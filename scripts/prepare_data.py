#!/usr/bin/env python3
"""Audit pinned source snapshots and build a deterministic bilingual NLI sample.

The output contains XNLI only. Clinical simplification pairs are exported as
UNREVIEWED candidates and are never assigned NLI labels automatically.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
LABELS = {0: "entailment", 1: "neutral", 2: "contradiction"}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", str(text)).casefold()
    return re.sub(r"\s+", " ", text).strip()


def digest(*parts: object) -> str:
    value = "\x1f".join(str(p) for p in parts)
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def schema_report(path: Path) -> dict:
    pf = pq.ParquetFile(path)
    metadata = pf.schema_arrow.metadata or {}
    return {
        "rows": pf.metadata.num_rows,
        "columns": pf.schema_arrow.names,
        "arrow_schema": str(pf.schema_arrow),
        "huggingface_metadata": metadata.get(b"huggingface", b"").decode("utf-8", "replace"),
    }


def load_xnli(lang: str, split: str) -> pd.DataFrame:
    path = RAW / f"xnli_{lang}_{split}.parquet"
    frame = pd.read_parquet(path, columns=["premise", "hypothesis", "label"])
    if list(frame.columns) != ["premise", "hypothesis", "label"]:
        raise AssertionError(f"Unexpected fields for {path.name}: {list(frame.columns)}")
    bad = sorted(set(frame.label.dropna().astype(int)) - set(LABELS))
    if bad:
        raise AssertionError(f"Unexpected XNLI labels in {path.name}: {bad}")
    frame["label"] = frame.label.astype(int)
    return frame


def original_xnli_pair_ids() -> dict:
    """Return source-authored pairIDs for XNLI dev by language and row.

    The XNLI test split is the held-out final test set and is deliberately not
    opened during data preparation.
    """
    result: dict[tuple[str, str, int], str] = {}
    with zipfile.ZipFile(RAW / "xnli-1.0.zip") as zf:
        for split in ("dev",):
            member = f"XNLI-1.0/xnli.{split}.tsv"
            with zf.open(member) as binary:
                rows = (line.decode("utf-8") for line in binary)
                reader = csv.DictReader(rows, delimiter="\t")
                counters: Counter[str] = Counter()
                for row in reader:
                    lang = row["language"]
                    idx = counters[lang]
                    counters[lang] += 1
                    result[(split, lang, idx)] = row["pairID"]
    return result


def build_xnli(max_groups_per_class: int) -> tuple[pd.DataFrame, dict]:
    en = load_xnli("en", "train")
    es = load_xnli("es", "train")
    if len(en) != len(es):
        raise AssertionError(f"EN/ES train row count mismatch: {len(en)} != {len(es)}")
    if not en.label.equals(es.label):
        mismatch = int((en.label != es.label).sum())
        raise AssertionError(f"EN/ES train label mismatch at {mismatch} row(s)")

    groups: dict[str, list[int]] = defaultdict(list)
    for idx, row in en.iterrows():
        group_id = digest("xnli", "train", norm(row.premise), norm(row.hypothesis), int(row.label))
        groups[group_id].append(int(idx))

    by_label: dict[int, list[str]] = defaultdict(list)
    for group_id, indices in groups.items():
        by_label[int(en.iloc[indices[0]].label)].append(group_id)
    selected: set[str] = set()
    for label in LABELS:
        ranked = sorted(by_label[label], key=lambda gid: digest("seed=42", gid))
        selected.update(ranked[:max_groups_per_class])

    split_by_group: dict[str, str] = {}
    for label in LABELS:
        chosen = [gid for gid in selected if int(en.iloc[groups[gid][0]].label) == label]
        ordered = sorted(chosen, key=lambda gid: digest("dev-seed=42", gid))
        dev_n = max(1, round(len(ordered) * 0.10))
        for position, gid in enumerate(ordered):
            split_by_group[gid] = "dev" if position < dev_n else "train"

    records = []
    for gid in sorted(selected):
        for idx in groups[gid]:
            for lang, frame in (("en", en), ("es", es)):
                row = frame.iloc[idx]
                records.append({
                    "example_id": digest("xnli", "train", idx, lang)[:24],
                    "source_dataset": "facebook/xnli",
                    "source_revision": "b8dd5d7af51114dbda02c0e3f6133f332186418e",
                    "source_split": "train",
                    "source_row_index": idx,
                    "source_pair_id": "",
                    "pair_id_status": "derived row-index surrogate; HF train config exposes no source-authored pairID",
                    "original_pair_group_id": gid,
                    "language": lang,
                    "premise": row.premise,
                    "hypothesis": row.hypothesis,
                    "label_id": int(row.label),
                    "label": LABELS[int(row.label)],
                    "split": split_by_group[gid],
                    "translation_provenance": "original MultiNLI English" if lang == "en" else "machine-translated MultiNLI training data per XNLI documentation",
                })
    data = pd.DataFrame.from_records(records)
    pair_hash = data.apply(lambda r: digest(r.language, norm(r.premise), norm(r.hypothesis), r.label_id), axis=1)
    data["normalized_pair_sha256"] = pair_hash
    split_conflicts = data.groupby("normalized_pair_sha256").split.nunique()
    cross_split_exact = int((split_conflicts > 1).sum())
    if cross_split_exact:
        raise AssertionError(f"Exact normalized pair leakage across train/dev: {cross_split_exact}")
    group_conflicts = data.groupby("original_pair_group_id").split.nunique()
    if int((group_conflicts > 1).sum()):
        raise AssertionError("A bilingual/duplicate group crossed splits")

    audit = {
        "selected_unique_groups": len(selected),
        "records": len(data),
        "duplicate_source_rows_grouped": sum(max(0, len(groups[gid]) - 1) for gid in selected),
        "cross_split_exact_normalized_pairs": cross_split_exact,
        "class_balance": data.groupby(["split", "language", "label"]).size().rename("count").reset_index().to_dict("records"),
    }
    return data, audit


def audit_validation() -> dict:
    en = load_xnli("en", "validation")
    es = load_xnli("es", "validation")
    if len(en) != len(es) or not en.label.equals(es.label):
        raise AssertionError("XNLI EN/ES validation pairing or labels do not align by row")
    ids = original_xnli_pair_ids()
    matched = sum(1 for i in range(len(en)) if ids.get(("dev", "en", i)) and ids.get(("dev", "es", i)))
    same_ids = sum(1 for i in range(len(en)) if ids.get(("dev", "en", i)) == ids.get(("dev", "es", i)))
    return {
        "rows_per_language": len(en),
        "labels": {LABELS[k]: int(v) for k, v in en.label.value_counts().sort_index().items()},
        "source_pair_ids_found_both_languages": matched,
        "same_source_pair_id_across_en_es": same_ids,
        "translation_provenance": "XNLI dev/test were translated by professional translators; training MT provenance differs",
    }


def export_clinical_candidates() -> dict:
    records = []
    gem_counts = {}
    for split in ("train", "validation"):
        path = RAW / f"gem_cochrane_{split}.json"
        frame = pd.read_json(path)
        required = {"gem_id", "doi", "source", "target"}
        if not required.issubset(frame.columns):
            raise AssertionError(f"GEM fields missing in {path.name}: {required - set(frame.columns)}")
        gem_counts[split] = len(frame)
        for _, row in frame.head(25).iterrows():
            records.append({
                "candidate_id": row.gem_id,
                "source_dataset": "GEM/cochrane-simplification",
                "source_split": split,
                "group_id": str(row.doi),
                "language": "en",
                "source": row.source,
                "target": row.target,
                "nli_label": "",
                "review_status": "UNREVIEWED_NOT_GOLD",
                "alignment_caveat": "paragraphs are roughly aligned; target may omit, aggregate, or add context",
            })

    clara_csic = pd.read_csv(RAW / "claramed1200_csic.tsv", sep="\t")
    # HF uses an unquoted semicolon delimiter and semicolons can occur in either
    # text field. Parse against the authoritative CSIC source strings instead of
    # guessing at a delimiter position.
    clara_lines = (RAW / "claramed1200.csv").read_text(encoding="utf-8-sig").splitlines()
    clara_header = clara_lines[0].split(";", 1)
    known_sources = sorted({str(value) for value in clara_csic["SOURCE"]}, key=len, reverse=True)
    clara_records = []
    for line_number, line in enumerate(clara_lines[1:], start=2):
        source = next((candidate for candidate in known_sources if line.startswith(candidate + ";")), None)
        if source is None:
            raise AssertionError(f"HF CLARA row {line_number} cannot be aligned to a CSIC source")
        clara_records.append((source, line[len(source) + 1 :]))
    clara = pd.DataFrame(clara_records, columns=clara_header)
    clara_columns = list(clara.columns)
    source_col = next((c for c in clara.columns if "source" in str(c).casefold() or "special" in str(c).casefold()), None)
    target_cols = [c for c in clara.columns if "target" in str(c).casefold() or "simpl" in str(c).casefold()]
    if source_col is None or not target_cols:
        raise AssertionError(f"Could not identify CLARA source/target fields: {clara_columns}")
    target_col = target_cols[-1]
    if not {"FILE_ID", "SOURCE", "SYNT_SIMPLIFIED", "SYNT_LEX_SIMPLIFIED"}.issubset(clara_csic.columns):
        raise AssertionError(f"Unexpected DIGITAL.CSIC fields: {list(clara_csic.columns)}")
    source_to_ids: dict[str, list[str]] = defaultdict(list)
    source_target_to_ids: dict[tuple[str, str], list[str]] = defaultdict(list)
    for _, csic_row in clara_csic.iterrows():
        source_to_ids[norm(csic_row["SOURCE"])].append(str(csic_row["FILE_ID"]))
        source_target_to_ids[(str(csic_row["SOURCE"]), str(csic_row["SYNT_SIMPLIFIED"]))].append(str(csic_row["FILE_ID"]))
        source_target_to_ids[(str(csic_row["SOURCE"]), str(csic_row["SYNT_LEX_SIMPLIFIED"]))].append(str(csic_row["FILE_ID"]))
    hf_sources_found_in_csic = sum(1 for value in clara[source_col] if norm(value) in source_to_ids)
    hf_targets_syntactic = sum(
        1 for _, row in clara.iterrows()
        if ((clara_csic.SOURCE == row[source_col]) & (clara_csic.SYNT_SIMPLIFIED == row[target_col])).any()
    )
    hf_targets_syntactic_lexical = sum(
        1 for _, row in clara.iterrows()
        if ((clara_csic.SOURCE == row[source_col]) & (clara_csic.SYNT_LEX_SIMPLIFIED == row[target_col])).any()
    )
    for idx, row in clara.head(25).iterrows():
        source_key = norm(row[source_col])
        file_ids = source_target_to_ids.get((str(row[source_col]), str(row[target_col])), [])
        records.append({
            "candidate_id": f"claramed1200:{idx}",
            "source_dataset": "CLARA-MeD/claramed1200",
            "source_split": "train",
            "group_id": file_ids[0] if file_ids else digest("claramed-source", source_key),
            "language": "es",
            "source": row[source_col],
            "target": row[target_col],
            "nli_label": "",
            "review_status": "UNREVIEWED_NOT_GOLD",
            "alignment_caveat": "manual simplification pair; entailment still requires claim-completeness review before NLI use",
        })
    pd.DataFrame(records).to_csv(OUT / "clinical_candidate_sample.csv", index=False)
    return {
        "gem_rows": gem_counts,
        "gem_fields": ["gem_id", "doi", "source", "target"],
        "claramed_rows": len(clara),
        "claramed_fields": clara_columns,
        "claramed_csic_rows": len(clara_csic),
        "claramed_csic_fields": list(clara_csic.columns),
        "hf_sources_matched_to_csic_source": hf_sources_found_in_csic,
        "hf_targets_matching_csic_syntactic": hf_targets_syntactic,
        "hf_targets_matching_csic_syntactic_lexical": hf_targets_syntactic_lexical,
        "claramed_source_field_used": str(source_col),
        "claramed_target_field_used": str(target_col),
        "exported_candidates": len(records),
        "assigned_nli_labels": 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-groups-per-class", type=int, default=600)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    required = list(RAW.glob("*"))
    if not required:
        raise SystemExit("No raw snapshots found. Run scripts/download_data.py first.")

    schemas = {}
    for lang in ("en", "es"):
        for split in ("train", "validation"):
            name = f"xnli_{lang}_{split}.parquet"
            schemas[name] = schema_report(RAW / name)
    data, split_audit = build_xnli(args.max_groups_per_class)
    validation_audit = audit_validation()
    clinical_audit = export_clinical_candidates()

    data.to_csv(OUT / "xnli_bilingual_sample.csv", index=False)
    manifest_cols = ["original_pair_group_id", "source_row_index", "label", "split"]
    data[manifest_cols].drop_duplicates().sort_values(manifest_cols).to_csv(OUT / "split_manifest.csv", index=False)
    audit = {
        "label_mapping_verified_from_hf_schema": LABELS,
        "schemas": schemas,
        "train_sample": split_audit,
        "official_validation": validation_audit,
        "clinical_sources": clinical_audit,
        "held_out_final_test_accessed": False,
        "training_started": False,
    }
    (REPORTS / "data_audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

