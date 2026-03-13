"""
Credential management module for Hugging Face and Kaggle API access.
Loads credentials from .env file securely.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

try:
    from src.utils.logger import get_logger
    logger = get_logger()
except ImportError:
    # Fallback to basic logging if logger module not available
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

# Load .env file
ENV_PATH = Path(__file__).parent.parent.parent / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
    logger.info(f"Loaded credentials from {ENV_PATH}")
else:
    logger.warning(f".env file not found at {ENV_PATH}")
    logger.info("Copy .env.example to .env and fill in your credentials")


def get_hf_token():
    """Get Hugging Face API token."""
    token = os.getenv("HF_TOKEN", "").strip()
    if not token:
        logger.warning(
            "HF_TOKEN not set. Some features may not work. "
            "Set it in .env file from https://huggingface.co/settings/tokens"
        )
    return token


def get_kaggle_credentials():
    """Get Kaggle API credentials as (username, key) tuple."""
    username = os.getenv("KAGGLE_USERNAME", "").strip()
    key = os.getenv("KAGGLE_KEY", "").strip()

    if not username or not key:
        logger.warning(
            "Kaggle credentials not set. "
            "Set KAGGLE_USERNAME and KAGGLE_KEY in .env file. "
            "Get them from https://www.kaggle.com/settings/account"
        )
        return None, None

    return username, key


def setup_kaggle_credentials():
    """Configure kaggle-cli with credentials from .env."""
    username, key = get_kaggle_credentials()
    if not username or not key:
        logger.error("Cannot setup Kaggle: credentials missing")
        return False

    kaggle_dir = Path.home() / ".kaggle"
    kaggle_dir.mkdir(exist_ok=True)

    kaggle_json = kaggle_dir / "kaggle.json"
    kaggle_json.write_text(
        '{"username":"' + username + '","key":"' + key + '"}'
    )
    kaggle_json.chmod(0o600)  # Secure permissions

    logger.info(f"Kaggle credentials configured at {kaggle_json}")
    return True


def setup_hf_credentials():
    """Configure Hugging Face with token from .env."""
    token = get_hf_token()
    if not token:
        logger.error("Cannot setup HF: token missing")
        return False

    os.environ["HUGGINGFACE_HUB_TOKEN"] = token
    logger.info("Hugging Face token configured")
    return True


def verify_credentials():
    """Verify both Kaggle and HF credentials are set."""
    hf_ok = bool(get_hf_token())
    kaggle_ok = all(get_kaggle_credentials())

    logger.info(f"HF credentials: {'✓' if hf_ok else '✗'}")
    logger.info(f"Kaggle credentials: {'✓' if kaggle_ok else '✗'}")

    return hf_ok and kaggle_ok


if __name__ == "__main__":
    print("Checking credentials...")
    verify_credentials()
