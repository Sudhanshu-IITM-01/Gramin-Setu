"""Deterministic ICMR-aligned clinical triage engine.

HARD RULE: Zero LLM calls. All LOW / MODERATE / HIGH risk classifications come
strictly from explicit if/else clinical thresholds and danger-symptom rules.
"""

from __future__ import annotations

from typing import Any

HIGH_DANGER_SYMPTOMS = {
    "bleeding",
    "vaginal_bleeding",
    "convulsions",
    "seizures",
    "unconscious",
    "blurred_vision",
    "severe_headache",
    "chest_pain",
    "breathlessness",
    "reduced_fetal_movement",
    "high_fever_rigors",
}

MODERATE_SYMPTOMS = {
    "fever",
    "dizziness",
    "vomiting",
    "fatigue",
    "pedal_edema",
    "swelling",
    "persistent_cough",
    "weakness",
    "abdominal_pain",
    "headache",
}

ASR_CONFIDENCE_THRESHOLD = 0.75


def _normalize_symptoms(symptoms: list[str] | None) -> list[str]:
    """Normalize symptom tokens to lowercase snake_case without duplicates."""
    if not symptoms:
        return []
    seen: set[str] = set()
    normalized: list[str] = []
    for item in symptoms:
        token = str(item).strip().lower().replace("-", "_").replace(" ", "_")
        if token and token not in seen:
            seen.add(token)
            normalized.append(token)
    return normalized


def _rule_entry(rule_id: str, severity: str, description: str) -> dict[str, str]:
    """Build a structured rule-firing entry."""
    return {
        "rule_id": rule_id,
        "severity": severity,
        "description": description,
    }


