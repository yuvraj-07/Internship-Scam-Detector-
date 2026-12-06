"""Service orchestration package for the Internship Scam Detector."""

from app.services.verification_service import (
    UnifiedAssessmentResult,
    VerificationService,
    run_verification_assessment,
)

__all__ = [
    "UnifiedAssessmentResult",
    "VerificationService",
    "run_verification_assessment",
]
