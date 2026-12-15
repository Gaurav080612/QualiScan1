# QualiScan1

On-premise review workspace for pharmaceutical batch records (BMR and TDS). QualiScan
is intended to organize checklist findings and page-level evidence; a qualified QA
reviewer makes every release decision.

## Run locally

```bash
python -m pip install -r requirements.txt
ollama pull llama3.1
uvicorn app.backend:app --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
streamlit run app/main.py
```

The Streamlit site sends uploads to the local FastAPI service. Uploaded files, extracted
text, and preliminary findings are stored under `./data` (override with
`QUALISCAN_DATA_DIR`). The service uses the local Ollama model named by `OLLAMA_MODEL`
(default `llama3.1`); set `OLLAMA_URL` if Ollama listens elsewhere. The API docs are at
`http://127.0.0.1:8000/docs`.

PDF, DOCX, and XLSX text is extracted locally. Scanned PDF pages and image files use
Tesseract OCR; install the Tesseract executable on the host. Intake checks file signatures,
stores SHA-256 and file size, and reports exact duplicates without deleting them.

AI output is only a preliminary aid, not a validated QA checklist, compliance finding,
or batch-release decision. Evidence quotes are checked against extracted text, but a
qualified reviewer must verify every result. This starter is not production-ready and
does not provide company authentication, malware scanning, encryption-at-rest, protected
audit trails, approved BMR/TDS rules, validated electronic signatures, or regulatory
validation. Do not upload real company records until company IT, security, and QA approve
the system and its controls. The backend binds to loopback by default.

GitHub Actions runs tests and Python compilation; it does not deploy the app. GitHub
Pages cannot host this Python backend or local Ollama service. Keep the app and data on
company-approved private infrastructure. The public GitHub repository contains source
only; local `data/`, secrets, and virtual environments are excluded by `.gitignore`.
