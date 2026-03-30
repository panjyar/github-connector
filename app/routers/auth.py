from fastapi import APIRouter, Depends
from fastapi.responses import RedirectResponse

from app.core.logger import logger
from app.core.security import get_current_user
from app.core.security import get_current_token, get_current_user
from app.core.token_store import revoke_token
from app.core.config import get_settings
from app.services.oauth_service import generate_authorization_url, exchange_code_for_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


@router.get(
    "/login",
    summary="Start OAuth 2.0 flow",
    description="Returns the GitHub authorization URL. Redirect your browser to it to authenticate.",
)
async def login():
    """
    Step 1 of OAuth 2.0:
    Returns the GitHub authorization URL.
    The client should redirect the browser to this URL.
    """
    auth_url = generate_authorization_url()
    logger.info("Auth login endpoint hit — returning authorization URL")
    return {
        "authorization_url": auth_url,
        "message": "Redirect your browser to authorization_url to begin OAuth flow",
    }


@router.get(
    "/callback",
    summary="GitHub OAuth callback",
    description=(
        "GitHub redirects here after the user authorizes the app. "
        "Exchanges the code for an access token, then redirects the user "
        "to the frontend with the token as a query parameter."
    ),
)
async def oauth_callback(code: str, state: str):
    """
    Step 2 of OAuth 2.0:
    GitHub redirects here with `code` and `state`.
    We exchange the code for a token, store it, then forward the user to
    the configured FRONTEND_REDIRECT_URL with ?token=<access_token>.
    """
    logger.info("OAuth callback received | state=%s", state)

    result = await exchange_code_for_token(code=code, state=state)
    access_token = result["access_token"]
    user = result["user"]

    redirect_url = f"{settings.frontend_redirect_url}?token={access_token}&login={user.get('login', '')}"
    logger.info(
        "Redirecting to frontend | user=%s | redirect=%s",
        user.get("login"), settings.frontend_redirect_url,
    )
    return RedirectResponse(url=redirect_url)


@router.get(
    "/me",
    summary="Get current authenticated user",
    description="Returns the GitHub profile of the currently authenticated user.",
)
async def get_me(current_user: dict = Depends(get_current_user)):
    """Returns the stored profile for the authenticated user."""
    logger.info("GET /auth/me | user=%s", current_user.get("login"))
    return current_user


@router.post(
    "/logout",
    summary="Logout / revoke token",
    description="Removes the token from the in-memory store.",
)
async def logout(token: str = Depends(get_current_token)):
    """Invalidates the current access token from the in-memory store."""
    revoked = revoke_token(token)
    logger.info("Logout | token_prefix=%s... | revoked=%s", token[:8], revoked)
    return {"message": "Successfully logged out." if revoked else "Token was already invalid."}
