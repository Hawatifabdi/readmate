"""21. Security: browser headers, same-site requests only, and the admin token."""
import hmac
from urllib.parse import urlsplit

from flask import jsonify, request

from app.ai import config

HEADERS = {
    "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; "
                               "base-uri 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


def protect(app):
    @app.before_request
    def same_site_only():
        origin = request.headers.get("Origin")
        if request.method == "POST" and origin and urlsplit(origin).netloc != request.host:
            return jsonify({"error": "Request from another site refused."}), 403
        return None

    @app.after_request
    def add_headers(response):
        for name, value in HEADERS.items():
            response.headers.setdefault(name, value)
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response


def is_admin(req) -> bool:
    token = config.text("ADMIN_TOKEN")
    return len(token) >= 16 and hmac.compare_digest(req.headers.get("X-Admin-Token", "").encode(), token.encode())
