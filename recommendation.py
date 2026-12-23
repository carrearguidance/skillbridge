import mysql.connector
from flask import Blueprint, current_app, g, jsonify

from backend.config import get_db_connection
from backend.services.recommendation_service import build_course_recommendations
from backend.utils.authentication import require_auth

recommendation_bp = Blueprint("recommendation", __name__)


@recommendation_bp.get("/api/recommendations")
@require_auth("student")
def student_recommendations():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT field_of_study FROM students WHERE id = %s", (g.current_user["id"],))
        student = cursor.fetchone()
        if student is None:
            return jsonify(error="Student account was not found."), 404
        skill_profile, courses = build_course_recommendations(
            cursor, g.current_user["id"], student[0]
        )
        return jsonify(
            skill_profile=skill_profile,
            skills_to_improve=[
                item["skill"] for item in skill_profile
                if item["status"] in {"weak", "developing"}
            ],
            recommended_courses=courses,
        )
    except mysql.connector.Error:
        current_app.logger.exception("Course recommendations could not be calculated.")
        return jsonify(error="Recommendations are unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
