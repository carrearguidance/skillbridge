import mysql.connector
from flask import Blueprint, current_app, g, jsonify, request

from backend.config import get_db_connection
from backend.services.recommendation_service import recalculate_course_progress
from backend.utils.authentication import require_auth

progress_bp = Blueprint("progress", __name__)


@progress_bp.get("/api/progress")
@require_auth()
def get_progress():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        student_id = g.current_user["id"]
        query = """
            SELECT e.student_id, e.course_id, c.title, e.status, e.progress_percent,
                   l.id, l.title, slc.lesson_id
            FROM enrollments AS e
            JOIN courses AS c ON c.id = e.course_id
            LEFT JOIN lessons AS l ON l.course_id = e.course_id
            LEFT JOIN student_lesson_completions AS slc
              ON slc.lesson_id = l.id AND slc.student_id = e.student_id
        """
        params = ()
        if g.current_user["role"] != "admin":
            query += " WHERE e.student_id = %s"
            params = (student_id,)
        query += " ORDER BY e.student_id, e.course_id, l.lesson_order"
        cursor.execute(query, params)
        records = [
            {
                "student_id": row[0],
                "course_id": row[1],
                "course_title": row[2],
                "status": row[3],
                "progress_percent": float(row[4]),
                "lesson_id": row[5],
                "lesson_title": row[6],
                "completed": row[7] is not None,
            }
            for row in cursor.fetchall()
        ]
        return jsonify(progress=records)
    except mysql.connector.Error:
        current_app.logger.exception("Progress query failed.")
        return jsonify(error="Progress data is unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@progress_bp.put("/api/progress/<int:lesson_id>")
@require_auth("student")
def update_progress(lesson_id):
    payload = request.get_json(silent=True)
    completed = payload.get("completed") if isinstance(payload, dict) else None
    if not isinstance(completed, bool):
        return jsonify(error="Provide a boolean completed value."), 400
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        student_id = g.current_user["id"]
        cursor.execute("SELECT course_id FROM lessons WHERE id = %s", (lesson_id,))
        lesson = cursor.fetchone()
        if lesson is None:
            return jsonify(error="Lesson not found."), 404
        course_id = lesson[0]
        cursor.execute(
            "SELECT id FROM enrollments WHERE student_id = %s AND course_id = %s FOR UPDATE",
            (student_id, course_id),
        )
        if cursor.fetchone() is None:
            return jsonify(error="Enroll in this course before recording lesson progress."), 403
        if completed:
            cursor.execute(
                """
                INSERT IGNORE INTO student_lesson_completions (student_id, lesson_id)
                VALUES (%s, %s)
                """,
                (student_id, lesson_id),
            )
        else:
            cursor.execute(
                "DELETE FROM student_lesson_completions WHERE student_id = %s AND lesson_id = %s",
                (student_id, lesson_id),
            )
        progress_by_student = recalculate_course_progress(cursor, course_id)
        connection.commit()
        percent = progress_by_student[student_id]
        return jsonify(
            message="Progress updated.",
            progress_percent=percent,
            course_completed=percent == 100,
        )
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        current_app.logger.exception("Progress update failed.")
        return jsonify(error="Progress could not be updated. Please try again."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
