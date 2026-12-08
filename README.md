# Bilingual Clinical Factual-Consistency Classification

Fine-tuning **Qwen/Qwen2.5-0.5B-Instruct** with one **LoRA** adapter to decide whether a plain-language adaptation is faithful to its source, in **English and Spanish**.

Given a **premise** (the source statement) and a **hypothesis** (the adapted statement), the model answers with exactly one word:

- `entailment`: the premise supports the complete hypothesis;
- `contradiction`: the hypothesis conflicts with an explicit fact in the premise;
- `neutral`: the premise neither supports nor contradicts the hypothesis.

This is an educational research project. The model is **not a clinical tool**.

## Results

The experiment compares the pinned base checkpoint used zero-shot with the same checkpoint plus one LoRA adapter (epoch 1, selected on dev macro-F1 by a rule fixed in advance). Prompt, parser and greedy decoding were frozen before the held-out evaluation, which was run once.

**XNLI test (held out, 5,010 pairs per language)**

| Model | Language | Accuracy | Macro-F1 | Recall N |
|---|---|---|---|---|
| Zero-shot | all | 0.587 | 0.536 | 0.156 |
| **LoRA** | all | **0.759** | **0.754** | **0.580** |
| Zero-shot | en | 0.622 | 0.574 | 0.189 |
| **LoRA** | en | **0.786** | **0.781** | **0.599** |
| Zero-shot | es | 0.552 | 0.498 | 0.123 |
| **LoRA** | es | **0.732** | **0.727** | **0.560** |

Macro-F1 rises by **+0.218** (95% bootstrap CI 0.207 to 0.228; McNemar exact test p < 1e-200, 2,406 items fixed vs 679 broken).

**Clinical probe (119 human-reviewed GEM Cochrane and CLARA-MeD items, evaluation only)**

| Model | Accuracy | Macro-F1 |
|---|---|---|
| Zero-shot | 0.513 | 0.473 |
| LoRA | 0.597 | 0.597 |

The probe gain is indicative only: McNemar p = 0.13 (23 items fixed vs 13 broken), and the probe was reviewed by a single annotator. Accuracy on controlled contradictions fell from 0.739 to 0.630 and Spanish probe macro-F1 fell from 0.518 to 0.440. Clinical performance is **not established**.

Full tables, statistics and limitations are in the [model card](docs/model_card.md) and the [process document](docs/process_document.pdf).

## Links

- Merged model on Hugging Face: [QuadBMJ/qwen2.5-0.5b-instruct-lora-bilingual-clinical-nli](https://huggingface.co/QuadBMJ/qwen2.5-0.5b-instruct-lora-bilingual-clinical-nli)
- GGUF (Q4_K_M) build: [QuadBMJ/qwen2.5-0.5b-instruct-lora-bilingual-clinical-nli-Q4_K_M-GGUF](https://huggingface.co/QuadBMJ/qwen2.5-0.5b-instruct-lora-bilingual-clinical-nli-Q4_K_M-GGUF)
- Base model: [Qwen/Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) at revision `7ae557604adf67be50417f59c2c2f167def9a775`
- Training data: [facebook/xnli](https://huggingface.co/datasets/facebook/xnli) (English and Spanish)

The adapter weights are not stored in this repository; download the model from Hugging Face.

## Reproduce

Everything runs in Google Colab (a free T4 GPU is enough; training takes about 11 minutes). Run the four notebooks in [`notebooks/`](notebooks/) in this order:

| # | Notebook | What it does | Main output |
|---|---|---|---|
| 1 | `bilingual_clinical_factual_consistency_classification.ipynb` | Verifies the workspace zip, downloads and checksums the pinned sources, builds the grouped, class-balanced train/dev sample (3,240 / 360) and runs the leakage and data-contract checks. CPU only. | `data-preparation-outputs.zip` |
| 2 | `bilingual_clinical_factual_consistency_zero_shot_baseline.ipynb` | Tests the GPU environment, fixes prompt, parser and LoRA settings, scores the zero-shot baseline on dev, and runs a LoRA smoke test. | `baseline-outputs.zip` |
| 3 | `bilingual_clinical_factual_consistency_lora_training.ipynb` | Trains one LoRA adapter for 3 epochs and selects the epoch by dev macro-F1. | `training-outputs.zip` |
| 4 | `bilingual_clinical_factual_consistency_final_comparison_and_publication.ipynb` | Freezes the reviewed clinical probe, runs the held-out comparison once, and publishes the merged model and model card. | `final-outputs.zip` |

Before notebook 1, upload [`colab/bilingual-clinical-factual-consistency.zip`](colab/) to `MyDrive/bilingual-clinical-factual-consistency/` in Google Drive (or use the upload button in step 2). The notebook checks its SHA-256 against `colab/bilingual-clinical-factual-consistency.zip.sha256` (`f93a7976…a789`). The zip contains the same scripts, configs and docs as the root of this repository.

Notebook 4 needs the reviewed clinical probe in `annotation/`. That file is **not** in this repository (see Licences below); rebuild it from the 75 clinical candidates that notebook 1 exports, following [`docs/annotation_guide.md`](docs/annotation_guide.md).

To run the data preparation without a notebook, see [`WORKSPACE.md`](WORKSPACE.md).

## Repository layout

| Path | Contents |
|---|---|
| `notebooks/` | The four Colab notebooks, with their recorded outputs |
| `scripts/`, `configs/`, `requirements/`, `tests/` | Data download, preparation, verification and probe-freezing code; pinned sources and checksums; environments; data-contract tests |
| `colab/` | The checksummed workspace zip that notebook 1 expects |
| `results/training/` | Training log, loss curve, dev metrics by epoch, dev predictions, `frozen_protocol.json`, adapter config |
| `results/final/` | Held-out results (`final_results.csv`, `final_stats.json`), XNLI test predictions, coded XNLI error sample, confusion matrices, probe predictions by item ID only |
| `docs/` | Process document (PDF), published model card, annotation guide, dataset and licence inventory, publication checklist |
| `evidence/` | Captured licence texts and source cards for every dataset and the base model |

## Data and safety boundaries

- XNLI (English and Spanish) is the only training and development data. No clinical text and no patient data were used for training.
- English and Spanish versions of a pair, and exact duplicates, always share one split; there is zero train/dev leakage.
- The XNLI test split and the clinical probe were used only once, in notebook 4.
- **No clinical probe text is redistributed.** Probe results are published by item ID, labels and predictions only.

## Licences

- **Code** (`scripts/`, `tests/`, `configs/` and the notebook code): [MIT](LICENSE).
- **Data-derived artefacts** (everything in `results/` that contains or is computed from XNLI text) and the **model**: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), following XNLI. Non-commercial use only.
- **Base model** Qwen2.5-0.5B-Instruct: Apache-2.0 (see `evidence/licenses/qwen_LICENSE.txt`).
- **Clinical probe sources**: GEM Cochrane simplification (CC BY 4.0) and CLARA-MeD (CC BY-NC-SA 4.0) were used for evaluation only. Their text is not included here.

## Citation and attribution

- XNLI: Conneau et al. (2018), *XNLI: Evaluating Cross-lingual Sentence Representations*. MultiNLI: Williams et al. (2018).
- GEM Cochrane simplification: Devaraj et al. (2021). CLARA-MeD: CSIC.
- Base model: Qwen Team, *Qwen2.5* (2024).
