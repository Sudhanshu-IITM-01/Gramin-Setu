"""Separated, independently testable tool-calling boundaries for Gramin-Setu.

Tools defined here:
- ocr_mcp_card_tool: local pytesseract OCR (no paid vision APIs)
- sms_fallback_encoder_tool: <160-char offline SMS payload generator
- human_doctor_escalation_tool: mandatory PHC Doctor escalation on HIGH risk
- groq_structured_extract_tool: Groq llama-3.1-8b-instant JSON extraction/translation ONLY (masked PII)
- whisper_asr_fallback_stub: clearly stubbed Whisper ASR fallback interface
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
from typing import Any

import httpx
from PIL import Image

from models import (
    get_connection,
    init_db,
    insert_sms_packet,
    mask_pii_text,
    utc_now_iso,
)
from triage_engine import HIGH_DANGER_SYMPTOMS, icmr_deterministic_triage_tool  # noqa: F401

SYMPTOM_ABBREVIATIONS: dict[str, str] = {
    "bleeding": "BLD",
    "vaginal_bleeding": "VBL",
    "convulsions": "CNV",
    "seizures": "SZR",
    "unconscious": "UNC",
    "blurred_vision": "BLR",
    "severe_headache": "SHD",
    "chest_pain": "CHP",
    "breathlessness": "BRH",
    "reduced_fetal_movement": "RFM",
    "high_fever_rigors": "HFR",
    "pedal_edema": "PED",
    "swelling": "SWL",
    "dizziness": "DIZ",
    "fever": "FEV",
    "vomiting": "VOM",
    "vomiting_diarrhea": "VDR",
    "diarrhea": "DIA",
    "fatigue": "FTG",
    "persistent_cough": "CGH",
    "weakness": "WKN",
    "abdominal_pain": "ABD",
    "joint_pain": "JNT",
    "headache": "HED",
}


def _abbreviate_symptom(symptom: str) -> str:
    """Return a crisp 3-char clinical code for a symptom without mid-word truncation."""
    norm = str(symptom).strip().lower().replace("-", "_").replace(" ", "_")
    if norm in SYMPTOM_ABBREVIATIONS:
        return SYMPTOM_ABBREVIATIONS[norm]
    parts = [p for p in norm.split("_") if p]
    if len(parts) >= 2:
        code = (parts[0][0] + "".join(p[0] for p in parts[1:]))[:3]
        if len(code) < 3 and parts[0]:
            code = (code + parts[0][1:])[:3]
        return code.upper()
    clean = "".join(ch for ch in norm if ch.isalnum())
    return (clean[:3] or "SYM").upper()


def _deterministic_regex_extract(masked_text: str) -> dict[str, Any]:
    """Fallback non-LLM regex parser when GROQ_API_KEY is not configured."""
    hb_match = re.search(r"(?i)\b(?:hb|hemoglobin|haemoglobin)\s*[:=\-]?\s*(\d{1,2}(?:\.\d{1,2})?)", masked_text)
    bp_match = re.search(r"(?i)\b(?:bp|blood\s*pressure)?\s*[:=\-]?\s*(\d{2,3})\s*/\s*(\d{2,3})\b", masked_text)
    gw_match = re.search(r"(?i)\b(?:weeks?|gw|gestation)\s*[:=\-]?\s*(\d{1,2})\b", masked_text)

    symptom_keywords = {
        "severe_headache": ["severe headache", "tez sir dard", "sir dard", "headache"],
        "blurred_vision": ["blurred vision", "dhundhla", "vision"],
        "pedal_edema": ["swelling", "edema", "oedema", "sujan", "feet swell"],
        "dizziness": ["dizziness", "dizzy", "chakkar"],
        "fever": ["fever", "bukhar"],
        "bleeding": ["bleeding", "khoon"],
        "vomiting_diarrhea": ["vomiting", "diarrhea", "loose motion", "dast", "ulti"],
        "chest_pain": ["chest pain", "seene me dard"],
        "persistent_cough": ["persistent cough", "khansi", "cough"],
        "abdominal_pain": ["abdominal pain", "stomach pain", "pet dard"],
        "joint_pain": ["joint pain", "jodo me dard"],
        "fatigue": ["fatigue", "weakness", "kamzori"],
        "breathlessness": ["breathless", "shortness of breath", "saans"],
    }
    lower = masked_text.lower()
    found_symptoms = [
        code for code, phrases in symptom_keywords.items() if any(p in lower for p in phrases)
    ]

    return {
        "hb": float(hb_match.group(1)) if hb_match else None,
        "bp_systolic": int(bp_match.group(1)) if bp_match else None,
        "bp_diastolic": int(bp_match.group(2)) if bp_match else None,
        "gestational_weeks": int(gw_match.group(1)) if gw_match else None,
        "symptoms": found_symptoms,
    }


def ocr_mcp_card_tool(
    image_bytes: bytes | None = None,
    filename: str = "mcp_card.png",
    client_ocr_text: str | None = None,
) -> dict[str, Any]:
    """Extract text from an MCP card/prescription using local pytesseract (free/local).

    If the local `tesseract` binary is absent on PATH, reports that honestly and
    accepts client-side Tesseract.js text if supplied.
    """
    tesseract_bin = shutil.which("tesseract")
    extracted_text = (client_ocr_text or "").strip()
    engine_used = "client_tesseract_js" if extracted_text else "pytesseract"

    if image_bytes and tesseract_bin and not extracted_text:
        try:
            import pytesseract  # type: ignore

            img = Image.open(io.BytesIO(image_bytes))
            extracted_text = pytesseract.image_to_string(img).strip()
            engine_used = "pytesseract"
        except Exception as exc:  # pragma: no cover - runtime binary guard
            return {
                "ok": False,
                "engine": "pytesseract",
                "tesseract_available": True,
                "filename": filename,
                "extracted_text": "",
                "error": f"pytesseract failed: {exc}",
            }
    elif image_bytes and not tesseract_bin and not extracted_text:
        return {
            "ok": False,
            "engine": "pytesseract",
            "tesseract_available": False,
            "filename": filename,
            "extracted_text": "",
            "error": (
                "Local Tesseract binary not found on PATH. "
                "Use browser-side Tesseract.js OCR or install Tesseract OCR locally."
            ),
        }

    masked_text = mask_pii_text(extracted_text)
    return {
        "ok": True,
        "engine": engine_used,
        "tesseract_available": bool(tesseract_bin),
        "filename": filename,
        "extracted_text": masked_text,
        "pii_masked": True,
    }


def groq_structured_extract_tool(
    raw_text: str,
    raw_name: str | None = None,
    raw_abdm_id: str | None = None,
    target_language: str = "en",
    mode: str = "extract",
) -> dict[str, Any]:
    """Use Groq (llama-3.1-8b-instant) strictly for JSON extraction or translation on masked text.

    HARD RULES:
    - Masks raw_name, raw_abdm_id, phone, and Aadhaar patterns BEFORE any network call.
    - Never performs medical diagnosis or risk scoring.
    - Falls back to deterministic regex parser if GROQ_API_KEY is unset or unreachable.
    """
    masked_text = mask_pii_text(raw_text, raw_name=raw_name, raw_abdm_id=raw_abdm_id)
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant").strip() or "llama-3.1-8b-instant"

    if not api_key:
        extracted = _deterministic_regex_extract(masked_text) if mode == "extract" else {
            "translated_summary": masked_text,
            "target_language": target_language,
        }
        return {
            "ok": True,
            "provider": "deterministic_regex_fallback",
            "model": "none",
            "pii_masked": True,
            "masked_input": masked_text,
            "data": extracted,
            "note": "GROQ_API_KEY not set; used local deterministic extractor (zero PII sent externally).",
        }

    if mode == "translate":
        system_prompt = (
            "You are a medical translator. Translate/summarize ONLY the already-triaged guidance provided "
            "into the requested language. Do NOT diagnose, do NOT prescribe new medicines, and return valid JSON "
            'with keys {"translated_summary": string, "target_language": string}.'
        )
        user_prompt = f"Target language: {target_language}\nAlready-triaged text: {masked_text}"
    else:
        system_prompt = (
            "You are a clinical data parser. Extract ONLY explicit measurements and symptoms from masked OCR/voice "
            "text into valid JSON with keys: "
            '{"hb": number|null, "bp_systolic": int|null, "bp_diastolic": int|null, '
            '"gestational_weeks": int|null, "symptoms": [string]}. '
            "NEVER diagnose, NEVER estimate risk, and NEVER include personal identifiers."
        )
        user_prompt = f"Masked clinical text:\n{masked_text}"

    try:
        resp = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": 0.0,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=12.0,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return {
            "ok": True,
            "provider": "groq",
            "model": model,
            "pii_masked": True,
            "masked_input": masked_text,
            "data": parsed,
        }
    except Exception as exc:
        fallback_data = _deterministic_regex_extract(masked_text) if mode == "extract" else {
            "translated_summary": masked_text,
            "target_language": target_language,
        }
        return {
            "ok": True,
            "provider": "deterministic_regex_fallback",
            "model": model,
            "pii_masked": True,
            "masked_input": masked_text,
            "data": fallback_data,
            "note": f"Groq call fell back cleanly ({exc}).",
        }


def sms_fallback_encoder_tool(
    patient_code: str,
    hb: float | None,
    bp_systolic: int | None,
    bp_diastolic: int | None,
    risk_level: str,
    symptoms: list[str] | None = None,
    persist: bool = False,
    patient_token: str | None = None,
    vitals_id: int | None = None,
    direction: str = "OUTBOUND_OFFLINE",
    db_path: str | None = None,
) -> dict[str, Any]:
    """Compress vitals and deterministic risk into a <160-character SMS payload.

    Example output: GS|ID:402|HB:7.1|BP:155/95|RISK:HIGH
    """
    clean_code = re.sub(r"[^A-Za-z0-9]", "", str(patient_code).replace("GS-", ""))[:8] or "000"
    parts = [f"GS", f"ID:{clean_code}"]
    if hb is not None:
        parts.append(f"HB:{hb:.1f}")
    if bp_systolic is not None and bp_diastolic is not None:
        parts.append(f"BP:{bp_systolic}/{bp_diastolic}")
    parts.append(f"RISK:{str(risk_level).upper()}")
    base_payload = "|".join(parts)
    payload = base_payload
    if symptoms:
        # Prioritize HIGH-danger symptoms first so critical red flags are never cut
        norm_syms = [str(s).strip().lower().replace("-", "_").replace(" ", "_") for s in symptoms if str(s).strip()]
        prioritized = sorted(
            dict.fromkeys(norm_syms),
            key=lambda s: (0 if s in HIGH_DANGER_SYMPTOMS else 1),
        )
        codes: list[str] = []
        for sym in prioritized:
            abbr = _abbreviate_symptom(sym)
            if abbr not in codes:
                candidate_codes = [*codes, abbr]
                candidate = f"{base_payload}|SYM:{','.join(candidate_codes)}"
                if len(candidate) <= 159:
                    codes = candidate_codes
                    payload = candidate
                else:
                    break

    stored = None
    if persist:
        p_tok = patient_token or f"GS-{clean_code}"
        stored = insert_sms_packet(
            patient_token=p_tok,
            vitals_id=vitals_id,
            payload=payload,
            direction=direction,
            db_path=db_path,
        )

    return {
        "payload": payload,
        "char_count": len(payload),
        "within_160_limit": len(payload) < 160,
        "stored_packet": stored,
    }


def human_doctor_escalation_tool(
    patient_token: str,
    vitals_id: int,
    triage_result: dict[str, Any],
    asr_confidence: float = 1.0,
    audio_note_stub: str = "",
    force_escalation: bool = False,
    db_path: str | None = None,
) -> dict[str, Any]:
    """Halt automation and register mandatory PHC Doctor escalation on HIGH risk."""
    if triage_result.get("risk_level") != "HIGH" and not force_escalation:
        return {
            "escalated": False,
            "automation_halted": False,
            "reason": "Escalation not required for non-HIGH risk.",
        }

    init_db(db_path)
    now = utc_now_iso()
    fired_rules = triage_result.get("fired_rules", [])
    reason = triage_result.get("clinical_summary") or "HIGH risk flag triggered mandatory PHC Doctor handover."
    stub_ref = audio_note_stub or f"audio://stub/{patient_token}/visit-{vitals_id}.wav"

    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO escalations (
                patient_token, vitals_id, risk_level, reason, fired_rules_json,
                automation_halted, asr_confidence, audio_note_stub, status, created_at
            ) VALUES (?, ?, ?, ?, ?, 1, ?, ?, 'PENDING', ?)
            """,
            (
                patient_token,
                vitals_id,
                triage_result.get("risk_level", "HIGH"),
                reason,
                json.dumps(fired_rules),
                asr_confidence,
                stub_ref,
                now,
            ),
        )
        esc_id = int(cur.lastrowid)

    return {
        "escalated": True,
        "escalation_id": esc_id,
        "patient_token": patient_token,
        "vitals_id": vitals_id,
        "risk_level": triage_result.get("risk_level", "HIGH"),
        "automation_halted": True,
        "reason": reason,
        "fired_rules": fired_rules,
        "asr_confidence": asr_confidence,
        "audio_note_stub": stub_ref,
        "status": "PENDING",
        "created_at": now,
    }


def whisper_asr_fallback_stub(language: str = "hi", audio_filename: str = "voice_note.webm") -> dict[str, Any]:
    """Clearly stubbed Whisper ASR fallback interface (not wired to a paid API)."""
    return {
        "status": "stubbed",
        "provider": "whisper_asr_fallback_stub",
        "language": language,
        "audio_filename": audio_filename,
        "transcript": "",
        "confidence": 0.0,
        "note": (
            "Whisper backend is intentionally stubbed for zero-cost deployment. "
            "Primary ASR uses browser-native Web Speech API; confidence < 0.75 triggers icon-button fallback."
        ),
    }
