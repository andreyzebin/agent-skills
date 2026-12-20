#!/usr/bin/env python3
"""Snapshot a Habr article or verify its public revision."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from lxml import html


def cls(name):
    return f'contains(concat(" ", normalize-space(@class), " "), " {name} ")'


def norm(text):
    return " ".join(text.split())


def snapshot(url):
    parsed = urlsplit(url)
    match = re.fullmatch(r"/(ru|en)/articles/(\d+)/?", parsed.path)
    if parsed.scheme != "https" or parsed.netloc != "habr.com" or not match:
        raise ValueError("Use https://habr.com/ru/articles/ID/ or the equivalent /en/ URL")
    clean = f"https://habr.com{parsed.path.rstrip('/')}/"
    with urlopen(Request(clean, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"}),
                 timeout=14) as response:
        final = urlsplit(response.geturl())
        if final.netloc != "habr.com" or final.path.rstrip("/") != parsed.path.rstrip("/"):
            raise ValueError("Public article redirected away from the requested ID")
        doc = html.fromstring(response.read(16 * 1024 * 1024).decode("utf-8"))
    bodies = doc.xpath('//*[@id="post-content-body"]')
    if len(bodies) != 1:
        raise ValueError("Expected exactly one article body")
    body = bodies[0]
    text = norm(body.text_content())
    title = norm(doc.xpath("string(//h1)"))
    if not text or not title:
        raise ValueError("Public article title or body is empty")
    hubs = doc.xpath(f'//*[{cls("tm-publication-hubs")}]//a[contains(@href,"/hubs/")]')
    if not hubs:
        hubs = doc.xpath('//a[contains(@class,"tm-publication-hub")]')
    if not hubs:
        raise ValueError("Public hub list unavailable")
    article = body.xpath("ancestor::article[1]")[0]
    author = article.xpath(f'(.//a[{cls("tm-user-info__username")}])[1]/@href')
    reach = article.xpath(f'.//*[{cls("reach-counter")}]//*[{cls("tm-icon-counter__value")}]')
    vote = doc.xpath('//*[contains(@class,"tm-votes-lever_appearance-article")]')
    votes = vote[0] if vote else None
    return {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "article_id": int(match[2]), "url": clean,
        "title": title, "author_url": urljoin(clean, author[0]) if author else None,
        "body_sha256": sha256(text.encode()).hexdigest(),
        "body_html_sha256": sha256(html.tostring(body, encoding="utf-8", with_tail=False)).hexdigest(),
        "body_text": text,
        "images": body.xpath(".//img/@src"),
        "links": body.xpath(".//a/@href"),
        "code": [n.text_content() for n in body.xpath(".//pre")],
        "tables": [[norm(td.text_content()) for td in t.xpath(".//td|.//th")] for t in body.xpath(".//table")],
        "hubs": [norm(a.text_content()).removesuffix(" *") for a in hubs],
        "tags": doc.xpath('//meta[@name="keywords"]/@content'),
        "cover": doc.xpath('//meta[@property="og:image"]/@content'),
        "description": doc.xpath('//meta[@property="og:description"]/@content'),
        "score": norm(" ".join(votes.xpath('.//*[contains(@class,"__score")]/text()'))) or None if votes is not None else None,
        "vote_detail": votes.get("title") if votes is not None else None,
        "reach": norm(reach[0].text_content()) if reach else None,
        "reach_exact": reach[0].get("title") if reach else None,
        "comments": norm(doc.xpath('string(//*[contains(@class,"article-comments-counter-link")][1])')) or None,
    }


def verify(before, current, args):
    if (before["article_id"], before["url"]) != (current["article_id"], current["url"]):
        raise ValueError("Snapshot belongs to a different public article")
    if args.title and current["title"] != args.title:
        raise ValueError("Public title differs from --title")
    if args.hub and current["hubs"] != args.hub:
        raise ValueError(f"Hub order differs. Current hubs: {current['hubs']!r}")
    for label in args.contains:
        if norm(label) not in current["body_text"]:
            raise ValueError(f"Approved fragment missing: {label[:100]!r}")
    frozen = {"author_url", "images", "links", "code", "tables", "tags", "cover", "description"}
    if not args.hub:
        frozen.add("hubs")
    if not args.title:
        frozen.add("title")
    if not args.body_changed:
        frozen.update({"body_sha256", "body_html_sha256"})
    frozen.difference_update(args.allow_change)
    changes = sorted(k for k in frozen if before[k] != current[k])
    if changes:
        raise ValueError("Unexpected public changes: " + ", ".join(changes))
    if args.body_changed and current["body_sha256"] == before["body_sha256"]:
        raise ValueError("Article text still matches the pre-edit snapshot")
    print("VERIFIED: public article and requested changes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--before", type=Path)
    parser.add_argument("--title")
    parser.add_argument("--hub", action="append", default=[])
    parser.add_argument("--contains", action="append", default=[])
    parser.add_argument("--body-changed", action="store_true")
    parser.add_argument("--allow-change", action="append", default=[],
                        choices=["images", "links", "code", "tables", "tags", "cover", "description"])
    args = parser.parse_args()
    try:
        current = snapshot(args.url)
        if args.out:
            with args.out.open("x") as handle:
                json.dump(current, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
        print(json.dumps({k: v for k, v in current.items()
                          if k not in {"body_text", "code", "tables", "links", "images"}},
                         ensure_ascii=False, indent=2), flush=True)
        if args.before:
            verify(json.loads(args.before.read_text()), current, args)
        elif args.title or args.hub or args.contains or args.body_changed or args.allow_change:
            raise ValueError("Verification options require a --before snapshot")
    except (ValueError, OSError, KeyError, IndexError) as error:
        parser.exit(1, f"ERROR: {error}\n")


if __name__ == "__main__":
    main()
