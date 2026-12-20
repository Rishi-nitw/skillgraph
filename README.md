# SkillGraph

> **Resumes claim. SkillGraph proves.**

Evidence-based career readiness platform for students and early-career job seekers (AWS Hackathon track).

## Key Features
- **Resume & Job Intelligence:** PDF/DOCX/TXT resume upload (PII stripped before AI call) and job description parsing via text paste or public job URL.
- **Deterministic Gap Analysis & Skill ROI:** Pure-Python readiness coverage (`claimed 0.4×` / `demonstrated 0.8×` / `verified 1.0×`) plus **"Biggest wins"** ranked by points gained per study hour.
- **Role Matcher (`/matcher`):** Ranks all saved jobs against your current skills and highlights **Unlock Skills** that help multiple roles.
- **Interactive SkillGraph:** Cycle-checked prerequisite dependency graph (React Flow) with evidence rules.
- **Roadmap & AI Project Architect:** Priority-ordered study plans and tailored portfolio project blueprints.
- **GitHub Evidence Analyzer:** Static inspection of public repos to upgrade skills to **Demonstrated**.
- **Per-Skill Verified Quizzes:** Content-matched 12-skill demo bank + Bedrock validation & cross-check; requires **≥ 2 questions AND ≥ 70%** per skill to mark **Verified**.
- **Shareable Signed Credential (`/c/:id`):** Public, tamper-evident credential showing only **Demonstrated/Verified** skills (HMAC-SHA256 locally, optional AWS KMS in production).
- **AWS Proof Panel (`/aws-activity`):** Live `/api/health/aws` checks and real call metadata.

## Quick Start (Local Mode)
```bash
copy .env.example .env
pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
python run_local.py
```
Open `http://localhost:5173`. Click **Load Sample Data** on Onboarding/Dashboard to explore 1 sample resume + 3 sample roles immediately.

## AWS End-to-End Deploy
```bash
export APP_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
bash deploy.sh
```
`deploy.sh` builds the frontend (same-origin `VITE_API_URL=""`), runs `sam build` + `sam deploy`, uploads `frontend/dist` to private S3 behind CloudFront OAC, invalidates CloudFront, and prints the public URL.

## Docs
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/SUBMISSION.md](docs/SUBMISSION.md)
- [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)
- [CREDITS.md](CREDITS.md)
- [AI_TOOLS_USED.md](AI_TOOLS_USED.md)
