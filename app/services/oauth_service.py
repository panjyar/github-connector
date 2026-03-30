import secrets
from typing import Dict
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.logger import logger
from app.core.token_store import save_token
from app.services.github_service import fetch_authenticated_user

settings = get_settings()

# ── State store ────────────────────────────────────────────────────────────────
# Short-lived in-memory store for OAuth `state` param (CSRF protection).
# state → True  (just a presence check; expires naturally when used)
_pending_states: Dict[str, bool] = {}


def generate_authorization_url() -> str:
    """
    Build the GitHub OAuth authorization URL.
    Generates a cryptographically random `state` token for CSRF protection.
    """
    state = secrets.token_urlsafe(32)
    _pending_states[state] = True

    params = {
        "client_id": settings.github_client_id,
        "redirect_uri": settings.github_redirect_uri,
        "scope": "repo user",          # repo = full repo access, user = read profile
        "state": state,
        "allow_signup": "true",
    }

    auth_url = f"{settings.github_oauth_authorize_url}?{urlencode(params)}"
    logger.info("Generated OAuth authorization URL | state=%s", state)
    return auth_url


async def exchange_code_for_token(code: str, state: str) -> Dict[str, str]:
    """
    Exchange the temporary `code` (received from GitHub callback) for an
    access token.

    Validates the `state` parameter to prevent CSRF attacks.
    """
    # ── CSRF validation ────────────────────────────────────────────────────────
    if state not in _pending_states:
        logger.warning("OAuth callback received unknown or reused state | state=%s", state)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state parameter. Please restart the login flow.",
        )
    del _pending_states[state]  # one-time use

    logger.info("Exchanging OAuth code for access token | state=%s", state)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            settings.github_oauth_token_url,
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": settings.github_redirect_uri,
            },
        )

    if not response.is_success:
        logger.error(
            "Token exchange failed | status=%d | body=%s",
            response.status_code, response.text,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to exchange code with GitHub. Please try again.",
        )

    token_data = response.json()

    if "error" in token_data:
        logger.error("GitHub returned OAuth error | %s: %s", token_data["error"], token_data.get("error_description"))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"GitHub OAuth error: {token_data.get('error_description', token_data['error'])}",
        )

    access_token = token_data.get("access_token")
    if not access_token:
        logger.error("No access_token in GitHub response | response=%s", token_data)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="GitHub did not return an access token.",
        )

    # ── Fetch & store user info alongside token ────────────────────────────────
    user_info = await fetch_authenticated_user(access_token)
    save_token(access_token, user_info)

    logger.info(
        "OAuth flow complete | user=%s | token_prefix=%s...",
        user_info.get("login"), access_token[:8],
    )

    return {"access_token": access_token, "user": user_info}
