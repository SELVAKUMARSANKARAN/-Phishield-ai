# PHIShield AI

**Synthetic healthcare privacy demonstration | Version 1.0 | 24 December 2026**

A local Streamlit PoC for discovery, classification and transformation of sensitive data across illustrative US healthcare payer and provider workflows, including FACETS-related scenarios. It uses a hybrid of structured-field rules, regex and a small supervised NLP model trained from labeled fictional notes. No paid LLM or external model API is needed.

> DEMONSTRATION ONLY. Use exclusively fictional synthetic data or appropriately de-identified sample data. Do not enter real PHI/PII. This is not a validated de-identification service or a HIPAA-compliant production system.

## Quick start (Windows + VS Code)

1. Extract the ZIP into your preferred project directory. Open the extracted `phishield-ai` folder in VS Code (**File → Open Folder**). The root contains `app.py` and `run_windows.bat`.
2. Double-click `run_windows.bat`, or from the VS Code PowerShell terminal execute:

   ```powershell
   .\run_windows.bat
   ```

   The script creates `.venv`, installs the required packages, runs all automated tests, and launches the application **only when tests pass**. Internet access is required for the first dependency installation. Python 3.12 or 3.13 and its Windows `py` launcher must be installed. Python 3.12 was used in the development environment; the Windows script and Python 3.13 have not been executed here.
3. Open `http://127.0.0.1:8501` if a browser does not open automatically. Keep the terminal open during the demonstration. Press Ctrl+C to stop the server.

### Manual install (if desired)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

On Linux/macOS, run `bash run.sh` (Python 3.12/3.13 recommended).

## Suggested 5-minute client demonstration

1. Launch the app: the 100-record synthetic dashboard loads automatically.
2. Select **Claims**, **Enrollment**, or **All scenarios**, select 1,000 records and run discovery.
3. In **Protected data**, enable the synthetic original-vs-protected comparison. Show how member ID, name, DOB, claim ID, contact information and clinical notes are masked.
4. Select Redaction, run again, and show entity labels. Select Keyed pseudonymization to show a consistent pseudonym within a single scan. New scans use new keys.
5. Select **Paste sample text** and confirm synthetic-only input. Try `Patient Elena Rivera reports fatigue. Contact elena@example.com or 202-555-0142. Claim CLM00001234.` Run with AI on and off to demonstrate the AI name recognizer separately from deterministic patterns.
6. Open **Discovery findings** and filter to `AI / trained NLP`. Open **Data catalog** to show illustrative business context, source/consuming systems, classification, access recommendation and dependencies. Explain that actual FACETS source-to-target lineage must be validated with the health plan.
7. Export protected CSV/JSON, findings, data catalog and audit summary. Explain why transformation counts do not measure undetected PHI or prove de-identification.

## Architecture

```
Synthetic input generator / flat CSV / flat JSON / sample notes
   ↓ input size, structure, confirmation checks
Field-context rules + pattern recognizers + supervised NLP classifier
   ↓ merge overlapping spans / classify candidate sensitive data
Full mask | typed redaction | keyed pseudonymization (HMAC)
   ↓
Protected output + findings without raw values + data catalog + audit summary
   ↓
Streamlit dashboard / downloadable CSV and JSON
```

The NLP model uses scikit-learn's DictVectorizer and LogisticRegression with local lexical and contextual token features. Training data is generated from explicitly labeled synthetic sentence templates. The small model learns a person-name classifier; rules handle structured names and other supported entity types. No user input is used to retrain the model. This implementation intentionally uses scikit-learn instead of the initially considered Presidio/spaCy stack to avoid a separate downloaded model, and to make the AI behavior and training reproducible. The demonstration does not require an LLM, external model service, database or cloud resources.

## Dataset

`data/synthetic_healthcare_1000.csv`: 1,000 entirely fabricated records, 20 fields, 8 business scenarios. The records use fictional names, example.com email addresses, 202-555-01xx phone values, invalid 000-prefix SSNs and fictional member, claim, auth and MRN identifiers. The NPI-like strings are deliberately non-valid examples, not registered NPIs. The record structure is a deliberately denormalized, cross-system demonstration schema, not an actual FACETS database extract or data dictionary. The application can generate 10–1,000 records on demand and supports 8 scenarios: Enrollment, Claims, Provider Management, Utilization Management, Pharmacy, Clinical Operations, Customer Service, and Revenue Cycle Management.

Uploads support flat CSV and flat JSON objects/arrays, with scalar values, up to 1 MB, 1,000 rows, 40 fields, and 4,000 characters per cell. JSON values are coerced to strings. CSV exports prefix formula-like cells with an apostrophe for spreadsheet safety. Raw uploaded input is not written to disk by this application; data may exist in app/server/browser session memory and downloads. Only the original built-in synthetic dataset can be shown as a side-by-side comparison.

## Classification and protection interpretation

- Entity classification describes candidate identifiers/potential PHI or PII, clinical/sensitive content, financial/sensitive content and business context. Whether a data element is legally PHI depends on its linking context and regulated use; the demo does not make legal determinations.
- Provider NPI and other business-context fields are retained when no supported sensitive pattern is detected; they must still be evaluated in context.
- Masking replaces detected spans with asterisks and can reveal span length. Redaction replaces spans with entity-type placeholders. HMAC pseudonyms permit within-scan linkage and are not a reversible token vault; a fresh secret is created for each scan and is not exported.
- Clinical and financial fields are protected conservatively in this demo, not just direct identifiers.
- Findings report entity, location, method, model score (only AI), transformation and status without the original value. Unknown fields and unrecognized patterns require review. Data lineage is illustrative, not automatically discovered from physical systems.
- A 100% detected-span transformation rate means only the detected spans were replaced. It is not 100% detection accuracy and does not establish HIPAA Safe Harbor or Expert Determination.
- No enterprise authentication, RBAC, key management, persistent audit database, encryption-at-rest implementation, DLP enforcement, image/PDF OCR, actual FACETS connectors or regulatory certification. Never use this app for actual PHI. A shared cloud demo must use only synthetic samples.

## Automated testing

Run `python -m unittest discover -s tests -v` from the project folder. The test suite covers deterministic sample data, batch processing, structured and unstructured entity discovery, model toggle, mask/redact/pseudonym modes, corrected overlap behavior, data validation, formula injection mitigation, audit content, and Streamlit AppTest interactions for uploads and paste. `test_results.txt` records the completed test run. `evaluation.json` is reproducible with `python scripts/evaluate.py`; it includes the synthetic batch result and a small curated name-detection stress check. See `TEST_REPORT.md` for verified results and gaps.

## Publish to your GitHub (optional)

No external repository has been created. The source is GitHub-ready, with `.gitignore`, VS Code settings, and `.github/workflows/tests.yml` to run tests on pushes and pull requests.

After signing into your GitHub account, install GitHub CLI if needed (`gh`), then from this project folder:

```powershell
gh auth login
git init -b main
git add .
git commit -m "Initial PHIShield AI synthetic privacy PoC"
gh repo create phishield-ai --private --source . --remote origin --push
```

Choose a different fresh repository name if `phishield-ai` already exists; do not overwrite an existing project. Configure your Git username and email if Git requests them. Do not upload real healthcare data, credentials or `.venv`. For Streamlit deployment, use this repository, choose `app.py` as the entry point and select a compatible Python version. Cloud deployment requires your GitHub and hosting account access and has not yet been performed.
