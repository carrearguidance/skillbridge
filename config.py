import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parent
load_dotenv(BACKEND_ROOT / ".env")


class Config:
    MAX_CONTENT_LENGTH = 16 * 1024
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")
    JWT_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "false").lower() in {
        "1",
        "true",
        "yes",
    }
    TOKEN_LIFETIME_MINUTES = 30


def get_db_connection():
    user = os.environ.get("MYSQL_USER")
    database = os.environ.get("MYSQL_DATABASE")
    if not user or not database:
        raise RuntimeError("MYSQL_USER and MYSQL_DATABASE must be configured.")
    return mysql.connector.connect(
        host=os.environ.get("MYSQL_HOST", "127.0.0.1"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
        user=user,
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=database,
        charset="utf8mb4",
    )
