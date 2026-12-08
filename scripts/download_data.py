#!/usr/bin/env python3
"""Download pinned public source snapshots and record SHA-256 checksums.

This script downloads only the pinned public sources and never downloads a held-out clinical test set.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import ssl
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import certifi

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
EVIDENCE = ROOT / "evidence"

XNLI_REV = "b8dd5d7af51114dbda02c0e3f6133f332186418e"
GEM_REV = "75a92ae445171fa1b7641a229bfe3c77c0d8723d"
CLARA_REV = "5d4a64ea5b316302c34db7e13d63918859330edf"
QWEN_REV = "7ae557604adf67be50417f59c2c2f167def9a775"

FILES = {
    "xnli_en_train.parquet": f"https://huggingface.co/datasets/facebook/xnli/resolve/{XNLI_REV}/en/train-00000-of-00001.parquet",
    "xnli_es_train.parquet": f"https://huggingface.co/datasets/facebook/xnli/resolve/{XNLI_REV}/es/train-00000-of-00001.parquet",
    "xnli_en_validation.parquet": f"https://huggingface.co/datasets/facebook/xnli/resolve/{XNLI_REV}/en/validation-00000-of-00001.parquet",
    "xnli_es_validation.parquet": f"https://huggingface.co/datasets/facebook/xnli/resolve/{XNLI_REV}/es/validation-00000-of-00001.parquet",
    "xnli-1.0.zip": "https://dl.fbaipublicfiles.com/XNLI/XNLI-1.0.zip",
    "gem_cochrane_train.json": f"https://huggingface.co/datasets/GEM/cochrane-simplification/resolve/{GEM_REV}/train.json",
    "gem_cochrane_validation.json": f"https://huggingface.co/datasets/GEM/cochrane-simplification/resolve/{GEM_REV}/validation.json",
    "claramed1200.csv": f"https://huggingface.co/datasets/CLARA-MeD/claramed1200/resolve/{CLARA_REV}/claramed1200.csv",
    "claramed1200_csic.tsv": "https://digital.csic.es/bitstream/10261/346579/1/claramed_synt_simp_aligned.tsv",
}

EVIDENCE_FILES = {
    "source_cards/xnli_hf_README.md": f"https://huggingface.co/datasets/facebook/xnli/raw/{XNLI_REV}/README.md",
    "licenses/XNLI_LICENSE.txt": "https://raw.githubusercontent.com/facebookresearch/XNLI/main/LICENSE",
    "source_cards/XNLI_UPSTREAM_README.md": "https://raw.githubusercontent.com/facebookresearch/XNLI/main/README.md",
    "source_cards/multinli_hf_README.md": "https://huggingface.co/datasets/nyu-mll/multi_nli/raw/b510fee6f0dcd395795a6a9b337ca81d970d8d1e/README.md",
    "source_cards/gem_cochrane_README.md": f"https://huggingface.co/datasets/GEM/cochrane-simplification/raw/{GEM_REV}/README.md",
    "source_cards/claramed1200_hf_README.md": f"https://huggingface.co/datasets/CLARA-MeD/claramed1200/raw/{CLARA_REV}/README.md",
    "source_cards/claramed1200_csic_dc.xml": "https://digital.csic.es/references?format=dc&item_id=545986",
    "source_cards/qwen_model_README.md": f"https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/raw/{QWEN_REV}/README.md",
    "licenses/qwen_LICENSE.txt": f"https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/raw/{QWEN_REV}/LICENSE",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path, force: bool) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not force:
        return {"status": "reused", "bytes": dest.stat().st_size, "sha256": sha256(dest)}
    request = urllib.request.Request(url, headers={"User-Agent": "bilingual-clinical-fc-data-prep/1.0"})
    tls = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(request, timeout=120, context=tls) as response:
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
            shutil.copyfileobj(response, tmp)
            tmp_path = Path(tmp.name)
    os.replace(tmp_path, dest)
    return {"status": "downloaded", "bytes": dest.stat().st_size, "sha256": sha256(dest)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    expected_all = json.loads((ROOT / "configs" / "expected_checksums.json").read_text(encoding="utf-8"))
    expected = {**expected_all["raw_sources"], **expected_all["evidence"]}
    raw_mismatches: list[str] = []
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "files": {},
    }
    for name, url in FILES.items():
        result = download(url, RAW / name, args.force)
        key = str(Path("data/raw") / name)
        manifest["files"][key] = {"url": url, **result}
        ok = result["sha256"] == expected.get(key, {}).get("sha256")
        if not ok:
            raw_mismatches.append(key)
        print(f"{result['status']:10s} {name} {result['bytes']} bytes  sha256 {'OK' if ok else 'MISMATCH'}")
    for rel, url in EVIDENCE_FILES.items():
        result = download(url, EVIDENCE / rel, args.force)
        key = str(Path("evidence") / rel)
        manifest["files"][key] = {"url": url, **result}
        ok = result["sha256"] == expected.get(key, {}).get("sha256")
        note = "OK" if ok else "CHANGED UPSTREAM (warning only; evidence page, not training data)"
        print(f"{result['status']:10s} {rel} {result['bytes']} bytes  sha256 {note}")
    out = RAW / "download_manifest.json"
    payload = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    out.write_text(payload, encoding="utf-8")
    report_copy = ROOT / "reports" / "source_download_manifest.json"
    report_copy.parent.mkdir(parents=True, exist_ok=True)
    report_copy.write_text(payload, encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}")
    print(f"wrote {report_copy.relative_to(ROOT)}")
    if raw_mismatches:
        print("FAIL: raw source checksum mismatch: " + ", ".join(raw_mismatches))
        return 1
    print(f"PASS: all {len(FILES)} raw source files match the pinned SHA-256 values")
    return 0


if __name__ == "__main__":
    sys.exit(main())

