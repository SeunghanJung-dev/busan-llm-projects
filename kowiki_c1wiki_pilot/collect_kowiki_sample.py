#!/usr/bin/env python3
"""Download a Korean Wikipedia XML shard and count its category labels."""
from __future__ import annotations

import argparse
import bz2
import csv
import hashlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

# 분석 대상은 한국어 위키백과 전체가 아닌 첫 번째 분할 덤프입니다.
BASE_URL = "https://dumps.wikimedia.org/kowiki/latest"
DUMP_NAME = "kowiki-latest-pages-articles1.xml-p1p82407.bz2"
DUMP_URL = f"{BASE_URL}/{DUMP_NAME}"
MD5_URL = f"{BASE_URL}/kowiki-latest-md5sums.txt"
# 본문에 적힌 분류 링크를 찾습니다. 위키 문법 전체를 해석하지는 않습니다.
CATEGORY_RE = re.compile(r"\[\[\s*(?:분류|category)\s*:\s*([^\]|#]+)", re.IGNORECASE)


# Wikimedia XML의 namespace 접두어를 제외하고 요소 이름만 비교합니다.
def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def child_text(parent: ET.Element, wanted: str) -> str:
    for child in parent.iter():
        if local_name(child.tag) == wanted and child.text:
            return child.text.strip()
    return ""


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "C1-WIKI category-count pilot"})
    with urllib.request.urlopen(request, timeout=90) as response, destination.open("wb") as out:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)


def md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# 공식 MD5 목록의 날짜형 파일명과 latest 파일명을 같은 이름으로 맞춰 비교합니다.
def expected_md5(text: str, filename: str) -> str | None:
    suffix = filename.replace("kowiki-latest", "", 1)
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        listed_name = parts[-1].rsplit("/", 1)[-1]
        normalized = re.sub(r"^kowiki-\d{8}", "", listed_name)
        if normalized == suffix:
            return parts[0].lower()
    return None


# 한 문서에 같은 분류 링크가 반복되어도 해당 분류의 페이지 수는 1만 증가합니다.
def page_categories(wikitext: str) -> set[str]:
    return {match.strip() for match in CATEGORY_RE.findall(wikitext) if match.strip()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dump", type=Path, help="Use an existing .bz2 dump instead of downloading")
    parser.add_argument("--download-dir", type=Path, default=Path("work/kowiki_c1wiki_pilot"))
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("outputs/kowiki_c1wiki_pilot/wikipedia_category_counts.csv"),
    )
    args = parser.parse_args()

    download_dir = args.download_dir.resolve()
    dump_path = args.dump.resolve() if args.dump else download_dir / DUMP_NAME
    print("Step 1/5: checking dump file...", flush=True)
    if not dump_path.exists():
        print(f"Downloading {DUMP_URL}", file=sys.stderr)
        download(DUMP_URL, dump_path)
    if not dump_path.is_file():
        raise SystemExit(f"Dump file not found: {dump_path}")

    print(f"Step 2/5: dump ready ({dump_path.stat().st_size:,} bytes); checking MD5...", flush=True)
    md5_path = download_dir / "kowiki-latest-md5sums.txt"
    if not md5_path.exists():
        download(MD5_URL, md5_path)
    md5_text = md5_path.read_text(encoding="utf-8", errors="replace")
    actual_md5 = md5_file(dump_path)
    expected = expected_md5(md5_text, DUMP_NAME)
    if expected and actual_md5 != expected:
        raise SystemExit(f"MD5 mismatch: expected {expected}, got {actual_md5}")

    print("Step 3/5: MD5 check passed or no matching official entry; scanning XML categories...", flush=True)
    category_pages: Counter[str] = Counter()
    pages_with_categories = 0
    pages_scanned = 0
    root = None

    # 압축 XML을 페이지 단위로 순회해 덤프 전체를 메모리에 올리지 않습니다.
    with bz2.open(dump_path, "rb") as compressed:
        for event, element in ET.iterparse(compressed, events=("start", "end")):
            if root is None and event == "start":
                root = element
            if event != "end" or local_name(element.tag) != "page":
                continue

            # ns=0은 일반 문서입니다. 리다이렉트는 분류 집계 대상에서 제외합니다.
            if child_text(element, "ns") == "0":
                is_redirect = any(local_name(child.tag) == "redirect" for child in element)
                if not is_redirect:
                    revision = next(
                        (node for node in element.iter() if local_name(node.tag) == "revision"),
                        None,
                    )
                    if revision is not None:
                        wikitext = ""
                        for node in revision.iter():
                            if local_name(node.tag) == "text":
                                wikitext = node.text or ""
                                break
                        if wikitext.strip():
                            pages_scanned += 1
                            if pages_scanned % 5000 == 0:
                                print(f"  scanned {pages_scanned:,} pages; found {len(category_pages):,} categories so far", flush=True)
                            # 한 페이지에는 서로 다른 분류가 여러 개 붙을 수 있습니다.
                            categories = page_categories(wikitext)
                            if categories:
                                pages_with_categories += 1
                                category_pages.update(categories)

            # 처리한 XML 요소를 비워 큰 덤프에서도 메모리 사용을 제한합니다.
            element.clear()
            if root is not None:
                root.clear()

    print(f"Step 4/5: XML scan complete ({pages_scanned:,} pages; {len(category_pages):,} unique categories); writing CSV...", flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # UTF-8 BOM을 써서 Windows Excel에서 한글 분류명이 깨지지 않게 합니다.
    with args.output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["wikipedia_category", "page_count"])
        writer.writerows(category_pages.most_common())
    print(f"Step 5/5: CSV saved ({len(category_pages):,} rows).", flush=True)

    if expected is None:
        checksum_status = "official checksum entry unavailable"
    else:
        checksum_status = "matched"
    print(f"Dump: {dump_path}")
    print(f"MD5: {actual_md5} ({checksum_status})")
    print(f"Non-redirect main-namespace pages with text scanned: {pages_scanned:,}")
    print(f"Pages with at least one category: {pages_with_categories:,}")
    print(f"Unique categories: {len(category_pages):,}")
    print(f"Results: {args.output.resolve()}")


if __name__ == "__main__":
    main()
