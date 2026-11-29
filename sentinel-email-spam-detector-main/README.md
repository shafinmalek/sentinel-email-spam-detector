# 🛡️ SENTINEL // Email Threat Intelligence & Spam Classification SaaS

A portfolio-grade cybersecurity analytics application migrated to a modern decoupled architecture:
- **Frontend:** React 19 + TypeScript + Vite + Tailwind CSS (`lucide-react`)
- **Backend:** FastAPI + Uvicorn + Pydantic v2
- **Machine Learning Core:** scikit-learn (`TfidfVectorizer` + `MultinomialNB`), pandas, NumPy
- **Streamlit Fallback:** Retained in [`app.py`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/app.py) for backward compatibility

---

## 🌟 Architecture & Features

### 🖥️ Frontend (React + TypeScript + Vite + Tailwind CSS)
1. **System Overview:** Dataset telemetry, threat vs benign distribution, empirical validation KPIs, and pipeline architecture status.
2. **Email Analyzer (Live Payload Inspection):** 1-click realistic threat scenario presets (*Phishing Credential Harvest*, *Wire Transfer Urgency*, *Engineering Standup*, *Logistics Tracking*), prominent inspection CTA, unmistakable SPAM/HAM verdict banners, dual Bayesian probability distribution bars, and Explainable AI (XAI) feature attribution cards.
3. **Model Analytics:** Empirical KPI cards (**Accuracy**, **Precision**, **Recall**, **F1-Score**) on held-out test splits, operational confusion matrix grid (TN, FP, FN, TP), and detailed per-class scikit-learn classification report.
4. **Dataset Explorer:** Search and filter active training records with pagination, drag-and-drop CSV upload with schema validation, and reset to baseline sample corpus.
5. **Model Settings:** Interactive hyperparameter controls (test split ratio, Laplace smoothing $\alpha$, n-gram range, max vocabulary features) with real-time in-memory model retraining.

### ⚙️ Backend (FastAPI + Pydantic)
- `GET /api/health` — Engine readiness and operational health check.
- `POST /api/predict` — Payload threat classification with probability distributions and log-likelihood token attribution.
- `GET /api/evaluate` — Scikit-learn test split metrics and confusion matrix breakdown.
- `GET /api/dataset/summary` — Active corpus statistics and class counts.
- `GET /api/dataset/records` — Searchable, filterable, paginated record query.
- `POST /api/dataset/upload` — Validated CSV upload (restricted to `.csv`, $\le 10$ MB) with automated pipeline retraining.
- `POST /api/dataset/reset` — Reverts in-memory corpus to the baseline sample dataset.
- `GET /api/model/status` — Operational status and active hyperparameters.
- `POST /api/model/retrain` — In-memory retraining with custom hyperparameters.

---

## 📁 Project Structure

