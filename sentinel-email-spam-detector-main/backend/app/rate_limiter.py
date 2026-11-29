"""Thread-safe in-memory sliding window rate limiter for SENTINEL API.

Enforces configurable request quotas per client IP or authenticated entity,
validating reverse proxy headers (X-Forwarded-For, X-Real-IP) strictly against
explicitly authorized trusted proxy IPs/CIDRs, and returning RFC 6585 compliant
HTTP 429 responses with Retry-After headers.
"""

from collections import defaultdict
import ipaddress
import logging
import os
import threading
import time
from typing import Dict, List, Optional, Tuple, Union
from fastapi import Request, HTTPException, status

logger = logging.getLogger("sentinel.ratelimit")


def parse_trusted_proxies(config_str: Optional[str]) -> List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network, ipaddress.IPv4Address, ipaddress.IPv6Address]]:
    """Parse a comma-separated list of trusted proxy IP addresses and CIDR subnets.

    Raises:
        ValueError: If any entry is malformed or invalid.
    """
    if not config_str:
        return []

    trusted = []
    tokens = [t.strip() for t in config_str.split(",") if t.strip()]
    for token in tokens:
        try:
            if "/" in token:
                trusted.append(ipaddress.ip_network(token, strict=False))
            else:
                trusted.append(ipaddress.ip_address(token))
        except ValueError as ex:
            raise ValueError(f"Malformed trusted proxy entry '{token}': {ex}") from ex
    return trusted


def is_ip_trusted(
    ip_str: str,
    trusted_list: List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network, ipaddress.IPv4Address, ipaddress.IPv6Address]],
) -> bool:
    """Check if an IP address belongs to any trusted address or CIDR subnet."""
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False

    for item in trusted_list:
        if isinstance(item, (ipaddress.IPv4Network, ipaddress.IPv6Network)):
            if ip in item:
                return True
        elif ip == item:
            return True
    return False


def validate_proxy_configuration() -> None:
    """Validate proxy configuration at application startup to fail fast on malformed entries."""
    trust_proxy = os.getenv("TRUST_PROXY", "false").lower() in ("true", "1", "yes")
    trusted_proxies_env = os.getenv("TRUSTED_PROXIES", "")
    if trusted_proxies_env:
        parse_trusted_proxies(trusted_proxies_env)
    elif trust_proxy:
        logger.warning(
            "TRUST_PROXY is enabled but TRUSTED_PROXIES is empty. Forwarded headers will not be trusted."
        )


def get_client_ip(request: Request) -> str:
    """Extract client IP safely.

    Security Policy:
    1. TRUST_PROXY defaults to 'false'.
    2. If TRUST_PROXY is false, always return peer IP (request.client.host).
    3. If TRUST_PROXY is true:
       - Only trust forwarded headers if request.client.host is within TRUSTED_PROXIES.
       - If TRUSTED_PROXIES is empty or peer IP is not trusted, return peer IP.
       - If peer IP is trusted, extract the first valid IP from X-Forwarded-For or X-Real-IP.
    """
    peer_ip = request.client.host if request.client and request.client.host else "127.0.0.1"

    trust_proxy = os.getenv("TRUST_PROXY", "false").lower() in ("true", "1", "yes")
    if not trust_proxy:
        return peer_ip

    trusted_proxies_env = os.getenv("TRUSTED_PROXIES", "")
    try:
        trusted_list = parse_trusted_proxies(trusted_proxies_env)
    except ValueError as ex:
        logger.error("Configuration error in TRUSTED_PROXIES: %s. Falling back to peer IP.", ex)
        return peer_ip

    if not trusted_list:
        return peer_ip

    if not is_ip_trusted(peer_ip, trusted_list):
        return peer_ip

    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        for candidate in [p.strip() for p in forwarded_for.split(",") if p.strip()]:
            try:
                ipaddress.ip_address(candidate)
                return candidate
            except ValueError:
                continue

    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        candidate = real_ip.strip()
        try:
            ipaddress.ip_address(candidate)
            return candidate
        except ValueError:
            pass

    return peer_ip


class SlidingWindowRateLimiter:
    """In-memory sliding window rate limiter tracking request timestamps per key."""

    def __init__(self, requests: int, window_seconds: int, name: str = "rate_limit"):
        self.requests = requests
        self.window_seconds = window_seconds
        self.name = name
        self._lock = threading.Lock()
        self._history: Dict[str, List[float]] = defaultdict(list)

    def is_allowed(self, key: str) -> Tuple[bool, int]:
        """Check if request is permitted under the current window.

        Returns:
            Tuple[bool, int]: (is_allowed, retry_after_seconds)
        """
        now = time.time()
        window_start = now - self.window_seconds

        with self._lock:
            timestamps = self._history[key]
            # Prune timestamps older than current window
            valid_timestamps = [t for t in timestamps if t > window_start]
            self._history[key] = valid_timestamps

            if len(valid_timestamps) >= self.requests:
                earliest = valid_timestamps[0]
                retry_after = max(1, int(earliest + self.window_seconds - now))
                return False, retry_after

            valid_timestamps.append(now)
            return True, 0

    def reset(self) -> None:
        """Reset internal rate limiter state."""
        with self._lock:
            self._history.clear()

    async def __call__(self, request: Request) -> None:
        """FastAPI dependency callback enforcing rate limits."""
        client_ip = get_client_ip(request)
        key = f"{self.name}:{client_ip}"
        allowed, retry_after = self.is_allowed(key)

        if not allowed:
            logger.warning(
                "Rate limit '%s' exceeded for client IP %s. Retry after %d seconds.",
                self.name,
                client_ip,
                retry_after,
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded for {self.name}. Maximum {self.requests} requests per {self.window_seconds}s. Try again in {retry_after} seconds.",
                headers={"Retry-After": str(retry_after)},
            )


# Predefined rate limiters adhering to production specifications
limiter_predict = SlidingWindowRateLimiter(requests=60, window_seconds=60, name="predict")
limiter_threshold = SlidingWindowRateLimiter(requests=10, window_seconds=60, name="model_threshold")
limiter_upload = SlidingWindowRateLimiter(requests=5, window_seconds=3600, name="dataset_upload")
limiter_retrain = SlidingWindowRateLimiter(requests=2, window_seconds=3600, name="model_retrain")
