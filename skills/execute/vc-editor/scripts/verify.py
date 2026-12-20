#!/usr/bin/env python3
"""Check the public vc.ru page against a local editing plan."""
import argparse
from html import unescape
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.request import Request, urlopen

from lxml import html
from PIL import Image, ImageChops, ImageOps, ImageStat, UnidentifiedImageError


def fetch(url, limit=20 * 1024 * 1024):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"}), timeout=12) as response:
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError(f"Response too large: {urlsplit(url).hostname}")
        return response.geturl(), data


def document(url):
    check = urlsplit(url)
    if check.scheme != "https" or check.netloc != "vc.ru":
        raise ValueError("Use a public https://vc.ru/ URL")
    final, source = fetch(url)
    if urlsplit(final).netloc != "vc.ru":
        raise ValueError("Unexpected redirect outside vc.ru")
    return final, html.fromstring(source.decode("utf-8"))


def class_query(name):
    return f'contains(concat(" ", normalize-space(@class), " "), " {name} ")'


def normalized(text):
    return " ".join(text.split())


def link_target(link):
    parsed = urlsplit(link)
    if parsed.netloc in {"vc.ru", "api.vc.ru"} and "/redirect" in parsed.path:
        return parse_qs(parsed.query).get("to", [link])[0]
    return unescape(link)


def image_distance(original, fetched, crop=False):
    with Image.open(original) as expected, Image.open(BytesIO(fetched)) as actual:
        expected = ImageOps.exif_transpose(expected).convert("RGB")
        actual = ImageOps.exif_transpose(actual).convert("RGB")
        if crop:
            expected = ImageOps.fit(expected, (96, 96))
            actual = ImageOps.fit(actual, (96, 96))
        elif abs(expected.width / expected.height - actual.width / actual.height) > 0.065:
            return float("inf")
        diff = ImageChops.difference(expected.resize((96, 96)), actual.resize((96, 96)))
        return sum(ImageStat.Stat(diff).mean) / 3


def image_bytes(url, base):
    url = urljoin(base, url)
    if urlsplit(url).scheme != "https":
        raise ValueError("Public media must use HTTPS")
    return fetch(url)[1]


def verify_article(url, plan_path, topic, observe):
    final, doc = document(url)
    expected_id = re.search(r"/(\d+)(?:-|/|$)", urlsplit(url).path)
    actual_id = re.search(r"/(\d+)(?:-|/|$)", urlsplit(final).path)
    if not expected_id or not actual_id or expected_id[1] != actual_id[1]:
        raise ValueError("Public article ID did not survive redirect")
    bodies = doc.xpath(f'//article[{class_query("content__blocks")}]')
    if len(bodies) != 1:
        raise ValueError(f"Expected one public article body, found {len(bodies)}")
    body = bodies[0]
    title = normalized(doc.xpath("string(//h1)"))
    codes = [n.text_content().strip("\r\n") for n in body.xpath(f'.//*[{class_query("block-code")}]')]
    images = [i for f in body.xpath(".//figure[.//img]") for i in f.xpath("(.//img)[1]/@src")]
    links = {link_target(link) for link in body.xpath(".//a/@href")}
    print(json.dumps({"url": final, "title": title, "images": len(images), "code_lines": [
        len(code.splitlines()) for code in codes], "links": len(links)}, ensure_ascii=False), flush=True)
    if topic and not doc.xpath(f'//a[{class_query("content-header-author__subsite")} and normalize-space(.)=$topic]', topic=topic):
        # Header markup has also used a generic link within content-header.
        matches = doc.xpath('//*[contains(@class,"content-header")]//a[normalize-space(.)=$topic]', topic=topic)
        if not matches:
            raise ValueError(f"Public topic {topic!r} was not found in the article header")
    if not plan_path:
        if not observe:
            raise ValueError("Supply --plan for post-verification or --observe for an inventory")
        return
    plan = json.loads(plan_path.read_text())
    if title != normalized(plan["title"]):
        raise ValueError("Public title differs from the plan")
    expected_codes = [b["data"]["text"].strip("\r\n") for b in plan["blocks"] if b["type"] == "code"]
    if codes != expected_codes:
        raise ValueError(f"Code content or order differs. Expected {len(expected_codes)} native code blocks, found {len(codes)}")
    expected_images = [b["data"] for b in plan["blocks"] if b["type"] == "media"]
    if len(images) != len(expected_images):
        raise ValueError(f"Expected {len(expected_images)} public images, found {len(images)}")
    expected_links = set()
    for block in plan["blocks"]:
        if block["type"] in {"text", "header"}:
            frag = html.fragment_fromstring(block["data"]["text"], create_parent=True)
            expected_links.update(frag.xpath(".//a[not(starts-with(@href,'#'))]/@href"))
    if expected_links - links:
        raise ValueError(f"{len(expected_links - links)} article links missing from the public page")
    public_text = normalized(body.text_content())
    ordered_text = []
    for block in plan["blocks"]:
        if block["type"] not in {"text", "header"}:
            continue
        frag = html.fragment_fromstring(block["data"]["text"], create_parent=True)
        label = normalized(frag.text_content())
        ordered_text.append(re.sub(r"^(?:• |❝ |\d+\. )", "", label) if block["type"] == "text" else label)
    cursor = 0
    for label in ordered_text:
        offset = public_text.find(label, cursor)
        if offset < 0:
            raise ValueError(f"Article text differs or moved: {label[:100]!r}")
        cursor = offset + len(label)
    for index, (image, expected) in enumerate(zip(images, expected_images), 1):
        difference = image_distance(plan_path.parent / expected["file"], image_bytes(image, final))
        if difference > 11:
            raise ValueError(f"Public image {index} does not match {expected['file']} (difference {difference:.1f})")
    print("VERIFIED: title, text, links, code and the contents of all public images")


def verify_avatar(url, path):
    final, doc = document(url)
    if urlsplit(url).path.rstrip("/") != urlsplit(final).path.rstrip("/"):
        raise ValueError("Profile changed after redirect")
    photos = doc.xpath('//*[contains(@class,"subsite-card__avatar")]//img/@src')
    if not photos:
        photos = doc.xpath('//meta[@property="og:image"]/@content')
    if not photos or image_distance(path, image_bytes(photos[0], final), crop=True) > 18:
        raise ValueError("Public profile image differs from the supplied avatar")
    print("VERIFIED: public profile avatar")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?")
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--topic")
    parser.add_argument("--observe", action="store_true")
    parser.add_argument("--avatar", type=Path)
    parser.add_argument("--validate-image", type=Path)
    args = parser.parse_args()
    try:
        if args.validate_image:
            if args.validate_image.stat().st_size > 16 * 1024 * 1024:
                raise ValueError("Avatar exceeds 16 MiB")
            with Image.open(args.validate_image) as image:
                if image.format not in {"PNG", "JPEG", "WEBP"} or min(image.size) < 32:
                    raise ValueError("Avatar must be a PNG, JPEG or WebP of at least 32 × 32")
                image.verify()
        elif args.url and args.avatar:
            verify_avatar(args.url, args.avatar)
        elif args.url:
            verify_article(args.url, args.plan, args.topic, args.observe)
        else:
            parser.error("URL or --validate-image is required")
    except (ValueError, OSError, KeyError, UnidentifiedImageError) as error:
        parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    main()
