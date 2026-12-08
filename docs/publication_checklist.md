# Model access and publication readiness checklist

Status as of 2026-12-03.

## Base model access

- [x] Public model repository identified: `Qwen/Qwen2.5-0.5B-Instruct`.
- [x] Repository card and Apache 2.0 license evidence captured.
- [x] Immutable model commit `7ae557604adf67be50417f59c2c2f167def9a775` resolved and written to `sources.lock.json`.
- [ ] Model weights/tokenizer downloaded in the intended Colab runtime.
- [ ] Deterministic three-label inference returns a parseable label.
- [ ] GPU memory and throughput measured.

## Hugging Face publication

- [x] Hugging Face account and token availability confirmed by the user.
- [x] Token-handling rule established: use `HF_TOKEN` only through a Colab secret; never commit, save in outputs, or print it.
- [ ] Authentication and repository write permission tested without exposing the token.
- [ ] Target publication namespace and repository name confirmed.
- [ ] Repository name selected.
- [ ] Write permission tested with a private dry-run repository if authorized.
- [ ] Adapter reload tested from a clean runtime.
- [ ] Base model commit, PEFT/LoRA config, tokenizer, prompt, labels, seed, and environment recorded.
- [ ] Model card includes intended use (human review support only), non-medical-advice warning, language/domain limits, metrics, known failures, and citation/attribution.
- [ ] Training-data statement names exact snapshots and distinguishes original, machine-translated, professionally translated, simplification, and synthetic/perturbed material.
- [ ] CLARA-MeD license conflict resolved in writing or CLARA-MeD excluded from training.
- [ ] XNLI/MultiNLI terms reviewed for adapter publication; final license chosen only afterward.
- [ ] No source-dataset text, held-out clinical cases, tokens, credentials, or personal data included in upload.
- [ ] Published repository URL and commit captured only after an actual successful upload.

No publication has occurred yet (Milestone 1 complete).

