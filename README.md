# GitHub Cloud Connector

A production-ready REST API connector for GitHub built with **Python** and **FastAPI**.  
Supports **OAuth 2.0** authentication and exposes endpoints to manage repositories, issues, pull requests, and commits.

---

## Table of Contents

- [Features](#features)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Setup Instructions](#setup-instructions)
- [Running the Project](#running-the-project)
- [OAuth 2.0 Flow](#oauth-20-flow)
- [API Endpoints](#api-endpoints)
- [Logging](#logging)
- [Error Handling](#error-handling)

---

## Features

- **OAuth 2.0** authentication with GitHub (CSRF-protected via `state` parameter)
- **In-memory token store** — no database required
- **Bearer token** authorization on all protected endpoints
- Full **CRUD-style** GitHub operations:
  - Fetch repositories (user / org / authenticated user)
  - Create & list issues
  - Create pull requests
  - Fetch commits (with branch filter)
- **Structured logging** to console + rotating file (`logs/app.log`)
- Request/response logging middleware
- Clean error handling with meaningful HTTP status codes

---

## Project Structure

```
github-connector/
├── app/
│   ├── main.py                  # FastAPI app, middleware, router registration
│   ├── core/
│   │   ├── config.py            # Settings loaded from .env via pydantic-settings
│   │   ├── logger.py            # Rotating file + console logger
│   │   ├── security.py          # Bearer token FastAPI dependency
│   │   └── token_store.py       # In-memory token store
│   ├── models/
│   │   └── schemas.py           # Pydantic request/response models
│   ├── routers/
│   │   ├── auth.py              # /auth/login, /auth/callback, /auth/me, /auth/logout
│   │   ├── repos.py             # /repos
│   │   ├── issues.py            # /issues
│   │   ├── pulls.py             # /pulls
│   │   └── commits.py           # /commits
│   └── services/
│       ├── github_service.py    # All GitHub API HTTP calls
│       └── oauth_service.py     # OAuth 2.0 code exchange logic
├── logs/                        # Auto-created; contains app.log
├── .env.example                 # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Prerequisites

- Python **3.10+**
- A **GitHub OAuth App** (free to create)

### Create a GitHub OAuth App

1. Go to **GitHub → Settings → Developer settings → OAuth Apps → New OAuth App**
2. Fill in:
   - **Application name**: `GitHub Cloud Connector` (or any name)
   - **Homepage URL**: `http://localhost:8000`
   - **Authorization callback URL**: `http://localhost:8000/auth/callback`
3. Click **Register application**
4. Copy the **Client ID** and generate a **Client Secret** — you'll need both below

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/your-username/github-connector.git
cd github-connector
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in your values:

```env
GITHUB_CLIENT_ID=your_actual_client_id
GITHUB_CLIENT_SECRET=your_actual_client_secret
GITHUB_REDIRECT_URI=http://localhost:8000/auth/callback
FRONTEND_REDIRECT_URL=http://localhost:3000
APP_ENV=development
LOG_LEVEL=INFO
```

> ⚠️ **Never commit your `.env` file.** It is already in `.gitignore`.

---

## Running the Project

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:

| URL | Description |
|-----|-------------|
| `http://localhost:8000` | Root / welcome message |
| `http://localhost:8000/docs` | Interactive Swagger UI |
| `http://localhost:8000/redoc` | ReDoc documentation |
| `http://localhost:8000/health` | Health check |

---

## OAuth 2.0 Flow

```
┌─────────┐         ┌──────────────────┐         ┌────────────────┐
│ Browser │         │  Your API        │         │    GitHub      │
└────┬────┘         └────────┬─────────┘         └───────┬────────┘
     │                       │                           │
     │  GET /auth/login       │                           │
     │──────────────────────>│                           │
     │                       │                           │
     │ { authorization_url } │                           │
     │<──────────────────────│                           │
     │                       │                           │
     │  Redirect to GitHub   │                           │
     │──────────────────────────────────────────────────>│
     │                       │                           │
     │                       │   Redirect to /callback   │
     │                       │<──────────────────────────│
     │                       │                           │
     │                       │  Exchange code for token  │
     │                       │──────────────────────────>│
     │                       │                           │
     │                       │  { access_token }         │
     │                       │<──────────────────────────│
     │                       │                           │
     │  Redirect to frontend │                           │
     │  ?token=<token>       │                           │
     │<──────────────────────│                           │
```

**Steps:**

1. Call `GET /auth/login` → get `authorization_url`
2. Open `authorization_url` in your browser
3. Authorize the app on GitHub
4. GitHub redirects to `GET /auth/callback?code=...&state=...`
5. API exchanges the code, stores the token, redirects to:
   `http://localhost:3000?token=<access_token>&login=<github_login>`
6. Use the token as a **Bearer token** in all subsequent requests:
   ```
   Authorization: Bearer <access_token>
   ```

---

## API Endpoints

### Authentication

| Method | Endpoint | Auth Required | Description |
|--------|----------|---------------|-------------|
| `GET` | `/auth/login` | No | Get GitHub OAuth authorization URL |
| `GET` | `/auth/callback` | No | GitHub OAuth callback (handled automatically) |
| `GET` | `/auth/me` | Yes | Get current authenticated user profile |
| `POST` | `/auth/logout` | Yes | Invalidate current token |

---

### Repositories

| Method | Endpoint | Auth Required | Description |
|--------|----------|---------------|-------------|
| `GET` | `/repos` | Yes | Fetch repositories |

**Query Parameters for `GET /repos`:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `username` | string | No | — | Fetch a specific user's public repos |
| `org` | string | No | — | Fetch an organization's repos |
| `per_page` | int | No | 30 | Results per page (1–100) |
| `page` | int | No | 1 | Page number |

> If neither `username` nor `org` is provided, returns the authenticated user's repos.

**Example:**
```bash
# Authenticated user's repos
curl -H "Authorization: Bearer <token>" http://localhost:8000/repos

# A specific user's repos
curl -H "Authorization: Bearer <token>" "http://localhost:8000/repos?username=torvalds"

# An org's repos
curl -H "Authorization: Bearer <token>" "http://localhost:8000/repos?org=microsoft&per_page=10"
```

---

### Issues

| Method | Endpoint | Auth Required | Description |
|--------|----------|---------------|-------------|
| `GET` | `/issues` | Yes | List issues in a repository |
| `POST` | `/issues` | Yes | Create a new issue |

**Query Parameters for `GET /issues`:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `owner` | string | **Yes** | — | Repository owner |
| `repo` | string | **Yes** | — | Repository name |
| `state` | string | No | `open` | `open` / `closed` / `all` |
| `per_page` | int | No | 30 | Results per page (1–100) |
| `page` | int | No | 1 | Page number |

**Request Body for `POST /issues`:**

```json
{
  "owner": "octocat",
  "repo": "Hello-World",
  "title": "Bug: Something is broken",
  "body": "Detailed description of the issue",
  "labels": ["bug", "help wanted"],
  "assignees": ["octocat"]
}
```

**Examples:**
```bash
# List open issues
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/issues?owner=octocat&repo=Hello-World"

# Create an issue
curl -X POST http://localhost:8000/issues \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"owner":"octocat","repo":"Hello-World","title":"Found a bug","body":"It crashes on startup"}'
```

---

### Pull Requests

| Method | Endpoint | Auth Required | Description |
|--------|----------|---------------|-------------|
| `POST` | `/pulls` | Yes | Create a pull request |

**Request Body for `POST /pulls`:**

```json
{
  "owner": "octocat",
  "repo": "Hello-World",
  "title": "Add new feature",
  "head": "feature/my-branch",
  "base": "main",
  "body": "Description of changes",
  "draft": false
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `owner` | string | **Yes** | Repository owner |
| `repo` | string | **Yes** | Repository name |
| `title` | string | **Yes** | PR title |
| `head` | string | **Yes** | Branch with your changes |
| `base` | string | **Yes** | Branch to merge into |
| `body` | string | No | PR description |
| `draft` | bool | No | Open as draft PR (default: false) |

**Example:**
```bash
curl -X POST http://localhost:8000/pulls \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "owner": "octocat",
    "repo": "Hello-World",
    "title": "Fix login bug",
    "head": "fix/login-bug",
    "base": "main",
    "body": "Fixes #42"
  }'
```

---

### Commits

| Method | Endpoint | Auth Required | Description |
|--------|----------|---------------|-------------|
| `GET` | `/commits` | Yes | Fetch commits from a repository |

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `owner` | string | **Yes** | — | Repository owner |
| `repo` | string | **Yes** | — | Repository name |
| `branch` | string | No | default branch | Filter by branch name |
| `per_page` | int | No | 30 | Results per page (1–100) |
| `page` | int | No | 1 | Page number |

**Example:**
```bash
curl -H "Authorization: Bearer <token>" \
  "http://localhost:8000/commits?owner=torvalds&repo=linux&branch=master&per_page=5"
```

---

### Health

| Method | Endpoint | Auth Required | Description |
|--------|----------|---------------|-------------|
| `GET` | `/health` | No | Server health check |

---

## Logging

Logs are written to **two destinations simultaneously**:

| Destination | Location | Rotation |
|-------------|----------|----------|
| Console (stdout) | Terminal | — |
| File | `logs/app.log` | 10 MB max, 5 backups kept |

**Log format:**
```
2024-01-15 14:23:05 | INFO     | github_connector:log_requests:42 | Incoming request | method=GET | path=/repos | client=127.0.0.1
2024-01-15 14:23:05 | INFO     | github_connector:fetch_user_repos:67 | Fetching repositories | target=authenticated_user | page=1 | per_page=30
2024-01-15 14:23:06 | INFO     | github_connector:log_requests:52 | Request completed | method=GET | path=/repos | status=200 | duration=423.17ms
```

Set `LOG_LEVEL=DEBUG` in `.env` to see verbose output during development.

---

## Error Handling

The API returns consistent JSON error responses:

```json
{
  "detail": "Human-readable error message"
}
```

| HTTP Status | Scenario |
|-------------|----------|
| `400` | Invalid OAuth state / bad request parameters |
| `401` | Missing, invalid, or expired Bearer token |
| `403` | Insufficient GitHub permissions for the operation |
| `404` | Repository, issue, or resource not found |
| `422` | GitHub validation error (e.g. branch doesn't exist for PR) |
| `502` | GitHub API unreachable or returned an unexpected error |
| `500` | Unexpected internal server error |
