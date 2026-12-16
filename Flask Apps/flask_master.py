import os
from pathlib import Path
from quart import Quart, jsonify, request, send_from_directory

import shared_vars
from ai_utils import AIError, list_supported_exams
from PPT_pdf_dalle_flask import ppt_pdf_blueprint
from Roadmap_flask import roadmap_blueprint
from Weightage_and_quiz_flask import weightage_blueprint
from chatbot_flask import chat_blueprint
from paper_accurate_flask_modular import paper_accurate_blueprint
from ppt_manual_dalle_flask import ppt_manual_blueprint
from teacher_quiz_combined_flask import quiz_combined_blueprint

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIST_DIR = BASE_DIR / "frontend" / "dist"

app = Quart(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB max upload


@app.before_request
async def handle_preflight():
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"}), 200


@app.after_request
async def add_cors_headers(response):
    response.headers.setdefault("Access-Control-Allow-Origin", "*")
    response.headers.setdefault("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    response.headers.setdefault("Access-Control-Allow-Headers", "Content-Type, Authorization")
    response.headers.setdefault("Access-Control-Expose-Headers", "Content-Disposition")
    return response


@app.errorhandler(AIError)
async def handle_ai_error(error: AIError):
    return jsonify({"error": error.message}), error.status_code


@app.errorhandler(400)
async def handle_bad_request(error):
    return jsonify({"error": "Invalid request payload."}), 400


@app.errorhandler(413)
async def handle_payload_too_large(error):
    return jsonify({"error": "Uploaded file is too large. Maximum size is 32 MB."}), 413


@app.errorhandler(404)
async def handle_not_found(error):
    if request.path.startswith("/api/") or request.method != "GET":
        return jsonify({"error": "Endpoint not found."}), 404
    if FRONTEND_DIST_DIR.is_dir():
        return await send_from_directory(str(FRONTEND_DIST_DIR), "index.html")
    return jsonify({"error": "Not found. Build frontend/dist or run Vite dev server."}), 404


@app.errorhandler(500)
async def handle_internal_error(error):
    return jsonify({"error": "An unexpected internal server error occurred."}), 500


@app.route("/health", methods=["GET"])
@app.route("/api/health", methods=["GET"])
async def health_check():
    return jsonify(
        {
            "status": "ok",
            "ai_configured": shared_vars.is_ai_configured(),
            "model": shared_vars.DEFAULT_MODEL,
        }
    )


@app.route("/exams", methods=["GET"])
@app.route("/api/exams", methods=["GET"])
async def get_exams():
    return jsonify({"exams": list_supported_exams()})


# Register blueprints both directly (for Vite dev proxy) and under /api (for production SPA)
_BLUEPRINTS = [
    (quiz_combined_blueprint, "/quiz"),
    (paper_accurate_blueprint, "/paper"),
    (weightage_blueprint, "/weightage"),
    (roadmap_blueprint, "/roadmap"),
    (ppt_manual_blueprint, "/ppt_manual"),
    (ppt_pdf_blueprint, "/ppt_pdf"),
    (chat_blueprint, "/chat"),
]

for bp, prefix in _BLUEPRINTS:
    app.register_blueprint(bp, url_prefix=prefix)
    app.register_blueprint(bp, url_prefix=f"/api{prefix}", name=f"api_{bp.name}")


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
async def serve_frontend(path: str):
    if not FRONTEND_DIST_DIR.is_dir():
        return jsonify(
            {
                "service": "EduGen AI API",
                "status": "running",
                "hint": "Run 'npm run build' in frontend/ to serve the UI directly, or use the Vite dev server.",
            }
        )
    target = FRONTEND_DIST_DIR / path
    if path and target.is_file():
        return await send_from_directory(str(FRONTEND_DIST_DIR), path)
    return await send_from_directory(str(FRONTEND_DIST_DIR), "index.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
