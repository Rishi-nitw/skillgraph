# Architecture Overview

```mermaid
flowchart TB
  User[Browser] --> CF[CloudFront OAC]
  CF -->|/*| FE[Private S3 Frontend]
  CF -->|/api/*, /health| APIGW[HTTP API Gateway]
  APIGW --> L[Lambda: FastAPI + Mangum]
  L --> S3[Private S3 Resumes]
  L --> DDB[(DynamoDB Single Table)]
  L --> BR[Amazon Bedrock Converse]
  L --> KMS[AWS KMS Signing]
  L --> CW[CloudWatch Logs]
```

## Single-Table DynamoDB Design (`PK`, `SK`, `GSI1`)
| Entity | PK | SK | GSI1PK | GSI1SK |
|---|---|---|---|---|
| User Profile | `USER#<id>` | `PROFILE` | `EMAIL#<email>` | `USER#<id>` |
| Resume | `USER#<id>` | `RESUME#<rid>` | — | — |
| User Skill | `USER#<id>` | `USERSKILL#<norm>` | — | — |
| Job | `USER#<id>` | `JOB#<jid>` | — | — |
| Analysis | `USER#<id>` | `ANALYSIS#<aid>` | `JOB#<jid>` | `ANALYSIS#<aid>` |
| Roadmap | `USER#<id>` | `ROADMAP#<rmid>` | — | — |
| Project | `USER#<id>` | `PROJECT#<pid>` | — | — |
| GitHub Report | `USER#<id>` | `GITHUB#<id>` | — | — |
| Assessment | `USER#<id>` | `ASSESS#<id>` | — | — |
| Credential | `USER#<id>` | `CREDENTIAL#<cid>` | `CRED#<cid>` | `CRED#<cid>` |
| Daily AI Cap | `USER#<id>` | `AIUSAGE#<YYYY-MM-DD>` | — | — |
| AI Cache | `USER#<id>` | `CACHE#<sha256>` | — | — |

## Dual-Mode Adapters
- `StorageAdapter`: `S3Storage` (aws) / `LocalFileStorage` (local)
- `DatabaseAdapter`: `DynamoDBAdapter` (aws) / `LocalSQLiteDB` (local)
- `AIAdapter`: `BedrockConverseAI` (aws) / `DemoAIAdapter` (demo)
- `signing.py`: `KMS_RSASSA_PKCS1_V1_5_SHA_256` (aws + `KMS_KEY_ID`) / `HMAC_SHA256` (local)
