from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CourseCandidate:
    id: int
    title: str
    description: str
    field_of_study: str
    skills: tuple[str, ...]


def format_skill_results(rows: list[tuple[Any, Any, Any]]) -> list[dict[str, Any]]:
    results = []
    for skill, total, correct in rows:
        percentage = round(int(correct) / int(total) * 100, 1)
        status = "strong" if percentage >= 70 else "weak" if percentage < 50 else "developing"
        results.append(
            {
                "skill": skill,
                "correct": int(correct),
                "total": int(total),
                "percentage": percentage,
                "status": status,
            }
        )
    return results


def load_skill_profile(cursor, student_id: int):
    cursor.execute(
        """
        SELECT q.skill, COUNT(*), SUM(a.is_correct)
        FROM assessment_submissions AS s
        JOIN assessment_answers AS a ON a.submission_id = s.id
        JOIN assessment_questions AS q ON q.id = a.question_id
        WHERE s.student_id = %s
          AND s.id = (
              SELECT MAX(latest.id)
              FROM assessment_submissions AS latest
              WHERE latest.student_id = s.student_id
                AND latest.assessment_id = s.assessment_id
          )
        GROUP BY q.skill
        ORDER BY q.skill
        """,
        (student_id,),
    )
    return format_skill_results(cursor.fetchall())


def build_course_recommendations(cursor, student_id: int, student_field: str):
    skill_profile = load_skill_profile(cursor, student_id)
    skill_scores = {item["skill"]: item["percentage"] for item in skill_profile}
    cursor.execute(
        "SELECT id, title, description, field_of_study FROM courses ORDER BY title"
    )
    course_rows = cursor.fetchall()
    cursor.execute("SELECT course_id FROM enrollments WHERE student_id = %s", (student_id,))
    enrolled_ids = {row[0] for row in cursor.fetchall()}
    cursor.execute("SELECT course_id, skill FROM course_skills ORDER BY course_id, skill")
    skills_by_course: dict[int, list[str]] = {}
    for course_id, skill in cursor.fetchall():
        skills_by_course.setdefault(course_id, []).append(skill)

    recommendations = []
    normalized_field = student_field.casefold()
    for row in course_rows:
        course_id, title, description, field = row
        if course_id in enrolled_ids:
            continue
        skills = skills_by_course.get(course_id, [])
        matching = [skill for skill in skills if skill in skill_scores and skill_scores[skill] >= 70]
        improve = [
            skill for skill in skills
            if skill not in skill_scores or skill_scores[skill] < 70
        ]
        field_match = field.casefold() == normalized_field
        if not skills and not field_match:
            continue
        score = round(
            min(100, (len(matching) / len(skills) * 75 if skills else 0) + (25 if field_match else 0))
        )
        recommendations.append(
            {
                "id": course_id,
                "title": title,
                "description": description,
                "field_of_study": field,
                "skills": skills,
                "match_score": score,
                "matching_skills": matching,
                "skills_to_improve": improve,
            }
        )
    recommendations.sort(key=lambda item: (-item["match_score"], item["title"].casefold()))
    return skill_profile, recommendations


def recalculate_course_progress(cursor, course_id: int):
    cursor.execute(
        "SELECT id, student_id FROM enrollments WHERE course_id = %s FOR UPDATE",
        (course_id,),
    )
    progress_by_student = {}
    for enrollment_id, student_id in cursor.fetchall():
        cursor.execute(
            """
            SELECT COUNT(l.id), COUNT(c.lesson_id)
            FROM lessons AS l
            LEFT JOIN student_lesson_completions AS c
              ON c.lesson_id = l.id AND c.student_id = %s
            WHERE l.course_id = %s
            """,
            (student_id, course_id),
        )
        total_lessons, completed_lessons = cursor.fetchone()
        progress = round(completed_lessons / total_lessons * 100, 2) if total_lessons else 0
        status = "completed" if total_lessons and completed_lessons == total_lessons else "in_progress"
        cursor.execute(
            """
            UPDATE enrollments
            SET progress_percent = %s,
                status = %s,
                completed_at = CASE
                    WHEN %s = 'completed' THEN COALESCE(completed_at, UTC_TIMESTAMP())
                    ELSE NULL
                END
            WHERE id = %s
            """,
            (progress, status, status, enrollment_id),
        )
        progress_by_student[student_id] = progress
    return progress_by_student
