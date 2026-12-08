#!/usr/bin/env python3
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "xnli_bilingual_sample.csv"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    rows = list(csv.DictReader(DATA.open(encoding="utf-8")))
    assert rows, "prepared sample is empty"
    assert {r["language"] for r in rows} == {"en", "es"}
    assert {r["label"] for r in rows} == {"entailment", "neutral", "contradiction"}
    group_splits = defaultdict(set)
    group_langs = defaultdict(set)
    pair_splits = defaultdict(set)
    for row in rows:
        group_splits[row["original_pair_group_id"]].add(row["split"])
        group_langs[row["original_pair_group_id"]].add(row["language"])
        pair_splits[row["normalized_pair_sha256"]].add(row["split"])
    assert all(len(v) == 1 for v in group_splits.values()), "group leakage"
    assert all(v == {"en", "es"} for v in group_langs.values()), "missing bilingual pair"
    assert all(len(v) == 1 for v in pair_splits.values()), "exact-pair leakage"
    balance = Counter((r["split"], r["language"], r["label"]) for r in rows)

    outputs = [
        ROOT / "data" / "raw" / "download_manifest.json",
        ROOT / "data" / "processed" / "xnli_bilingual_sample.csv",
        ROOT / "data" / "processed" / "split_manifest.csv",
        ROOT / "data" / "processed" / "clinical_candidate_sample.csv",
        ROOT / "reports" / "data_audit.json",
    ]
    manifest = {str(p.relative_to(ROOT)): {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in outputs}
    (ROOT / "reports" / "output_checksums.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    expected = json.loads((ROOT / "configs" / "expected_checksums.json").read_text(encoding="utf-8"))["processed_outputs"]
    mismatches = [k for k, v in expected.items() if manifest.get(k, {}).get("sha256") != v["sha256"]]
    for k, v in expected.items():
        print(f"{'MATCH' if k not in mismatches else 'MISMATCH':8s} {k} {manifest[k]['sha256']}")
    if mismatches:
        print("FAIL: processed outputs differ from the reference run: " + ", ".join(mismatches))
        return 1
    print(f"PASS: {len(rows)} rows; {len(group_splits)} grouped pairs; no grouped/exact leakage; outputs identical to reference run")
    print(json.dumps({"class_balance": {"|".join(k): v for k, v in sorted(balance.items())}}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

