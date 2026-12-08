#!/usr/bin/env python3
"""Validate the human-reviewed clinical probe and write the frozen gold file.

Input: annotation/clinical_probe_review.xlsx (or the CSV with the same columns)
after the reviewer has filled `reviewer_label`, `reviewer`, `review_date` and
`adjudication_status` for every row.

Output: data/processed/clinical_probe_gold.csv plus a SHA-256 in
reports/clinical_probe_gold.sha256. The gold file is EVALUATION ONLY: it must
never be used for training, prompt selection or decoding choices.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"entailment", "neutral", "contradiction"}
STATUSES = {"accepted", "corrected", "excluded"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=str(ROOT / "annotation" / "clinical_probe_review.xlsx"))
    args = parser.parse_args()
    path = Path(args.input)
    df = pd.read_excel(path, dtype=str) if path.suffix == ".xlsx" else pd.read_csv(path, dtype=str)
    df = df.fillna("")
    for col in ("reviewer_label", "adjudication_status", "reviewer", "review_date"):
        df[col] = df[col].str.strip()
    df["reviewer_label"] = df["reviewer_label"].str.lower()
    df["adjudication_status"] = df["adjudication_status"].str.lower()

    problems: list[str] = []
    for r in df.itertuples():
        if r.adjudication_status not in STATUSES:
            problems.append(f"{r.item_id}: adjudication_status is '{r.adjudication_status}' (needs accepted/corrected/excluded)")
            continue
        if r.adjudication_status == "excluded":
            continue
        if r.reviewer_label not in LABELS:
            problems.append(f"{r.item_id}: reviewer_label '{r.reviewer_label}' is not entailment/neutral/contradiction")
        if r.adjudication_status == "accepted" and r.reviewer_label != r.draft_label:
            problems.append(f"{r.item_id}: status 'accepted' but reviewer_label differs from draft_label (use 'corrected')")
        if r.adjudication_status == "corrected" and r.reviewer_label == r.draft_label:
            problems.append(f"{r.item_id}: status 'corrected' but reviewer_label equals draft_label (use 'accepted')")
        if not r.reviewer or not r.review_date:
            problems.append(f"{r.item_id}: reviewer and review_date are required")
    if problems:
        print(f"FAIL: {len(problems)} problem(s) to fix in {path.name}:")
        print("\n".join("  - " + p for p in problems[:60]))
        return 1

    gold = df[df.adjudication_status != "excluded"].copy()
    gold["label"] = gold["reviewer_label"]
    keep = ["item_id", "item_type", "language", "source_dataset", "source_id", "group_id", "premise", "hypothesis",
            "label", "draft_label", "adjudication_status", "draft_error_type", "ambiguity_flag", "reviewer", "review_date",
            "source_licence"]
    out = ROOT / "data" / "processed" / "clinical_probe_gold.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    gold[keep].to_csv(out, index=False, encoding="utf-8")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "clinical_probe_gold.sha256").write_text(f"{digest}  data/processed/clinical_probe_gold.csv\n")

    agree = (gold.adjudication_status == "accepted").mean()
    print(f"PASS: {len(gold)} gold items ({(df.adjudication_status == 'excluded').sum()} excluded); draft-label agreement {agree:.1%}")
    print(gold.groupby(["language", "label"]).size().to_string())
    print(f"sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
