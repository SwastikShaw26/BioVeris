import os
import logging
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Environment configuration
APP_NAME = os.getenv("APP_NAME", "BioVeris")
APP_ENV = os.getenv("APP_ENV", "development")
DEBUG = os.getenv("DEBUG", "False").lower() == "true"
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
CORS_ALLOW_ALL = os.getenv("CORS_ALLOW_ALL", "False").lower() == "True"

# Logging configuration
logging.basicConfig(
    level=logging.INFO if not DEBUG else logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def get_settings():
    """Return application settings as a dict."""
    return {
        "app_name": APP_NAME,
        "env": APP_ENV,
        "debug": DEBUG,
        "host": HOST,
        "port": PORT,
        "base_dir": str(BASE_DIR),
        "cors_allow_all": CORS_ALLOW_ALL,
    }