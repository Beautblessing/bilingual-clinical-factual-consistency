---
base_model: Qwen/Qwen2.5-0.5B-Instruct
datasets:
- facebook/xnli
language:
- en
- es
library_name: transformers
license: cc-by-nc-4.0
metrics:
- accuracy
- f1
pipeline_tag: text-generation
tags:
- lora
- peft
- nli
- text-classification
- factual-consistency
- bilingual
- spanish
- clinical
base_model_relation: finetune
---

# qwen2.5-0.5b-instruct-lora-bilingual-clinical-nli

A LoRA fine-tune (merged) of [Qwen/Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) that classifies the relationship
between a **premise** and a **hypothesis** in **English or Spanish** as `entailment`, `neutral` or `contradiction`.
It was built to study factual consistency between source statements and plain-language adaptations, and was trained only on
general-domain XNLI data. It is an educational research model, **not a clinical tool**.

- **Author:** QuadBMJ
- **Base model:** Qwen/Qwen2.5-0.5B-Instruct (revision `7ae557604adf67be50417f59c2c2f167def9a775`)
- **Model type:** decoder-only causal LM, 0.5B parameters, LoRA merged into fp16 weights
- **Languages:** English, Spanish
- **Licence:** CC BY-NC 4.0 (the training data, XNLI, is CC BY-NC 4.0; the base model is Apache-2.0)

## Intended uses

- Research and teaching on natural language inference and factual-consistency checking in English and Spanish.
- A first-pass flag for whether a rewritten sentence is supported by, conflicts with, or goes beyond its source, **with a human reviewing every output**.

## Out-of-scope uses

- Any clinical, diagnostic, treatment or patient-facing decision. The model has not been validated for clinical safety.
- Using it as the only check on medical, legal or safety-critical text.
- Languages other than English and Spanish, very long documents, and prompts different from the one below.
- Commercial use (non-commercial licence).

## Training data

