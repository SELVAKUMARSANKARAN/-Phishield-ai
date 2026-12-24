# PHIShield AI — automated validation report

**24 December 2026** · Python 3.12.16 · Streamlit 1.69.0 · scikit-learn 1.8.0

| Check | Result |
|---|---|
| Unit and integration suite | 40 of 40 tests passed |
| Engine/input tests | 32 passed |
| Streamlit AppTest UI tests | 8 passed |
| 1,000-record synthetic batch | 1,000 scanned, 20 fields, 15,451 detected spans, 15,451 transformed |
| Confirmed local Streamlit health endpoint | Responded successfully |
| Browser rendering / download click test | Not completed: Chromium executable wrapper exists, but browser binary is missing in this environment |
| Windows startup script | Included; not executed on a Windows laptop |
| GitHub Actions | Workflow included; not run remotely, repository not connected |

The curated 14-note person-name stress check had 11 expected name spans: 8 exact-span true positives, 0 additional predicted spans, 3 misses (a sentence-leading name, a lowercase name, and a name with initials). Exact-span recall 72.7%, precision 100% and F1 84.2% **on this small curated set only**. Some contexts informed development. These figures are not a representative or independent accuracy benchmark. The core engine successfully applied all requested transformations to the spans it detected; undetected PHI could remain. This is why the application is synthetic-only and does not claim compliance or de-identification.

For reproduction: `python -m unittest discover -s tests -v` and `python scripts/evaluate.py`. Full logs are in `test_results.txt`; evaluation details in `evaluation.json`.
