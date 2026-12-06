"""SQLite schema, PII masking/tokenization, consent enforcement, and hard purge helpers."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Generator

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "gramin_setu.db"
DB_PATH = "/tmp/gramin_setu.db" if os.environ.get("VERCEL") else str(DEFAULT_DB_PATH)


def get_db_path() -> Path:
    """Resolve the active SQLite database path from env, Vercel /tmp, or local default."""
    env_path = os.getenv("GRAMIN_SETU_DB_PATH", "").strip()
    if env_path:
        return Path(env_path)
    if os.environ.get("VERCEL"):
        return Path("/tmp/gramin_setu.db")
    return DEFAULT_DB_PATH


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def followup_iso(hours: int = 24) -> str:
    """Return ISO-8601 timestamp for automated follow-up scheduling."""
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).replace(microsecond=0).isoformat()


@contextmanager
def get_connection(db_path: Path | str | None = None) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection with Row factory enabled."""
    target = Path(db_path) if db_path else get_db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: Path | str | None = None) -> None:
    """Create all Gramin-Setu tables if they do not already exist."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS consent_log (
                consent_token TEXT PRIMARY KEY,
                patient_token TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'en',
                verbal_confirmed INTEGER NOT NULL DEFAULT 1,
                granted_at TEXT NOT NULL,
                revoked_at TEXT,
                status TEXT NOT NULL DEFAULT 'ACTIVE'
            );

            CREATE TABLE IF NOT EXISTS patients (
                patient_token TEXT PRIMARY KEY,
                short_code TEXT NOT NULL,
                masked_label TEXT NOT NULL,
                abdm_hash TEXT,
                patient_type TEXT NOT NULL DEFAULT 'pregnancy',
                age INTEGER,
                age_band TEXT DEFAULT '20-29',
                gestational_weeks INTEGER,
                language TEXT NOT NULL DEFAULT 'hi',
                consent_token TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS vitals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_token TEXT NOT NULL,
                consent_token TEXT NOT NULL,
                hb REAL,
                bp_systolic INTEGER,
                bp_diastolic INTEGER,
                temp_c REAL,
                spo2 INTEGER,
                symptoms_json TEXT NOT NULL DEFAULT '[]',
                asr_confidence REAL NOT NULL DEFAULT 1.0,
                input_mode TEXT NOT NULL DEFAULT 'voice',
                risk_level TEXT NOT NULL,
                fired_rules_json TEXT NOT NULL DEFAULT '[]',
                referral_target TEXT NOT NULL,
                guidance_summary TEXT NOT NULL,
                followup_due_at TEXT NOT NULL,
                source_channel TEXT NOT NULL DEFAULT 'asha_app',
                recorded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS escalations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_token TEXT NOT NULL,
                vitals_id INTEGER NOT NULL,
                risk_level TEXT NOT NULL,
                reason TEXT NOT NULL,
                fired_rules_json TEXT NOT NULL DEFAULT '[]',
                automation_halted INTEGER NOT NULL DEFAULT 1,
                asr_confidence REAL NOT NULL DEFAULT 1.0,
                audio_note_stub TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'PENDING',
                accepted_by TEXT,
                accepted_at TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sms_packets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_token TEXT NOT NULL,
                vitals_id INTEGER,
                payload TEXT NOT NULL,
                char_count INTEGER NOT NULL,
                direction TEXT NOT NULL DEFAULT 'OUTBOUND_OFFLINE',
                created_at TEXT NOT NULL
            );
            """
        )
        # Safe additive migrations for existing SQLite files
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(patients)").fetchall()}
        if "patient_type" not in cols:
            conn.execute("ALTER TABLE patients ADD COLUMN patient_type TEXT NOT NULL DEFAULT 'pregnancy'")
        if "age" not in cols:
            conn.execute("ALTER TABLE patients ADD COLUMN age INTEGER")