def icmr_deterministic_triage_tool(
    hb: float | None = None,
    bp_systolic: int | None = None,
    bp_diastolic: int | None = None,
    symptoms: list[str] | None = None,
    asr_confidence: float = 1.0,
    gestational_weeks: int | None = None,
    temp_c: float | None = None,
    spo2: int | None = None,
) -> dict[str, Any]:
    """Evaluate vitals and symptoms using deterministic ICMR thresholds.

    Returns structured risk level (LOW/MODERATE/HIGH), fired rule records,
    referral destination, automation halt status, and icon-fallback flag.
    """
    norm_symptoms = _normalize_symptoms(symptoms)
    symptom_set = set(norm_symptoms)
    fired_rules: list[dict[str, str]] = []

    has_high = False
    has_moderate = False

    # --- 1. Hemoglobin (ICMR Antenatal & Primary Care Anemia Cutoffs) ---
    if hb is not None:
        if hb < 7.0:
            has_high = True
            fired_rules.append(
                _rule_entry(
                    "ICMR_SEVERE_ANEMIA",
                    "HIGH",
                    f"Hemoglobin {hb:.1f} g/dL < 7.0 g/dL threshold (severe anemia; urgent referral).",
                )
            )
        elif hb <= 7.5 and (gestational_weeks is not None or (bp_systolic is not None and bp_systolic >= 140)):
            has_high = True
            fired_rules.append(
                _rule_entry(
                    "ICMR_MATERNAL_HIGH_RISK_ANEMIA",
                    "HIGH",
                    f"Maternal Hemoglobin {hb:.1f} g/dL <= 7.5 g/dL with pregnancy/hypertensive co-factor.",
                )
            )
        elif hb < 10.0:
            has_moderate = True
            fired_rules.append(
                _rule_entry(
                    "ICMR_MODERATE_ANEMIA",
                    "MODERATE",
                    f"Hemoglobin {hb:.1f} g/dL in 7.0-9.9 g/dL range (PHC IFA/parenteral iron review).",
                )
            )
        elif hb < 11.0:
            has_moderate = True
            fired_rules.append(
                _rule_entry(
                    "ICMR_MILD_ANEMIA",
                    "MODERATE",
                    f"Hemoglobin {hb:.1f} g/dL < 11.0 g/dL threshold (mild anemia follow-up).",
                )
            )

    # --- 2. Blood Pressure & Preeclampsia Screening ---
    preeclampsia_signs = symptom_set & {"severe_headache", "blurred_vision", "pedal_edema", "swelling", "convulsions"}
    if bp_systolic is not None and bp_diastolic is not None:
        if bp_systolic >= 160 or bp_diastolic >= 110:
            has_high = True
            fired_rules.append(
                _rule_entry(
                    "ICMR_HYPERTENSIVE_CRISIS",
                    "HIGH",
                    f"BP {bp_systolic}/{bp_diastolic} mmHg >= 160/110 mmHg (severe hypertension emergency).",
                )
            )
        elif (bp_systolic >= 155 or bp_diastolic >= 95) or (
            (bp_systolic >= 140 or bp_diastolic >= 90) and bool(preeclampsia_signs)
        ):
            has_high = True
            fired_rules.append(
                _rule_entry(
                    "ICMR_PREECLAMPSIA_ALERT",
                    "HIGH",
                    f"BP {bp_systolic}/{bp_diastolic} mmHg with preeclampsia threshold/danger signs.",
                )
            )
        elif bp_systolic >= 140 or bp_diastolic >= 90:
            has_moderate = True
            fired_rules.append(
                _rule_entry(
                    "ICMR_GESTATIONAL_HTN_WATCH",
                    "MODERATE",
                    f"BP {bp_systolic}/{bp_diastolic} mmHg >= 140/90 mmHg (same-day PHC repeat check).",
                )
            )

    # --- 3. Danger Symptoms ---
    matched_high_symptoms = sorted(symptom_set & HIGH_DANGER_SYMPTOMS)
    if matched_high_symptoms:
        has_high = True
        fired_rules.append(
            _rule_entry(
                "ICMR_DANGER_SYMPTOMS",
                "HIGH",
                f"Red-flag symptom(s) present: {', '.join(matched_high_symptoms)}.",
            )
        )

    matched_mod_symptoms = sorted(symptom_set & MODERATE_SYMPTOMS)
    if matched_mod_symptoms:
        has_moderate = True
        fired_rules.append(
            _rule_entry(
                "ICMR_MODERATE_SYMPTOMS",
                "MODERATE",
                f"Clinical symptom(s) requiring PHC check: {', '.join(matched_mod_symptoms)}.",
            )
        )

    # --- 4. Oxygen Saturation & Temperature ---
    if spo2 is not None and spo2 < 92:
        has_high = True
        fired_rules.append(
            _rule_entry(
                "ICMR_HYPOXIA_CRITICAL",
                "HIGH",
                f"SpO2 {spo2}% < 92% critical oxygen threshold.",
            )
        )

    if temp_c is not None:
        if temp_c >= 39.0:
            has_high = True
            fired_rules.append(
                _rule_entry(
                    "ICMR_HIGH_FEVER",
                    "HIGH",
                    f"Temperature {temp_c:.1f} C >= 39.0 C threshold.",
                )
            )
        elif temp_c >= 38.0:
            has_moderate = True
            fired_rules.append(
                _rule_entry(
                    "ICMR_MODERATE_FEVER",
                    "MODERATE",
                    f"Temperature {temp_c:.1f} C >= 38.0 C threshold.",
                )
            )

    # --- 5. ASR Confidence Gate (< 0.75 forces icon-button fallback & verification) ---
    requires_icon_fallback = asr_confidence < ASR_CONFIDENCE_THRESHOLD
    if requires_icon_fallback:
        has_moderate = True
        fired_rules.append(
            _rule_entry(
                "ASR_LOW_CONFIDENCE_FALLBACK",
                "MODERATE",
                f"ASR confidence {asr_confidence:.2f} < {ASR_CONFIDENCE_THRESHOLD:.2f}; switch to 3 large icon buttons + TTS confirmation.",
            )
        )

    # --- 6. Final Deterministic Risk Decision ---
    if has_high:
        risk_level = "HIGH"
        referral_target = "DISTRICT_HOSPITAL"
        automation_halted = True
        mandatory_escalation = True
        followup_hours = 4
        clinical_summary = (
            "HIGH RISK: Automation halted. Mandatory PHC/District Hospital doctor handover required immediately."
        )
    elif has_moderate:
        risk_level = "MODERATE"
        referral_target = "PHC"
        automation_halted = False
        mandatory_escalation = False
        followup_hours = 24
        clinical_summary = (
            "MODERATE RISK: Schedule PHC review within 24 hours; verify low-confidence symptoms if flagged."
        )
    else:
        risk_level = "LOW"
        referral_target = "HOME_ASHA"
        automation_halted = False
        mandatory_escalation = False
        followup_hours = 24
        fired_rules.append(
            _rule_entry(
                "ICMR_ROUTINE_NORMAL",
                "LOW",
                "All vitals within normal ICMR primary-care thresholds; no danger symptoms reported.",
            )
        )
        clinical_summary = "LOW RISK: Routine ASHA home care and automated 24-hour follow-up check."

    return {
        "risk_level": risk_level,
        "fired_rules": fired_rules,
        "fired_rule_ids": [r["rule_id"] for r in fired_rules],
        "referral_target": referral_target,
        "automation_halted": automation_halted,
        "mandatory_escalation": mandatory_escalation,
        "requires_icon_fallback": requires_icon_fallback,
        "asr_confidence": round(float(asr_confidence), 3),
        "followup_hours": followup_hours,
        "clinical_summary": clinical_summary,
        "normalized_symptoms": norm_symptoms,
        "engine": "icmr_deterministic_v1_no_llm",
    }
