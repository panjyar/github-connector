from typing import Any, Dict, List, Optional

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.logger import logger

settings = get_settings()

GITHUB_API = settings.github_api_base_url


def _build_headers(token: str) -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _raise_for_github_error(response: httpx.Response, context: str) -> None:
    """Parse GitHub error body and raise a clean HTTPException."""
    try:
        error_body = response.json()
        github_message = error_body.get("message", "Unknown GitHub error")
    except Exception:
        github_message = response.text or "Unknown GitHub error"

    logger.error(
        "GitHub API error | context=%s | status=%d | message=%s",
        context,
        response.status_code,
        github_message,
    )

    # Map common GitHub status codes to sensible HTTP responses
    if response.status_code == 401:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"GitHub authentication failed: {github_message}",
        )
    elif response.status_code == 403:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"GitHub permission denied: {github_message}",
        )
    elif response.status_code == 404:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"GitHub resource not found: {github_message}",
        )
    elif response.status_code == 422:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"GitHub validation error: {github_message}",
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"GitHub API error ({response.status_code}): {github_message}",
        )


# ── User ───────────────────────────────────────────────────────────────────────

async def fetch_authenticated_user(token: str) -> Dict[str, Any]:
    """Fetch the authenticated user's GitHub profile."""
    logger.info("Fetching authenticated user profile")
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{GITHUB_API}/user",
            headers=_build_headers(token),
        )
    if not response.is_success:
        _raise_for_github_error(response, "fetch_authenticated_user")

    user = response.json()
    logger.info("Fetched user profile | login=%s", user.get("login"))
    return user


# ── Repositories ───────────────────────────────────────────────────────────────

async def fetch_user_repos(
    token: str,
    username: Optional[str] = None,
    org: Optional[str] = None,
    per_page: int = 30,
    page: int = 1,
) -> List[Dict[str, Any]]:
    """
    Fetch repositories.
      - If org is provided  → fetch org repos
      - If username is provided → fetch that user's public repos
      - Otherwise → fetch the authenticated user's repos
    """
    if org:
        url = f"{GITHUB_API}/orgs/{org}/repos"
        log_target = f"org={org}"
    elif username:
        url = f"{GITHUB_API}/users/{username}/repos"
        log_target = f"user={username}"
    else:
        url = f"{GITHUB_API}/user/repos"
        log_target = "authenticated_user"

    logger.info("Fetching repositories | target=%s | page=%d | per_page=%d", log_target, page, per_page)

    async with httpx.AsyncClient() as client:
        response = await client.get(
            url,
            headers=_build_headers(token),
            params={"per_page": per_page, "page": page, "sort": "updated"},
        )

    if not response.is_success:
        _raise_for_github_error(response, "fetch_user_repos")

    repos = response.json()
    logger.info("Fetched %d repositories | target=%s", len(repos), log_target)
    return repos


# ── Issues ─────────────────────────────────────────────────────────────────────

async def create_issue(
    token: str,
    owner: str,
    repo: str,
    title: str,
    body: Optional[str] = None,
    labels: Optional[List[str]] = None,
    assignees: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Create a new issue in the given repository."""
    logger.info("Creating issue | repo=%s/%s | title='%s'", owner, repo, title)

    payload: Dict[str, Any] = {"title": title}
    if body:
        payload["body"] = body
    if labels:
        payload["labels"] = labels
    if assignees:
        payload["assignees"] = assignees

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{GITHUB_API}/repos/{owner}/{repo}/issues",
            headers=_build_headers(token),
            json=payload,
        )

    if not response.is_success:
        _raise_for_github_error(response, "create_issue")

    issue = response.json()
    logger.info(
        "Issue created | repo=%s/%s | issue_number=#%d | url=%s",
        owner, repo, issue["number"], issue["html_url"],
    )
    return issue


async def list_issues(
    token: str,
    owner: str,
    repo: str,
    state: str = "open",
    per_page: int = 30,
    page: int = 1,
) -> List[Dict[str, Any]]:
    """List issues in a repository. state can be 'open', 'closed', or 'all'."""
    logger.info(
        "Listing issues | repo=%s/%s | state=%s | page=%d", owner, repo, state, page
    )

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/issues",
            headers=_build_headers(token),
            params={"state": state, "per_page": per_page, "page": page},
        )

    if not response.is_success:
        _raise_for_github_error(response, "list_issues")

    issues = response.json()
    # GitHub returns PRs in the issues endpoint too — filter them out
    issues = [i for i in issues if "pull_request" not in i]
    logger.info("Fetched %d issues | repo=%s/%s | state=%s", len(issues), owner, repo, state)
    return issues


# ── Pull Requests ──────────────────────────────────────────────────────────────

async def create_pull_request(
    token: str,
    owner: str,
    repo: str,
    title: str,
    head: str,
    base: str,
    body: Optional[str] = None,
    draft: bool = False,
) -> Dict[str, Any]:
    """Create a pull request."""
    logger.info(
        "Creating pull request | repo=%s/%s | %s → %s | title='%s'",
        owner, repo, head, base, title,
    )

    payload: Dict[str, Any] = {
        "title": title,
        "head": head,
        "base": base,
        "draft": draft,
    }
    if body:
        payload["body"] = body

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{GITHUB_API}/repos/{owner}/{repo}/pulls",
            headers=_build_headers(token),
            json=payload,
        )

    if not response.is_success:
        _raise_for_github_error(response, "create_pull_request")

    pr = response.json()
    logger.info(
        "PR created | repo=%s/%s | pr_number=#%d | url=%s",
        owner, repo, pr["number"], pr["html_url"],
    )
    return pr


# ── Commits ────────────────────────────────────────────────────────────────────

async def fetch_commits(
    token: str,
    owner: str,
    repo: str,
    branch: Optional[str] = None,
    per_page: int = 30,
    page: int = 1,
) -> List[Dict[str, Any]]:
    """Fetch commits from a repository, optionally filtered by branch."""
    logger.info(
        "Fetching commits | repo=%s/%s | branch=%s | page=%d",
        owner, repo, branch or "default", page,
    )

    params: Dict[str, Any] = {"per_page": per_page, "page": page}
    if branch:
        params["sha"] = branch

    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/commits",
            headers=_build_headers(token),
            params=params,
        )

    if not response.is_success:
        _raise_for_github_error(response, "fetch_commits")

    raw_commits = response.json()
    logger.info("Fetched %d commits | repo=%s/%s", len(raw_commits), owner, repo)
    return raw_commits
