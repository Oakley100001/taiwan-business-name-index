#!/usr/bin/env python3
"""Build a privacy-minimized Taiwan tax-ID-to-name index."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import tempfile
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_SOURCE = "https://eip.fia.gov.tw/data/BGMOPEN1.zip"
UBN_RE = re.compile(r"^\d{8}$")


def obtain_source(source: str, temp_dir: Path) -> Path:
    if source.startswith(("https://", "http://")):
        target = temp_dir / "BGMOPEN1.zip"
        request = urllib.request.Request(source, headers={"User-Agent": "taiwan-business-name-index/1.0"})
        with urllib.request.urlopen(request, timeout=180) as response, target.open("wb") as output:
            shutil.copyfileobj(response, output)
        return target
    return Path(source)


def open_csv(source: Path):
    if zipfile.is_zipfile(source):
        archive = zipfile.ZipFile(source)
        csv_names = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if len(csv_names) != 1:
            archive.close()
            raise ValueError("Expected exactly one CSV in the source archive")
        binary = archive.open(csv_names[0])
        text = io.TextIOWrapper(binary, encoding="utf-8-sig", newline="")
        return archive, text
    binary = source.open("rb")
    text = io.TextIOWrapper(binary, encoding="utf-8-sig", newline="")
    return binary, text


def load_index(source: Path) -> tuple[dict[str, dict[str, str]], str]:
    owner, stream = open_csv(source)
    partitions: dict[str, dict[str, str]] = {}
    dataset_date = ""
    try:
        reader = csv.DictReader(stream)
        required = {"統一編號", "營業人名稱"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("Source CSV is missing required government fields")
        first_column = reader.fieldnames[0]
        for row in reader:
            ubn = str(row.get("統一編號") or "").strip()
            name = str(row.get("營業人名稱") or "").strip()
            if not ubn and not name and not dataset_date:
                dataset_date = str(row.get(first_column) or "").strip()
            if not UBN_RE.fullmatch(ubn) or not name:
                continue
            partition = partitions.setdefault(ubn[:3], {})
            previous = partition.get(ubn)
            if previous and previous != name:
                raise ValueError(f"Conflicting official names for UBN {ubn}")
            partition[ubn] = name
    finally:
        stream.close()
        owner.close()
    return partitions, dataset_date


def write_site(partitions: dict[str, dict[str, str]], output: Path, source_url: str, dataset_date: str) -> None:
    if output.exists():
        shutil.rmtree(output)
    data_dir = output / "data"
    data_dir.mkdir(parents=True)
    digest = hashlib.sha256()
    entry_count = 0
    for prefix in sorted(partitions):
        payload = json.dumps(dict(sorted(partitions[prefix].items())), ensure_ascii=False, separators=(",", ":"))
        (data_dir / f"{prefix}.json").write_text(payload + "\n", encoding="utf-8")
        digest.update(payload.encode("utf-8"))
        entry_count += len(partitions[prefix])
    meta = {
        "source": "財政部財政資訊中心－全國營業（稅籍）登記資料集",
        "source_url": source_url,
        "license": "政府資料開放授權條款－第 1 版",
        "license_url": "https://data.gov.tw/license",
        "dataset_date": dataset_date,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "entry_count": entry_count,
        "partition_count": len(partitions),
        "content_sha256": digest.hexdigest(),
        "published_fields": ["統一編號", "營業人名稱"],
    }
    (data_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output / "index.html").write_text(
        """<!doctype html><html lang=\"zh-Hant\"><meta charset=\"utf-8\">\n"
        "<title>Taiwan Business Name Index</title><body><h1>Taiwan Business Name Index</h1>\n"
        "<p>僅發布財政部公開的統一編號與營業人名稱索引。</p>\n"
        "<p>資料提供機關：財政部財政資訊中心。資料依政府資料開放授權條款－第 1 版使用。</p>\n"
        "<p><a href=\"data/meta.json\">更新資訊</a> · <a href=\"https://data.gov.tw/dataset/9400\">官方資料集</a></p></body></html>\n""",
        encoding="utf-8",
    )
    (output / ".nojekyll").write_text("", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default=DEFAULT_SOURCE)
    parser.add_argument("--output", default="site")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        source_path = obtain_source(args.source, Path(temp))
        partitions, dataset_date = load_index(source_path)
    if not partitions:
        raise SystemExit("No valid government records found")
    write_site(partitions, Path(args.output), args.source, dataset_date)


if __name__ == "__main__":
    main()
