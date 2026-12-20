# SkillGraph — Hackathon Submission

## Problem
Resumes are full of unverifiable keyword claims. Students and early-career job seekers cannot tell which skills are genuinely proven, which job roles fit them best right now, or what single skill to learn first for maximum impact.

## Solution
SkillGraph replaces keyword counting with an **evidence ladder** (`Claimed 0.4× → Demonstrated 0.8× → Verified 1.0×`), a **deterministic Python readiness score**, an **ROI-ranked roadmap**, **cross-role matching**, **per-skill verified quizzes**, and a **cryptographically signed shareable credential**.

```mermaid
flowchart LR
  R[Resume PDF/DOCX/TXT] --> G[Deterministic Gap Engine]
  J[Job Descriptions / URLs] --> G
  G --> ROI[Skill ROI & Role Matcher]
  G --> SG[Skill Dependency Graph]
  SG --> RM[Roadmap & Projects]
  RM --> GH[GitHub Evidence]
  RM --> Q[Per-Skill Verified Quiz]
  GH --> C[Signed Credential /c/:id]
  Q --> C
```

## AWS Services Used
- **Amazon S3:** Private encrypted buckets for user resumes and static frontend build (via CloudFront OAC).
- **Amazon CloudFront:** Single domain serving the SPA (`403/404 → /index.html`) and same-origin `/api/*` + `/health`.
- **Amazon DynamoDB:** Single-table design (`PK`/`SK` + `GSI1`) with atomic daily AI cap (`AIUSAGE#`).
- **Amazon Bedrock:** Converse API for structured JSON extraction and quiz cross-checking (with caching & PII stripping).
- **AWS Lambda + HTTP API Gateway:** Serverless FastAPI via Mangum.
- **AWS KMS:** Optional asymmetric `RSASSA_PKCS1_V1_5_SHA_256` signing for public credentials.
- **Amazon CloudWatch:** Structured JSON logs (no PII/tokens).
- **Amazon Cognito:** User pool provisioned in SAM template.

## Verified vs Unverified
- **Verified locally (`pytest` + `npm run build`):** Auth & isolation, assessment integrity (per-skill labels, ≥2 questions & ≥70% rule, invalid LLM question drop), deterministic gap math & Skill ROI, Role Matcher, signed Credential (tamper detection, claimed exclusion, no PII, revoke → 410).
- **Unverified until deployed:** Live AWS calls (`S3`, `DynamoDB`, `Bedrock`, `CloudFront`, `KMS`, `CloudWatch`). Deploy with `bash deploy.sh` and check `/api/health/aws`.

## Known Limitations
- Quizzes measure conceptual knowledge, not production system architecture under load.
- GitHub Evidence Analyzer performs static inspection only (never executes repo code).
- Credential signatures prove unmodified SkillGraph data, not employer endorsement.
