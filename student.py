import mysql.connector
from flask import Blueprint, current_app, g, jsonify

from backend.config import get_db_connection
from backend.services.recommendation_service import build_course_recommendations
from backend.utils.authentication import require_auth

student_bp = Blueprint("student", __name__)


@student_bp.get("/api/profile")
@require_auth()
def student_profile():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT student_name, email, phone, education_level, field_of_study, role
            FROM students WHERE id = %s
            """,
            (g.current_user["id"],),
        )
        row = cursor.fetchone()
        if row is None:
            return jsonify(error="Student account was not found."), 404
        return jsonify(
            student={
                "name": row[0],
                "email": row[1],
                "phone": row[2],
                "education_level": row[3],
                "field_of_study": row[4],
                "role": row[5],
            }
        )
    except mysql.connector.Error:
        current_app.logger.exception("Student profile query failed.")
        return jsonify(error="Profile data is unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@student_bp.get("/api/dashboard")
@require_auth()
def student_dashboard():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        student_id = g.current_user["id"]
        cursor.execute(
            """
            SELECT student_name, email, phone, education_level, field_of_study
            FROM students WHERE id = %s
            """,
            (student_id,),
        )
        student = cursor.fetchone()
        if student is None:
            return jsonify(error="Student account was not found."), 404
        cursor.execute(
            """
            SELECT c.id, c.title, c.description, e.progress_percent
            FROM enrollments AS e JOIN courses AS c ON c.id = e.course_id
            WHERE e.student_id = %s AND e.status = 'in_progress'
            ORDER BY e.enrolled_at DESC, c.title
            """,
            (student_id,),
        )
        enrolled_rows = cursor.fetchall()
        cursor.execute(
            """
            SELECT c.id, c.title, c.description, e.completed_at
            FROM enrollments AS e JOIN courses AS c ON c.id = e.course_id
            WHERE e.student_id = %s AND e.status = 'completed'
            ORDER BY e.completed_at DESC, c.title
            """,
            (student_id,),
        )
        completed_rows = cursor.fetchall()
        cursor.execute(
            """
            SELECT assessment_name, score, max_score, assessed_at
            FROM assessment_scores WHERE student_id = %s
            ORDER BY assessed_at DESC, assessment_name
            """,
            (student_id,),
        )
        assessment_rows = cursor.fetchall()
        skill_profile, recommendations = build_course_recommendations(
            cursor, student_id, student[4]
        )
        enrolled = [
            {
                "id": row[0],
                "title": row[1],
                "description": row[2],
                "progress_percent": round(float(row[3]), 1),
            }
            for row in enrolled_rows
        ]
        completed = [
            {
                "id": row[0],
                "title": row[1],
                "description": row[2],
                "completed_at": row[3].isoformat() if row[3] else None,
            }
            for row in completed_rows
        ]
        assessments = [
            {
                "assessment_name": row[0],
                "score": float(row[1]),
                "max_score": float(row[2]),
                "assessed_at": row[3].isoformat() if row[3] else None,
            }
            for row in assessment_rows
        ]
        all_progress = [item["progress_percent"] for item in enrolled] + [100.0] * len(completed)
        overall = round(sum(all_progress) / len(all_progress), 1) if all_progress else 0
        total_score = sum(item["score"] for item in assessments)
        total_possible = sum(item["max_score"] for item in assessments)
        average = round(total_score / total_possible * 100, 1) if total_possible else None
        return jsonify(
            student={
                "name": student[0],
                "email": student[1],
                "phone": student[2],
                "education_level": student[3],
                "field_of_study": student[4],
                "role": g.current_user["role"],
            },
            summary={
                "enrolled_course_count": len(enrolled),
                "completed_course_count": len(completed),
                "overall_progress": overall,
                "assessment_average": average,
            },
            enrolled_courses=enrolled,
            completed_courses=completed,
            assessment_scores=assessments,
            skill_profile=skill_profile,
            skills_to_improve=[
                item["skill"] for item in skill_profile
                if item["status"] in {"weak", "developing"}
            ],
            recommended_courses=recommendations,
        )
    except mysql.connector.Error:
        current_app.logger.exception("Student dashboard query failed.")
        return jsonify(error="Dashboard data is unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
