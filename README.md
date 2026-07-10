# 5G Network Troubleshooting Assistant — RAG vs. Fine-Tuning

A side-by-side comparison of two domain-adaptation techniques — Retrieval-Augmented
Generation and LoRA fine-tuning — applied to the same narrow problem: diagnosing 5G
network failures from ticket-style descriptions, grounded in public 3GPP specifications.

> **Status:** 🚧 In progress. This README will be updated with real evaluation
> results as each component is built and tested — no numbers below are final
> until backed by the eval framework in `/eval`.

## Problem

Network engineers diagnosing 5G failures (RRC connection issues, handover failures,
PDU session errors) need to cross-reference dense 3GPP specifications and cause-code
tables. This project prototypes two approaches to speeding that up:

1. **RAG system** — retrieves relevant spec sections/cause codes and grounds Claude's
   answer in cited source text.
2. **Fine-tuned model** — a small model LoRA-tuned on synthetic ticket data to
   directly classify failures and generate diagnoses.

Both are evaluated on the **same held-out question set**, so the comparison is fair.

## Scope (intentionally narrow)

| Failure category | Included |
|---|---|
| RRC connection setup/release failures | ✅ |
| Handover failures (intra/inter-gNB) | ✅ |
| PDU session establishment errors | ✅ |

Source documents (public only): [to be listed in `/data/raw/SOURCES.md`]

## Architecture

```
5g-assistant/
├── data/
│   ├── raw/          # source spec documents (not committed if large)
│   ├── processed/     # chunked/cleaned text for RAG
│   └── synthetic/     # generated ticket Q&A pairs for fine-tuning + eval
├── rag/               # RAG pipeline: embedding, retrieval, generation
├── finetune/           # LoRA fine-tuning notebook + inference code
├── eval/               # shared eval harness + held-out test set
├── ui/                 # demo interface
├── notebooks/          # Colab/Kaggle training notebooks
└── docs/               # write-ups, architecture notes
```

## Tech stack

- **Generation:** Claude API (Anthropic)
- **Embeddings:** Voyage AI / OpenAI (TBD — see `.env.example`)
- **Vector store:** Supabase (Postgres + pgvector)
- **Fine-tuning:** QLoRA on Mistral 7B / Llama 3 8B via Unsloth, trained on Colab/Kaggle free-tier GPU
- **Backend:** FastAPI
- **UI:** [TBD]

## Evaluation

Both systems are scored on the same held-out set of diagnostic questions:
- Root cause accuracy
- Cause-code / spec citation correctness
- Hallucination rate (invented cause codes or unsupported claims)
- Latency

Results will be reported in `/eval/RESULTS.md` once both pipelines are complete.

## Honest scope note

This is a portfolio project demonstrating domain-adaptation technique and rigorous
evaluation methodology on a narrow, well-defined slice of a real industry problem —
not a production-ready NOC tool. Limitations and failure modes are documented in
`/eval/RESULTS.md` alongside the results.

## Setup

```bash
git clone <this-repo>
cd 5g-assistant
cp .env.example .env   # fill in your API keys
pip install -r requirements.txt
```

Further setup instructions per component are in each subdirectory's README.

## License

MIT
