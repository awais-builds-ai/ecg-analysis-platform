"""Read local configuration without depending on the launch directory."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", interpolate=False)


def database_settings():
    return {
        "host": os.getenv("OSPP_DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("OSPP_DB_PORT", "3306")),
        "database": os.getenv("OSPP_DB_NAME", "ospp_demo"),
        "user": os.getenv("OSPP_DB_USER"),
        "password": os.getenv("OSPP_DB_PASSWORD"),
        "ssh_host": os.getenv("OSPP_SSH_HOST"),
        "ssh_port": int(os.getenv("OSPP_SSH_PORT", "22")),
        "ssh_user": os.getenv("OSPP_SSH_USER"),
        "ssh_password": os.getenv("OSPP_SSH_PASSWORD"),
    }
