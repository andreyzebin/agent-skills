#!/usr/bin/python3
"""Operate the exact Russian Habr editor or read an open statistics page on Linux."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

import gi
gi.require_version("Atspi", "2.0")
from gi.repository import Atspi

HERE = Path(__file__).resolve().parent
FIELD_NAMES = {"title": "Заголовок", "body": "Текст публикации"}


def children(node):
    for i in range(node.get_child_count()):
        child = node.get_child_at_index(i)
        if child:
            yield child


def walk(node, depth=0):
    yield node
    if depth < 29:
        for child in children(node):
            yield from walk(child, depth + 1)


def one(items, label):
    matches = list(items)
    if len(matches) != 1:
        raise RuntimeError(f"Expected one {label}; found {len(matches)}")
    return matches[0]


def attrs(node):
    return dict(item.split(":", 1) for item in node.get_attributes_as_array() if ":" in item)


def text(node):
    return Atspi.Text.get_text(node, 0, -1) or ""


def normalized(value):
    return " ".join(value.split())


def active(node, status):
    return node.get_state_set().contains(status)


def document(article, mode):
    routes = {"edit": rf"/ru/article/edit/{article}/?", "stats": rf"/ru/statistics/{article}(?:/.*)?"}
    matches = []
    for app in children(Atspi.get_desktop(0)):
        if app.get_name() not in {"Google Chrome", "Chromium"}:
            continue
        for frame in children(app):
            for node in walk(frame):
                if node.get_role_name() != "document web":
                    continue
                url = urlsplit(Atspi.Document.get_document_attribute_value(node, "URI") or "")
                if url.scheme == "https" and url.netloc == "habr.com" and re.fullmatch(routes[mode], url.path):
                    matches.append((frame, node))
    front = [(f, n) for f, n in matches if active(f, Atspi.StateType.ACTIVE)]
    visible = [(f, n) for f, n in front or matches if active(n, Atspi.StateType.SHOWING)]
    return one(visible or front or matches, f"Habr {mode} tab for article {article}")


def field(doc, label):
    return one((n for n in walk(doc) if n.get_role_name() == "entry" and n.get_name() == label), label)


def press(node, label):
    if not node.get_n_actions() or not node.do_action(0):
        raise RuntimeError(f"Could not activate {label}")


def button(doc, label):
    return one((n for n in walk(doc) if n.get_name() == label and n.get_role_name() == "push button"
                and active(n, Atspi.StateType.SENSITIVE)), f"{label!r} button")


def wait_for(read, label, attempts=16):
    last = "unavailable"
    for _ in range(attempts):
        try:
            result = read()
            if result:
                return result
        except RuntimeError as error:
            last = str(error)
        time.sleep(0.35)
    raise RuntimeError(f"{label}: {last}")


def fields(doc):
    return {key: text(field(doc, label)).rstrip("\n") for key, label in FIELD_NAMES.items()}


def editor_state(doc, article):
    data = fields(doc)
    return {"id": article, "title": data["title"],
            "body_sha256": sha256(data["body"].encode()).hexdigest(), "body_chars": len(data["body"])}


def output(record, path):
    if path:
        with path.open("x") as handle:
            json.dump(record, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    print(json.dumps(record, ensure_ascii=False, indent=2), flush=True)


def replace_fields(frame, doc, updates):
    if not active(frame, Atspi.StateType.ACTIVE):
        raise RuntimeError("Bring the exact Habr editor window to the foreground")
    for key in updates:
        item = field(doc, FIELD_NAMES[key])
        if not active(item, Atspi.StateType.EDITABLE):
            raise RuntimeError(f"Field {key} is not editable. Confirm Markdown mode.")
    with tempfile.TemporaryDirectory(prefix="habr-keyboard-") as directory:
        executable = Path(directory) / "keyboard"
        subprocess.run(["cc", "-Wall", "-Wextra", "-o", executable, HERE / "keyboard.c"], check=True, timeout=10)
        backup = subprocess.run(["wl-paste", "--primary", "--no-newline"], capture_output=True, timeout=3)
        keyboard = subprocess.Popen([executable], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            if keyboard.stdout.readline().strip() != b"ready":
                raise RuntimeError("Virtual keyboard unavailable. Check /dev/uinput and Wayland.")
            for key, wanted in updates.items():
                item = field(doc, FIELD_NAMES[key])
                if text(item).rstrip("\n") == wanted:
                    continue
                if not Atspi.Component.grab_focus(item):
                    raise RuntimeError(f"Could not focus {key}")
                wait_for(lambda: active(item, Atspi.StateType.FOCUSED), f"{key} did not receive focus")

                def focused():
                    if not active(frame, Atspi.StateType.ACTIVE) or not active(item, Atspi.StateType.FOCUSED):
                        raise RuntimeError(f"Focus changed before editing {key}")

                count = Atspi.Text.get_character_count(item)
                if count:
                    focused()
                    keyboard.stdin.write(b"a")
                    keyboard.stdin.flush()
                    time.sleep(0.25)
                    selection = Atspi.Text.get_selection(item, 0)
                    if not selection or (selection.start_offset, selection.end_offset) != (0, count):
                        raise RuntimeError(f"Whole-field selection failed: {key}")
                if wanted:
                    subprocess.run(["wl-copy", "--primary", "--type", "text/plain;charset=utf-8"],
                                   input=wanted.encode(), check=True, timeout=3)
                    focused()
                    keyboard.stdin.write(b"p")
                    keyboard.stdin.flush()
                else:
                    raise RuntimeError(f"Refusing to replace {key} with an empty value")
                wait_for(lambda: text(item).rstrip("\n") == wanted, f"Editor {key} differs after paste")
        finally:
            keyboard.stdin.close()
            keyboard.wait(timeout=4)
            if backup.returncode == 0:
                subprocess.run(["wl-copy", "--primary", "--type", "text/plain;charset=utf-8"],
                               input=backup.stdout, check=True, timeout=3)
            else:
                subprocess.run(["wl-copy", "--primary", "--clear"], check=True, timeout=3)


def chips(doc):
    values = {}
    for n in walk(doc):
        if "base-chips__added_hubs" in attrs(n).get("class", ""):
            label = one((c.get_name().strip() for c in children(n) if c.get_role_name() == "static"
                         and c.get_name().strip()), "hub chip label")
            values[label] = one((c for c in children(n) if "base-chips__delete" in
                                 attrs(c).get("class", "").split()), f"remove button for {label}")
    return values


def settings(doc, article):
    audience = field(doc, "Выберите целевую аудиторию")
    hubs = list(chips(doc))
    if not hubs:
        raise RuntimeError("Hub settings unavailable or empty")
    return {"id": article, "audience": text(audience).strip(), "hubs": hubs}


def choose(frame, item, label):
    if not active(frame, Atspi.StateType.ACTIVE) or not Atspi.Component.grab_focus(item):
        raise RuntimeError("Activate the exact Habr settings page before selecting a value")
    parent = item.get_parent().get_parent().get_parent()
    press(item, "selector")
    if not Atspi.EditableText.set_text_contents(item, ""):
        raise RuntimeError("Could not clear selector search field")
    if not Atspi.generate_keyboard_event(0, label, Atspi.KeySynthType.STRING):
        raise RuntimeError("Could not enter the option name")
    option = wait_for(lambda: one(
        (n for n in walk(parent) if n.get_role_name() == "list item" and any(
            c.get_role_name() == "static" and c.get_name().strip() == label for c in children(n))),
        f"available option {label!r}"), "Selection failed")
    press(option, label)


def route(frame, doc, article, args):
    before = json.loads(args.before.read_text())
    if settings(doc, article) != before:
        raise RuntimeError("Audience or hub order changed since inspection")
    wanted = args.hub or before["hubs"]
    if len(wanted) != len(set(wanted)):
        raise RuntimeError("Hub list contains duplicates")
    # Keeping a common prefix avoids re-adding hubs whose position is already correct.
    common = 0
    while common < min(len(wanted), len(before["hubs"])) and wanted[common] == before["hubs"][common]:
        common += 1
    for label in before["hubs"][common:]:
        press(chips(doc)[label], f"remove hub {label}")
        wait_for(lambda: label not in chips(doc), f"Hub still selected: {label}")
    for label in wanted[common:]:
        choose(frame, field(doc, "Выберите хабы"), label)
        wait_for(lambda: label in chips(doc), f"Hub was not selected: {label}")
    if args.audience and before["audience"] != args.audience:
        choose(frame, field(doc, "Выберите целевую аудиторию"), args.audience)
    expected = {"id": article, "audience": args.audience or before["audience"], "hubs": wanted}
    wait_for(lambda: settings(doc, article) == expected, "Editor audience or hub order differs")
    return expected


METRICS = {
    "Охват": "reach", "Среднее время": "average_time", "Общее время": "total_time",
    "Читатели": "readers", "Дочтения": "completions", "Доскроллы": "scroll_completions", "Отказы": "bounces",
}
STAGES = ["Начало страницы", "Начали читать", "1/4 текста", "Середина текста", "3/4 текста", "Дочтения"]


def collect_stats(doc, article):
    items = [normalized(n.get_name() or "") for n in walk(doc) if n.get_role_name() == "static"]
    items = [item for item in items if item]
    if "Статистика статьи" not in items:
        raise RuntimeError("Habr statistics page is not loaded or is unavailable for this account")
    start = items.index("Статистика статьи")
    if "ВОРОНКИ" not in items[start:]:
        raise RuntimeError("Statistics summary is incomplete")
    end = items.index("ВОРОНКИ", start)
    summary = items[start:end]
    record = {"timestamp": datetime.now().astimezone().isoformat(timespec="seconds"), "id": article}
    for label, key in METRICS.items():
        if label not in summary:
            raise RuntimeError(f"Missing Habr metric: {label}")
        value = summary[summary.index(label) + 1]
        if not re.match(r"^\d", value):
            raise RuntimeError(f"Unexpected Habr metric: {label} = {value!r}")
        record[key] = value
    for label in summary:
        if re.fullmatch(r"[\d.,KКMМ\s]+просмотров,?", label):
            record["views"] = label.split()[0]
            break
    mode = next((n.get_name() for n in walk(doc) if n.get_role_name() == "radio button"
                 and active(n, Atspi.StateType.CHECKED)), None)
    if mode:
        record["funnel_mode"] = mode
    marker = "Текущая статья"
    if mode in {"Дочтения", "Доскроллы"} and marker in items[end:]:
        funnel = items[items.index(marker, end):]
        depths = {}
        cursor = 0
        for stage in STAGES:
            try:
                found = funnel.index(stage, cursor)
                percent = funnel[found + 1]
            except (ValueError, IndexError):
                break
            if not re.fullmatch(r"\d+(?:[.,]\d+)?%", percent):
                break
            depths[stage] = percent
            cursor = found + 2
        if len(depths) == len(STAGES):
            record["funnel"] = depths
            record["comparison"] = funnel[1]
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ["inspect", "stage", "settings", "verify-settings", "route", "next", "save-settings", "confirm", "stats"]:
        sub = commands.add_parser(action)
        sub.add_argument("id", type=int)
        sub.add_argument("--out", type=Path)
        if action in {"stage", "route", "next", "save-settings", "verify-settings", "confirm"}:
            sub.add_argument("--before", type=Path, required=True)
        if action == "stage":
            sub.add_argument("--title-file", type=Path)
            sub.add_argument("--body", type=Path)
            sub.add_argument("--from-markdown", type=Path)
        if action == "stats":
            sub.add_argument("--require-funnel", action="store_true")
        if action == "route":
            sub.add_argument("--hub", action="append", default=[])
            sub.add_argument("--audience")
        if action == "confirm":
            sub.add_argument("--title", required=True)
            sub.add_argument("--hub", action="append", default=[])
            sub.add_argument("--contains", action="append", default=[])
            sub.add_argument("--body-changed", action="store_true")
            sub.add_argument("--allow-change", action="append", default=[],
                             choices=["images", "links", "code", "tables", "tags", "cover", "description"])
    args = parser.parse_args()
    try:
        if args.out and args.out.exists():
            raise RuntimeError(f"Output already exists: {args.out}")
        frame, doc = document(args.id, "stats" if args.action == "stats" else "edit")
        if args.action == "stats":
            record = collect_stats(doc, args.id)
            if args.require_funnel and (record.get("funnel_mode") != "Дочтения" or not record.get("funnel")):
                raise RuntimeError("Open Воронки → Дочтения and wait for the full depth chart")
            output(record, args.out)
        elif args.action == "inspect":
            output(wait_for(lambda: editor_state(doc, args.id), "Markdown editor fields not ready"), args.out)
        elif args.action in {"settings", "verify-settings"}:
            actual = settings(doc, args.id)
            if args.action == "verify-settings" and actual != json.loads(args.before.read_text()):
                raise RuntimeError(f"Audience or hub order differs from the approved settings: {actual}")
            output(actual, args.out)
        elif args.action in {"stage", "next"}:
            before = json.loads(args.before.read_text())
            if editor_state(doc, args.id) != before:
                raise RuntimeError("Article text or title changed since editor inspection")
            if args.action == "stage":
                updates = {key: file.read_text().rstrip("\n") for key, file in
                           {"title": args.title_file, "body": args.body}.items() if file}
                if args.from_markdown:
                    if updates:
                        raise RuntimeError("Use --from-markdown by itself or pass separate title/body files")
                    match = re.fullmatch(r"# ([^\n]+)\n+([\s\S]+)", args.from_markdown.read_text().strip())
                    if not match:
                        raise RuntimeError("Approved Markdown must start with a single-line H1")
                    updates = {"title": match[1], "body": match[2]}
                if "body" in updates:
                    relative = [src for src in re.findall(r"!\[[^\]]*\]\(<?([^>)\s]+)", updates["body"])
                                if urlsplit(src).scheme not in {"http", "https"}]
                    if relative:
                        raise RuntimeError(f"Upload and replace local article image references before staging: {relative}")
                if not updates or any(not value.strip() for value in updates.values()):
                    raise RuntimeError("Specify a nonempty approved title or body")
                replace_fields(frame, doc, updates)
                output(editor_state(doc, args.id), args.out)
            else:
                press(button(doc, "Далее к настройкам"), "Далее к настройкам")
                output(wait_for(lambda: settings(document(args.id, "edit")[1], args.id),
                                "Settings page did not open"), args.out)
        elif args.action == "route":
            if not args.hub and not args.audience:
                raise RuntimeError("Specify the approved audience or ordered hubs")
            try:
                output(route(frame, doc, args.id, args), args.out)
            except (RuntimeError, KeyError):
                print("Inspect the unsaved settings after the interrupted edit.", flush=True)
                raise
        elif args.action == "save-settings":
            if settings(doc, args.id) != json.loads(args.before.read_text()):
                raise RuntimeError("Editor routing settings differ from approved settings")
            press(button(doc, "Сохранить"), "Сохранить")
            wait_for(lambda: button(document(args.id, "edit")[1], "Опубликовать"),
                     "Expected live-update confirmation did not open")
            print("Live-update confirmation opened. Check its title, then use confirm.")
        elif args.action == "confirm":
            before = json.loads(args.before.read_text())
            if before["article_id"] != args.id:
                raise RuntimeError("Public pre-edit snapshot belongs to a different article")
            if args.body_changed and not args.contains:
                raise RuntimeError("Supply a distinctive approved --contains fragment for a text revision")
            url = f"https://habr.com/ru/articles/{args.id}/"
            if before["url"] != url:
                raise RuntimeError("Public snapshot does not match the expected URL")
            target = button(doc, "Опубликовать")
            container = target.get_parent().get_parent().get_parent()
            if not any(normalized(n.get_name() or "") == normalized(args.title) for n in walk(container)):
                raise RuntimeError("Expected title not found in the confirmation dialog")
            prior = subprocess.run(["python3", HERE / "public.py", url, "--before", args.before],
                                   text=True, capture_output=True, timeout=20)
            if prior.returncode:
                raise RuntimeError("Public article changed since inspection. " + prior.stderr.strip())
            frame, doc = document(args.id, "edit")
            target = button(doc, "Опубликовать")
            container = target.get_parent().get_parent().get_parent()
            if not any(normalized(n.get_name() or "") == normalized(args.title) for n in walk(container)):
                raise RuntimeError("Confirmation target changed while checking the public article")
            press(target, "Опубликовать")
            print(f"Confirmation clicked for article {args.id}; verifying the public page", flush=True)
            command = ["python3", HERE / "public.py", url, "--before", args.before, "--title", args.title]
            if args.body_changed:
                command.append("--body-changed")
            for flag, values in [("--hub", args.hub), ("--contains", args.contains),
                                 ("--allow-change", args.allow_change)]:
                for value in values:
                    command.extend([flag, value])
            for _ in range(4):
                time.sleep(1.5)
                result = subprocess.run(command, text=True, capture_output=True, timeout=20)
                if result.returncode == 0:
                    print(result.stdout, end="")
                    break
            else:
                raise RuntimeError(
                    "Update submitted but public verification failed. Inspect this same article before retrying. "
                    + result.stderr.strip())
    except (RuntimeError, ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    main()
