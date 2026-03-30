from typing import List, Literal

from fastapi import APIRouter, Depends, Query

from app.core.logger import logger
from app.core.security import get_current_token
from app.models.schemas import CreateIssueRequest, Issue
from app.services.github_service import create_issue, list_issues

router = APIRouter(prefix="/issues", tags=["Issues"])


@router.get(
    "",
    response_model=List[Issue],
    summary="List issues in a repository",
    description="Returns issues for the specified owner/repo. Filters out pull requests.",
)
async def get_issues(
    owner: str = Query(..., description="Repository owner (user or org)"),
    repo: str = Query(..., description="Repository name"),
    state: Literal["open", "closed", "all"] = Query("open", description="Issue state filter"),
    per_page: int = Query(30, ge=1, le=100, description="Results per page (1–100)"),
    page: int = Query(1, ge=1, description="Page number"),
    token: str = Depends(get_current_token),
):
    logger.info("GET /issues | repo=%s/%s | state=%s | page=%d", owner, repo, state, page)
    issues = await list_issues(
        token=token,
        owner=owner,
        repo=repo,
        state=state,
        per_page=per_page,
        page=page,
    )
    return issues


@router.post(
    "",
    response_model=Issue,
    status_code=201,
    summary="Create an issue",
    description="Creates a new issue in the specified repository.",
)
async def post_issue(
    payload: CreateIssueRequest,
    token: str = Depends(get_current_token),
):
    logger.info(
        "POST /issues | repo=%s/%s | title='%s'",
        payload.owner, payload.repo, payload.title,
    )
    issue = await create_issue(
        token=token,
        owner=payload.owner,
        repo=payload.repo,
        title=payload.title,
        body=payload.body,
        labels=payload.labels,
        assignees=payload.assignees,
    )
    return issue
