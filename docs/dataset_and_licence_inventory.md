# Dataset inventory and licensing evidence

Audit date: 2026-12-01 (re-verified 2026-12-03). “Verified” below means verified against the pinned files actually downloaded; it is not legal advice.

| Source | Actual structure | Pair/group identity | Provenance and caveats | License evidence | Decision |
|---|---|---|---|---|---|
| XNLI, `facebook/xnli` | Per-language train/validation Parquet: `premise`, `hypothesis`, `label`; label IDs `0 entailment`, `1 neutral`, `2 contradiction` | HF train omits source-authored MultiNLI `pairID`; stable row index plus content hash is used as a disclosed surrogate. Original XNLI 1.0 dev TSV supplies source `pairID`, checked across EN/ES. | English train derives from MultiNLI; Spanish train is machine translated. XNLI dev/test translations were produced by professional translators. Train and validation must not be described as having the same translation quality. | XNLI upstream `LICENSE` is CC BY-NC 4.0. MultiNLI is a mixed-source corpus: most under OANC terms, fiction portions under several terms. The MIT license found in a MultiNLI code repository is not a blanket corpus license. | Eligible for non-commercial course research with attribution; publication license review remains required. Do not claim commercial clearance. |
| GEM Cochrane Simplification | JSON-array fields: `gem_id`, `doi`, `source`, `target`; train and validation | Group by DOI, not row, to avoid review-level leakage | English paragraph pairs are roughly aligned. A target may omit details, aggregate claims, or contain context not licensed as an automatic NLI entailment label. | Pinned dataset card states CC BY 4.0. | Candidate pool only; zero gold labels; draft labels prepared for human review (evaluation probe only). |
| CLARA-MeD `claramed1200` | HF CSV: 1,200 `SOURCE`/`TARGET` Spanish pairs. CSIC TSV: `FILE_ID`, `SOURCE`, `SYNT_SIMPLIFIED`, `SYNT_LEX_SIMPLIFIED`. All 1,200 HF targets match the CSIC syntactic+lexical variant; for 101 rows the two CSIC variants are identical. | Group by EudraCT/file ID; 1,195 unique source strings across 1,200 rows | The HF CSV has unquoted semicolons inside fields, so ordinary delimiter parsing can corrupt records. The tested parser aligns exact CSIC source prefixes. Manual simplification still does not guarantee complete NLI entailment. | HF card metadata says CC BY-NC 4.0. DIGITAL.CSIC DOI record `10.20350/digitalCSIC/16110` says CC BY-NC-SA 4.0. | Conflict resolved operationally in favor of the authoritative repository’s more restrictive CC BY-NC-SA 4.0; written clarification is still required before redistribution/model licensing. Candidate pool only. |
| Qwen2.5-0.5B-Instruct | Decoder-only instruction model; API metadata reports public, ungated, enabled | Immutable repository commit pinned: `7ae557604adf67be50417f59c2c2f167def9a775` | Repository metadata/card/license were reachable; actual weight download, tokenizer load, and inference remain untested. | Pinned repository exposes Apache 2.0 license file. | Milestone 2 gate: load weights/tokenizer and run an inference smoke test before any training. |

## License conclusions that are intentionally not made

- The audit does not determine whether every training-data term propagates to adapter weights.
- It does not select a final Hugging Face adapter license.
- It does not treat “open access” as equivalent to permission for every reuse.
- It does not treat a repository’s code license as the dataset’s license.

Until the CLARA conflict and MultiNLI mixed-source terms are cleared, the safest publication path is to distribute code, manifests, attribution, and the adapter only after instructor/institutional confirmation; do not redistribute source text in the model repository.

## Captured evidence

The bundle includes pinned cards, upstream license text, DIGITAL.CSIC Dublin Core metadata, URLs, repository revisions, byte sizes, and SHA-256 checksums in `data/raw/download_manifest.json`.

