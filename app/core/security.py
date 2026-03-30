from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.token_store import get_token_data, token_exists

bearer_scheme = HTTPBearer()


def get_current_token(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> str:
    """
    FastAPI dependency.
    Extracts the Bearer token from the Authorization header and validates
    it exists in our in-memory store (i.e. the user has completed OAuth).

    Usage in a route:
        @router.get("/repos")
        def list_repos(token: str = Depends(get_current_token)):
            ...
    """
    token = credentials.credentials

    if not token_exists(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token. Please authenticate via /auth/login.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return token


def get_current_user(token: str = Depends(get_current_token)) -> dict:
    """Returns stored user metadata for the authenticated token."""
    return get_token_data(token)
