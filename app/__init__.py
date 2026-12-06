"""Flask application factory for the Internship Scam Detector."""

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException


def create_app(test_config=None):
    """Create and configure the Flask application instance."""
    app = Flask(__name__)

    # Load default settings from app.config
    app.config.from_object("app.config")

    # Apply configuration overrides if provided
    if test_config:
        app.config.update(test_config)

    # Register blueprints
    from app.routes.api import api_bp
    from app.routes.web import web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)

    # Register consistent JSON error handlers
    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({
            "error": {
                "code": "not_found",
                "message": "The requested resource was not found."
            }
        }), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(error):
        return jsonify({
            "error": {
                "code": "method_not_allowed",
                "message": "The requested method is not allowed for this resource."
            }
        }), 405

    @app.errorhandler(413)
    def handle_request_entity_too_large(error):
        return jsonify({
            "error": {
                "code": "request_entity_too_large",
                "message": "The request payload exceeds the maximum allowed limit."
            }
        }), 413

    @app.errorhandler(500)
    @app.errorhandler(Exception)
    def handle_internal_server_error(error):
        # Let other HTTPExceptions be handled by their specific handlers or default
        if isinstance(error, HTTPException) and error.code != 500:
            return error
        return jsonify({
            "error": {
                "code": "internal_server_error",
                "message": "An internal server error occurred."
            }
        }), 500

    return app
