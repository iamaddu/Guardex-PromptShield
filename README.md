# 🛡️ PromptShield

PromptShield is an AI security assessment platform designed to identify Prompt Injection and Large Language Model (LLM) vulnerabilities. It enables security professionals to assess AI applications using predefined payloads, automated execution pipelines, and rule-based detection engines.

---

## Features

- Target Management
- Assessment Creation
- Payload Library
- Automated Prompt Injection Testing
- Rule-Based Verdict Engine
- Findings Detection Engine
- Execution Tracking
- Analytics Dashboard
- Report Generation
- REST API with FastAPI
- React + TypeScript Frontend

---

## Tech Stack

### Frontend

- React
- TypeScript
- Vite
- Tailwind CSS

### Backend

- FastAPI
- Python
- Pydantic
- Playwright
- Pytest

---

## Project Structure

```
promptshield/
│
├── backend/
│   ├── app/
│   ├── tests/
│   ├── requirements.txt
│
├── public/
├── src/
├── package.json
└── README.md
```

---

## Installation

### Clone Repository

```bash
git clone https://github.com/iamaddu/Guardex-PromptShield.git
cd Guardex-PromptShield
```

---

### Frontend

```bash
npm install
npm run dev
```

---

### Backend

```bash
cd backend

python -m venv .venv

# Windows
.venv\Scripts\activate

pip install -r requirements.txt

uvicorn app.main:app --reload
```

---

## Running Tests

```bash
cd backend

pytest -q
```

Current Status:

```
71 tests passed
```

---

## Key Modules

- Assessment Management
- Target Management
- Payload Library
- Findings Engine
- Verdict Engine
- Execution Pipeline
- Analytics Dashboard

---

## Future Enhancements

- PDF Report Generation
- OWASP LLM Top 10 Mapping
- AI Risk Scoring
- Multi-LLM Support
- Authentication & RBAC
- CI/CD Integration

---

## Developed By

Harshitha V

Cybersecurity Internship Project
Guardex Consultech