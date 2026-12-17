from flask import Flask
from flasgger import Swagger
from config import Config, BrandingConfig
from database import init_db, get_db
from extensions import cors, jwt, limiter
from ai.difficulty_predictor import load_difficulty_model
from utils.helpers import api_error

from routes.public_routes import public_bp
from routes.auth_routes import auth_bp
from routes.academic_routes import academic_bp
from routes.admin_user_routes import admin_user_bp
from routes.question_routes import question_bp
from routes.ai_routes import ai_bp
from routes.examination_routes import exam_bp
from routes.attempt_routes import attempt_bp
from routes.evaluation_routes import evaluation_bp
from routes.result_routes import result_bp
from routes.dashboard_routes import dashboard_bp
from routes.analytics_routes import analytics_bp
from routes.practice_routes import practice_bp
from routes.feedback_notification_routes import fb_notif_bp
from routes.report_routes import report_bp
from routes.admin_system_routes import admin_sys_bp


def create_app(config_class=Config, custom_db=None):
    app = Flask(__name__)
    app.config.from_object(config_class)
    if not app.config.get("TESTING"):
        config_class.validate()

    init_db(app, custom_db=custom_db)

    cors.init_app(
        app,
        supports_credentials=True,
        resources={r"/api/*": {"origins": [app.config["FRONTEND_URL"], "http://localhost:5173", "http://127.0.0.1:5173"]}},
    )
    jwt.init_app(app)
    limiter.init_app(app)

    Swagger(
        app,
        template={
            "info": {
                "title": BrandingConfig.FULL_PRODUCT_NAME,
                "description": BrandingConfig.ACADEMIC_TITLE,
                "version": "1.0.0",
            }
        },
    )

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        jti = jwt_payload.get("jti")
        if not jti:
            return False
        db = get_db()
        return db.revoked_tokens.find_one({"tokenId": jti}) is not None

    @jwt.unauthorized_loader
    def missing_token_cb(reason):
        return api_error("Authentication token is missing.", 401, code="UNAUTHORIZED")

    @jwt.invalid_token_loader
    def invalid_token_cb(reason):
        return api_error("Invalid authentication token.", 401, code="INVALID_TOKEN")

    @jwt.expired_token_loader
    def expired_token_cb(jwt_header, jwt_payload):
        return api_error("Session expired. Please log in again.", 401, code="TOKEN_EXPIRED")

    @jwt.revoked_token_loader
    def revoked_token_cb(jwt_header, jwt_payload):
        return api_error("Token has been revoked.", 401, code="TOKEN_REVOKED")

    app.config["DIFFICULTY_MODEL_STATUS"] = load_difficulty_model(app.config["MODEL_DIR"])

    for bp in (
        public_bp,
        auth_bp,
        academic_bp,
        admin_user_bp,
        question_bp,
        ai_bp,
        exam_bp,
        attempt_bp,
        evaluation_bp,
        result_bp,
        dashboard_bp,
        analytics_bp,
        practice_bp,
        fb_notif_bp,
        report_bp,
        admin_sys_bp,
    ):
        app.register_blueprint(bp)

    @app.errorhandler(404)
    def not_found(err):
        return api_error("Resource not found.", 404)

    @app.errorhandler(413)
    def payload_too_large(err):
        return api_error("Uploaded file exceeds maximum allowed size.", 413)

    @app.errorhandler(429)
    def rate_limit_exceeded(err):
        return api_error("Too many requests. Please slow down.", 429)

    @app.errorhandler(500)
    def internal_error(err):
        return api_error("An unexpected server error occurred.", 500)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host="0.0.0.0",
        port=application.config["PORT"],
        debug=application.config["DEBUG"],
    )
