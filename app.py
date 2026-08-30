from flask import Flask, render_template, request, jsonify
import sqlite3
from pathlib import Path
from datetime import datetime

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "database" / "hospitalcare.db"

app = Flask(__name__)


def db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                heart_rate INTEGER,
                temperature REAL,
                systolic_bp INTEGER,
                spo2 INTEGER,
                symptoms TEXT,
                priority_score INTEGER NOT NULL,
                priority_level TEXT NOT NULL,
                reasons TEXT,
                registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


HIGH_RISK_KEYWORDS = [
    "chest pain", "difficulty breathing", "shortness of breath", "unconscious",
    "seizure", "severe bleeding", "stroke", "not breathing", "choking",
    "severe allergic", "anaphylaxis", "head injury", "suicidal",
]
MODERATE_RISK_KEYWORDS = [
    "fever", "vomiting", "fracture", "dehydration", "abdominal pain",
    "dizziness", "burn", "infection", "high blood pressure",
]


def assess_priority(age, heart_rate, temperature, systolic_bp, spo2, symptoms):
    score = 0
    reasons = []
    symptoms_l = (symptoms or "").lower()

    if age is not None:
        if age >= 75 or age <= 2:
            score += 2
            reasons.append("Age is in a higher-risk group.")
        elif age >= 60 or age <= 5:
            score += 1
            reasons.append("Age moderately raises risk.")

    if heart_rate is not None:
        if heart_rate >= 130 or heart_rate <= 40:
            score += 3
            reasons.append("Heart rate is critically abnormal.")
        elif heart_rate >= 110 or heart_rate <= 50:
            score += 2
            reasons.append("Heart rate is notably abnormal.")

    if temperature is not None:
        if temperature >= 40 or temperature <= 34.5:
            score += 3
            reasons.append("Body temperature is critically abnormal.")
        elif temperature >= 38.5:
            score += 1
            reasons.append("Fever detected.")

    if systolic_bp is not None:
        if systolic_bp <= 80 or systolic_bp >= 190:
            score += 3
            reasons.append("Blood pressure is critically abnormal.")
        elif systolic_bp <= 90 or systolic_bp >= 160:
            score += 2
            reasons.append("Blood pressure is notably abnormal.")

    if spo2 is not None:
        if spo2 <= 90:
            score += 4
            reasons.append("Oxygen saturation is dangerously low.")
        elif spo2 <= 94:
            score += 2
            reasons.append("Oxygen saturation is below normal.")

    for kw in HIGH_RISK_KEYWORDS:
        if kw in symptoms_l:
            score += 4
            reasons.append(f"Reported symptom '{kw}' is a critical warning sign.")
            break

    for kw in MODERATE_RISK_KEYWORDS:
        if kw in symptoms_l:
            score += 2
            reasons.append(f"Reported symptom '{kw}' needs timely attention.")
            break

    if score >= 8:
        level = "Critical"
    elif score >= 5:
        level = "High"
    elif score >= 2:
        level = "Moderate"
    else:
        level = "Low"

    if not reasons:
        reasons.append("No major risk indicators reported.")

    return score, level, reasons


def to_float(v):
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def to_int(v):
    try:
        return int(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/patients", methods=["GET"])
def list_patients():
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM patients ORDER BY priority_score DESC, registered_at ASC"
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/patients", methods=["POST"])
def add_patient():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Patient name is required."}), 400

    age = to_int(payload.get("age"))
    heart_rate = to_int(payload.get("heart_rate"))
    temperature = to_float(payload.get("temperature"))
    systolic_bp = to_int(payload.get("systolic_bp"))
    spo2 = to_int(payload.get("spo2"))
    symptoms = (payload.get("symptoms") or "").strip()

    score, level, reasons = assess_priority(
        age, heart_rate, temperature, systolic_bp, spo2, symptoms
    )

    with db() as conn:
        cur = conn.execute(
            """INSERT INTO patients
            (name, age, heart_rate, temperature, systolic_bp, spo2, symptoms,
             priority_score, priority_level, reasons)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                name, age, heart_rate, temperature, systolic_bp, spo2, symptoms,
                score, level, " | ".join(reasons),
            ),
        )
        new_id = cur.lastrowid

    return jsonify({
        "id": new_id,
        "name": name,
        "priority_score": score,
        "priority_level": level,
        "reasons": reasons,
    }), 201


@app.route("/api/patients/<int:patient_id>", methods=["DELETE"])
def delete_patient(patient_id):
    with db() as conn:
        cur = conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    if cur.rowcount == 0:
        return jsonify({"error": "Patient not found."}), 404
    return jsonify({"ok": True})


@app.route("/api/stats", methods=["GET"])
def stats():
    with db() as conn:
        rows = conn.execute("SELECT priority_level FROM patients").fetchall()
    counts = {"Critical": 0, "High": 0, "Moderate": 0, "Low": 0}
    for r in rows:
        if r["priority_level"] in counts:
            counts[r["priority_level"]] += 1
    return jsonify(counts)


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Not found."}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({"error": "Internal server error."}), 500


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
