from datetime import datetime, timezone

import jwt
import mysql.connector
from flask import Blueprint, current_app, jsonify, redirect, request
from mysql.connector import IntegrityError, errorcode
from werkzeug.security import check_password_hash, generate_password_hash

from backend.config import get_db_connection
from backend.utils.authentication import (
    TOKEN_COOKIE,
    clear_auth_cookie,
    create_access_token,
    set_auth_cookie,
)
from backend.utils.validation import EMAIL_PATTERN, validate_registration

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/api/register")
def register_student():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Submit registration details as JSON."), 400
    registration, validation_error = validate_registration(payload)
    if validation_error:
        field, message = validation_error
        return jsonify(error=message, field=field), 400
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO students
                (student_name, email, phone, password_hash, education_level, field_of_study)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                registration["student_name"],
                registration["email"],
                registration["phone"],
                generate_password_hash(registration["password"]),
                registration["education_level"],
                registration["field_of_study"],
            ),
        )
        student_id = cursor.lastrowid
        connection.commit()
        response = jsonify(message="Registration completed.")
        set_auth_cookie(response, create_access_token(student_id, "student"))
        return response, 201
    except IntegrityError as error:
        if connection:
            connection.rollback()
        if error.errno == errorcode.ER_DUP_ENTRY:
            return jsonify(error="This email is already registered.", field="email"), 409
        current_app.logger.exception("Student registration constraint failed.")
        return jsonify(error="Registration could not be completed. Please try again."), 500
    except (mysql.connector.Error, RuntimeError, ValueError):
        if connection:
            connection.rollback()
        current_app.logger.exception("Student registration failed.")
        return jsonify(error="Registration service is unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@auth_bp.post("/api/login")
def login_student():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Submit login details as JSON."), 400
    email = payload.get("email")
    password = payload.get("password")
    normalized_email = email.strip().lower() if isinstance(email, str) else ""
    if (
        len(normalized_email) > 254
        or not EMAIL_PATTERN.fullmatch(normalized_email)
        or not isinstance(password, str)
        or not password
        or len(password) > 128
    ):
        return jsonify(error="Enter a valid email address and password."), 400
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, student_name, password_hash, role FROM students WHERE email = %s",
            (normalized_email,),
        )
        user = cursor.fetchone()
        if user is None or not check_password_hash(user[2], password):
            return jsonify(error="Email or password is incorrect."), 401
        response = jsonify(message="Login successful.", studentName=user[1], role=user[3])
        return set_auth_cookie(response, create_access_token(user[0], user[3]))
    except (mysql.connector.Error, RuntimeError, ValueError):
        current_app.logger.exception("Student login failed.")
        return jsonify(error="Login service is unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@auth_bp.post("/api/logout")
def logout_student():
    token = request.cookies.get(TOKEN_COOKIE)
    try:
        if token:
            secret = current_app.config.get("JWT_SECRET_KEY")
            if not secret:
                raise RuntimeError("JWT_SECRET_KEY must be configured.")
            claims = jwt.decode(
                token,
                secret,
                algorithms=["HS256"],
                options={"require": ["exp", "jti"]},
            )
            expires_at = datetime.fromtimestamp(claims["exp"], timezone.utc).replace(tzinfo=None)
            connection = get_db_connection()
            cursor = None
            try:
                cursor = connection.cursor()
                cursor.execute("DELETE FROM revoked_tokens WHERE expires_at <= UTC_TIMESTAMP()")
                cursor.execute(
                    "INSERT INTO revoked_tokens (token_id, expires_at) VALUES (%s, %s)",
                    (claims["jti"], expires_at),
                )
                connection.commit()
            finally:
                if cursor:
                    cursor.close()
                connection.close()
    except jwt.InvalidTokenError:
        pass
    except (mysql.connector.Error, RuntimeError, ValueError):
        current_app.logger.exception("JWT revocation failed during logout.")
        response = jsonify(error="Logout could not be confirmed. Please try again.")
        response.status_code = 503
        return clear_auth_cookie(response)
    if request.mimetype in {"application/x-www-form-urlencoded", "multipart/form-data"}:
        response = redirect("/")
    else:
        response = jsonify(message="Logged out.")
    return clear_auth_cookie(response)