```text
email-spam-detector/
│
├── backend/
│   └── app/
│       ├── __init__.py
│       ├── main.py              # FastAPI app, CORS, error handling, route registration
│       ├── schemas.py           # Pydantic v2 request/response models
│       ├── state.py             # Singleton managing pipeline lifecycle and in-memory corpus
│       └── routes/
│           ├── __init__.py
│           ├── health.py        # /api/health
│           ├── predict.py       # /api/predict
│           ├── analytics.py     # /api/evaluate
│           ├── dataset.py       # /api/dataset/summary, /api/dataset/records, /api/dataset/upload
│           └── model.py         # /api/model/status, /api/model/retrain
│
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts           # Vite dev server with /api proxy to FastAPI
│   ├── tailwind.config.js       # Cyber dark theme color tokens
│   ├── postcss.config.js
│   └── src/
│       ├── main.tsx
│       ├── App.tsx              # Main dashboard layout with sidebar navigation
│       ├── index.css            # Tailwind directives and dark styling
│       ├── types/index.ts       # Shared TypeScript schemas
│       ├── services/api.ts      # Fetch API client
│       ├── components/
│       │   ├── Sidebar.tsx      # Cyber SaaS navigation shell
│       │   ├── Header.tsx       # Top bar with real-time API health beacon
│       │   ├── MetricCard.tsx   # KPI cards with benchmark badges
│       │   └── ConfusionMatrix.tsx # Labeled confusion matrix grid
│       └── pages/
│           ├── Overview.tsx
│           ├── EmailAnalyzer.tsx
│           ├── ModelAnalytics.tsx
│           ├── DatasetExplorer.tsx
│           └── ModelSettings.tsx
│
├── src/                         # Shared machine learning core
│   ├── __init__.py
│   ├── data_loader.py           # Data parsing, column normalization, stratified split
│   └── model.py                 # SpamClassifier (TfidfVectorizer + MultinomialNB)
│
├── data/
│   └── sample_emails.csv        # 80 balanced, realistic labeled emails (spam & ham)
│
├── tests/                       # 34 automated unit and integration tests
│   ├── __init__.py
│   ├── test_api.py              # FastAPI TestClient endpoint integration tests
│   ├── test_data_loader.py      # Data loading and column normalization tests
│   ├── test_model.py            # Pipeline training, evaluation, and serialization tests
│   └── test_ui_contract.py      # Contract regression tests
│
├── logs/                        # Runtime stdout & stderr logs (backend.log, frontend.log, PIDs)
├── scripts/
│   ├── start_services.ps1       # Background launcher with hidden windows and readiness polling
│   ├── stop_services.ps1        # Safe process-targeted shutdown utility
│   ├── start_backend.bat        # Dedicated FastAPI backend service launcher (interactive)
│   └── start_frontend.bat       # Dedicated Vite frontend dashboard launcher (interactive)
├── start.bat                    # One-command master background launcher (double-clickable)
├── stop.bat                     # Safe one-command shutdown script (double-clickable)
├── app.py                       # Working Streamlit application preserved as fallback
├── requirements.txt             # Python dependencies (FastAPI, uvicorn, scikit-learn, streamlit)
├── .env.example                 # Environment configuration template
├── .gitignore
└── README.md
```

---

## 🚀 Launch Instructions on Windows

### ⚡ Method 1: Background Startup System (Recommended)

Simply double-click [`start.bat`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/start.bat) in File Explorer, or run in your terminal:

```cmd
cd "c:\Users\bhavs\OneDrive\Desktop\Project\EMAIL SPAM DETECTION\email-spam-detector"
start.bat
```

or in **PowerShell**:
```powershell
cd "c:\Users\bhavs\OneDrive\Desktop\Project\EMAIL SPAM DETECTION\email-spam-detector"
.\start.bat
```

#### What `start.bat` does automatically:
1. **Pre-flight verification:** Validates `.venv\Scripts\python.exe`, `backend\app\main.py`, and `frontend\package.json`.
2. **Dependency assurance:** Checks for `frontend\node_modules` and runs `npm install` automatically if missing.
3. **Clean background execution:** Starts both the FastAPI Backend and React/Vite Frontend in the background with hidden windows (`ShowWindow = 0`), leaving **zero extra visible terminal windows open**.
4. **Persistent file-based logging:** Redirects stdout and stderr to [`logs/backend.log`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/logs/backend.log) and [`logs/frontend.log`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/logs/frontend.log).
5. **Port conflict safety:** Automatically detects if port 8000 or 5173 is already in use. If port 5173 is occupied by another application, Vite safely binds to the next available port (e.g., 5174, 5175).
6. **Readiness polling:** Actively polls `http://127.0.0.1:8000/api/health` and the frontend HTTP endpoint to ensure both services are fully initialized before opening the browser.
7. **Dynamic browser launch:** Automatically launches your default web browser directly to the active frontend URL.

---

### 🛑 Safe Service Shutdown (`stop.bat`)

To stop the services, simply double-click [`stop.bat`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/stop.bat) or run:

```cmd
cd "c:\Users\bhavs\OneDrive\Desktop\Project\EMAIL SPAM DETECTION\email-spam-detector"
stop.bat
```

