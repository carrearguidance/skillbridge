import mysql.connector
from flask import Blueprint, current_app, g, jsonify, request

from backend.config import get_db_connection
from backend.services.recommendation_service import format_skill_results
from backend.utils.authentication import require_auth

assessment_bp = Blueprint("assessment", __name__)


@assessment_bp.get("/api/assessments")
@require_auth("student")
def list_assessments():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT a.id, a.title, a.description, a.field_of_study, COUNT(q.id)
            FROM assessments AS a
            LEFT JOIN assessment_questions AS q ON q.assessment_id = a.id
            WHERE a.is_active = TRUE
            GROUP BY a.id, a.title, a.description, a.field_of_study
            ORDER BY a.title
            """
        )
        return jsonify(
            assessments=[
                {
                    "id": row[0],
                    "title": row[1],
                    "description": row[2],
                    "field_of_study": row[3],
                    "question_count": row[4],
                }
                for row in cursor.fetchall()
            ]
        )
    except mysql.connector.Error:
        current_app.logger.exception("Assessment catalog query failed.")
        return jsonify(error="Assessments are unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


def _assessment_questions(assessment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT id, title, description, field_of_study
            FROM assessments WHERE id = %s AND is_active = TRUE
            """,
            (assessment_id,),
        )
        assessment = cursor.fetchone()
        if assessment is None:
            return jsonify(error="Assessment not found."), 404
        cursor.execute(
            """
            SELECT id, prompt, skill, option_a, option_b, option_c, option_d
            FROM assessment_questions WHERE assessment_id = %s ORDER BY question_order
            """,
            (assessment_id,),
        )
        questions = [
            {
                "id": row[0],
                "prompt": row[1],
                "skill": row[2],
                "options": [
                    {"key": "A", "text": row[3]},
                    {"key": "B", "text": row[4]},
                    {"key": "C", "text": row[5]},
                    {"key": "D", "text": row[6]},
                ],
            }
            for row in cursor.fetchall()
        ]
        return jsonify(
            assessment={
                "id": assessment[0],
                "title": assessment[1],
                "description": assessment[2],
                "field_of_study": assessment[3],
            },
            questions=questions,
        )
    except mysql.connector.Error:
        current_app.logger.exception("Assessment question query failed.")
        return jsonify(error="Assessment questions are unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@assessment_bp.get("/api/assessments/<int:assessment_id>/questions")
@assessment_bp.get("/api/assessments/<int:assessment_id>")
@require_auth("student")
def get_assessment_questions(assessment_id):
    return _assessment_questions(assessment_id)


def _submit_assessment(assessment_id, answers):
    if not isinstance(answers, list) or not answers:
        return jsonify(error="Submit an answer for every assessment question."), 400
    selected_answers = {}
    for answer in answers:
        if not isinstance(answer, dict):
            return jsonify(error="Assessment answers are invalid."), 400
        question_id = answer.get("questionId")
        selected = answer.get("selectedOption")
        if (
            isinstance(question_id, bool)
            or not isinstance(question_id, int)
            or question_id <= 0
            or not isinstance(selected, str)
            or selected.upper() not in {"A", "B", "C", "D"}
            or question_id in selected_answers
        ):
            return jsonify(error="Assessment answers are invalid."), 400
        selected_answers[question_id] = selected.upper()

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "SELECT title FROM assessments WHERE id = %s AND is_active = TRUE",
            (assessment_id,),
        )
        assessment = cursor.fetchone()
        if assessment is None:
            return jsonify(error="Assessment not found."), 404
        cursor.execute(
            """
            SELECT id, skill, correct_option FROM assessment_questions
            WHERE assessment_id = %s ORDER BY question_order
            """,
            (assessment_id,),
        )
        questions = cursor.fetchall()
        question_ids = {row[0] for row in questions}
        if not questions:
            return jsonify(error="This assessment does not have any questions."), 409
        if set(selected_answers) != question_ids:
            return jsonify(error="Submit an answer for every assessment question."), 400

        score = 0
        totals = {}
        scored_answers = []
        for question_id, skill, correct_option in questions:
            correct = selected_answers[question_id] == correct_option
            score += int(correct)
            totals.setdefault(skill, [0, 0])
            totals[skill][0] += 1
            totals[skill][1] += int(correct)
            scored_answers.append((question_id, selected_answers[question_id], correct))
        cursor.execute(
            """
            INSERT INTO assessment_submissions (student_id, assessment_id, score, max_score)
            VALUES (%s, %s, %s, %s)
            """,
            (g.current_user["id"], assessment_id, score, len(questions)),
        )
        submission_id = cursor.lastrowid
        for question_id, selected, correct in scored_answers:
            cursor.execute(
                """
                INSERT INTO assessment_answers
                    (submission_id, question_id, selected_option, is_correct)
                VALUES (%s, %s, %s, %s)
                """,
                (submission_id, question_id, selected, correct),
            )
        cursor.execute(
            """
            INSERT INTO assessment_scores (student_id, assessment_name, score, max_score)
            VALUES (%s, %s, %s, %s)
            """,
            (g.current_user["id"], assessment[0], score, len(questions)),
        )
        connection.commit()
        skill_results = format_skill_results(
            [(skill, counts[0], counts[1]) for skill, counts in sorted(totals.items())]
        )
        return jsonify(
            message="Assessment submitted.",
            score=score,
            max_score=len(questions),
            percentage=round(score / len(questions) * 100, 1),
            skill_results=skill_results,
        ), 201
    except mysql.connector.Error:
        if connection:
            connection.rollback()
        current_app.logger.exception("Assessment submission failed.")
        return jsonify(error="Assessment could not be submitted. Please try again."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@assessment_bp.post("/api/assessments/submit")
@require_auth("student")
def submit_assessment():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Submit assessment answers as JSON."), 400
    assessment_id = payload.get("assessmentId")
    if isinstance(assessment_id, bool) or not isinstance(assessment_id, int) or assessment_id <= 0:
        return jsonify(error="Select a valid assessment.", field="assessmentId"), 400
    return _submit_assessment(assessment_id, payload.get("answers"))


@assessment_bp.post("/api/assessments/<int:assessment_id>/submit")
@require_auth("student")
def submit_assessment_legacy(assessment_id):
    payload = request.get_json(silent=True)
    return _submit_assessment(
        assessment_id,
        payload.get("answers") if isinstance(payload, dict) else None,
    )


@assessment_bp.get("/api/assessments/<int:assessment_id>/results")
@require_auth("student")
def get_assessment_results(assessment_id):
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT id, score, max_score, submitted_at
            FROM assessment_submissions
            WHERE student_id = %s AND assessment_id = %s
            ORDER BY submitted_at DESC, id DESC LIMIT 1
            """,
            (g.current_user["id"], assessment_id),
        )
        submission = cursor.fetchone()
        if submission is None:
            return jsonify(error="No results are available for this assessment yet."), 404
        cursor.execute(
            """
            SELECT q.skill, COUNT(*), SUM(a.is_correct)
            FROM assessment_answers AS a
            JOIN assessment_questions AS q ON q.id = a.question_id
            WHERE a.submission_id = %s GROUP BY q.skill ORDER BY q.skill
            """,
            (submission[0],),
        )
        skills = format_skill_results(cursor.fetchall())
        return jsonify(
            score=submission[1],
            max_score=submission[2],
            percentage=round(submission[1] / submission[2] * 100, 1),
            submitted_at=submission[3].isoformat() if submission[3] else None,
            skill_results=skills,
        )
    except mysql.connector.Error:
        current_app.logger.exception("Assessment result query failed.")
        return jsonify(error="Assessment results are unavailable. Please try again later."), 503
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
