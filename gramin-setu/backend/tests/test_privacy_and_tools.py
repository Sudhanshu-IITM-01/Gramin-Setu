"""Pytest suite verifying PII masking before LLM calls, consent enforcement, and hard SQLite purge."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main
import models
import tools


def test_pii_is_masked_before_groq_llm_call(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify raw name, ABDM ID, and phone never appear in outbound Groq payload."""
    captured_payload: dict = {}

    class DummyResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "hb": 7.1,
                                    "bp_systolic": 155,
                                    "bp_diastolic": 95,
                                    "gestational_weeks": 28,
                                    "symptoms": ["severe_headache"],
                                }
                            )
                        }
                    }
                ]
            }

    def fake_post(url: str, headers: dict, json: dict, timeout: float) -> DummyResp:  # noqa: A002
        captured_payload.update(json)
        return DummyResp()

    monkeypatch.setenv("GROQ_API_KEY", "test-key-masked-check")
    monkeypatch.setattr(tools.httpx, "post", fake_post)

    res = tools.groq_structured_extract_tool(
        raw_text="Name: Kavita Devi, ABDM: 14-2233-4455-6677, Phone: 9876543210, HB: 7.1, BP: 155/95, severe headache",
        raw_name="Kavita Devi",
        raw_abdm_id="14-2233-4455-6677",
    )

    sent_user_msg = captured_payload["messages"][1]["content"]
    assert "Kavita" not in sent_user_msg
    assert "Devi" not in sent_user_msg
    assert "14-2233-4455-6677" not in sent_user_msg
    assert "9876543210" not in sent_user_msg
    assert res["pii_masked"] is True
    assert res["data"]["hb"] == 7.1


def test_triage_rejects_missing_or_revoked_consent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify consent is strictly enforced before any clinical capture."""
    db_file = tmp_path / "test_consent.db"
    monkeypatch.setenv("GRAMIN_SETU_DB_PATH", str(db_file))
    models.init_db(db_file)

    with pytest.raises(HTTPException) as exc_info:
        main.ingest_and_triage(
            main.TriageRequest(
                consent_token="CONSENT-INVALID",
                hb=11.0,
                bp_systolic=120,
                bp_diastolic=80,
                symptoms=[],
            )
        )
    assert exc_info.value.status_code == 403


def test_revoke_consent_and_purge_deletes_all_sqlite_rows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify Revoke Consent & Purge PII actually removes rows across all 5 SQLite tables."""
    db_file = tmp_path / "test_purge.db"
    monkeypatch.setenv("GRAMIN_SETU_DB_PATH", str(db_file))
    models.init_db(db_file)

    consent = models.create_consent_record(
        language="hi",
        short_code="488",
        raw_abdm_id="14-9999-8888-7777",
        db_path=db_file,
    )
    outcome = main.ingest_and_triage(
        main.TriageRequest(
            consent_token=consent["consent_token"],
            hb=6.8,
            bp_systolic=160,
            bp_diastolic=100,
            symptoms=["severe_headache"],
            generate_sms=True,
        )
    )
    assert outcome["escalation"] is not None

    purge_res = models.revoke_consent_and_purge(consent["consent_token"], db_path=db_file)
    assert purge_res["purged"] is True
    assert purge_res["deleted_rows"] == {
        "escalations": 1,
        "sms_packets": 1,
        "vitals": 1,
        "patients": 1,
        "consent_log": 1,
    }

    with models.get_connection(db_file) as conn:
        for table in ("consent_log", "patients", "vitals", "escalations", "sms_packets"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert count == 0


def test_sms_encoder_prioritizes_critical_symptoms_and_abbreviates_cleanly() -> None:
    """Verify HIGH-risk symptoms are prioritized, abbreviated (no mid-word cut), and stay <160 chars."""
    sms_402 = tools.sms_fallback_encoder_tool(
        patient_code="402",
        hb=7.1,
        bp_systolic=155,
        bp_diastolic=95,
        risk_level="HIGH",
        symptoms=["pedal_edema", "severe_headache", "blurred_vision"],
    )
    assert sms_402["payload"] == "GS|ID:402|HB:7.1|BP:155/95|RISK:HIGH|SYM:SHD,BLR,PED"
    assert sms_402["within_160_limit"] is True

    # Even with many symptoms, critical red flags appear first and no token is cut mid-word
    many_symptoms = [f"mild_symptom_{i}" for i in range(40)] + ["bleeding", "convulsions"]
    sms_long = tools.sms_fallback_encoder_tool(
        patient_code="499",
        hb=6.5,
        bp_systolic=165,
        bp_diastolic=105,
        risk_level="HIGH",
        symptoms=many_symptoms,
    )
    assert sms_long["within_160_limit"] is True
    assert "|SYM:BLD,CNV" in sms_long["payload"]
    assert not sms_long["payload"].endswith("_")


def test_vercel_db_path_and_cold_start_auto_seed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify VERCEL env selects /tmp/gramin_setu.db and empty DB auto-seeds on startup."""
    monkeypatch.delenv("GRAMIN_SETU_DB_PATH", raising=False)
    monkeypatch.setenv("VERCEL", "1")
    assert models.get_db_path().as_posix() == "/tmp/gramin_setu.db"

    cold_db = tmp_path / "cold_start.db"
    monkeypatch.setenv("GRAMIN_SETU_DB_PATH", str(cold_db))
    main.ensure_seeded_on_startup()

    with models.get_connection(cold_db) as conn:
        count = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
    assert count == 3

