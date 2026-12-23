import mysql.connector
from flask import Blueprint, current_app, g, jsonify, request
from mysql.connector import IntegrityError, errorcode

from backend.config import get_db_connection
from backend.utils.authentication import require_auth
from backend.utils.validation import replace_course_skills, validate_course_payload

courses_bp = Blueprint("courses", __name__)


@courses_bp.get("/api/courses")
@require_auth()
def list_courses():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT id, title, description, field_of_study FROM courses ORDER BY title")
        rows = cursor.fetchall()
        cursor.execute("SELECT course_id, skill FROM course_skills ORDER BY course_id, skill")
        skills = {}
        for course_id, skill in cursor.fetchall():
            skills.setdefault(course_id, []).append(skill)
        return jsonify(
            courses=[
                {
                    "id": row[0],
                    "title": row[1],
                    "description": row[2],
                    "field_of_study": row[3],
                    "skills": skills.get(row[0], []),
                }
                for row in rows
            ],
            can_manage=g.current_user["role"] == "admin",
            user={"name": g.current_user["student_name"], "role": g.current_user["role"]},
        )
    except mysql.connector.Error:
        current_app.logger.exception("Course catalog query failed.")
        return jsonify(error="Courses are unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@courses_bp.get("/api/courses/<int:course_id>")
@require_auth()
def get_course(course_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "SELECT id, title, description, field_of_study FROM courses WHERE id = %s",
            (course_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return jsonify(error="Course not found."), 404
        cursor.execute("SELECT skill FROM course_skills WHERE course_id = %s ORDER BY skill", (course_id,))
        return jsonify(
            course={
                "id": row[0],
                "title": row[1],
                "description": row[2],
                "field_of_study": row[3],
                "skills": [item[0] for item in cursor.fetchall()],
            }
        )
    except mysql.connector.Error:
        current_app.logger.exception("Course details query failed.")
        return jsonify(error="Course details are unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@courses_bp.get("/api/courses/<int:course_id>/lessons")
@require_auth()
def list_course_lessons(course_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT id FROM courses WHERE id = %s", (course_id,))
        if cursor.fetchone() is None:
            return jsonify(error="Course not found."), 404
        student_id = g.current_user["id"]
        cursor.execute(
            "SELECT progress_percent FROM enrollments WHERE student_id = %s AND course_id = %s",
            (student_id, course_id),
        )
        enrollment = cursor.fetchone()
        cursor.execute(
            """
            SELECT l.id, l.title, l.lesson_order, c.lesson_id
            FROM lessons AS l
            LEFT JOIN student_lesson_completions AS c
              ON c.lesson_id = l.id AND c.student_id = %s
            WHERE l.course_id = %s ORDER BY l.lesson_order
            """,
            (student_id, course_id),
        )
        lessons = [
            {"id": row[0], "title": row[1], "order": row[2], "completed": row[3] is not None}
            for row in cursor.fetchall()
        ]
        return jsonify(
            lessons=lessons,
            is_enrolled=enrollment is not None,
            progress_percent=float(enrollment[0]) if enrollment else 0,
            can_manage=g.current_user["role"] == "admin",
        )
    except mysql.connector.Error:
        current_app.logger.exception("Course lesson query failed.")
        return jsonify(error="Course lessons are unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@courses_bp.post("/api/admin/courses/<int:course_id>/lessons")
@require_auth("admin")
def create_course_lesson(course_id):
    payload = request.get_json(silent=True)
    title = payload.get("title") if isinstance(payload, dict) else None
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 180:
        return jsonify(error="Enter a lesson title (up to 180 characters).", field="title"), 400
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT id FROM courses WHERE id = %s FOR UPDATE", (course_id,))
        if cursor.fetchone() is None:
            return jsonify(error="Course not found."), 404
        cursor.execute(
            "SELECT COALESCE(MAX(lesson_order), 0) + 1 FROM lessons WHERE course_id = %s",
            (course_id,),
        )
        order = cursor.fetchone()[0]
        cursor.execute(
            "INSERT INTO lessons (course_id, title, lesson_order) VALUES (%s, %s, %s)",
            (course_id, title.strip(), order),
        )
        connection.commit()
        return jsonify(message="Lesson added.", lessonId=cursor.lastrowid), 201
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        current_app.logger.exception("Lesson creation failed.")
        return jsonify(error="Lesson could not be added. Please try again."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@courses_bp.post("/api/courses")
@courses_bp.post("/api/admin/courses")
@require_auth("admin")
def create_course():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Submit course details as JSON."), 400
    course, error = validate_course_payload(payload)
    if error:
        return jsonify(error=error[1], field=error[0]), 400
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO courses (title, description, field_of_study) VALUES (%s, %s, %s)",
            (course["title"], course["description"], course["field_of_study"]),
        )
        course_id = cursor.lastrowid
        replace_course_skills(cursor, course_id, course["skills"])
        connection.commit()
        return jsonify(message="Course created.", courseId=course_id), 201
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        current_app.logger.exception("Course creation failed.")
        return jsonify(error="Course could not be created. Please try again."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@courses_bp.put("/api/courses/<int:course_id>")
@courses_bp.put("/api/admin/courses/<int:course_id>")
@require_auth("admin")
def update_course(course_id):
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Submit course details as JSON."), 400
    course, error = validate_course_payload(payload)
    if error:
        return jsonify(error=error[1], field=error[0]), 400
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT id FROM courses WHERE id = %s", (course_id,))
        if cursor.fetchone() is None:
            return jsonify(error="Course not found."), 404
        cursor.execute(
            """
            UPDATE courses SET title = %s, description = %s, field_of_study = %s
            WHERE id = %s
            """,
            (course["title"], course["description"], course["field_of_study"], course_id),
        )
        replace_course_skills(cursor, course_id, course["skills"])
        connection.commit()
        return jsonify(message="Course updated.")
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        current_app.logger.exception("Course update failed.")
        return jsonify(error="Course could not be updated. Please try again."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@courses_bp.delete("/api/courses/<int:course_id>")
@courses_bp.delete("/api/admin/courses/<int:course_id>")
@require_auth("admin")
def delete_course(course_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("DELETE FROM courses WHERE id = %s", (course_id,))
        if cursor.rowcount == 0:
            return jsonify(error="Course not found."), 404
        connection.commit()
        return jsonify(message="Course deleted.")
    except IntegrityError as error:
        if connection:
            connection.rollback()
        if error.errno == errorcode.ER_ROW_IS_REFERENCED_2:
            return jsonify(error="Courses with student enrollments cannot be deleted."), 409
        current_app.logger.exception("Course deletion constraint failed.")
        return jsonify(error="Course could not be deleted. Please try again."), 500
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        current_app.logger.exception("Course deletion failed.")
        return jsonify(error="Course could not be deleted. Please try again."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