> [!IMPORTANT]
> `stop.bat` targets **only** the backend and frontend process trees started by SENTINEL (using tracked PID files and verified project command-line signatures). It will **never** terminate unrelated Python processes or other Node applications.

---

### 📋 Inspecting Runtime Logs

Logs are continuously captured in the `logs/` directory:
- **Backend Logs:** [`logs/backend.log`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/logs/backend.log)
- **Frontend Logs:** [`logs/frontend.log`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/logs/frontend.log)

To monitor logs in real-time in PowerShell:
```powershell
Get-Content .\logs\backend.log -Wait -Tail 20
Get-Content .\logs\frontend.log -Wait -Tail 20
```

---

### 🧪 Method 2: Run Automated Test Suite (91 Tests)

Open **PowerShell** in `email-spam-detector`:

```powershell
cd "c:\Users\bhavs\OneDrive\Desktop\Project\EMAIL SPAM DETECTION\email-spam-detector"
.\.venv\Scripts\python.exe -m pytest -v
```

Expected output:
```text
======================== 91 passed in 4.47s ========================
```

---

### 🛠️ Method 3: Interactive Visible Terminal Launch

If you prefer running services with visible interactive terminal windows for debugging:
- Backend only: Double-click [`scripts\start_backend.bat`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/scripts/start_backend.bat)
- Frontend only: Double-click [`scripts\start_frontend.bat`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/scripts/start_frontend.bat)

---

### 🔄 Method 4: Standalone Streamlit Fallback

The original standalone Streamlit interface remains fully functional:

```powershell
cd "c:\Users\bhavs\OneDrive\Desktop\Project\EMAIL SPAM DETECTION\email-spam-detector"
.\.venv\Scripts\python.exe -m streamlit run app.py
```
Available at: `http://localhost:8501`

---

### 🐳 Method 5: Production Docker Compose Stack

Run the decoupled production stack (FastAPI Backend + Caddy TLS Reverse Proxy):

```bash
docker compose up -d
```
- Web Application: `https://localhost` (or configured `DOMAIN_NAME`)
- Automatic TLS 1.3, HSTS, rate-limiting, and non-root execution (UID 10001).

---

### ☁️ Method 6: Render Free Cloud Deployment (Blueprint)

Deploy to Render Free using the included [`render.yaml`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/render.yaml):
1. Push this repository to GitHub.
2. In the [Render Dashboard](https://dashboard.render.com), create a **New Blueprint Instance**.
3. Connect your repository. Render automatically reads `render.yaml`, provisions the Web Service, builds the Docker image, generates `SENTINEL_ADMIN_KEY`, and enables `DEMO_MODE=true` on ephemeral storage.

---

## 📜 Dataset Attribution & Licensing Disclaimer

### Data Sources
1. **Apache SpamAssassin Public Corpus:** Collected and released by the Apache Software Foundation for spam filtering research. Available under the Apache License 2.0 / Public Domain.
2. **Enron Email Dataset:** Originally made public by the Federal Energy Regulatory Commission (FERC) and curated by the CALO Project / Carnegie Mellon University for academic research.
3. **Curated Synthetic Benchmark Set:** Tailored threat scenarios and benign notifications created for feature attribution and edge-case testing.

### PII Sanitization
All public training datasets underwent automated privacy scrubbing via [`src/pii_sanitizer.py`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/src/pii_sanitizer.py). Email addresses, phone numbers, credit card numbers, Social Security Numbers, physical addresses, and employee IDs were systematically redacted prior to corpus unification.

### Licensing & Usage Scope
- **License:** MIT License (Application Source Code).
- **Intended Purpose:** Educational demonstration, cybersecurity analytics research, and portfolio evaluation.
- **Commercial Use Disclaimer:** This application and its bundled model artifacts are provided **"AS IS" for research and educational purposes**. Commercial deployment in live corporate mail gateways requires dedicated enterprise data governance, compliance audits, and legal review of underlying third-party training corpora. Do not deploy as a primary corporate spam filter without independent verification.
