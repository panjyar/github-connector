from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from app.core.logger import logger
from app.core.security import get_current_token
from app.models.schemas import Commit
from app.services.github_service import fetch_commits

router = APIRouter(prefix="/commits", tags=["Commits"])


@router.get(
    "",
    response_model=List[Commit],
    summary="Fetch commits from a repository",
    description=(
        "Returns commits for the specified owner/repo. "
        "Optionally filter by branch name. Supports pagination."
    ),
)
async def get_commits(
    owner: str = Query(..., description="Repository owner (user or org)"),
    repo: str = Query(..., description="Repository name"),
    branch: Optional[str] = Query(None, description="Branch name (defaults to repo's default branch)"),
    per_page: int = Query(30, ge=1, le=100, description="Results per page (1–100)"),
    page: int = Query(1, ge=1, description="Page number"),
    token: str = Depends(get_current_token),
):
    logger.info(
        "GET /commits | repo=%s/%s | branch=%s | page=%d",
        owner, repo, branch or "default", page,
    )
    raw_commits = await fetch_commits(
        token=token,
        owner=owner,
        repo=repo,
        branch=branch,
        per_page=per_page,
        page=page,
    )

    # Flatten the nested GitHub response into our clean Commit schema
    result: List[Commit] = []
    for c in raw_commits:
        commit_detail = c.get("commit", {})
        author = commit_detail.get("author") or {}
        committer = commit_detail.get("committer") or {}
        result.append(
            Commit(
                sha=c["sha"],
                html_url=c.get("html_url", ""),
                message=commit_detail.get("message", ""),
                author_name=author.get("name"),
                author_email=author.get("email"),
                author_date=author.get("date"),
                committer_name=committer.get("name"),
            )
        )
    return result
