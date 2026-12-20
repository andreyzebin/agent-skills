#!/usr/bin/env python3
"""Build a local vc.ru editing plan and preview from HTML or Habr Markdown."""

import argparse
from html import escape
import json
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import unquote, urlsplit

from lxml import etree, html
from markdown_it import MarkdownIt
from PIL import Image, ImageDraw, ImageFont


IMAGE_FORMATS = {"PNG": "png", "JPEG": "jpg", "WEBP": "webp", "GIF": "gif"}
INLINE = {"a", "b", "strong", "i", "em", "code", "s", "del", "u", "br", "sub", "sup"}
LANG = {"sh": "bash", "shell": "bash", "py": "python", "text": "plaintext",
        "js": "javascript", "ts": "typescript"}
CODE_LANGUAGES = {"bash", "plaintext", "python", "javascript", "typescript", "sql", "php"}


def plain(node):
    return " ".join(node.text_content().split())


def inline(node):
    parts = [escape(node.text or "")]
    for child in node:
        tag = child.tag
        if tag == "a":
            href = child.get("href", "")
            url = urlsplit(href)
            if url.scheme not in {"https", "http", "mailto"} and not href.startswith("#"):
                raise ValueError(f"Unsupported inline link {href!r}. Use an absolute URL or an anchor.")
            parts.append(f'<a href="{escape(href, quote=True)}">{inline(child)}</a>')
        elif tag == "br":
            parts.append("<br>")
        elif tag in INLINE:
            parts.append(f"<{tag}>{inline(child)}</{tag}>")
        elif tag in {"span", "p", "div"}:
            parts.append(inline(child))
            if child.getnext() is not None and tag != "span":
                parts.append("<br>")
        else:
            raise ValueError(f"Unsupported inline element: {tag!r}")
        parts.append(escape(child.tail or ""))
    return "".join(parts).strip()


def read_source(path):
    source = path.read_text()
    if path.suffix.lower() in {".md", ".markdown"}:
        # Render Habr spoiler wrappers as containers while Markdown parses their contents.
        source = re.sub(r'^<spoiler\s+title="([^"]+)">\s*$', r'<details><summary>\1</summary>\n', source, flags=re.M)
        source = re.sub(r"^</spoiler>\s*$", "\n</details>\n", source, flags=re.M)
        source = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"]).render(source)
    elif path.suffix.lower() not in {".html", ".htm"}:
        raise ValueError("Expected .html or .md article")
    doc = html.fromstring(source)
    article = doc.xpath("//article | //main[not(.//article)]")
    if len(article) > 1:
        raise ValueError("Source has multiple articles")
    return article[0] if article else doc.find("body") if doc.find("body") is not None else doc


def table_image(rows, width, target):
    font = ImageFont.truetype("DejaVuSans.ttf", 31)
    bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 31)
    columns = len(rows[0])
    if columns > 8 or any(len(row) != columns for row in rows):
        raise ValueError("Table must be rectangular with at most eight columns")
    # Allocate more room to prose columns, retaining a minimum for short numeric cells.
    minimum = width / (2 * columns)
    weights = [max(1, min(26, max(len(row[i]) for row in rows))) for i in range(columns)]
    widths = [round(minimum + (width / 2) * w / sum(weights)) for w in weights]
    widths[-1] += width - sum(widths)

    def wrap(text, available, face):
        lines, current = [], ""
        for word in text.split():
            if face.getlength(word) > available:
                raise ValueError(f"Table cell contains a word too wide to render: {word!r}")
            candidate = f"{current} {word}".strip()
            if face.getlength(candidate) > available:
                lines.append(current)
                current = word
            else:
                current = candidate
        return lines + [current]

    wrapped = [[wrap(cell, widths[i] - 32, bold if j == 0 else font)
                for i, cell in enumerate(row)] for j, row in enumerate(rows)]
    heights = [max(map(len, row)) * 43 + 24 for row in wrapped]
    if sum(heights) > 4000:
        raise ValueError("Table image exceeds 4000 px. Split it into smaller tables.")
    image = Image.new("RGB", (width + 1, sum(heights) + 1), "white")
    draw = ImageDraw.Draw(image)
    y = 0
    for j, (row, height) in enumerate(zip(wrapped, heights)):
        fill = "#e9eff6" if j == 0 else ("white" if j % 2 else "#f6f8fb")
        draw.rectangle((0, y, width, y + height), fill=fill)
        x = 0
        for cell, cell_width in zip(row, widths):
            for k, line in enumerate(cell):
                draw.text((x + 16, y + 12 + 43 * k), line, font=bold if j == 0 else font, fill="#182331")
            x += cell_width
        y += height
    grid = "#a0aec0"
    y = 0
    for height in [*heights, 0]:
        draw.line((0, y, width, y), fill=grid, width=2)
        y += height
    x = 0
    for cell_width in [*widths, 0]:
        draw.line((x, 0, x, image.height - 1), fill=grid, width=2)
        x += cell_width
    image.save(target)


