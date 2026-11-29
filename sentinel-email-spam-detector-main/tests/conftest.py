"""PyTest configuration and global fixtures for SENTINEL test suite."""

import os
import pytest
from backend.app.rate_limiter import (
    limiter_predict,
    limiter_threshold,
    limiter_upload,
    limiter_retrain,
)

# Configure default test admin key in environment for test suite execution
TEST_ADMIN_KEY = "sentinel-test-admin-key"
os.environ["SENTINEL_ADMIN_KEY"] = TEST_ADMIN_KEY


@pytest.fixture(autouse=True)
def reset_rate_limiters_between_tests():
    """Reset rate limiter state before each test to isolate test cases."""
    limiter_predict.reset()
    limiter_threshold.reset()
    limiter_upload.reset()
    limiter_retrain.reset()
    yield
