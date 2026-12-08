# Bilingual Clinical Factual-Consistency Classification

Fine-tuning `Qwen/Qwen2.5-0.5B-Instruct` (pinned revision `7ae557604adf67be50417f59c2c2f167def9a775`) with one LoRA adapter to classify premise/hypothesis pairs in English and Spanish as **entailment**, **neutral** or **contradiction**.

This folder is the isolated project workspace that you upload to Google Colab. Run it with the notebook `bilingual-clinical-factual-consistency-classification.ipynb`, which is delivered next to this zip.

## Layout

| Path | Purpose |
|---|---|
| `configs/sources.lock.json` | Pinned dataset and model revisions plus licence status |
| `configs/expected_checksums.json` | Reference SHA-256 values for raw sources and prepared outputs |
| `requirements/data-preparation.txt` | Pinned CPU environment for Milestone 1 |
| `requirements/training.txt` | Pinned GPU environment for Milestones 2 to 4 (resolved; GPU-tested in Milestone 2) |
| `scripts/download_data.py` | Downloads the pinned public sources and enforces their checksums |
| `scripts/prepare_data.py` | Builds the balanced, grouped bilingual XNLI train/dev sample and exports the 75 clinical candidates |
| `scripts/verify_outputs.py` | Checks balance, grouping and leakage, and that outputs match the reference run byte for byte |
| `scripts/finalise_clinical_probe.py` | Validates your reviewed clinical labels and freezes the evaluation-only gold file |
| `tests/test_data_contract.py` | Four data-contract tests |
| `annotation/` | Empty in this package; the reviewed clinical probe is uploaded here at Milestone 4 |
| `docs/` | Annotation guide, dataset and licence inventory, publication checklist |
| `evidence/` | Captured licence texts and source cards |
| `data/raw/`, `data/processed/`, `reports/` | Filled by the notebook; raw data is not shipped |

## Data boundaries

- XNLI (English and Spanish) is the only training and development data. Spanish training text is machine-translated; XNLI dev/test was professionally translated.
- The **held-out final test set** is the XNLI test split (5,010 pairs per language) plus the human-reviewed clinical probe. Neither is used for training, prompt selection or decoding choices. Data preparation does not open the XNLI test split.
- Clinical candidates from GEM Cochrane (CC BY 4.0) and CLARA-MeD (CC BY-NC-SA 4.0) are evaluation only. They are never used for training and their text is never uploaded to Hugging Face.
- English and Spanish versions of a pair, and exact duplicates, always share one split.
- No real patient data are used.

## Reproduce Milestone 1 without the notebook

```bash
python -m venv .venv && .venv/bin/pip install -r requirements/data-preparation.txt
.venv/bin/python scripts/download_data.py
.venv/bin/python scripts/prepare_data.py --max-groups-per-class 600
.venv/bin/python scripts/verify_outputs.py
.venv/bin/python -m unittest discover -s tests -v
```

The final line of `verify_outputs.py` must start with `PASS:` and report that outputs are identical to the reference run.