def build(args, output):
    article = read_source(args.source)
    titles = article.xpath("./h1")
    if len(titles) != 1:
        raise ValueError("Expected one top-level H1 as the article title")
    plan = {"version": 1, "title": plain(titles[0]), "blocks": []}
    blocks = plan["blocks"]
    preview = []
    seen_prompt = 0

    def add(kind, data, markup):
        blocks.append({"type": kind, "data": data})
        preview.append(markup)

    def local_image(source, label, cover=False):
        if not source.is_file():
            raise ValueError(f"Image file missing: {source}")
        with Image.open(source) as image:
            image.verify()
            extension = IMAGE_FORMATS.get(image.format)
        if not extension:
            raise ValueError(f"Unsupported image format: {source}")
        if source.stat().st_size > 16 * 1024 * 1024:
            raise ValueError(f"Image exceeds 16 MiB: {source}")
        target = f"assets/{len(blocks):03d}.{extension}"
        shutil.copyfile(source, output / target)
        add("media", {"file": target, "title": label, "cover": cover},
            f'<figure><img src="{target}" alt="{escape(label, quote=True)}"></figure>')

    def image_node(node, label=""):
        src = node.get("src", "")
        url = urlsplit(src)
        if not src or url.scheme or url.netloc or Path(unquote(url.path)).is_absolute():
            raise ValueError(f"Use a local relative image path or pass a local --cover: {src!r}")
        local_image(args.source.parent / unquote(url.path), label or node.get("alt", ""))

    def visit(node, list_depth=0):
        nonlocal seen_prompt
        tag = node.tag
        if not isinstance(tag, str):
            return
        if tag == "h1":
            return
        if tag in {"details", "spoiler"}:
            summaries = node.xpath("./summary")
            label = plain(summaries[0]) if summaries else node.get("title", "")
            if label:
                add("header", {"style": "h3", "text": escape(label)}, f"<h3>{escape(label)}</h3>")
            if (node.text or "").strip():
                raise ValueError("Unexpected unwrapped spoiler text")
            for child in node:
                if child.tag != "summary":
                    visit(child)
        elif tag in {"h2", "h3", "h4", "h5", "h6"}:
            style = "h2" if tag == "h2" else "h3"
            label = inline(node)
            add("header", {"style": style, "text": label}, f"<{style}>{label}</{style}>")
        elif tag == "pre":
            source = node.xpath("./code")
            code = source[0] if source else node
            lang = next((c.removeprefix("language-") for c in code.get("class", "").split()
                         if c.startswith("language-")), "plaintext")
            lang = LANG.get(lang, lang)
            # Markdown rendering adds one terminal newline to fenced code.
            value = code.text_content().removesuffix("\n")
            add("code", {"text": value, "lang": lang if lang in CODE_LANGUAGES else "",
                         "lineWrapping": False}, f"<pre><code>{escape(value)}</code></pre>")
        elif tag == "blockquote":
            value = "\n".join(c.text_content() for c in node if isinstance(c.tag, str))
            if not value:
                value = node.text_content().strip()
            if args.copy_quote and value.startswith(args.copy_quote):
                seen_prompt += 1
                add("code", {"text": value, "lang": "plaintext", "lineWrapping": True},
                    f"<pre class=wrap><code>{escape(value)}</code></pre>")
            else:
                label = inline(node)
                add("text", {"text": f"<p>❝ {label}</p>"}, f"<blockquote>{label}</blockquote>")
        elif tag == "table":
            if node.xpath(".//a|.//img|.//table|.//td[@colspan or @rowspan]|.//th[@colspan or @rowspan]"):
                raise ValueError("Use a simple table without linked cells, nested content or spans")
            rows = [[plain(cell) for cell in row.xpath("./th|./td")] for row in node.xpath(".//tr")]
            if not rows or not rows[0]:
                raise ValueError("Empty table")
            target = f"assets/{len(blocks):03d}.png"
            table_image(rows, args.table_width, output / target)
            caption = node.xpath("./caption")
            title = plain(caption[0]) if caption else ""
            add("media", {"file": target, "title": title, "rows": rows},
                f'<figure><img src="{target}" alt="{escape(title or "Table", quote=True)}"></figure>')
        elif tag in {"ul", "ol"}:
            start = int(node.get("start", "1"))
            for i, item in enumerate(node.xpath("./li"), start):
                nested = item.xpath("./ul|./ol")
                for child in nested:
                    item.remove(child)
                label = inline(item)
                prefix = f"{i}. " if tag == "ol" else "• "
                prefix = "  " * list_depth + prefix
                add("text", {"text": f"<p>{prefix}{label}</p>"}, f"<p>{prefix}{label}</p>")
                for child in nested:
                    visit(child, list_depth + 1)
        elif tag in {"figure", "p", "img"} and (tag == "img" or node.xpath(".//img")):
            image = [node] if tag == "img" else node.xpath("./img")
            caption = node.xpath("./figcaption")
            if len(image) != 1 or (node.text or "").strip() or any((c.tail or "").strip() for c in node):
                raise ValueError("Expected a standalone source image")
            if any(c.tag not in {"img", "figcaption"} for c in node):
                raise ValueError("Unsupported image wrapper")
            image_node(image[0], plain(caption[0]) if caption else "")
        elif tag == "hr":
            add("delimiter", {}, "<hr>")
        elif tag == "p":
            label = inline(node)
            if label:
                add("text", {"text": f"<p>{label}</p>"}, f"<p>{label}</p>")
        elif tag in {"div", "section", "main", "article"} and not (node.text or "").strip():
            for child in node:
                visit(child)
        else:
            raise ValueError(f"Unsupported article element: {tag!r}")

    if args.cover:
        local_image(args.cover, "", cover=True)
    for node in article:
        visit(node)
        if (node.tail or "").strip():
            raise ValueError("Unexpected unwrapped article text")
    if args.copy_quote and seen_prompt != 1:
        raise ValueError(f"Expected exactly one quote matching --copy-quote, found {seen_prompt}")
    if not plan["title"] or not blocks:
        raise ValueError("Article needs a title and body")

    (output / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
    (output / "preview.html").write_text(
        '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(plan["title"])}</title><style>'
        'body{font:17px/1.55 system-ui;max-width:740px;margin:3rem auto;padding:0 1rem}'
        'h1,h2,h3{line-height:1.2}figure{margin:1.5rem 0}img{max-width:100%;height:auto}'
        'pre{padding:1rem;background:#eef1f4;overflow:auto}.wrap{white-space:pre-wrap}'
        '</style><article>'
        f'<h1>{escape(plan["title"])}</h1>{"".join(preview)}</article></html>'
    )
    print(f"Prepared {len(blocks)} blocks, {sum(b['type'] == 'code' for b in blocks)} code, "
          f"{sum(b['type'] == 'media' for b in blocks)} images")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cover", type=Path)
    parser.add_argument("--copy-quote", help="Unique opening phrase of a quote to make copyable")
    parser.add_argument("--table-width", type=int, default=1200, choices=range(900, 1601, 100))
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=args.output.parent, prefix=".vc-prepare-") as directory:
            staging = Path(directory) / "package"
            (staging / "assets").mkdir(parents=True)
            build(args, staging)
            staging.rename(args.output)
    except (ValueError, OSError, etree.LxmlError) as error:
        parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    main()
