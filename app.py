import hashlib
import hmac
import json
import os
import sqlite3
from datetime import datetime

from flask import Flask, abort, jsonify, request

SHARED_SECRET = b"test_secret"
DB_PATH = os.path.join(os.path.dirname(__file__), "payment_events.db")

app = Flask(__name__)


def get_db_connection():
    conn = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT NOT NULL UNIQUE,
            payment_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            received_at TEXT NOT NULL,
            payload_json TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def compute_signature(raw_body: bytes) -> str:
    return hmac.new(SHARED_SECRET, raw_body, hashlib.sha256).hexdigest()


def verify_signature(raw_body: bytes, signature: str) -> bool:
    if not signature:
        return False
    expected_signature = compute_signature(raw_body)
    return hmac.compare_digest(expected_signature, signature)


def parse_payment_event(payload):
    if not isinstance(payload, dict):
        raise ValueError("Webhook payload must be a JSON object")

    if "event" in payload and "payload" in payload:
        event_type = payload.get("event")
        event_id = payload.get("id")
        payment_entity = payload["payload"]["payment"]["entity"]
        payment_id = payment_entity.get("id")
        event_type = event_type.replace(".", "_") if isinstance(event_type, str) else event_type
    elif "event_type" in payload and "resource" in payload:
        event_type = payload.get("event_type")
        event_id = payload.get("id")
        resource = payload["resource"]
        payment_id = resource.get("id") or resource.get("invoice_id")
    else:
        raise ValueError("Unsupported webhook payload format")

    if not event_type or not event_id or not payment_id:
        raise ValueError("Missing required event_id, payment_id, or event_type")

    return event_type, event_id, payment_id


@app.route("/webhook/payments", methods=["POST"])
def receive_webhook():
    raw_body = request.get_data()
    signature = request.headers.get("X-Razorpay-Signature", "")

    # Debug: print what we're checking
    expected = compute_signature(raw_body)
    print(f"DEBUG: Received signature: {signature}")
    print(f"DEBUG: Expected signature: {expected}")
    print(f"DEBUG: Body length: {len(raw_body)}")

    if not verify_signature(raw_body, signature):
        return jsonify({"error": "Invalid or missing signature", "debug": {"received": signature, "expected": expected}}), 403

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        preview = raw_body[:200].decode("utf-8", errors="replace")
        return (
            jsonify(
                {
                    "error": "Invalid JSON payload",
                    "body_preview": preview,
                    "body_length": len(raw_body),
                }
            ),
            400,
        )

    try:
        event_type, event_id, payment_id = parse_payment_event(payload)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO payment_events (event_id, payment_id, event_type, received_at, payload_json) VALUES (?, ?, ?, ?, ?)",
            (
                event_id,
                payment_id,
                event_type,
                datetime.utcnow().isoformat() + "Z",
                json.dumps(payload, ensure_ascii=False),
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"status": "duplicate", "event_id": event_id}), 200

    conn.close()
    return jsonify({"status": "accepted", "event_id": event_id, "payment_id": payment_id}), 201


@app.route("/payments/<payment_id>/events", methods=["GET"])
def payment_events(payment_id: str):
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT event_type, received_at FROM payment_events WHERE payment_id = ? ORDER BY received_at ASC",
        (payment_id,),
    ).fetchall()
    conn.close()

    events = [
        {"event_type": row["event_type"], "received_at": row["received_at"]}
        for row in rows
    ]
    return jsonify(events), 200


@app.route("/", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "message": "Payment webhook listener active"}), 200


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)
