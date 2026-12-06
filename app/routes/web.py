"""Frontend web blueprint for serving the single-page assessment interface."""

from flask import Blueprint, render_template

web_bp = Blueprint("web", __name__)


@web_bp.route("/", methods=["GET"])
def index():
    """Render the single-page Internship Scam Detector application."""
    return render_template("index.html")
