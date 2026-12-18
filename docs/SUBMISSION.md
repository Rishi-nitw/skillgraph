# SkillGraph — Hackathon Submission

## Problem
Students and early-career job seekers rely on generic resume keyword checkers that cannot distinguish between a keyword *claimed* on a PDF and a skill *demonstrated* in code or *verified* by assessment.

## Solution
SkillGraph connects the full loop:
```mermaid
flowchart LR
  R[Resume PDF/DOCX] --> G[Deterministic Gap Engine]
  J[Job Description] --> G
  G --> SG[Skill Dependency Graph]
  SG --> RM[Roadmap]
  RM --> P[AI Project Architect]
  P --> GH[GitHub Evidence]
  GH --> Q[Assessments]
  Q --> D[Readiness Dashboard]
```

## Key Differentiator
- **Evidence rules:** Claimed (0.4x) → Demonstrated via GitHub (0.8x) → Verified via Quiz (1.0x).
- **Deterministic scoring:** Pure Python formula; the LLM never invents a score.
- **Honest AWS Proof Panel:** Live `/api/health/aws` checks and real operation metadata.

## AWS Services Used
- **Amazon S3:** Private encrypted bucket for user resumes with per-user prefixes.
- **Amazon DynamoDB:** Single-table design (`PK`/`SK` + `GSI1`).
- **Amazon Bedrock:** Converse API for structured JSON extraction and grading (with caching & PII stripping).
- **AWS Lambda + HTTP API Gateway:** Serverless FastAPI via Mangum.
- **Amazon CloudWatch:** Structured JSON logs (no PII/tokens).
- **Amazon Cognito:** User pool provisioned in SAM template.

## Verified vs Unverified
- Verified locally via `pytest` (unit + full end-to-end journey in local/demo mode).
- Live AWS calls require deploying the SAM stack with real AWS credentials and running `/api/health/aws`.
