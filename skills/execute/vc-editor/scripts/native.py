#!/usr/bin/python3
"""Handle the matching browser confirmation or the GNOME avatar file chooser."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from urllib.parse import parse_qs, urlsplit

import gi
gi.require_version("Atspi", "2.0")
from gi.repository import Atspi


def children(node):
    for i in range(node.get_child_count()):
        child = node.get_child_at_index(i)
        if child:
            yield child


def walk(node, depth=0):
    yield node
    if depth < 28:
        for child in children(node):
            yield from walk(child, depth + 1)


def one(items, description):
    values = list(items)
    if len(values) != 1:
        raise RuntimeError(f"Expected one {description}, found {len(values)}")
    return values[0]


def chrome_frames():
    for app in children(Atspi.get_desktop(0)):
        if app.get_name() in {"Google Chrome", "Chromium"}:
            yield from children(app)


def uri(node):
    return urlsplit(Atspi.Document.get_document_attribute_value(node, "URI") or "")


def is_editor(url, article):
    query = parse_qs(url.query)
    return url.scheme == "https" and url.netloc == "vc.ru" and (
        url.path.rstrip("/") == f"/editor/edit/{article}" or
        (query.get("modal") == ["editor"] and query.get("id") == [article])
    )


def click(node, description):
    if not node.do_action(0):
        raise RuntimeError(f"Could not activate {description}")


def button(node, names):
    return one((n for n in walk(node) if n.get_role_name() == "push button"
                and n.get_name() in names and n.get_state_set().contains(Atspi.StateType.SENSITIVE)),
               " / ".join(sorted(names)) + " button")


def confirm(article, action):
    name = "Опубликовать" if action == "publish" else "Сохранить"
    phrase = "Опубликовать пост?" if action == "publish" else "Сохранить изменения?"
    frame, doc = one(((frame, n) for frame in chrome_frames() for n in walk(frame)
                      if n.get_role_name() == "document web" and n.get_state_set().contains(Atspi.StateType.SHOWING)
                      and is_editor(uri(n), article)), "matching VC editor")
    click(button(doc, {name}), name)
    for _ in range(20):
        dialogs = [n for n in walk(frame) if n.get_role_name() in {"dialog", "alert"}
                   and n.get_name() == "vc.ru says"]
        if dialogs:
            dialog = one(dialogs, "VC confirmation")
            if not any(n.get_name() == phrase for n in walk(dialog)):
                raise RuntimeError("Unexpected VC confirmation text. Inspect the open dialog.")
            click(button(dialog, {"OK", "ОК"}), phrase)
            print(f"Confirmed {name} for article {article}", flush=True)
            return
        time.sleep(0.25)
    if action == "publish":
        raise RuntimeError("Expected publish confirmation did not appear")
    print(f"Save clicked for article {article}. Verify public persistence.", flush=True)


def avatar(profile, path):
    one((n for f in chrome_frames() for n in walk(f) if n.get_role_name() == "document web"
         and n.get_state_set().contains(Atspi.StateType.SHOWING)
         and uri(n).scheme == "https" and uri(n).netloc == "vc.ru" and uri(n).path == profile),
        "matching VC profile")
    downloads = Path(subprocess.check_output(["xdg-user-dir", "DOWNLOAD"], text=True).strip())
    if downloads == Path.home() and (Path.home() / "Downloads").is_dir():
        downloads = Path.home() / "Downloads"
    if not downloads.is_dir():
        raise RuntimeError(f"Downloads directory unavailable: {downloads}")
    with tempfile.NamedTemporaryFile(dir=downloads, prefix="vc-avatar-", suffix=path.suffix) as staged:
        shutil.copyfile(path, staged.name)
        name = Path(staged.name).name
        for _ in range(20):
            dialogs = [f for a in children(Atspi.get_desktop(0)) if a.get_name() == "xdg-desktop-portal-gnome"
                       for f in children(a) if f.get_name() in {"Open File", "Open Files", "Открыть файл"}]
            if dialogs:
                dialog = one(dialogs, "GNOME file chooser")
                rows = [n for n in walk(dialog) if n.get_role_name() == "table row"
                        and (n.get_name() or "").startswith(name + " ")]
                if rows:
                    row = one(rows, "staged image row")
                    selection = row.get_parent().get_selection_iface()
                    if not selection.select_child(row.get_index_in_parent()):
                        raise RuntimeError("Could not select staged avatar")
                    if not row.get_state_set().contains(Atspi.StateType.SELECTED):
                        raise RuntimeError("Staged avatar row was not selected")
                    click(button(dialog, {"Select", "Open", "Выбрать", "Открыть"}), "select avatar")
                    for _ in range(15):
                        if not dialog.get_state_set().contains(Atspi.StateType.SHOWING):
                            time.sleep(1)
                            return
                        time.sleep(0.2)
                    raise RuntimeError("Avatar chooser did not close")
            time.sleep(0.25)
    raise RuntimeError("Avatar chooser could not find the staged file. Open Downloads in the chooser and retry.")


parser = argparse.ArgumentParser(description=__doc__)
commands = parser.add_subparsers(dest="command", required=True)
dialog = commands.add_parser("confirm")
dialog.add_argument("id")
dialog.add_argument("action", choices=["save", "publish"])
file = commands.add_parser("avatar")
file.add_argument("profile")
file.add_argument("image", type=Path)
args = parser.parse_args()
try:
    if args.command == "confirm":
        confirm(args.id, args.action)
    else:
        avatar(args.profile, args.image)
except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as error:
    parser.exit(1, f"ERROR: {error}\n")
