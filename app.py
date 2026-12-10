"""
SkillBridge Flask Application & REST API.
Connects the dark-tech SaaS frontend with the Pandas Gap Engine and SQLite Data Store.
"""

import json
import os
import re
from functools import wraps
from flask import Flask, jsonify, request, session
from flask_cors import CORS
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from database import (
    DB_PATH,
    get_all_roles,
    get_connection,
    get_role_by_title_or_slug,
    init_db,
    utc_now_iso,
)
from gap_engine import analyze_skill_gap, normalize_skill_name, parse_proficiency_level, PROFICIENCY_LABELS
from scraper_utils import extract_skills_from_jd_html

app = Flask(__name__, static_folder="frontend", static_url_path="")
app.secret_key = os.environ.get("SKILLBRIDGE_SECRET_KEY", "skillbridge-dev-secret-2026-change-in-prod")
app.config["JSON_SORT_KEYS"] = False

# CORS configuration for Vercel frontend -> Render API
raw_cors = os.environ.get("CORS_ORIGINS", "*").strip()
if raw_cors == "*" or not raw_cors:
    cors_origins = [re.compile(r"^https?://.*$")]
else:
    cors_origins = [o.strip().rstrip("/") for o in raw_cors.split(",") if o.strip()]

CORS(
    app,
    resources={r"/api/*": {"origins": cors_origins}},
    supports_credentials=True,
    allow_headers=["Content-Type", "Authorization"],
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
)

TOKEN_MAX_AGE_SECONDS = 60 * 60 * 24 * 7  # 7 days


def _token_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(app.secret_key, salt="skillbridge-auth")


def create_auth_token(user_id: int) -> str:
    return _token_serializer().dumps({"uid": int(user_id)})


def verify_auth_token(token: str) -> int | None:
    if not token:
        return None
    try:
        data = _token_serializer().loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
        uid = data.get("uid")
        return int(uid) if uid is not None else None
    except (BadSignature, SignatureExpired, ValueError, TypeError):
        return None

# Ensure database schema and seed data exist on startup
init_db(DB_PATH)


