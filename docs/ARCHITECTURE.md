# Architecture Overview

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
| Assessment | `USER#<id>` | `ASSESS#<id>` | — | — |
| AI Cache | `USER#<id>` | `CACHE#<sha256>` | — | — |

## Dual-Mode Adapters
- `StorageAdapter`: `S3Storage` (aws) / `LocalFileStorage` (local)
- `DatabaseAdapter`: `DynamoDBAdapter` (aws) / `LocalSQLiteDB` (local)
- `AIAdapter`: `BedrockConverseAI` (aws) / `DemoAIAdapter` (demo)
