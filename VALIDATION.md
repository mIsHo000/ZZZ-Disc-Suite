# Validation — 0.1.14 public beta candidate

- Maintainer reported that Manager, both OCR interfaces, and live Game Bar click-through status work in local development builds through 0.1.13.
- 0.1.14 changes only startup sizing behavior, release version and documentation/branding. Manager, OCR engine, capture worker, decision lookup, widget source and approved terms are unchanged from 0.1.13.
- Final Windows build, installation/update, runtime checks, dependency notices and new SHA-256 must be verified before publishing. See [historical records](VALIDATION_HISTORY.md). This is not a legal or malware audit.

- Local regression for this candidate: 124 passed / 127 discovered, three Windows-only tests skipped. Real Tk viewport tests ran under Xvfb; CustomTkinter was unavailable and the capture-controller tests used an import-only base-class stub, not native rendering. Startup fit, fixed window height after expansion, manual resize and scrollbar visibility passed.
- Original BETA_TERMS.txt and all Widget files match 0.1.13 byte-for-byte; only GUI version strings, viewport behavior and their tests changed in Assistant.
