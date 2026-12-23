import mysql.connector
from flask import Blueprint, current_app, g, jsonify, request
from mysql.connector import IntegrityError, errorcode

from backend.config import get_db_connection
from backend.utils.authentication import require_auth
from backend.utils.validation import EMAIL_PATTERN

enrollment_bp = Blueprint("enrollment", __name__)


@enrollment_bp.get("/api/enrollments")
@require_auth()
def list_enrollments():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        query = """
            SELECT e.id, e.student_id, s.student_name, e.course_id, c.title,
                   e.status, e.progress_percent, e.enrolled_at, e.completed_at
            FROM enrollments AS e
            JOIN students AS s ON s.id = e.student_id
            JOIN courses AS c ON c.id = e.course_id
        """
        parameters = ()
        if g.current_user["role"] != "admin":
            query += " WHERE e.student_id = %s"
            parameters = (g.current_user["id"],)
        query += " ORDER BY e.enrolled_at DESC, c.title"
        cursor.execute(query, parameters)
        enrollments = [
            {
                "id": row[0],
                "student_id": row[1],
                "student_name": row[2],
                "course_id": row[3],
                "course_title": row[4],
                "status": row[5],
                "progress_percent": float(row[6]),
                "enrolled_at": row[7].isoformat() if row[7] else None,
                "completed_at": row[8].isoformat() if row[8] else None,
            }
            for row in cursor.fetchall()
        ]
        return jsonify(enrollments=enrollments)
    except mysql.connector.Error:
        current_app.logger.exception("Enrollment query failed.")
        return jsonify(error="Enrollments are unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@enrollment_bp.post("/api/enrollments")
@enrollment_bp.post("/api/admin/enrollments")
@require_auth()
def create_enrollment():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Submit enrollment details as JSON."), 400
    course_id = payload.get("courseId")
    if isinstance(course_id, bool) or not isinstance(course_id, int) or course_id <= 0:
        return jsonify(error="Select a valid course.", field="courseId"), 400
    if g.current_user["role"] == "admin":
        email = payload.get("email")
        normalized_email = email.strip().lower() if isinstance(email, str) else ""
        if len(normalized_email) > 254 or not EMAIL_PATTERN.fullmatch(normalized_email):
            return jsonify(error="Enter a valid student email address.", field="email"), 400
    else:
        normalized_email = None

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        if normalized_email is None:
            student_id = g.current_user["id"]
        else:
            cursor.execute(
                "SELECT id FROM students WHERE email = %s AND role = 'student'",
                (normalized_email,),
            )
            student = cursor.fetchone()
            if student is None:
                return jsonify(error="Student account not found.", field="email"), 404
            student_id = student[0]
        cursor.execute("SELECT id FROM courses WHERE id = %s", (course_id,))
        if cursor.fetchone() is None:
            return jsonify(error="Course not found.", field="courseId"), 404
        cursor.execute(
            "INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s)",
            (student_id, course_id),
        )
        connection.commit()
        return jsonify(message="Student enrolled in course."), 201
    except IntegrityError as error:
        if connection:
            connection.rollback()
        if error.errno == errorcode.ER_DUP_ENTRY:
            return jsonify(error="Student is already enrolled in this course."), 409
        current_app.logger.exception("Enrollment constraint failed.")
        return jsonify(error="Student could not be enrolled. Please try again."), 500
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        current_app.logger.exception("Enrollment creation failed.")
        return jsonify(error="Student could not be enrolled. Please try again."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