- **[facebook/xnli](https://huggingface.co/datasets/facebook/xnli)** (revision `b8dd5d7a`), English and Spanish train configs. This is a deterministic, class-balanced sample of
  **3,240 training** and **360 development** records (540 / 60 per class per language), drawn from 1,800 bilingual groups.
- English and Spanish versions of a pair, and exact duplicates, always share one split; there is zero train/dev leakage.
- Spanish training text is machine-translated (XNLI); development and test text is professionally translated.
- No clinical text and no patient data were used for training.

## Training procedure

- **Technique:** LoRA (r=16, alpha=32, dropout=0.05, all linear layers), then merged into the base weights.
- **Objective:** generate the single label word; prompt tokens are masked from the loss.
- **Hyperparameters:** learning rate 0.0002, cosine schedule, warmup ratio 0.05, effective batch size
  8, fp16 mixed precision, seed 42. Trained for 3 epochs;
  **epoch 1** was selected by dev macro-F1 under a rule fixed in advance.
- **Hardware:** 1 × NVIDIA T4 (Google Colab), 11.1 minutes of training.

## Evaluation

The prompt, parser and greedy decoding were fixed before any test data was used, and the held-out evaluation was run once.

### XNLI test (held out, professionally translated, 5,010 pairs per language)

| Model | Language | n | Accuracy | Macro-F1 | Recall E | Recall N | Recall C |
|---|---|---|---|---|---|---|---|
| zero-shot | all | 10020 | 0.587 | 0.536 | 0.829 | 0.156 | 0.776 |
| lora | all | 10020 | 0.759 | 0.754 | 0.815 | 0.580 | 0.883 |
| zero-shot | en | 5010 | 0.622 | 0.574 | 0.870 | 0.189 | 0.808 |
| lora | en | 5010 | 0.786 | 0.781 | 0.852 | 0.599 | 0.908 |
| zero-shot | es | 5010 | 0.552 | 0.498 | 0.789 | 0.123 | 0.744 |
| lora | es | 5010 | 0.732 | 0.727 | 0.778 | 0.560 | 0.859 |

The macro-F1 gain (all languages) has a 95% bootstrap CI of [0.2068, 0.2282]. A McNemar exact test on paired
correctness gives p < 1e-200 (2406 items fixed vs 679 broken by fine-tuning).

### Clinical probe (small, human-reviewed, evaluation only)

The probe has 119 items, built from GEM Cochrane (CC BY 4.0) and CLARA-MeD (CC BY-NC-SA 4.0) simplification pairs.
They are natural plain-language sentences plus single-edit controlled contradictions. Labels were drafted with an LLM and then reviewed
by one annotator (draft agreement 91%). The probe text is not redistributed.

| Model | Language | n | Accuracy | Macro-F1 | Recall E | Recall N | Recall C |
|---|---|---|---|---|---|---|---|
| zero-shot | all | 119 | 0.513 | 0.473 | 0.486 | 0.276 | 0.660 |
| lora | all | 119 | 0.597 | 0.597 | 0.757 | 0.483 | 0.547 |
| zero-shot | en | 72 | 0.375 | 0.311 | 0.050 | 0.348 | 0.621 |
| lora | en | 72 | 0.583 | 0.586 | 0.550 | 0.609 | 0.586 |
| zero-shot | es | 47 | 0.723 | 0.518 | 1.000 | 0.000 | 0.708 |
| lora | es | 47 | 0.617 | 0.440 | 1.000 | 0.000 | 0.500 |

Neutral recall on unsupported clinical details: zero-shot 0.3684, fine-tuned 0.6842 (n = 19).

On the probe, the macro-F1 gain has a 95% bootstrap CI of [0.0215, 0.2243], but the McNemar test is not significant (p = 0.13; 23 items fixed vs 13 broken), so probe differences are indicative only.

## Limitations

- Trained on general-domain NLI. Clinical performance is only indicated by a small single-annotator probe and is **not established**.
- On the XNLI test, Spanish macro-F1 is 0.054 below English for the fine-tuned model; Spanish training data is machine-translated.
- Works reliably only with the exact prompt below and greedy decoding.
- Most errors involve the neutral class: 58% of fine-tuned XNLI test errors are neutral items predicted as contradiction or entailment.
- On the probe, accuracy on controlled contradictions fell from 0.739 to 0.630 after fine-tuning, and Spanish probe macro-F1 fell from 0.518 to 0.440. Spanish has only 6 neutral probe items, and neither model labelled any of them correctly.

## Bias, risks and recommendations

- XNLI premises come from MultiNLI genres (fiction, government, travel, telephone speech…), not from patient communication.
- A wrong `entailment` on a safety-relevant rewrite could hide an error. Always keep a human reviewer, especially for dosage,
  negation and certainty changes.
- Biases of the base model have not been analysed.

## Environmental impact

Fine-tuning: about 13 Wh, roughly 3 g CO2eq (11.1 min × 70 W T4 × 0.2 kg CO2eq/kWh). This excludes
evaluation runs and pre-training of the base model.

## How to use

```python
from transformers import pipeline
pipe = pipeline("text-generation", model="QuadBMJ/qwen2.5-0.5b-instruct-lora-bilingual-clinical-nli")
instruction = "Decide the logical relationship between the premise and the hypothesis.\n- entailment: the premise supports the complete hypothesis.\n- contradiction: the hypothesis conflicts with an explicit fact in the premise.\n- neutral: the premise neither supports nor contradicts the hypothesis.\nAnswer with exactly one word: entailment, neutral, or contradiction."
premise = "The patient should take one tablet twice daily."
hypothesis = "The patient should take one tablet once a day."
msgs = [{"role": "user", "content": f"{instruction}\n\nPremise: {premise}\nHypothesis: {hypothesis}"}]
print(pipe(msgs, max_new_tokens=5, do_sample=False)[0]["generated_text"][-1]["content"])  # expected: contradiction.
```

## Citation and attribution

- XNLI: Conneau et al. (2018), *XNLI: Evaluating Cross-lingual Sentence Representations*. MultiNLI: Williams et al. (2018).
- GEM Cochrane simplification (Devaraj et al., 2021) and CLARA-MeD (CSIC) were used only for the evaluation probe.
- Base model: Qwen Team, *Qwen2.5* (2024).
