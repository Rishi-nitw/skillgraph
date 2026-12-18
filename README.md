# SkillGraph

> **Know what you need. Learn what matters. Build what proves it.**

Evidence-based career readiness platform for students and early-career job seekers, built for the AWS Hackathon track.

## Core Loop
`Resume → Job Description → Deterministic Gap Analysis → Skill Dependency Graph → Roadmap → Project Architect → GitHub Evidence → Assessments → Readiness Dashboard`

## Quick Start (Local Mode)
1. Copy `.env.example` to `.env` (defaults to `STORAGE_MODE=local`, `DB_MODE=local`, `AI_MODE=demo`).
2. Install backend deps:
   ```bash
   pip install -r backend/requirements.txt
   ```
3. Install frontend deps:
   ```bash
   cd frontend && npm install
   ```
4. Run both servers:
   ```bash
   python run_local.py
   ```
   Open `http://localhost:5173`. Click **Load Sample Data** on the Dashboard or Onboarding to explore immediately.

## AWS Deployment (SAM)
```bash
sam build -t infrastructure/template.yaml
sam deploy --guided
```
Set `STORAGE_MODE=aws`, `DB_MODE=aws`, `AI_MODE=aws`, and your `BEDROCK_MODEL_ID` (default `amazon.nova-lite-v1:0`).

## Docs
- [ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [SUBMISSION.md](docs/SUBMISSION.md)
- [DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)
- [CREDITS.md](CREDITS.md)
- [AI_TOOLS_USED.md](AI_TOOLS_USED.md)
