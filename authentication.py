from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any
from uuid import uuid4

import jwt
import mysql.connector
from flask import current_app, g, jsonify, request

from backend.config import get_db_connection

TOKEN_COOKIE = "skillbridge_access"


def create_access_token(user_id: int, role: str) -> str:
    secret = current_app.config.get("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY must be configured.")
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "role": role,
            "jti": str(uuid4()),
            "iat": now,
            "exp": now + timedelta(minutes=current_app.config["TOKEN_LIFETIME_MINUTES"]),
        },
        secret,
        algorithm="HS256",
    )


def set_auth_cookie(response, token: str):
    response.set_cookie(
        TOKEN_COOKIE,
        token,
        max_age=current_app.config["TOKEN_LIFETIME_MINUTES"] * 60,
        httponly=True,
        secure=current_app.config["JWT_COOKIE_SECURE"],
        samesite="Lax",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return response


def clear_auth_cookie(response):
    response.delete_cookie(
        TOKEN_COOKIE,
        path="/",
        httponly=True,
        secure=current_app.config["JWT_COOKIE_SECURE"],
        samesite="Lax",
    )
    response.headers["Cache-Control"] = "no-store"
    return response


def get_authenticated_user() -> dict[str, Any] | None:
    token = request.cookies.get(TOKEN_COOKIE)
    if not token:
        return None
    secret = current_app.config.get("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY must be configured.")
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            options={"require": ["exp", "iat", "jti", "role", "sub"]},
        )
    except jwt.InvalidTokenError:
        return None
    subject = claims.get("sub")
    role = claims.get("role")
    if role not in {"student", "admin"} or not isinstance(subject, str) or not subject.isdigit():
        return None

    connection = get_db_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT s.id, s.student_name, s.email, s.role, r.token_id
            FROM students AS s
            LEFT JOIN revoked_tokens AS r
              ON r.token_id = %s AND r.expires_at > UTC_TIMESTAMP()
            WHERE s.id = %s
            """,
            (claims["jti"], int(subject)),
        )
        user = cursor.fetchone()
        if user is None or user[4] is not None or user[3] != role:
            return None
        return {
            "id": user[0],
            "student_name": user[1],
            "email": user[2],
            "role": user[3],
        }
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def require_auth(role: str | None = None):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            try:
                user = get_authenticated_user()
            except (mysql.connector.Error, RuntimeError, ValueError):
                current_app.logger.exception("Authentication could not be verified.")
                return jsonify(error="Authentication service is unavailable."), 503
            if user is None:
                return jsonify(error="Authentication is required."), 401
            if role and user["role"] != role:
                return jsonify(error="You do not have permission to access this resource."), 403
            g.current_user = user
            return view(*args, **kwargs)

        return wrapped

    return decorate
