from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ── Auth ───────────────────────────────────────────────────────────────────────

class AuthLoginResponse(BaseModel):
    authorization_url: str
    message: str = "Redirect your browser to authorization_url to begin OAuth flow"


class AuthCallbackResponse(BaseModel):
    message: str
    user: dict


# ── Repositories ───────────────────────────────────────────────────────────────

class Repository(BaseModel):
    id: int
    name: str
    full_name: str
    private: bool
    html_url: str
    description: Optional[str]
    language: Optional[str]
    stargazers_count: int
    forks_count: int
    open_issues_count: int
    default_branch: str
    created_at: str
    updated_at: str


# ── Issues ─────────────────────────────────────────────────────────────────────

class CreateIssueRequest(BaseModel):
    owner: str = Field(..., description="Repository owner (user or org)")
    repo: str = Field(..., description="Repository name")
    title: str = Field(..., min_length=1, description="Issue title")
    body: Optional[str] = Field(None, description="Issue body/description")
    labels: Optional[List[str]] = Field(default_factory=list, description="Labels to apply")
    assignees: Optional[List[str]] = Field(default_factory=list, description="GitHub usernames to assign")


class Issue(BaseModel):
    id: int
    number: int
    title: str
    state: str
    html_url: str
    body: Optional[str]
    user: Optional[Dict[str, Any]]
    labels: List[Dict[str, Any]]
    assignees: List[Dict[str, Any]]
    created_at: str
    updated_at: str


# ── Pull Requests ──────────────────────────────────────────────────────────────

class CreatePullRequestRequest(BaseModel):
    owner: str = Field(..., description="Repository owner (user or org)")
    repo: str = Field(..., description="Repository name")
    title: str = Field(..., min_length=1, description="Pull request title")
    head: str = Field(..., description="Branch containing changes (e.g. 'feature/my-branch')")
    base: str = Field(..., description="Branch to merge into (e.g. 'main')")
    body: Optional[str] = Field(None, description="Pull request description")
    draft: bool = Field(False, description="Open as a draft PR")


class PullRequest(BaseModel):
    id: int
    number: int
    title: str
    state: str
    html_url: str
    body: Optional[str]
    head: Dict[str, Any]
    base: Dict[str, Any]
    user: Optional[Dict[str, Any]]
    draft: bool
    created_at: str
    updated_at: str


# ── Commits ────────────────────────────────────────────────────────────────────

class Commit(BaseModel):
    sha: str
    html_url: str
    message: str
    author_name: Optional[str]
    author_email: Optional[str]
    author_date: Optional[str]
    committer_name: Optional[str]


# ── Generic ────────────────────────────────────────────────────────────────────

class ErrorResponse(BaseModel):
    detail: str
    github_message: Optional[str] = None
