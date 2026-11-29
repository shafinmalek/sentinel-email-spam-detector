"""Administrative authentication and authorization module for SENTINEL API.

Secures state-mutating and administrative operations via constant-time
API key validation without hardcoded secrets or development bypasses.
"""

import logging
import os
import secrets
from typing import Optional
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader, HTTPBearer, HTTPAuthorizationCredentials

logger = logging.getLogger("sentinel.auth")

ADMIN_KEY_HEADER = "X-Admin-Key"
ENV_ADMIN_KEY_VAR = "SENTINEL_ADMIN_KEY"

# Define standard security schemes
api_key_header_scheme = APIKeyHeader(name=ADMIN_KEY_HEADER, auto_error=False)
bearer_token_scheme = HTTPBearer(auto_error=False)


def get_configured_admin_key() -> Optional[str]:
    """Retrieve the configured administrative secret key from the environment."""
    key = os.getenv(ENV_ADMIN_KEY_VAR)
    if key:
        key = key.strip()
    return key if key else None


def require_admin(
    header_key: Optional[str] = Security(api_key_header_scheme),
    bearer: Optional[HTTPAuthorizationCredentials] = Security(bearer_token_scheme),
) -> str:
    """Validate administrative credentials using constant-time comparison.

    Accepts:
    1. 'X-Admin-Key: <secret>' header
    2. 'Authorization: Bearer <secret>' header

    Returns:
    Verified API key string on success.

    Raises:
    HTTP 401: If credentials are missing or invalid.
    HTTP 403: If administrative access is not configured on the server.
    """
    configured_key = get_configured_admin_key()
    provided_key = header_key or (bearer.credentials if bearer else None)

    if not provided_key:
        logger.warning("Unauthorized access attempt to administrative endpoint: Missing credentials.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrative credentials required. Provide a valid key via X-Admin-Key or Authorization Bearer header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not configured_key:
        logger.error(
            "Administrative access denied: Server environment variable %s is not configured.",
            ENV_ADMIN_KEY_VAR,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrative access is disabled on this server. Administrative key is unconfigured.",
        )

    # Constant-time comparison prevents timing analysis attacks
    if not secrets.compare_digest(provided_key.strip(), configured_key):
        logger.warning("Unauthorized access attempt to administrative endpoint: Invalid credentials.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid administrative credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return provided_key
