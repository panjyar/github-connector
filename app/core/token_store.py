from typing import Dict, Optional

# ── In-memory token store ──────────────────────────────────────────────────────
# Key: access_token   Value: dict with user info and scopes
# NOTE: This is intentionally simple (in-memory).
#       Tokens are lost on server restart.
_token_store: Dict[str, dict] = {}


def save_token(access_token: str, user_info: dict) -> None:
    """Persist a token alongside the authenticated user's info."""
    _token_store[access_token] = {
        "access_token": access_token,
        "login": user_info.get("login"),
        "name": user_info.get("name"),
        "avatar_url": user_info.get("avatar_url"),
        "html_url": user_info.get("html_url"),
    }


def get_token_data(access_token: str) -> Optional[dict]:
    """Return stored metadata for a token, or None if not found."""
    return _token_store.get(access_token)


def revoke_token(access_token: str) -> bool:
    """Remove a token from the store. Returns True if it existed."""
    return _token_store.pop(access_token, None) is not None


def token_exists(access_token: str) -> bool:
    return access_token in _token_store
