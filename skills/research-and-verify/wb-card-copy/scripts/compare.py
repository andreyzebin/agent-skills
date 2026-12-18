#!/usr/bin/env python3
"""Compare seller and candidate galleries without relying on image order."""

import argparse
from itertools import product
import json
from pathlib import Path

from PIL import Image, UnidentifiedImageError


def dhash(path):
    with Image.open(path) as image:
        pixels = list(image.convert("L").resize((9, 8), Image.Resampling.LANCZOS).getdata())
    result = 0
    for row in range(8):
        for column in range(8):
            position = row * 9 + column
            result = (result << 1) | (pixels[position] > pixels[position + 1])
    return result


def read_gallery(directory):
    if not directory.is_dir():
        raise ValueError(f"{directory}: expected a gallery directory")
    fingerprints = {}
    skipped = []
    for path in sorted(directory.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue
        try:
            fingerprints[path.name] = dhash(path)
        except (OSError, UnidentifiedImageError):
            skipped.append(path.name)
    if not fingerprints:
        raise ValueError(f"{directory}: no readable images (skipped: {', '.join(skipped)})")
    return fingerprints, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--max-distance", type=int, default=2)
    parser.add_argument("--offset", type=int, help="Compare positions with this shift in the candidate gallery")
    args = parser.parse_args()
    if not 0 <= args.max_distance <= 64:
        parser.error("--max-distance must be between 0 and 64")

    try:
        originals, skipped_originals = read_gallery(args.originals)
        candidate, skipped_candidate = read_gallery(args.candidate)
    except ValueError as error:
        parser.error(str(error))

    if args.offset is None:
        pairs = product(originals, candidate)
    else:
        candidate_names = list(candidate)
        pairs = (
            (original, candidate_names[index + args.offset])
            for index, original in enumerate(originals)
            if 0 <= index + args.offset < len(candidate_names)
        )
    matches = []
    pairs_compared = 0
    for original_name, candidate_name in pairs:
        pairs_compared += 1
        distance = (originals[original_name] ^ candidate[candidate_name]).bit_count()
        if distance <= args.max_distance:
            matches.append({
                "original": original_name,
                "candidate": candidate_name,
                "distance": distance,
            })
    matches.sort(key=lambda pair: (pair["distance"], pair["original"], pair["candidate"]))
    print(json.dumps({
        "originals_read": len(originals),
        "candidate_read": len(candidate),
        "skipped_originals": skipped_originals,
        "skipped_candidate": skipped_candidate,
        "max_distance": args.max_distance,
        "offset": args.offset,
        "pairs_compared": pairs_compared,
        "matches": matches,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
