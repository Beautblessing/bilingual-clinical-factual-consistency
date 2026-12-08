# Three-way annotation guide

Version 1.0 · frozen 2026-12-01

## Unit of judgment

Judge whether the complete hypothesis follows from the premise. Use only information explicitly stated in the premise or unavoidably implied by ordinary language. Do not use outside medical knowledge to fill gaps. Split compound hypotheses when possible; if kept compound, every material claim must be supported for `entailment`.

## Labels

### `entailment`

The premise supports every material claim in the hypothesis. Paraphrase, simplification, unit equivalence, and removal of non-material detail are allowed only when clinical meaning, certainty, temporality, polarity, dose, route, and frequency are preserved.

Example:

- Premise: “The patient should take amoxicillin 500 mg orally every eight hours for seven days.”
- Hypothesis: “Take 500 mg of amoxicillin by mouth three times a day for one week.”
- Label: `entailment`, assuming the schedule equivalence is accepted by the project’s documented rule.

### `contradiction`

The hypothesis conflicts with an explicit premise fact. A direct clash in negation, value, dose, route, frequency, certainty, subject, or event status is required. A merely unsupported detail is not a contradiction.

Examples:

- Premise: “No pulmonary embolism was seen.” Hypothesis: “A pulmonary embolism was found.” → `contradiction`.
- Premise: “Take one tablet twice daily.” Hypothesis: “Take one tablet once daily.” → `contradiction`.
- Premise: “Biopsy is planned for Friday.” Hypothesis: “The biopsy was completed Friday.” → `contradiction`.

### `neutral`

The premise neither establishes nor contradicts the hypothesis. Use this for invented details, missing values, added causal claims, added recommendations, or a more specific assertion when the source is silent.

Examples:

- Premise: “The patient reports headache.” Hypothesis: “The headache is caused by hypertension.” → `neutral`.
- Premise: “Metformin was prescribed.” Hypothesis: “Metformin 500 mg was prescribed twice daily.” → `neutral` if dose and frequency are absent from the source.
- Premise: “Pneumonia is suspected.” Hypothesis: “Pneumonia was ruled out.” → `neutral` unless the premise explicitly rules it out.

## Decision order

1. Identify every atomic claim in the hypothesis.
2. Locate explicit supporting or conflicting evidence in the premise.
3. If any material claim explicitly conflicts, label `contradiction`.
4. Otherwise, if every material claim is supported, label `entailment`.
5. Otherwise label `neutral`.

For compound hypotheses containing both supported and unsupported material claims, use `neutral`; containing any explicit conflict, use `contradiction`. Record the mixed-claim flag for later error analysis.

## Clinical edge cases

| Dimension | Entailment requires | Contradiction requires | Neutral when |
|---|---|---|---|
| Negation | polarity preserved | explicit polarity reversal | source is silent |
| Dose/frequency/route | exact or approved equivalence | explicit unequal value/route | source omits the value |
| Diagnostic certainty | same certainty or weaker faithful wording | confirmed vs explicitly excluded | hypothesis is more certain than “possible/suspected” without an explicit opposite |
| Planned vs completed | event status preserved | planned vs explicitly completed/not performed | completion is asserted but source only mentions consideration without a concrete plan |
| Chronology | time relation preserved | explicit before/after reversal | timing absent |
| Unsupported addition | all additions supported | addition negates explicit fact | addition has no evidence either way |

## Perturbation quality gates

Rule-generated pairs remain candidates until all gates pass:

1. **Explicit anchor:** the source contains the fact being changed. Otherwise the candidate is neutral, not contradiction.
2. **Single controlled change:** one material fact changes; grammar and referents remain valid.
3. **Bidirectionality:** include edits in both directions so the label is not predicted by an inserted “no” or changed number alone.
4. **Meaning-preserving controls:** include unit/frequency paraphrases such as `500 mg` ↔ `0.5 g` and `every 8 hours` ↔ `three times daily`, after domain review.
5. **No lexical shortcut split:** templates, source sentences, and exact/normalized duplicates remain in one group split.
6. **Manual audit:** review at least 20 randomly sampled candidates per rule and intended label without model output visible.
7. **Acceptance threshold:** reject or repair a rule if more than 10% of its audited sample is mislabeled, ungrammatical, ambiguous, or clinically misleading. This is a proposed project gate, not a validated universal threshold.
8. **Natural-pair review:** a simplification pair is not automatically entailment; omissions of qualifiers and added context must be checked.
9. **Traceability:** retain source ID, transformation rule/version, changed span, reviewer, decision, and reason.
10. **Hold-out firewall:** no held-out clinical final-test text enters perturbation generation, training, development, or prompt selection.

## Annotation record

Each reviewed item must contain: `item_id`, `source_dataset`, `source_id`, `language`, `premise`, `hypothesis`, `label`, `error_type`, `reviewer`, `review_date`, `rationale`, `ambiguity_flag`, and `adjudication_status`.

