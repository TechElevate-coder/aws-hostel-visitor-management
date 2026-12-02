"""Hostel Visitor Management System.

A small Flask app for recording visitors who sign in and out of a hostel.
Configuration is read from environment variables, which the deployment populates from
AWS Systems Manager Parameter Store (see deploy/user-data.sh), so no secrets live in the repo.
"""
import os
import sqlite3
from datetime import datetime, timezone

from flask import Flask, g, jsonify, redirect, render_template, request, url_for

DATABASE = os.environ.get("DATABASE_PATH", "/var/lib/hostel/visitors.db")
# Base URL for static assets. Set to the CloudFront domain in production
# so CSS/JS are served from the S3 + CloudFront edge instead of the instance.
STATIC_BASE_URL = os.environ.get("STATIC_BASE_URL", "").rstrip("/")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")


def get_db():
    if "db" not in g:
        os.makedirs(os.path.dirname(DATABASE), exist_ok=True)
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute(
            """CREATE TABLE IF NOT EXISTS visitors (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   name TEXT NOT NULL,
                   phone TEXT,
                   resident_visited TEXT NOT NULL,
                   room TEXT,
                   purpose TEXT,
                   time_in TEXT NOT NULL,
                   time_out TEXT
               )"""
        )
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.context_processor
def inject_static_base():
    def asset(path):
        if STATIC_BASE_URL:
            return f"{STATIC_BASE_URL}/static/{path}"
        return url_for("static", filename=path)

    return {"asset": asset}


def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@app.route("/health")
def health():
    """Used by the Application Load Balancer target group health check."""
    return jsonify(status="ok"), 200


@app.route("/")
def index():
    db = get_db()
    inside = db.execute(
        "SELECT * FROM visitors WHERE time_out IS NULL ORDER BY time_in DESC"
    ).fetchall()
    recent = db.execute(
        "SELECT * FROM visitors WHERE time_out IS NOT NULL ORDER BY time_out DESC LIMIT 10"
    ).fetchall()
    return render_template(
        "index.html",
        inside=inside,
        recent=recent,
        instance_id=os.environ.get("INSTANCE_ID", "local"),
    )


@app.route("/visitors", methods=["POST"])
def sign_in():
    name = request.form.get("name", "").strip()
    resident = request.form.get("resident_visited", "").strip()
    if not name or not resident:
        return "Visitor name and resident visited are required.", 400
    db = get_db()
    db.execute(
        "INSERT INTO visitors (name, phone, resident_visited, room, purpose, time_in) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            name,
            request.form.get("phone", "").strip(),
            resident,
            request.form.get("room", "").strip(),
            request.form.get("purpose", "").strip(),
            now_utc(),
        ),
    )
    db.commit()
    return redirect(url_for("index"))


@app.route("/visitors/<int:visitor_id>/checkout", methods=["POST"])
def sign_out(visitor_id):
    db = get_db()
    db.execute(
        "UPDATE visitors SET time_out = ? WHERE id = ? AND time_out IS NULL",
        (now_utc(), visitor_id),
    )
    db.commit()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
