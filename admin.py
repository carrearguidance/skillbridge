import mysql.connector
from flask import Blueprint, current_app, jsonify, request

from backend.config import get_db_connection
from backend.utils.authentication import require_auth

admin_bp = Blueprint("admin", __name__)


@admin_bp.get("/api/admin/dashboard")
@admin_bp.get("/api/admin/summary")
@require_auth("admin")
def admin_dashboard():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM students WHERE role = 'student'),
                (SELECT COUNT(*) FROM courses),
                (SELECT COUNT(*) FROM enrollments)
            """
        )
        totals = cursor.fetchone()
        return jsonify(
            total_students=totals[0],
            total_courses=totals[1],
            total_enrollments=totals[2],
        )
    except mysql.connector.Error:
        current_app.logger.exception("Admin dashboard query failed.")
        return jsonify(error="Admin dashboard is unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@admin_bp.get("/api/admin/students")
@require_auth("admin")
def list_students():
    search = request.args.get("q", "").strip()
    page_value = request.args.get("page", "1")
    if len(search) > 120 or not page_value.isdigit() or int(page_value) < 1:
        return jsonify(error="Use a valid search term and page number."), 400
    page_size = 50
    offset = (int(page_value) - 1) * page_size
    pattern = f"%{search}%"
    parameters = (search, pattern, pattern)
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT COUNT(*) FROM students
            WHERE role = 'student'
              AND (%s = '' OR student_name LIKE %s OR email LIKE %s)
            """,
            parameters,
        )
        total = cursor.fetchone()[0]
        cursor.execute(
            """
            SELECT id, student_name, email, phone, education_level, field_of_study, created_at
            FROM students
            WHERE role = 'student'
              AND (%s = '' OR student_name LIKE %s OR email LIKE %s)
            ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s
            """,
            (*parameters, page_size, offset),
        )
        students = [
            {
                "id": row[0],
                "name": row[1],
                "email": row[2],
                "phone": row[3],
                "education_level": row[4],
                "field_of_study": row[5],
                "created_at": row[6].isoformat() if row[6] else None,
            }
            for row in cursor.fetchall()
        ]
        return jsonify(students=students, total=total, page=int(page_value), page_size=page_size)
    except mysql.connector.Error:
        current_app.logger.exception("Admin student directory query failed.")
        return jsonify(error="Student records are unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@admin_bp.get("/api/admin/learning-progress")
@require_auth("admin")
def admin_learning_progress():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT s.id, s.student_name, s.email, c.title, e.status,
                   e.progress_percent, e.enrolled_at, assessment_average.average_score
            FROM students AS s
            JOIN enrollments AS e ON e.student_id = s.id
            JOIN courses AS c ON c.id = e.course_id
            LEFT JOIN (
                SELECT student_id, SUM(score) / NULLIF(SUM(max_score), 0) * 100 AS average_score
                FROM assessment_scores GROUP BY student_id
            ) AS assessment_average ON assessment_average.student_id = s.id
            WHERE s.role = 'student'
            ORDER BY s.student_name, e.enrolled_at DESC LIMIT 500
            """
        )
        records = [
            {
                "student_id": row[0],
                "student_name": row[1],
                "email": row[2],
                "course_title": row[3],
                "status": row[4],
                "progress_percent": float(row[5]) if row[5] is not None else None,
                "enrolled_at": row[6].isoformat() if row[6] else None,
                "assessment_average": round(float(row[7]), 1) if row[7] is not None else None,
            }
            for row in cursor.fetchall()
        ]
        return jsonify(records=records)
    except mysql.connector.Error:
        current_app.logger.exception("Admin learning progress query failed.")
        return jsonify(error="Learning progress is unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
