"""Pytest suite verifying the deterministic ICMR triage engine on the 3 seeded cases."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from seed_data import SEED_CASES
from tools import sms_fallback_encoder_tool
from triage_engine import icmr_deterministic_triage_tool


def _case_by_name(name: str) -> dict:
    return next(c for c in SEED_CASES if c["case_name"] == name)


def test_seeded_case_1_normal_antenatal_returns_low_risk() -> None:
    """Case 1: Normal vitals and high ASR confidence must return LOW risk."""
    case = _case_by_name("normal_antenatal")
    result = icmr_deterministic_triage_tool(
        hb=case["hb"],
        bp_systolic=case["bp_systolic"],
        bp_diastolic=case["bp_diastolic"],
        symptoms=case["symptoms"],
        asr_confidence=case["asr_confidence"],
        gestational_weeks=case["gestational_weeks"],
        temp_c=case["temp_c"],
        spo2=case["spo2"],
    )

    assert result["risk_level"] == "LOW"
    assert result["mandatory_escalation"] is False
    assert result["automation_halted"] is False
    assert result["requires_icon_fallback"] is False
    assert "ICMR_ROUTINE_NORMAL" in result["fired_rule_ids"]


def test_seeded_case_2_high_risk_preeclampsia_anemia_returns_high_risk() -> None:
    """Case 2: Severe maternal anemia + preeclampsia must return HIGH risk and halt automation."""
    case = _case_by_name("high_risk_preeclampsia_anemia")
    result = icmr_deterministic_triage_tool(
        hb=case["hb"],
        bp_systolic=case["bp_systolic"],
        bp_diastolic=case["bp_diastolic"],
        symptoms=case["symptoms"],
        asr_confidence=case["asr_confidence"],
        gestational_weeks=case["gestational_weeks"],
        temp_c=case["temp_c"],
        spo2=case["spo2"],
    )

    assert result["risk_level"] == "HIGH"
    assert result["mandatory_escalation"] is True
    assert result["automation_halted"] is True
    assert result["referral_target"] == "DISTRICT_HOSPITAL"
    assert "ICMR_PREECLAMPSIA_ALERT" in result["fired_rule_ids"]
    assert "ICMR_MATERNAL_HIGH_RISK_ANEMIA" in result["fired_rule_ids"]

    sms = sms_fallback_encoder_tool(
        patient_code=case["short_code"],
        hb=case["hb"],
        bp_systolic=case["bp_systolic"],
        bp_diastolic=case["bp_diastolic"],
        risk_level=result["risk_level"],
    )
    assert sms["payload"] == "GS|ID:402|HB:7.1|BP:155/95|RISK:HIGH"
    assert sms["within_160_limit"] is True


def test_seeded_case_3_low_asr_confidence_returns_moderate_and_icon_fallback() -> None:
    """Case 3: ASR confidence < 0.75 must return MODERATE risk and trigger icon-button fallback."""
    case = _case_by_name("low_asr_confidence_uncertain")
    result = icmr_deterministic_triage_tool(
        hb=case["hb"],
        bp_systolic=case["bp_systolic"],
        bp_diastolic=case["bp_diastolic"],
        symptoms=case["symptoms"],
        asr_confidence=case["asr_confidence"],
        gestational_weeks=case["gestational_weeks"],
        temp_c=case["temp_c"],
        spo2=case["spo2"],
    )

    assert result["risk_level"] == "MODERATE"
    assert result["requires_icon_fallback"] is True
    assert "ASR_LOW_CONFIDENCE_FALLBACK" in result["fired_rule_ids"]
    assert result["referral_target"] == "PHC"
