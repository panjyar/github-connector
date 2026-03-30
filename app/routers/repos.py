from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from app.core.logger import logger
from app.core.security import get_current_token
from app.models.schemas import Repository
from app.services.github_service import fetch_user_repos

router = APIRouter(prefix="/repos", tags=["Repositories"])


@router.get(
    "",
    response_model=List[Repository],
    summary="Fetch repositories",
    description=(
        "Fetch repositories for the authenticated user, a specific GitHub user, "
        "or an organization. Supports pagination."
    ),
)
async def get_repos(
    username: Optional[str] = Query(None, description="GitHub username — fetches that user's public repos"),
    org: Optional[str] = Query(None, description="GitHub organization name — fetches org repos"),
    per_page: int = Query(30, ge=1, le=100, description="Results per page (1–100)"),
    page: int = Query(1, ge=1, description="Page number"),
    token: str = Depends(get_current_token),
):
    logger.info(
        "GET /repos | username=%s | org=%s | per_page=%d | page=%d",
        username, org, per_page, page,
    )
    repos = await fetch_user_repos(
        token=token,
        username=username,
        org=org,
        per_page=per_page,
        page=page,
    )
    return repos
