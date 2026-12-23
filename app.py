import logging
import os

from flask import Flask, jsonify, redirect, send_from_directory
import mysql.connector

from backend.config import BACKEND_ROOT, Config
from backend.routes import register_blueprints

PROJECT_ROOT = BACKEND_ROOT.parent
STATIC_FILES = {
    "career-recommendations.html",
    "career-recommendations.js",
    "courses.html",
    "courses.js",
    "dashboard.html",
    "dashboard.js",
    "assessments.html",
    "assessments.js",
    "admin-dashboard.html",
    "admin-dashboard.js",
    "index.html",
    "learning-roadmap.html",
    "learning-roadmap.js",
    "login.html",
    "login.js",
    "mock-interview.html",
    "mock-interview.js",
    "register.html",
    "resume-analyzer.html",
    "resume-analyzer.js",
    "script.js",
    "student-profile.html",
    "student-profile.js",
    "styles.css",
}
PROTECTED_PAGES = {
    "career-recommendations.html",
    "assessments.html",
    "courses.html",
    "dashboard.html",
    "learning-roadmap.html",
    "mock-interview.html",
    "resume-analyzer.html",
    "student-profile.html",
}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    register_blueprints(app)

    @app.get("/")
    def home():
        return send_from_directory(PROJECT_ROOT, "index.html")

    @app.get("/<path:filename>")
    def frontend_file(filename):
        if filename not in STATIC_FILES:
            return jsonify(error="Not found."), 404
        if filename in PROTECTED_PAGES or filename == "admin-dashboard.html":
            from backend.utils.authentication import get_authenticated_user

            try:
                user = get_authenticated_user()
            except (mysql.connector.Error, RuntimeError, ValueError):
                app.logger.exception("Authentication could not be verified for a protected page.")
                return jsonify(error="Authentication service is unavailable."), 503
            if user is None:
                return redirect("/login.html")
            if filename == "admin-dashboard.html" and user["role"] != "admin":
                return jsonify(error="Administrator access is required."), 403
        return send_from_directory(PROJECT_ROOT, filename)

    return app


app = create_app()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")))
