"""Idempotent seeder for 3 synthetic Gramin-Setu benchmark cases."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from models import (
    create_consent_record,
    init_db,
    insert_vitals_record,
    revoke_consent_and_purge,
)
from tools import human_doctor_escalation_tool, sms_fallback_encoder_tool
from triage_engine import icmr_deterministic_triage_tool

SEED_CASES: list[dict[str, Any]] = [
    {
        "case_name": "normal_antenatal",
        "short_code": "401",
        "consent_token": "CONSENT-401-SEED",
        "language": "hi",
        "age_band": "20-29",
        "gestational_weeks": 22,
        "hb": 11.8,
        "bp_systolic": 116,
        "bp_diastolic": 74,
        "temp_c": 36.8,
        "spo2": 98,
        "symptoms": [],
        "asr_confidence": 0.94,
        "input_mode": "voice",
        "expected_risk": "LOW",
    },
    {
        "case_name": "high_risk_preeclampsia_anemia",
        "short_code": "402",
        "consent_token": "CONSENT-402-SEED",
        "language": "te",
        "age_band": "20-29",
        "gestational_weeks": 28,
        "hb": 7.1,
        "bp_systolic": 155,
        "bp_diastolic": 95,
        "temp_c": 37.2,
        "spo2": 96,
        "symptoms": ["severe_headache", "blurred_vision", "pedal_edema"],
        "asr_confidence": 0.91,
        "input_mode": "ocr",
        "expected_risk": "HIGH",
    },
    {
        "case_name": "low_asr_confidence_uncertain",
        "short_code": "403",
        "consent_token": "CONSENT-403-SEED",
        "language": "or",
        "age_band": "30-39",
        "gestational_weeks": 18,
        "hb": 10.4,
        "bp_systolic": 128,
        "bp_diastolic": 82,
        "temp_c": 37.1,
        "spo2": 97,
        "symptoms": ["dizziness"],
        "asr_confidence": 0.58,
        "input_mode": "icon_buttons",
        "expected_risk": "MODERATE",
    },
]


def seed_database(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Reset and insert the 3 synthetic cases into SQLite."""
    init_db(db_path)
    seeded_summary: list[dict[str, Any]] = []

    for case in SEED_CASES:
        # Cleanly purge prior seed record for idempotency
        revoke_consent_and_purge(case["consent_token"], db_path=db_path)

        consent = create_consent_record(
            language=case["language"],
            short_code=case["short_code"],
            age_band=case["age_band"],
            gestational_weeks=case["gestational_weeks"],
            explicit_consent_token=case["consent_token"],
            db_path=db_path,
        )
        patient_token = consent["patient_token"]

        # Add an earlier baseline visit for GS-402 so timeline demonstrates progression
        if case["short_code"] == "402":
            prior_triage = icmr_deterministic_triage_tool(
                hb=8.4,
                bp_systolic=132,
                bp_diastolic=84,
                symptoms=["fatigue"],
                asr_confidence=0.89,
                gestational_weeks=26,
            )
            prior_ts = (datetime.now(timezone.utc) - timedelta(days=14)).replace(microsecond=0).isoformat()
            insert_vitals_record(
                patient_token=patient_token,
                consent_token=case["consent_token"],
                hb=8.4,
                bp_systolic=132,
                bp_diastolic=84,
                temp_c=36.9,
                spo2=98,
                symptoms=prior_triage["normalized_symptoms"],
                asr_confidence=0.89,
                input_mode="voice",
                triage_result=prior_triage,
                source_channel="asha_app",
                recorded_at=prior_ts,
                db_path=db_path,
            )

        triage = icmr_deterministic_triage_tool(
            hb=case["hb"],
            bp_systolic=case["bp_systolic"],
            bp_diastolic=case["bp_diastolic"],
            symptoms=case["symptoms"],
            asr_confidence=case["asr_confidence"],
            gestational_weeks=case["gestational_weeks"],
            temp_c=case["temp_c"],
            spo2=case["spo2"],
        )

        vitals_id = insert_vitals_record(
            patient_token=patient_token,
            consent_token=case["consent_token"],
            hb=case["hb"],
            bp_systolic=case["bp_systolic"],
            bp_diastolic=case["bp_diastolic"],
            temp_c=case["temp_c"],
            spo2=case["spo2"],
            symptoms=triage["normalized_symptoms"],
            asr_confidence=case["asr_confidence"],
            input_mode=case["input_mode"],
            triage_result=triage,
            source_channel="seeded_demo",
            db_path=db_path,
        )

        sms = sms_fallback_encoder_tool(
            patient_code=case["short_code"],
            hb=case["hb"],
            bp_systolic=case["bp_systolic"],
            bp_diastolic=case["bp_diastolic"],
            risk_level=triage["risk_level"],
            symptoms=triage["normalized_symptoms"],
            persist=True,
            patient_token=patient_token,
            vitals_id=vitals_id,
            db_path=db_path,
        )

        esc = None
        if triage["mandatory_escalation"]:
            esc = human_doctor_escalation_tool(
                patient_token=patient_token,
                vitals_id=vitals_id,
                triage_result=triage,
                asr_confidence=case["asr_confidence"],
                db_path=db_path,
            )

        seeded_summary.append(
            {
                "case_name": case["case_name"],
                "patient_token": patient_token,
                "risk_level": triage["risk_level"],
                "sms_payload": sms["payload"],
                "escalated": bool(esc),
            }
        )

    return seeded_summary


if __name__ == "__main__":
    results = seed_database()
    for row in results:
        print(
            f"Seeded {row['case_name']} -> {row['patient_token']} | "
            f"RISK={row['risk_level']} | ESCALATED={row['escalated']} | SMS={row['sms_payload']}"
        )
