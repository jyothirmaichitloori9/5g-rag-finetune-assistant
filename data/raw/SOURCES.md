# Source Documents

All source material is public, ETSI-hosted 3GPP specifications (Release 16/17).
Listed here with exact document, version, and retrieval date for
reproducibility and to keep citation claims honest.

| Failure category | Document | Version | Section(s) used | PDF pages | Retrieved | URL |
|---|---|---|---|---|---|---|
| RRC connection establishment | 3GPP TS 38.331 | V17.0.0 (2022-05) | §5.3.3 | 63–69 | 2026-07-10 | https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/17.00.00_60/ts_138331v170000p.pdf |
| RRC re-establishment | 3GPP TS 38.331 | V17.0.0 (2022-05) | §5.3.7 | 120–128 | 2026-07-10 | https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/17.00.00_60/ts_138331v170000p.pdf |
| RRC connection release | 3GPP TS 38.331 | V17.0.0 (2022-05) | §5.3.8 | 129–132 | 2026-07-10 | https://www.etsi.org/deliver/etsi_ts/138300_138399/138331/17.00.00_60/ts_138331v170000p.pdf |
| Handover (intra/inter-gNB) | 3GPP TS 38.300 | V16.4.0 (2021-01) | §9.2.3 (incl. §9.2.3.1) | 69–81 | 2026-07-10 | https://www.etsi.org/deliver/etsi_ts/138300_138399/138300/16.04.00_60/ts_138300v160400p.pdf |
| PDU session establishment | 3GPP TS 24.501 | V17.7.1 (2022-07) | §6.4.1 (UE-requested PDU session establishment procedure) | 532–576 | 2026-07-10 | https://www.etsi.org/deliver/etsi_ts/124500_124599/124501/17.07.01_60/ts_124501v170701p.pdf |
| Session management cause values | 3GPP TS 24.501 | V17.7.1 (2022-07) | Annex B (informative) | 885–888 | 2026-07-10 | https://www.etsi.org/deliver/etsi_ts/124500_124599/124501/17.07.01_60/ts_124501v170701p.pdf |

## Notes

- Full 3GPP spec PDFs are **not** committed to this repo due to size (the
  three source PDFs total ~13,000 pages combined) and redistribution
  considerations — only the scoped, extracted section text derived from
  them lives in `data/processed/`.
- Page numbers above are PDF page numbers (as counted by `pdftotext`/`pdfinfo`),
  not the printed page numbers in the document footer, which can differ
  slightly due to front-matter pagination.
- `§6.4.1` was chosen over the broader `§6.4` (UE-requested 5GSM procedures)
  because `§6.4` also covers PDU session *modification* (§6.4.2) and
  *release* (§6.4.3), which are out of scope for this project's PDU session
  *establishment* failure category.
- `Annex B` (5GSM / session management cause values) was used instead of
  `Annex A` (5GMM / mobility management cause values). §6.4.1 cross-references
  5GSM cause codes throughout (e.g. cause #26 "insufficient resources",
  cause #83 "semantic error in the QoS operation") — these are defined in
  Annex B, not Annex A. Annex A covers a different, unrelated cause set
  (registration/mobility rejects) and was dropped from the corpus.
- Extraction command used: `pdftotext -layout -f <start_page> -l <end_page> <source>.pdf <output>.txt`
