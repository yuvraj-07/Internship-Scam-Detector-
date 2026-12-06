"""Request payload validators for the Internship Scam Detector."""

from app.validators.assessment_validator import (
    ValidationResult,
    validate_assessment_input,
)

__all__ = ["ValidationResult", "validate_assessment_input"]
