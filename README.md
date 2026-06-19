# Content API

A serverless REST API built with **Python**, **AWS Lambda**, **API Gateway**, and **DynamoDB** — deployed via **AWS SAM**.

Demonstrates patterns used in production enterprise projects:
- Multi-function SAM architecture with shared common layer
- JWT authentication middleware (decorator pattern)
- Pydantic v2 request validation and response models
- DynamoDB single-table and GSI query patterns
- Stage-based deployments (dev / staging / prod)
- GitHub Actions CI/CD pipeline

---

## Stack

| Layer | Technology |
|---|---|
| Runtime | Python 3.12 (ARM64) |
| Infrastructure | AWS SAM (CloudFormation) |
| API | AWS API Gateway HTTP API |
| Compute | AWS Lambda |
| Database | Amazon DynamoDB |
| Auth | JWT (HS256, 24h expiry) |
| Validation | Pydantic v2 |
| CI/CD | GitHub Actions |

---

## Project Structure

```
content-api/
├── template.yaml              # SAM template — all resources defined here
├── samconfig.toml             # SAM deploy defaults
├── src/
│   ├── common/                # Shared across all functions
│   │   ├── auth.py            # JWT create/verify + @require_auth decorator
│   │   ├── db.py              # DynamoDB singleton client
│   │   ├── models.py          # Pydantic v2 request models
│   │   └── response.py        # Response helpers (ok, error, created)
│   ├── auth/
│   │   └── handler.py         # POST /auth/register, POST /auth/login
│   ├── articles/
│   │   └── handler.py         # GET/POST /articles, GET/PUT/DELETE /articles/{id}
│   └── categories/
│       └── handler.py         # GET/POST /categories, GET/PUT/DELETE /categories/{id}
└── .github/workflows/
    └── deploy.yml             # CI/CD — deploys on push to main
```

---

## API Endpoints

### Auth
| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Register a new user, returns JWT |
| POST | `/auth/login` | Login, returns JWT |

### Articles *(JWT required)*
| Method | Path | Description |
|---|---|---|
| GET | `/articles` | List articles (optional `?category_id=`) |
| POST | `/articles` | Create article |
| GET | `/articles/{id}` | Get article by ID |
| PUT | `/articles/{id}` | Update article |
| DELETE | `/articles/{id}` | Delete article |

### Categories *(JWT required)*
| Method | Path | Description |
|---|---|---|
| GET | `/categories` | List all categories |
| POST | `/categories` | Create category |
| GET | `/categories/{id}` | Get category by ID |
| PUT | `/categories/{id}` | Update category |
| DELETE | `/categories/{id}` | Delete category |

---

## Local Development

```bash
# Install SAM CLI
brew install aws-sam-cli

# Build
sam build

# Local API (requires Docker)
sam local start-api

# Deploy to dev
sam deploy
```

### SSM Parameters required before deploy

```bash
aws ssm put-parameter \
  --name /content-api/jwt-secret \
  --value "your-secret-key" \
  --type SecureString \
  --region ap-southeast-1
```

---

## Deploy

```bash
sam build && sam deploy
```

Prod:
```bash
sam deploy --config-env prod --parameter-overrides Stage=prod
```

---

## CI/CD

Push to `main` triggers auto-deploy to dev.
Manual workflow dispatch supports `dev`, `staging`, or `prod`.

Required GitHub secrets: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`

---

## Author

**Jaspher De Torres Atienza** — [atienzajaspher.dev](https://atienzajaspher.dev)