def mask_pii_text(
    text: str,
    raw_name: str | None = None,
    raw_abdm_id: str | None = None,
) -> str:
    """Scrub raw names, ABDM/ABHA IDs, Aadhaar numbers, and phone numbers before any LLM call."""
    if not text:
        return ""
    masked = text
    if raw_name and raw_name.strip():
        for part in [raw_name.strip(), *raw_name.strip().split()]:
            if len(part) >= 2:
                masked = re.sub(re.escape(part), "[MASKED_NAME]", masked, flags=re.IGNORECASE)
    if raw_abdm_id and raw_abdm_id.strip():
        masked = re.sub(re.escape(raw_abdm_id.strip()), "[MASKED_ABDM]", masked, flags=re.IGNORECASE)

    # Mask ABHA / ABDM 14-digit patterns (XX-XXXX-XXXX-XXXX or 14 consecutive digits)
    masked = re.sub(r"\b\d{2}-\d{4}-\d{4}-\d{4}\b", "[MASKED_ABDM]", masked)
    masked = re.sub(r"\b\d{14}\b", "[MASKED_ABDM]", masked)
    # Mask 12-digit Aadhaar-like numbers
    masked = re.sub(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b", "[MASKED_ID]", masked)
    # Mask 10-digit Indian mobile numbers
    masked = re.sub(r"\b(?:\+91[\s-]?)?[6-9]\d{9}\b", "[MASKED_PHONE]", masked)
    # Mask common "Name: ..." / "Patient: ..." / "ABDM: ..." header fields
    masked = re.sub(
        r"(?i)\b(patient\s*name|patient|name|naam|abdm(?:\s*id)?|abha(?:\s*id)?)\s*[:\-]\s*[^\n,;]+",
        r"\1: [MASKED_PII]",
        masked,
    )
    return masked


def tokenize_patient_identity(
    short_code: str | None = None,
    raw_abdm_id: str | None = None,
) -> tuple[str, str, str, str | None]:
    """Generate tokenized DB identifiers so zero raw PII is stored in SQLite."""
    code = re.sub(r"[^A-Za-z0-9]", "", short_code or "")[:6]
    if not code:
        code = str(uuid.uuid4().int % 900 + 100)
    patient_token = f"GS-{code}"
    masked_label = f"Patient #{code} (PII Masked)"
    abdm_hash = (
        hashlib.sha256(raw_abdm_id.strip().encode("utf-8")).hexdigest()[:16]
        if raw_abdm_id and raw_abdm_id.strip()
        else None
    )
    return patient_token, code, masked_label, abdm_hash


def create_consent_record(
    language: str = "hi",
    short_code: str | None = None,
    raw_abdm_id: str | None = None,
    patient_type: str = "pregnancy",
    age: int | None = None,
    age_band: str = "20-29",
    gestational_weeks: int | None = None,
    explicit_consent_token: str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Log verbal consent (timestamp + token) and initialize tokenized patient shell."""
    init_db(db_path)
    norm_type = patient_type if patient_type in {"general", "pregnancy", "elderly"} else "general"
    clean_gw = gestational_weeks if norm_type == "pregnancy" else None
    patient_token, code, masked_label, abdm_hash = tokenize_patient_identity(short_code, raw_abdm_id)
    consent_token = explicit_consent_token or f"CONSENT-{code}-{uuid.uuid4().hex[:6].upper()}"
    now = utc_now_iso()

    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO consent_log
            (consent_token, patient_token, language, verbal_confirmed, granted_at, revoked_at, status)
            VALUES (?, ?, ?, 1, ?, NULL, 'ACTIVE')
            """,
            (consent_token, patient_token, language, now),
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO patients
            (patient_token, short_code, masked_label, abdm_hash, patient_type, age, age_band, gestational_weeks, language, consent_token, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (patient_token, code, masked_label, abdm_hash, norm_type, age, age_band, clean_gw, language, consent_token, now),
        )

    return {
        "consent_token": consent_token,
        "patient_token": patient_token,
        "short_code": code,
        "masked_label": masked_label,
        "patient_type": norm_type,
        "age": age,
        "gestational_weeks": clean_gw,
        "language": language,
        "granted_at": now,
        "status": "ACTIVE",
    }


def get_active_consent(consent_token: str, db_path: Path | str | None = None) -> dict[str, Any] | None:
    """Return active consent row if valid, else None."""
    if not consent_token:
        return None
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM consent_log WHERE consent_token = ? AND status = 'ACTIVE' AND verbal_confirmed = 1",
            (consent_token,),
        ).fetchone()
    return dict(row) if row else None


def revoke_consent_and_purge(consent_token: str, db_path: Path | str | None = None) -> dict[str, Any]:
    """Hard-delete all SQLite records linked to a consent token or patient token."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        consent_row = conn.execute(
            "SELECT patient_token FROM consent_log WHERE consent_token = ?",
            (consent_token,),
        ).fetchone()
        if not consent_row:
            # Allow lookup by patient_token too as a fallback convenience
            patient_row = conn.execute(
                "SELECT patient_token, consent_token FROM patients WHERE patient_token = ?",
                (consent_token,),
            ).fetchone()
            if not patient_row:
                return {"purged": False, "reason": "consent_token_not_found", "deleted_rows": {}}
            patient_token = patient_row["patient_token"]
            target_consent = patient_row["consent_token"]
        else:
            patient_token = consent_row["patient_token"]
            target_consent = consent_token

        deleted_escalations = conn.execute(
            "DELETE FROM escalations WHERE patient_token = ?", (patient_token,)
        ).rowcount
        deleted_sms = conn.execute(
            "DELETE FROM sms_packets WHERE patient_token = ?", (patient_token,)
        ).rowcount
        deleted_vitals = conn.execute(
            "DELETE FROM vitals WHERE patient_token = ? OR consent_token = ?",
            (patient_token, target_consent),
        ).rowcount
        deleted_patients = conn.execute(
            "DELETE FROM patients WHERE patient_token = ?", (patient_token,)
        ).rowcount
        deleted_consent = conn.execute(
            "DELETE FROM consent_log WHERE consent_token = ? OR patient_token = ?",
            (target_consent, patient_token),
        ).rowcount

    return {
        "purged": True,
        "patient_token": patient_token,
        "consent_token": target_consent,
        "purged_at": utc_now_iso(),
        "deleted_rows": {
            "escalations": deleted_escalations,
            "sms_packets": deleted_sms,
            "vitals": deleted_vitals,
            "patients": deleted_patients,
            "consent_log": deleted_consent,
        },
    }


def insert_vitals_record(
    patient_token: str,
    consent_token: str,
    hb: float | None,
    bp_systolic: int | None,
    bp_diastolic: int | None,
    temp_c: float | None,
    spo2: int | None,
    symptoms: list[str],
    asr_confidence: float,
    input_mode: str,
    triage_result: dict[str, Any],
    source_channel: str = "asha_app",
    recorded_at: str | None = None,
    db_path: Path | str | None = None,
) -> int:
    """Persist vitals and deterministic triage output into SQLite and return vitals_id."""
    init_db(db_path)
    ts = recorded_at or utc_now_iso()
    due = followup_iso(triage_result.get("followup_hours", 24))
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO vitals (
                patient_token, consent_token, hb, bp_systolic, bp_diastolic,
                temp_c, spo2, symptoms_json, asr_confidence, input_mode,
                risk_level, fired_rules_json, referral_target, guidance_summary,
                followup_due_at, source_channel, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                patient_token,
                consent_token,
                hb,
                bp_systolic,
                bp_diastolic,
                temp_c,
                spo2,
                json.dumps(symptoms),
                asr_confidence,
                input_mode,
                triage_result["risk_level"],
                json.dumps(triage_result["fired_rules"]),
                triage_result["referral_target"],
                triage_result["clinical_summary"],
                due,
                source_channel,
                ts,
            ),
        )
        return int(cur.lastrowid)


def find_recent_duplicate_vitals(
    patient_token: str,
    hb: float | None,
    bp_systolic: int | None,
    bp_diastolic: int | None,
    temp_c: float | None,
    spo2: int | None,
    symptoms: list[str],
    window_seconds: int = 5,
    db_path: Path | str | None = None,
) -> dict[str, Any] | None:
    """Return existing vitals row if an identical submission arrived within window_seconds."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM vitals WHERE patient_token = ? ORDER BY id DESC LIMIT 1",
            (patient_token,),
        ).fetchone()
    if not row:
        return None
    row_dict = dict(row)
    try:
        prev_dt = datetime.fromisoformat(row_dict["recorded_at"])
        if prev_dt.tzinfo is None:
            prev_dt = prev_dt.replace(tzinfo=timezone.utc)
        age = abs((datetime.now(timezone.utc) - prev_dt).total_seconds())
    except Exception:
        return None

    if age > window_seconds:
        return None

    same_vitals = (
        row_dict["hb"] == hb
        and row_dict["bp_systolic"] == bp_systolic
        and row_dict["bp_diastolic"] == bp_diastolic
        and row_dict["temp_c"] == temp_c
        and row_dict["spo2"] == spo2
        and row_dict["symptoms_json"] == json.dumps(symptoms)
    )
    if not same_vitals:
        return None
    row_dict["symptoms"] = json.loads(row_dict.pop("symptoms_json", "[]"))
    row_dict["fired_rules"] = json.loads(row_dict.pop("fired_rules_json", "[]"))
    return row_dict


