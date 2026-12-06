"""Tests for API health check and application foundation."""

from app import create_app


def test_health_check_status_code(client):
    """Test that GET /api/health returns HTTP 200."""
    response = client.get("/api/health")
    assert response.status_code == 200


def test_health_check_json_structure(client):
    """Test that GET /api/health returns the expected JSON structure."""
    response = client.get("/api/health")
    assert response.is_json
    data = response.get_json()
    assert data == {"status": "ok"}


def test_unknown_route_returns_json_404(client):
    """Test that requesting an unknown route returns JSON HTTP 404."""
    response = client.get("/api/nonexistent-route")
    assert response.status_code == 404
    assert response.is_json
    data = response.get_json()
    assert data == {
        "error": {
            "code": "not_found",
            "message": "The requested resource was not found.",
        }
    }


def test_unsupported_method_returns_json_405(client):
    """Test that calling GET endpoint with POST returns JSON HTTP 405."""
    response = client.post("/api/health")
    assert response.status_code == 405
    assert response.is_json
    data = response.get_json()
    assert data == {
        "error": {
            "code": "method_not_allowed",
            "message": "The requested method is not allowed for this resource.",
        }
    }


def test_application_configured_request_limit(app):
    """Test that the application has the configured 1 MB request limit."""
    assert app.config["MAX_CONTENT_LENGTH"] == 1_048_576


def test_application_factory_test_config_overrides():
    """Test that create_app supports configuration overrides."""
    custom_app = create_app({
        "TESTING": True,
        "MAX_CONTENT_LENGTH": 2_097_152,
        "CUSTOM_SETTING": "stage_1_override",
    })
    assert custom_app.config["TESTING"] is True
    assert custom_app.config["MAX_CONTENT_LENGTH"] == 2_097_152
    assert custom_app.config["CUSTOM_SETTING"] == "stage_1_override"


def test_payload_too_large_returns_json_413():
    """Test that exceeding MAX_CONTENT_LENGTH returns JSON HTTP 413."""
    small_app = create_app({"TESTING": True, "MAX_CONTENT_LENGTH": 10})

    @small_app.route("/test-limit", methods=["POST"])
    def test_limit():
        from flask import request
        _ = request.get_data()
        return {"ok": True}

    test_client = small_app.test_client()
    response = test_client.post("/test-limit", data="0123456789ABCDEF")
    assert response.status_code == 413
    assert response.is_json
    assert response.get_json() == {
        "error": {
            "code": "request_entity_too_large",
            "message": "The request payload exceeds the maximum allowed limit.",
        }
    }


def test_internal_server_error_returns_json_500():
    """Test that unhandled exceptions return sanitized JSON HTTP 500."""
    err_app = create_app({"TESTING": False, "PROPAGATE_EXCEPTIONS": False})

    @err_app.route("/test-error")
    def test_error():
        raise RuntimeError("Simulated internal detail")

    test_client = err_app.test_client()
    response = test_client.get("/test-error")
    assert response.status_code == 500
    assert response.is_json
    data = response.get_json()
    assert data == {
        "error": {
            "code": "internal_server_error",
            "message": "An internal server error occurred.",
        }
    }
    assert "Simulated" not in str(data)