def log_activity(conn, user_id: int, action_type: str, description: str, meta: dict | None = None) -> None:
    """Record a user activity event in SQLite."""
    conn.execute(
        """
        INSERT INTO activity_log (user_id, action_type, description, meta_json, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, action_type, description, json.dumps(meta or {}), utc_now_iso()),
    )


def current_user_id() -> int | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        token_uid = verify_auth_token(token)
        if token_uid is not None:
            return token_uid
    uid = session.get("user_id")
    return int(uid) if uid is not None else None


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_user_id() is None:
            return jsonify({"error": "Authentication required. Please log in to continue."}), 401
        return fn(*args, **kwargs)
    return wrapper


def build_user_payload(conn, user_id: int) -> dict | None:
    """Assemble full user profile, skills, roadmap progress, and dashboard metrics."""
    user = conn.execute(
        "SELECT id, name, email, target_role, dream_company, experience_level, bio, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if not user:
        return None

    skill_rows = conn.execute(
        "SELECT skill_name, normalized_name, proficiency, updated_at FROM user_skills WHERE user_id = ? ORDER BY id ASC",
        (user_id,),
    ).fetchall()
    skills = [
        {"name": r["normalized_name"], "raw_name": r["skill_name"], "proficiency": r["proficiency"]}
        for r in skill_rows
    ]

    progress_rows = conn.execute(
        "SELECT skill_name, tier, completed, completed_at FROM roadmap_progress WHERE user_id = ?",
        (user_id,),
    ).fetchall()
    completed_skills = {r["skill_name"].lower() for r in progress_rows if r["completed"] == 1}

    # Always run fresh deterministic analysis against current saved skills + completed progress
    role_data = get_role_by_title_or_slug(user["target_role"], DB_PATH) or get_all_roles(DB_PATH)[0]
    live_analysis = analyze_skill_gap(
        role_data=role_data,
        user_skills=skills,
        dream_company=user["dream_company"] or "",
        completed_skills=completed_skills,
    )

    activities_rows = conn.execute(
        "SELECT id, action_type, description, meta_json, created_at FROM activity_log WHERE user_id = ? ORDER BY id DESC LIMIT 12",
        (user_id,),
    ).fetchall()
    activities = [
        {
            "id": a["id"],
            "action_type": a["action_type"],
            "description": a["description"],
            "meta": json.loads(a["meta_json"] or "{}"),
            "created_at": a["created_at"],
        }
        for a in activities_rows
    ]

    history_rows = conn.execute(
        "SELECT id, target_role, dream_company, match_score, readiness_label, created_at FROM analyses WHERE user_id = ? ORDER BY id DESC LIMIT 8",
        (user_id,),
    ).fetchall()
    analyses_history = [dict(h) for h in history_rows]

    # Compute roadmap completion metrics
    all_roadmap_steps = (
        live_analysis["roadmap"]["Beginner"]
        + live_analysis["roadmap"]["Intermediate"]
        + live_analysis["roadmap"]["Advanced"]
    )
    total_steps = len(all_roadmap_steps)
    done_steps = sum(1 for s in all_roadmap_steps if s["completed"])
    roadmap_pct = round((done_steps / total_steps) * 100, 1) if total_steps > 0 else 100.0

    # Recommended next courses/steps (top 4 uncompleted prioritized steps)
    recommended_steps = [s for s in all_roadmap_steps if not s["completed"]][:4]

    return {
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "target_role": user["target_role"],
            "dream_company": user["dream_company"],
            "experience_level": user["experience_level"],
            "bio": user["bio"],
            "created_at": user["created_at"],
        },
        "skills": skills,
        "completed_skills": sorted(completed_skills),
        "live_analysis": live_analysis,
        "roadmap_stats": {
            "total_steps": total_steps,
            "completed_steps": done_steps,
            "completion_pct": roadmap_pct,
        },
        "recommended_steps": recommended_steps,
        "activities": activities,
        "analyses_history": analyses_history,
    }


@app.route("/")
def index():
    return app.send_static_file("index.html")


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "SkillBridge API", "version": "1.0.0"})


@app.route("/api/roles", methods=["GET"])
def list_roles():
    q = request.args.get("q", "").strip().lower()
    category = request.args.get("category", "").strip().lower()
    roles = get_all_roles(DB_PATH)
    if q:
        roles = [
            r for r in roles
            if q in r["title"].lower()
            or q in r["description"].lower()
            or any(q in s["name"].lower() for s in r["required_skills"])
        ]
    if category and category != "all":
        roles = [r for r in roles if r["category"].lower() == category]
    return jsonify({"roles": roles})


@app.route("/api/roles/<slug>", methods=["GET"])
def get_role(slug: str):
    role = get_role_by_title_or_slug(slug, DB_PATH)
    if not role:
        return jsonify({"error": "Career role not found."}), 404
    return jsonify({"role": role})


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    target_role = (data.get("target_role") or "Data Analyst").strip()
    dream_company = (data.get("dream_company") or "").strip()
    experience_level = (data.get("experience_level") or "Student / Fresher").strip()

    if len(name) < 2:
        return jsonify({"error": "Please enter your full name (at least 2 characters)."}), 400
    if "@" not in email or "." not in email:
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400

    conn = get_connection(DB_PATH)
    existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        conn.close()
        return jsonify({"error": "An account with this email already exists."}), 409

    now = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO users (name, email, password_hash, target_role, dream_company, experience_level, bio, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            name,
            email,
            generate_password_hash(password),
            target_role,
            dream_company,
            experience_level,
            f"Building career readiness for {target_role}.",
            now,
        ),
    )
    user_id = cur.lastrowid
    log_activity(conn, user_id, "account_created", f"Created SkillBridge account targeting {target_role}")
    conn.commit()
    payload = build_user_payload(conn, user_id)
    conn.close()

    session["user_id"] = user_id
    payload["token"] = create_auth_token(user_id)
    return jsonify(payload), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    is_demo = bool(data.get("demo"))

    conn = get_connection(DB_PATH)
    if is_demo:
        user = conn.execute("SELECT * FROM users WHERE email = ?", ("demo@skillbridge.ai",)).fetchone()
        if not user:
            conn.close()
            return jsonify({"error": "Demo account unavailable."}), 404
    else:
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        if not email or not password:
            conn.close()
            return jsonify({"error": "Email and password are required."}), 400
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            conn.close()
            return jsonify({"error": "Invalid email or password."}), 401

    session["user_id"] = user["id"]
    log_activity(conn, user["id"], "login", "Signed into SkillBridge workspace")
    conn.commit()
    payload = build_user_payload(conn, user["id"])
    conn.close()
    payload["token"] = create_auth_token(user["id"])
    return jsonify(payload)


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.pop("user_id", None)
    return jsonify({"message": "Signed out successfully."})


@app.route("/api/auth/me", methods=["GET"])
def me():
    uid = current_user_id()
    if uid is None:
        return jsonify({"authenticated": False, "user": None})
    conn = get_connection(DB_PATH)
    payload = build_user_payload(conn, uid)
    conn.close()
    if not payload:
        session.pop("user_id", None)
        return jsonify({"authenticated": False, "user": None})
    payload["authenticated"] = True
    return jsonify(payload)


@app.route("/api/profile", methods=["PUT"])
@login_required
def update_profile():
    uid = current_user_id()
    data = request.get_json(silent=True) or {}

    name = (data.get("name") or "").strip()
    target_role = (data.get("target_role") or "Data Analyst").strip()
    dream_company = (data.get("dream_company") or "").strip()
    experience_level = (data.get("experience_level") or "Student / Fresher").strip()
    bio = (data.get("bio") or "").strip()
    skills_input = data.get("skills")

    if len(name) < 2:
        return jsonify({"error": "Name must be at least 2 characters."}), 400

    conn = get_connection(DB_PATH)
    conn.execute(
        """
        UPDATE users
        SET name = ?, target_role = ?, dream_company = ?, experience_level = ?, bio = ?
        WHERE id = ?
        """,
        (name, target_role, dream_company, experience_level, bio, uid),
    )

    if isinstance(skills_input, list):
        conn.execute("DELETE FROM user_skills WHERE user_id = ?", (uid,))
        now = utc_now_iso()
        seen = set()
        for item in skills_input:
            raw_name = (item.get("name") or "").strip()
            norm = normalize_skill_name(raw_name)
            if not norm or norm.lower() in seen:
                continue
            seen.add(norm.lower())
            lvl = parse_proficiency_level(item.get("proficiency", "Intermediate"))
            conn.execute(
                """
                INSERT INTO user_skills (user_id, skill_name, normalized_name, proficiency, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (uid, raw_name, norm, PROFICIENCY_LABELS[lvl], now),
            )

    log_activity(conn, uid, "profile_updated", f"Updated profile & goal ({target_role})")
    conn.commit()
    payload = build_user_payload(conn, uid)
    conn.close()
    return jsonify(payload)


@app.route("/api/analyze", methods=["POST"])
def run_analysis():
    data = request.get_json(silent=True) or {}
    target_role_input = (data.get("target_role") or "").strip()
    dream_company = (data.get("dream_company") or "").strip()
    skills_input = data.get("skills")

    if not target_role_input:
        return jsonify({"error": "Please select or enter a target job role."}), 400
    if not isinstance(skills_input, list) or len(skills_input) == 0:
        return jsonify({"error": "Please add at least one current skill to analyze."}), 400

    cleaned_skills = []
    for s in skills_input:
        if isinstance(s, str):
            name = s.strip()
            prof = data.get("default_proficiency", "Intermediate")
        elif isinstance(s, dict):
            name = (s.get("name") or "").strip()
            prof = s.get("proficiency") or data.get("default_proficiency", "Intermediate")
        else:
            continue
        if name:
            cleaned_skills.append({"name": name, "proficiency": prof})

    if not cleaned_skills:
        return jsonify({"error": "Please enter at least one valid skill name."}), 400

    role_data = get_role_by_title_or_slug(target_role_input, DB_PATH)
    custom_role_used = False
    if not role_data:
        # Graceful custom role handling based on closest engineering/analytics template
        custom_role_used = True
        base_role = get_role_by_title_or_slug("Software Developer", DB_PATH)
        role_data = dict(base_role)
        role_data["title"] = target_role_input
        role_data["slug"] = target_role_input.lower().replace(" ", "-")

    uid = current_user_id()
    completed_skills: set[str] = set()
    conn = get_connection(DB_PATH)

    if uid is not None:
        rows = conn.execute(
            "SELECT skill_name FROM roadmap_progress WHERE user_id = ? AND completed = 1",
            (uid,),
        ).fetchall()
        completed_skills = {r["skill_name"].lower() for r in rows}

    analysis = analyze_skill_gap(
        role_data=role_data,
        user_skills=cleaned_skills,
        dream_company=dream_company,
        completed_skills=completed_skills,
    )
    analysis["custom_role_mapped"] = custom_role_used

    # Persist for logged-in user
    if uid is not None:
        now = utc_now_iso()
        conn.execute(
            "UPDATE users SET target_role = ?, dream_company = ? WHERE id = ?",
            (role_data["title"], dream_company, uid),
        )
        # Sync user's skill inventory
        conn.execute("DELETE FROM user_skills WHERE user_id = ?", (uid,))
        seen = set()
        for item in cleaned_skills:
            norm = normalize_skill_name(item["name"])
            if not norm or norm.lower() in seen:
                continue
            seen.add(norm.lower())
            lvl = parse_proficiency_level(item["proficiency"])
            conn.execute(
                """
                INSERT INTO user_skills (user_id, skill_name, normalized_name, proficiency, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (uid, item["name"], norm, PROFICIENCY_LABELS[lvl], now),
            )

        cur = conn.execute(
            """
            INSERT INTO analyses (user_id, target_role, dream_company, submitted_skills_json, match_score, readiness_label, analysis_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                role_data["title"],
                dream_company,
                json.dumps(cleaned_skills),
                analysis["overall_match_score"],
                analysis["readiness_label"],
                json.dumps(analysis),
                now,
            ),
        )
        analysis["analysis_id"] = cur.lastrowid

        company_suffix = f" @ {dream_company}" if dream_company else ""
        log_activity(
            conn,
            uid,
            "gap_analysis",
            f"Analyzed {role_data['title']}{company_suffix} — {analysis['overall_match_score']}% match",
            {"match_score": analysis["overall_match_score"], "role": role_data["title"]},
        )
        conn.commit()

    conn.close()
    return jsonify({"analysis": analysis, "saved": uid is not None})


@app.route("/api/extract-jd", methods=["POST"])
def extract_jd():
    data = request.get_json(silent=True) or {}
    text = data.get("content") or ""
    if not text.strip():
        return jsonify({"error": "Please paste a job description snippet to extract skills."}), 400
    extracted = extract_skills_from_jd_html(text)
    return jsonify({"extracted_skills": extracted})


@app.route("/api/dashboard", methods=["GET"])
@login_required
def get_dashboard():
    uid = current_user_id()
    conn = get_connection(DB_PATH)
    payload = build_user_payload(conn, uid)
    conn.close()
    if not payload:
        return jsonify({"error": "User not found."}), 404
    return jsonify(payload)


@app.route("/api/roadmap/toggle", methods=["POST"])
@login_required
def toggle_roadmap_skill():
    uid = current_user_id()
    data = request.get_json(silent=True) or {}
    skill_name = normalize_skill_name(data.get("skill_name") or "")
    tier = (data.get("tier") or "Intermediate").strip()
    completed = 1 if data.get("completed", True) else 0

    if not skill_name:
        return jsonify({"error": "Skill name is required."}), 400

    conn = get_connection(DB_PATH)
    now = utc_now_iso()
    conn.execute(
        """
        INSERT INTO roadmap_progress (user_id, skill_name, tier, completed, completed_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(user_id, skill_name) DO UPDATE SET
            tier = excluded.tier,
            completed = excluded.completed,
            completed_at = excluded.completed_at
        """,
        (uid, skill_name, tier, completed, now if completed else None),
    )

    verb = "Completed" if completed else "Reopened"
    log_activity(
        conn,
        uid,
        "roadmap_progress",
        f"{verb} roadmap milestone: {skill_name} ({tier})",
        {"skill_name": skill_name, "completed": bool(completed)},
    )
    conn.commit()
    payload = build_user_payload(conn, uid)
    conn.close()
    return jsonify(payload)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=False)
