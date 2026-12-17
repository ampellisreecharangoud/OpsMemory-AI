"""Vercel API for the public, synthetic-only offline demo."""
import json
import os
import re
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

SAMPLE_INCIDENTS = (
    "Checkout in staging times out connecting to the database after sustained traffic.",
    "Checkout in staging times out connecting to the database on the first request after deployment.",
)
SAMPLE_CAUSE = "Failed requests left database connections checked out."
SAMPLE_FIX = "Release connections in the error cleanup path. The repeat load test passed."
TABLE = "opsmemory_demo_incidents"
SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL,
    incident TEXT NOT NULL CHECK (incident IN (
        'Checkout in staging times out connecting to the database after sustained traffic.',
        'Checkout in staging times out connecting to the database on the first request after deployment.'
    )),
    evidence JSONB NOT NULL,
    advice TEXT NOT NULL,
    record TEXT,
    outcome TEXT CHECK (outcome IS NULL OR outcome IN ('resolved', 'partial', 'failed'))
)
"""
SELECT_RECORDS = f"""
SELECT id, created_at, incident, evidence, advice, record, outcome
FROM {TABLE} ORDER BY created_at, id
"""


class InputError(Exception):
    pass


class ServiceUnavailable(Exception):
    pass


def open_connection():
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise ServiceUnavailable
    try:
        import psycopg
        return psycopg.connect(dsn, connect_timeout=5)
    except Exception as error:
        raise ServiceUnavailable from error


def ensure_schema(cursor):
    cursor.execute(SCHEMA)


def _words(text):
    return set(re.findall(r"[a-z]{4,}", text.lower())) - {
        "from", "with", "after", "when", "this", "that"
    }


def offline_match(text, records):
    query = _words(text)
    matches = []
    for row in reversed(records):
        if row.get("record") and len(query & _words(row["incident"])) >= 2:
            matches.append(row["record"])
            if len(matches) == 5:
                break
    return matches


def ticket_from_row(row):
    ticket = {
        "id": row[0],
        "time": row[1].astimezone(timezone.utc).strftime("%d %b %H:%M"),
        "incident": row[2],
        "evidence": row[3] if isinstance(row[3], list) else json.loads(row[3]),
        "advice": row[4],
    }
    if row[5] is not None:
        ticket["record"] = row[5]
    if row[6] is not None:
        ticket["outcome"] = row[6]
    return ticket


def _load_records(cursor):
    cursor.execute(SELECT_RECORDS)
    return [ticket_from_row(row) for row in cursor.fetchall()]


def get_records():
    with open_connection() as connection:
        with connection.cursor() as cursor:
            ensure_schema(cursor)
            return _load_records(cursor)


def analyse(incident):
    if not isinstance(incident, str) or incident not in SAMPLE_INCIDENTS:
        raise InputError("Choose one of the synthetic sample incidents.")
    with open_connection() as connection:
        with connection.cursor() as cursor:
            ensure_schema(cursor)
            records = _load_records(cursor)
            evidence = offline_match(incident, records)
            advice = (
                "Compare the timing and environment with the earlier incident. "
                "Verify the cause independently before trying the previous fix."
                if evidence else
                "No similar local record. Check when the problem starts and collect "
                "evidence before confirming a cause."
            )
            now = datetime.now(timezone.utc)
            ticket_id = "INC-" + uuid4().hex[:6].upper()
            cursor.execute(
                f"INSERT INTO {TABLE} (id, created_at, incident, evidence, advice) "
                "VALUES (%s, %s, %s, %s::jsonb, %s)",
                (ticket_id, now, incident, json.dumps(evidence), advice),
            )
            records.append({
                "id": ticket_id,
                "time": now.strftime("%d %b %H:%M"),
                "incident": incident,
                "evidence": evidence,
                "advice": advice,
            })
    return {"records": records, "id": ticket_id}


def save_outcome(payload):
    if not isinstance(payload, dict):
        raise InputError("Invalid submission.")
    ticket_id = payload.get("ticket")
    outcome = payload.get("outcome")
    if (not isinstance(ticket_id, str) or not re.fullmatch(r"INC-[A-F0-9]{6}", ticket_id)
            or payload.get("cause") != SAMPLE_CAUSE or payload.get("fix") != SAMPLE_FIX
            or outcome not in ("resolved", "partial", "failed")
            or payload.get("confirm") is not True):
        raise InputError("Choose the synthetic outcome and confirm before saving.")
    record = (f"Synthetic {ticket_id}. Engineer-reported cause: {SAMPLE_CAUSE} "
              f"Action and verification: {SAMPLE_FIX} Engineer-reported outcome: {outcome}.")
    with open_connection() as connection:
        with connection.cursor() as cursor:
            ensure_schema(cursor)
            records = _load_records(cursor)
            item = next((row for row in records if row["id"] == ticket_id), None)
            if item is None or item.get("record"):
                raise InputError("This ticket is unavailable or already updated. Reload the dashboard.")
            cursor.execute(
                f"UPDATE {TABLE} SET record = %s, outcome = %s "
                "WHERE id = %s AND record IS NULL RETURNING id",
                (record, outcome, ticket_id),
            )
            if cursor.fetchone() is None:
                raise InputError("This ticket is unavailable or already updated. Reload the dashboard.")
            item.update(record=record, outcome=outcome)
    return {"records": records, "id": ticket_id}


class handler(BaseHTTPRequestHandler):
    def _route(self):
        parsed = urlsplit(self.path)
        route = parse_qs(parsed.query).get("route", [""])[0]
        if not route and parsed.path.startswith("/api/"):
            route = parsed.path.removeprefix("/api/")
        return route

    def _reply(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        route = self._route()
        if route not in ("health", "records"):
            return self._reply(404, {"error": "Not found."})
        try:
            if route == "records":
                self._reply(200, {"records": get_records()})
            else:
                get_records()
                self._reply(200, {"status": "ok"})
        except ServiceUnavailable:
            self._reply(503, {"error": "Demo database is unavailable."})
        except Exception:
            self._reply(503, {"error": "Demo database is unavailable."})

    def do_POST(self):
        if self._route() not in ("analyse", "outcome"):
            return self._reply(404, {"error": "Not found."})
        if self.headers.get_content_type() != "application/json":
            return self._reply(415, {"error": "Submit JSON only."})
        length = self.headers.get("Content-Length", "")
        if not length.isdecimal() or len(length) > 5 or not 0 < int(length) <= 16000:
            return self._reply(413, {"error": "Check the submission size."})
        try:
            payload = json.loads(self.rfile.read(int(length)))
            if not isinstance(payload, dict):
                raise InputError("Invalid submission.")
            result = analyse(payload.get("incident")) if self._route() == "analyse" else save_outcome(payload)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self._reply(400, {"error": "Invalid JSON submission."})
        except InputError as error:
            return self._reply(400, {"error": str(error)})
        except ServiceUnavailable:
            return self._reply(503, {"error": "Demo database is unavailable."})
        except Exception:
            return self._reply(503, {"error": "Demo database is unavailable."})
        self._reply(200, result)
