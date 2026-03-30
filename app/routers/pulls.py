from fastapi import APIRouter, Depends

from app.core.logger import logger
from app.core.security import get_current_token
from app.models.schemas import CreatePullRequestRequest, PullRequest
from app.services.github_service import create_pull_request

router = APIRouter(prefix="/pulls", tags=["Pull Requests"])


@router.post(
    "",
    response_model=PullRequest,
    status_code=201,
    summary="Create a pull request",
    description=(
        "Opens a new pull request in the specified repository. "
        "The `head` branch must contain commits not present in `base`."
    ),
)
async def post_pull_request(
    payload: CreatePullRequestRequest,
    token: str = Depends(get_current_token),
):
    logger.info(
        "POST /pulls | repo=%s/%s | %s → %s | title='%s' | draft=%s",
        payload.owner, payload.repo,
        payload.head, payload.base,
        payload.title, payload.draft,
    )
    pr = await create_pull_request(
        token=token,
        owner=payload.owner,
        repo=payload.repo,
        title=payload.title,
        head=payload.head,
        base=payload.base,
        body=payload.body,
        draft=payload.draft,
    )
    return pr