def insert_sms_packet(
    patient_token: str,
    vitals_id: int | None,
    payload: str,
    direction: str = "OUTBOUND_OFFLINE",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Store a generated <160-char SMS packet, deduplicating identical bursts within 5s."""
    init_db(db_path)
    now = utc_now_iso()
    with get_connection(db_path) as conn:
        recent = conn.execute(
            """
            SELECT * FROM sms_packets
            WHERE patient_token = ? AND payload = ? AND direction = ?
            ORDER BY id DESC LIMIT 1
            """,
            (patient_token, payload, direction),
        ).fetchone()
        if recent:
            try:
                prev_dt = datetime.fromisoformat(recent["created_at"])
                if prev_dt.tzinfo is None:
                    prev_dt = prev_dt.replace(tzinfo=timezone.utc)
                if abs((datetime.now(timezone.utc) - prev_dt).total_seconds()) <= 5:
                    existing = dict(recent)
                    existing["deduplicated"] = True
                    return existing
            except Exception:
                pass

        cur = conn.execute(
            """
            INSERT INTO sms_packets (patient_token, vitals_id, payload, char_count, direction, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (patient_token, vitals_id, payload, len(payload), direction, now),
        )
        return {
            "id": int(cur.lastrowid),
            "patient_token": patient_token,
            "vitals_id": vitals_id,
            "payload": payload,
            "char_count": len(payload),
            "direction": direction,
            "created_at": now,
        }


def list_sms_packets(limit: int = 25, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Return recent compressed SMS packets."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM sms_packets ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def list_patients_summary(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Return tokenized patient summaries paired with their latest triage record."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        patients = conn.execute("SELECT * FROM patients ORDER BY created_at DESC").fetchall()
        results: list[dict[str, Any]] = []
        for p in patients:
            p_dict = dict(p)
            latest = conn.execute(
                "SELECT * FROM vitals WHERE patient_token = ? ORDER BY id DESC LIMIT 1",
                (p_dict["patient_token"],),
            ).fetchone()
            if latest:
                latest_dict = dict(latest)
                latest_dict["symptoms"] = json.loads(latest_dict.pop("symptoms_json", "[]"))
                latest_dict["fired_rules"] = json.loads(latest_dict.pop("fired_rules_json", "[]"))
                p_dict["latest_vitals"] = latest_dict
            else:
                p_dict["latest_vitals"] = None
            results.append(p_dict)
    return results


def get_patient_timeline(patient_token: str, db_path: Path | str | None = None) -> dict[str, Any] | None:
    """Return full longitudinal timeline, SMS history, and escalations for a tokenized patient."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        patient = conn.execute(
            "SELECT * FROM patients WHERE patient_token = ?", (patient_token,)
        ).fetchone()
        if not patient:
            return None
        vitals_rows = conn.execute(
            "SELECT * FROM vitals WHERE patient_token = ? ORDER BY recorded_at ASC, id ASC",
            (patient_token,),
        ).fetchall()
        esc_rows = conn.execute(
            "SELECT * FROM escalations WHERE patient_token = ? ORDER BY id DESC",
            (patient_token,),
        ).fetchall()
        sms_rows = conn.execute(
            "SELECT * FROM sms_packets WHERE patient_token = ? ORDER BY id DESC",
            (patient_token,),
        ).fetchall()

    timeline_events = []
    for v in vitals_rows:
        vd = dict(v)
        vd["symptoms"] = json.loads(vd.pop("symptoms_json", "[]"))
        vd["fired_rules"] = json.loads(vd.pop("fired_rules_json", "[]"))
        timeline_events.append(vd)

    escalations = []
    for e in esc_rows:
        ed = dict(e)
        ed["fired_rules"] = json.loads(ed.pop("fired_rules_json", "[]"))
        escalations.append(ed)

    return {
        "patient": dict(patient),
        "timeline": timeline_events,
        "escalations": escalations,
        "sms_packets": [dict(s) for s in sms_rows],
    }
