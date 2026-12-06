"""API blueprint and route definitions for the Internship Scam Detector."""

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import traceback
from typing import Any

from flask import Blueprint, abort, current_app, jsonify, request
from werkzeug.exceptions import HTTPException

from app.services.verification_service import VerificationService
from app.validators.assessment_validator import validate_assessment_input

logger = logging.getLogger(__name__)

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _json_error(
    code: str,
    message: str,
    status_code: int,
    field_errors: dict[str, str] | None = None,
) -> tuple[Any, int]:
    """Build a consistent sanitized JSON error payload matching app error handlers."""
    error_body: dict[str, Any] = {
        "code": code,
        "message": message,
    }
    if field_errors is not None:
        error_body["field_errors"] = field_errors
    return jsonify({"error": error_body}), status_code


def _log_unexpected_failure(exc: Exception) -> None:
    """Log safe operational diagnostics without recording submitted user inputs."""
    tb_frames = traceback.extract_tb(exc.__traceback__)
    last_frame = tb_frames[-1] if tb_frames else None
    location = (
        f"{Path(last_frame.filename).name}:{last_frame.lineno} in {last_frame.name}"
        if last_frame is not None
        else "unknown"
    )
    logger.error(
        "Unexpected error endpoint=/api/assess timestamp=%s error_category=%s location=%s",
        datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        type(exc).__name__,
        location,
    )


@api_bp.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint returning system status."""
    return jsonify({"status": "ok"}), 200


@api_bp.route("/assess", methods=["POST"])
def assess_internship_offer():
    """Evaluate a submitted internship offer JSON payload without persisting request data."""
    # Enforce configured maximum request payload ceiling before parsing
    max_content_length = current_app.config.get("MAX_CONTENT_LENGTH")
    if (
        max_content_length is not None
        and request.content_length is not None
        and request.content_length > max_content_length
    ):
        abort(413)

    # Reject non-JSON requests before reading or evaluating assessment content
    if request.mimetype != "application/json":
        return _json_error(
            code="unsupported_media_type",
            message="Content-Type must be application/json.",
            status_code=415,
        )

    # Read raw request body (Werkzeug raises RequestEntityTooLarge if over limit)
    raw_bytes = request.get_data(cache=False)
    if not raw_bytes or not raw_bytes.strip():
        return _json_error(
            code="invalid_json",
            message="Request body is required and must be valid JSON.",
            status_code=400,
        )

    try:
        payload = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _json_error(
            code="invalid_json",
            message="Malformed JSON request body.",
            status_code=400,
        )

    validation = validate_assessment_input(payload)
    if not validation.is_valid or validation.cleaned_data is None:
        logger.info(
            "Validation rejected endpoint=/api/assess timestamp=%s status=400 invalid_fields=%s",
            datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            ",".join(sorted(validation.field_errors.keys())),
        )
        return _json_error(
            code="validation_error",
            message="The submitted assessment data contains invalid or missing fields.",
            status_code=400,
            field_errors=validation.field_errors,
        )

    try:
        result = VerificationService().assess(validation.cleaned_data)
        return jsonify(result.to_dict()), 200
    except HTTPException:
        raise
    except Exception as exc:
        _log_unexpected_failure(exc)
        return _json_error(
            code="internal_server_error",
            message="An internal server error occurred.",
            status_code=500,
        )
