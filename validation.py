import re
from typing import Any

EMAIL_PATTERN = re.compile(
    r"^[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?"
    r"(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$",
    re.IGNORECASE,
)
PHONE_PATTERN = re.compile(r"^\+?[0-9][0-9\s().-]*$")


def validate_registration(payload: dict[str, Any]):
    name = payload.get("studentName")
    email = payload.get("email")
    phone = payload.get("phone")
    password = payload.get("password")
    education_level = payload.get("educationLevel")
    field_of_study = payload.get("fieldOfStudy")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 150:
        return None, ("studentName", "Enter your full name (up to 150 characters).")
    normalized_email = email.strip().lower() if isinstance(email, str) else ""
    if len(normalized_email) > 254 or not EMAIL_PATTERN.fullmatch(normalized_email):
        return None, ("email", "Enter a valid email address.")
    normalized_phone = phone.strip() if isinstance(phone, str) else ""
    phone_digits = re.sub(r"\D", "", normalized_phone)
    if (
        len(normalized_phone) > 24
        or not PHONE_PATTERN.fullmatch(normalized_phone)
        or not 7 <= len(phone_digits) <= 15
    ):
        return None, ("phone", "Enter a valid phone number with 7 to 15 digits.")
    if not isinstance(password, str) or not 8 <= len(password) <= 128:
        return None, ("password", "Password must be between 8 and 128 characters.")
    if (
        not isinstance(education_level, str)
        or not education_level.strip()
        or len(education_level.strip()) > 100
    ):
        return None, ("educationLevel", "Select an education level.")
    if (
        not isinstance(field_of_study, str)
        or not field_of_study.strip()
        or len(field_of_study.strip()) > 150
    ):
        return None, ("fieldOfStudy", "Enter your field of study.")
    return {
        "student_name": name.strip(),
        "email": normalized_email,
        "phone": normalized_phone,
        "password": password,
        "education_level": education_level.strip(),
        "field_of_study": field_of_study.strip(),
    }, None


def validate_course_payload(payload: dict[str, Any]):
    title = payload.get("title")
    description = payload.get("description")
    field_of_study = payload.get("fieldOfStudy")
    skills_value = payload.get("skills")
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 180:
        return None, ("title", "Enter a course title (up to 180 characters).")
    if (
        not isinstance(description, str)
        or not description.strip()
        or len(description.strip()) > 10000
    ):
        return None, ("description", "Enter a course description (up to 10,000 characters).")
    if (
        not isinstance(field_of_study, str)
        or not field_of_study.strip()
        or len(field_of_study.strip()) > 150
    ):
        return None, ("fieldOfStudy", "Enter a field of study (up to 150 characters).")
    if not isinstance(skills_value, str):
        return None, ("skills", "Enter the skills covered by this course.")
    skills = [skill.strip() for skill in skills_value.split(",")]
    if (
        not skills
        or any(not skill or len(skill) > 120 for skill in skills)
        or len(skills) > 20
        or len({skill.casefold() for skill in skills}) != len(skills)
    ):
        return None, ("skills", "Enter up to 20 unique skills, separated by commas.")
    return {
        "title": title.strip(),
        "description": description.strip(),
        "field_of_study": field_of_study.strip(),
        "skills": skills,
    }, None


def replace_course_skills(cursor, course_id: int, skills: list[str]):
    cursor.execute("DELETE FROM course_skills WHERE course_id = %s", (course_id,))
    for skill in skills:
        cursor.execute(
            "INSERT INTO course_skills (course_id, skill) VALUES (%s, %s)",
            (course_id, skill),
        )
