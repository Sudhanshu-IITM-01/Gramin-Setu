"""FastAPI application for Gramin-Setu backend core."""

from __future__ import annotations

import json
import os
import shutil
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

# Ensure sibling backend modules resolve whether invoked as `main:app` or `backend.main:app`
_BACKEND_DIR = Path(__file__).resolve().parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator, model_validator

from models import (
    create_consent_record,
    find_recent_duplicate_vitals,
    get_active_consent,
    get_connection,
    get_db_path,
    get_patient_timeline,
    init_db,
    insert_vitals_record,
    list_patients_summary,
    list_sms_packets,
    mask_pii_text,
    revoke_consent_and_purge,
    utc_now_iso,
)
from seed_data import seed_database
from tools import (
    groq_structured_extract_tool,
    human_doctor_escalation_tool,
    ocr_mcp_card_tool,
    sms_fallback_encoder_tool,
    whisper_asr_fallback_stub,
)
from triage_engine import icmr_deterministic_triage_tool

_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
if _ENV_FILE.exists():
    try:
        from dotenv import load_dotenv

        load_dotenv(_ENV_FILE)
    except ImportError:
        pass

LOCALIZED_REFERRAL_GUIDANCE: dict[str, dict[str, str]] = {
    "HIGH": {
        "en": "URGENT: High-risk maternal/primary alert. Do NOT stay home. Proceed immediately to PHC / District Hospital for doctor handover.",
        "hi": "तत्काल चेतावनी: उच्च जोखिम। घर पर न रुकें। तुरंत पीएचसी या जिला अस्पताल जाएं — डॉक्टर को सूचना भेज दी गई है।",
        "te": "అత్యవసర హెచ్చరిక: అధిక ప్రమాదం. ఇంట్లో ఉండకండి. వెంటనే PHC లేదా జిల్లా ఆసుపత్రికి వెళ్లండి.",
        "or": "ଜରୁରୀ ସୂଚନା: ଉଚ୍ଚ ବିପଦ। ଘରେ ରୁହନ୍ତୁ ନାହିଁ। ତୁରନ୍ତ PHC କିମ୍ବା ଜିଲ୍ଲା ହସ୍ପିଟାଲକୁ ଯାଆନ୍ତୁ।",
    },
    "MODERATE": {
        "en": "MODERATE RISK: Visit your nearest PHC within 24 hours for checkup and follow-up.",
        "hi": "मध्यम जोखिम: 24 घंटे के भीतर नजदीकी पीएचसी में जांच कराएं।",
        "te": "మధ్యస్థ ప్రమాదం: 24 గంటల్లో సమీప PHCలో పరీక్ష చేయించుకోండి.",
        "or": "ମଧ୍ୟମ ବିପଦ: ୨୪ ଘଣ୍ଟା ମଧ୍ୟରେ ନିକଟସ୍ଥ PHC ରେ ପରୀକ୍ଷା କରାନ୍ତୁ।",
    },
    "LOW": {
        "en": "LOW RISK: Routine ASHA home care, iron/folic adherence, and 24-hour check-in scheduled.",
        "hi": "कम जोखिम: सामान्य आशा देखभाल जारी रखें। 24 घंटे बाद पुनः जांच निर्धारित है।",
        "te": "తక్కువ ప్రమాదం: సాధారణ ఆశా సంరక్షణ కొనసాగించండి. 24 గంటల్లో తదుపరి పరిశీలన ఉంది.",
        "or": "କମ୍ ବିପଦ: ସାଧାରଣ ଆଶା ଯତ୍ନ ଜାରି ରଖନ୍ତୁ। ୨୪ ଘଣ୍ଟା ପରେ ପୁନଃ ଯାଞ୍ଚ ହେବ।",
    },
}


# ---------------------------------------------------------------------------
# Pydantic Request Models
# ---------------------------------------------------------------------------
class ConsentRequest(BaseModel):
    verbal_confirmed: bool = True
    language: str = "hi"
    short_code: str | None = None
    raw_name: str | None = Field(default=None, description="Accepted only to mask/discard; never persisted.")
    raw_abdm_id: str | None = Field(default=None, description="Hashed only; raw ID never persisted.")
    patient_type: str = "general"
    age: int | None = Field(default=None, ge=0, le=120)
    age_band: str = "20-29"
    gestational_weeks: int | None = None


class ExtractRequest(BaseModel):
    raw_text: str
    raw_name: str | None = None
    raw_abdm_id: str | None = None
    target_language: str = "en"
    mode: str = "extract"


class TriageRequest(BaseModel):
    consent_token: str
    patient_type: str | None = None
    age: int | None = Field(default=None, ge=0, le=120)
    hb: float | None = Field(default=None, ge=3.0, le=20.0)
    bp_systolic: int | None = Field(default=None, ge=60, le=250)
    bp_diastolic: int | None = Field(default=None, ge=40, le=150)
    temp_c: float | None = Field(default=None, ge=34.0, le=43.0)
    spo2: int | None = Field(default=None, ge=0, le=100)
    gestational_weeks: int | None = Field(default=None, ge=1, le=42)
    symptoms: list[str] = Field(default_factory=list)
    asr_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    input_mode: str = "voice"
    source_channel: str = "asha_app"
    language: str = "hi"
    offline_mode: bool = False
    generate_sms: bool = False
    force_high_risk_drill: bool = False

    @field_validator("offline_mode", "generate_sms", "force_high_risk_drill", mode="before")
    @classmethod
    def parse_strict_bool(cls, value: Any) -> bool:
        """Prevent non-empty strings like 'false' from ever evaluating truthy."""
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            norm = value.strip().lower()
            if norm in {"false", "0", "no", ""}:
                return False
            if norm in {"true", "1", "yes"}:
                return True
        if isinstance(value, (int, float)):
            return bool(value)
        raise ValueError(f"Invalid boolean value: {value!r}")

    @model_validator(mode="after")
    def validate_bp_order(self) -> "TriageRequest":
        if (
            self.bp_systolic is not None
            and self.bp_diastolic is not None
            and self.bp_diastolic >= self.bp_systolic
        ):
            raise ValueError("bp_diastolic must be less than bp_systolic.")
        return self


class OfflineSyncItem(BaseModel):
    consent_token: str
    verbal_confirmed: bool = True
    short_code: str | None = None
    language: str = "hi"
    patient_type: str | None = None
    age: int | None = Field(default=None, ge=0, le=120)
    hb: float | None = Field(default=None, ge=3.0, le=20.0)
    bp_systolic: int | None = Field(default=None, ge=60, le=250)
    bp_diastolic: int | None = Field(default=None, ge=40, le=150)
    temp_c: float | None = Field(default=None, ge=34.0, le=43.0)
    spo2: int | None = Field(default=None, ge=0, le=100)
    gestational_weeks: int | None = Field(default=None, ge=1, le=42)
    symptoms: list[str] = Field(default_factory=list)
    asr_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    input_mode: str = "offline_sync"
    recorded_at: str | None = None


class SyncRequest(BaseModel):
    items: list[OfflineSyncItem]


class SmsEncodeRequest(BaseModel):
    patient_code: str
    hb: float | None = None
    bp_systolic: int | None = None
    bp_diastolic: int | None = None
    risk_level: str = "LOW"
    symptoms: list[str] = Field(default_factory=list)
    persist: bool = True
    patient_token: str | None = None
    vitals_id: int | None = None
    offline_mode: bool = False


class EscalationCreateRequest(BaseModel):
    patient_token: str
    vitals_id: int = 0
    reason: str = "Manual or drill HIGH-risk escalation to PHC Doctor"
    asr_confidence: float = 1.0
    force_escalation: bool = True


class EscalationAcceptRequest(BaseModel):
    doctor_name: str = "Dr. PHC Duty Officer"


class IvrStepRequest(BaseModel):
    session_id: str = "ivr-demo"
    step: int = 0
    dtmf_digit: str | None = None
    language: str = "hi"
    short_code: str = "405"
    answers: dict[str, str] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# FastAPI Lifecycle & App
# ---------------------------------------------------------------------------
def ensure_seeded_on_startup() -> None:
    """Ensure SQLite schema exists and auto-seed on cold start when patients table is empty."""
    db_path = get_db_path()
    init_db(db_path)
    if db_path.exists():
        with get_connection(db_path) as conn:
            patient_count = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        if patient_count == 0:
            seed_database(db_path=db_path)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and auto-seed on every cold start if patients table is empty."""
    ensure_seeded_on_startup()
    yield


app = FastAPI(
    title="Gramin-Setu API",
    description="Offline-first, deterministic ICMR rural triage & PHC handover backend.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _process_triage_submission(
    consent: dict[str, Any],
    payload: TriageRequest | OfflineSyncItem,
    source_channel: str,
    offline_mode: bool = False,
    generate_sms: bool = False,
    force_high_risk_drill: bool = False,
) -> dict[str, Any]:
    """Shared deterministic triage -> SQLite -> SMS -> Escalation pipeline."""
    patient_token = consent["patient_token"]
    consent_token = consent["consent_token"]

    resolved_type = payload.patient_type
    resolved_age = payload.age
    if resolved_type is None or resolved_age is None:
        with get_connection() as conn:
            p_row = conn.execute(
                "SELECT patient_type, age FROM patients WHERE patient_token = ?", (patient_token,)
            ).fetchone()
        if p_row:
            if resolved_type is None:
                resolved_type = p_row["patient_type"]
            if resolved_age is None:
                resolved_age = p_row["age"]
    resolved_type = resolved_type if resolved_type in {"general", "pregnancy", "elderly"} else "pregnancy"
    clean_gw = payload.gestational_weeks if resolved_type == "pregnancy" else None

    triage_result = icmr_deterministic_triage_tool(
        hb=payload.hb,
        bp_systolic=payload.bp_systolic,
        bp_diastolic=payload.bp_diastolic,
        symptoms=payload.symptoms,
        asr_confidence=payload.asr_confidence,
        gestational_weeks=clean_gw,
        temp_c=payload.temp_c,
        spo2=payload.spo2,
        patient_type=resolved_type,
        age=resolved_age,
    )

    if force_high_risk_drill and triage_result["risk_level"] != "HIGH":
        triage_result["risk_level"] = "HIGH"
        triage_result["referral_target"] = "DISTRICT_HOSPITAL"
        triage_result["automation_halted"] = True
        triage_result["mandatory_escalation"] = True
        triage_result["followup_hours"] = 4
        triage_result["fired_rules"].append(
            {
                "rule_id": "DRILL_HIGH_RISK_OVERRIDE",
                "severity": "HIGH",
                "description": "Failure drill triggered mandatory HIGH-risk escalation halt.",
            }
        )
        triage_result["fired_rule_ids"].append("DRILL_HIGH_RISK_OVERRIDE")
        triage_result["clinical_summary"] = (
            "HIGH RISK (DRILL): Automation halted. Mandatory PHC Doctor handover triggered."
        )

    lang = payload.language if payload.language in {"en", "hi", "te", "or"} else "en"
    local_guidance = LOCALIZED_REFERRAL_GUIDANCE[triage_result["risk_level"]][lang]

    # Idempotency guard: ignore identical rapid re-submissions within 5 seconds
    recent_dup = None
    if not force_high_risk_drill and source_channel != "seeded_demo":
        recent_dup = find_recent_duplicate_vitals(
            patient_token=patient_token,
            hb=payload.hb,
            bp_systolic=payload.bp_systolic,
            bp_diastolic=payload.bp_diastolic,
            temp_c=payload.temp_c,
            spo2=payload.spo2,
            symptoms=triage_result["normalized_symptoms"],
        )

    if recent_dup:
        existing_vitals_id = int(recent_dup["id"])
        with get_connection() as conn:
            esc_row = conn.execute(
                "SELECT * FROM escalations WHERE vitals_id = ? ORDER BY id DESC LIMIT 1",
                (existing_vitals_id,),
            ).fetchone()
            sms_row = conn.execute(
                "SELECT * FROM sms_packets WHERE vitals_id = ? ORDER BY id DESC LIMIT 1",
                (existing_vitals_id,),
            ).fetchone()
        existing_esc = None
        if esc_row:
            existing_esc = dict(esc_row)
            existing_esc["escalation_id"] = existing_esc["id"]
            existing_esc["fired_rules"] = json.loads(existing_esc.pop("fired_rules_json", "[]"))
        existing_sms = {"payload": sms_row["payload"], "char_count": sms_row["char_count"], "stored_packet": dict(sms_row)} if sms_row else None
        return {
            "patient_token": patient_token,
            "consent_token": consent_token,
            "vitals_id": existing_vitals_id,
            "triage": triage_result,
            "localized_guidance": local_guidance,
            "sms_packet": existing_sms,
            "escalation": existing_esc,
            "followup_hours": triage_result["followup_hours"],
            "deduplicated": True,
        }

    vitals_id = insert_vitals_record(
        patient_token=patient_token,
        consent_token=consent_token,
        hb=payload.hb,
        bp_systolic=payload.bp_systolic,
        bp_diastolic=payload.bp_diastolic,
        temp_c=payload.temp_c,
        spo2=payload.spo2,
        symptoms=triage_result["normalized_symptoms"],
        asr_confidence=payload.asr_confidence,
        input_mode=payload.input_mode,
        triage_result=triage_result,
        source_channel=source_channel,
        recorded_at=getattr(payload, "recorded_at", None),
    )

    sms_packet = None
    # Risk level is always independent of online/offline state; offline_mode only controls SMS/queue output & label.
    if offline_mode or generate_sms or source_channel == "offline_sync":
        if offline_mode:
            sms_direction = "QUEUED_OFFLINE_SMS"
        elif source_channel == "offline_sync":
            sms_direction = "SYNCED_OFFLINE_SMS"
        elif source_channel == "vani_swasthya_ivr":
            sms_direction = "QUEUED_IVR_SMS"
        else:
            sms_direction = "OUTBOUND_ONLINE_SMS"

        sms_packet = sms_fallback_encoder_tool(
            patient_code=patient_token.replace("GS-", ""),
            hb=payload.hb,
            bp_systolic=payload.bp_systolic,
            bp_diastolic=payload.bp_diastolic,
            risk_level=triage_result["risk_level"],
            symptoms=triage_result["normalized_symptoms"],
            persist=True,
            patient_token=patient_token,
            vitals_id=vitals_id,
            direction=sms_direction,
        )

    escalation = None
    if triage_result["mandatory_escalation"]:
        escalation = human_doctor_escalation_tool(
            patient_token=patient_token,
            vitals_id=vitals_id,
            triage_result=triage_result,
            asr_confidence=payload.asr_confidence,
        )

    return {
        "patient_token": patient_token,
        "consent_token": consent_token,
        "vitals_id": vitals_id,
        "triage": triage_result,
        "localized_guidance": local_guidance,
        "sms_packet": sms_packet,
        "escalation": escalation,
        "followup_hours": triage_result["followup_hours"],
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Return service readiness, free-tier component flags, and DB row counts."""
    init_db()
    with get_connection() as conn:
        patient_count = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        escalation_count = conn.execute("SELECT COUNT(*) FROM escalations WHERE status = 'PENDING'").fetchone()[0]
    return {
        "status": "ok",
        "service": "gramin-setu",
        "tesseract_binary_available": bool(shutil.which("tesseract")),
        "groq_configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "patients_count": patient_count,
        "pending_escalations": escalation_count,
        "timestamp": utc_now_iso(),
    }


@app.post("/api/consent")
def capture_consent(req: ConsentRequest) -> dict[str, Any]:
    """Log verbal consent with timestamp and tokenized patient ID before any PII capture."""
    if not req.verbal_confirmed:
        raise HTTPException(
            status_code=400,
            detail="Verbal consent confirmation is mandatory before capturing any patient data.",
        )
    record = create_consent_record(
        language=req.language,
        short_code=req.short_code,
        raw_abdm_id=req.raw_abdm_id,
        patient_type=req.patient_type,
        age=req.age,
        age_band=req.age_band,
        gestational_weeks=req.gestational_weeks,
    )
    return {
        **record,
        "pii_note": "Raw name/ABDM ID masked and excluded from SQLite persistence.",
    }


@app.get("/api/consent/{consent_token}")
def check_consent(consent_token: str) -> dict[str, Any]:
    """Verify whether a consent token is currently active."""
    row = get_active_consent(consent_token)
    if not row:
        raise HTTPException(status_code=404, detail="Consent token not found or already revoked.")
    return row


@app.delete("/api/consent/{consent_token}")
def revoke_and_purge_consent(consent_token: str) -> dict[str, Any]:
    """Revoke consent and hard-delete all linked patient, vitals, SMS, and escalation rows from SQLite."""
    result = revoke_consent_and_purge(consent_token)
    if not result["purged"]:
        raise HTTPException(status_code=404, detail="No matching consent or patient token found to purge.")
    return result


@app.post("/api/ocr")
async def ocr_mcp_card(
    file: UploadFile | None = File(default=None),
    client_ocr_text: str = Form(default=""),
    raw_name: str = Form(default=""),
    raw_abdm_id: str = Form(default=""),
    target_language: str = Form(default="en"),
) -> dict[str, Any]:
    """Run local OCR (pytesseract or client Tesseract.js text), mask PII, and extract structured JSON."""
    image_bytes = await file.read() if file is not None else None
    filename = file.filename if file is not None and file.filename else "mcp_card.png"

    ocr_result = ocr_mcp_card_tool(
        image_bytes=image_bytes,
        filename=filename,
        client_ocr_text=client_ocr_text,
    )
    masked_ocr_text = mask_pii_text(
        ocr_result.get("extracted_text", ""),
        raw_name=raw_name or None,
        raw_abdm_id=raw_abdm_id or None,
    )
    extraction = (
        groq_structured_extract_tool(
            raw_text=masked_ocr_text,
            raw_name=raw_name or None,
            raw_abdm_id=raw_abdm_id or None,
            target_language=target_language,
            mode="extract",
        )
        if masked_ocr_text
        else {"ok": False, "provider": "none", "data": {}}
    )
    return {
        "ocr": {**ocr_result, "extracted_text": masked_ocr_text},
        "structured_extraction": extraction,
    }


@app.post("/api/extract")
def extract_masked_json(req: ExtractRequest) -> dict[str, Any]:
    """Mask PII and invoke Groq (or deterministic fallback) for JSON extraction/translation only."""
    return groq_structured_extract_tool(
        raw_text=req.raw_text,
        raw_name=req.raw_name,
        raw_abdm_id=req.raw_abdm_id,
        target_language=req.target_language,
        mode=req.mode,
    )


@app.post("/api/triage")
def ingest_and_triage(req: TriageRequest) -> dict[str, Any]:
    """Enforce active consent, run deterministic ICMR triage, store vitals, and escalate if HIGH."""
    consent = get_active_consent(req.consent_token)
    if not consent:
        raise HTTPException(
            status_code=403,
            detail="Active verbal consent token required before vitals capture or triage.",
        )
    return _process_triage_submission(
        consent=consent,
        payload=req,
        source_channel=req.source_channel,
        offline_mode=req.offline_mode,
        generate_sms=req.generate_sms,
        force_high_risk_drill=req.force_high_risk_drill,
    )


@app.post("/api/vitals")
def ingest_vitals_alias(req: TriageRequest) -> dict[str, Any]:
    """Alias endpoint for vitals ingestion + deterministic triage."""
    return ingest_and_triage(req)


@app.post("/api/sync")
def sync_offline_queue(req: SyncRequest) -> dict[str, Any]:
    """Sync queued offline assessments into SQLite with deterministic triage and SMS generation."""
    synced: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for idx, item in enumerate(req.items):
        consent = get_active_consent(item.consent_token)
        if not consent:
            if not item.verbal_confirmed:
                rejected.append({"index": idx, "reason": "Missing verbal consent confirmation."})
                continue
            consent = create_consent_record(
                language=item.language,
                short_code=item.short_code,
                patient_type=item.patient_type or "general",
                age=item.age,
                gestational_weeks=item.gestational_weeks,
                explicit_consent_token=item.consent_token,
            )

        result = _process_triage_submission(
            consent=consent,
            payload=item,
            source_channel="offline_sync",
            generate_sms=True,
        )
        synced.append(result)

    return {
        "synced_count": len(synced),
        "rejected_count": len(rejected),
        "synced": synced,
        "rejected": rejected,
    }


@app.post("/api/sms/encode")
def encode_sms_payload(req: SmsEncodeRequest) -> dict[str, Any]:
    """Generate (and optionally persist) a <160-char SMS packet."""
    return sms_fallback_encoder_tool(
        patient_code=req.patient_code,
        hb=req.hb,
        bp_systolic=req.bp_systolic,
        bp_diastolic=req.bp_diastolic,
        risk_level=req.risk_level,
        symptoms=req.symptoms,
        persist=req.persist,
        patient_token=req.patient_token,
        vitals_id=req.vitals_id,
        direction="QUEUED_OFFLINE_SMS" if req.offline_mode else "OUTBOUND_ONLINE_SMS",
    )


@app.get("/api/sms")
def list_sms(limit: int = 25) -> dict[str, Any]:
    """List generated <160-char SMS packets."""
    packets = list_sms_packets(limit=limit)
    return {"count": len(packets), "packets": packets}


@app.get("/api/escalations")
def list_escalations(status: str | None = None) -> dict[str, Any]:
    """List PHC doctor escalations ordered newest first."""
    init_db()
    with get_connection() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM escalations WHERE status = ? ORDER BY id DESC", (status.upper(),)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM escalations ORDER BY id DESC").fetchall()

        items = []
        for r in rows:
            d = dict(r)
            d["fired_rules"] = json.loads(d.pop("fired_rules_json", "[]"))
            items.append(d)
    return {"count": len(items), "escalations": items}


@app.post("/api/escalations")
def create_escalation(req: EscalationCreateRequest) -> dict[str, Any]:
    """Create a mandatory human doctor escalation entry."""
    triage_stub = {
        "risk_level": "HIGH",
        "clinical_summary": req.reason,
        "fired_rules": [
            {"rule_id": "MANUAL_OR_DRILL_ESCALATION", "severity": "HIGH", "description": req.reason}
        ],
    }
    return human_doctor_escalation_tool(
        patient_token=req.patient_token,
        vitals_id=req.vitals_id,
        triage_result=triage_stub,
        asr_confidence=req.asr_confidence,
        force_escalation=req.force_escalation,
    )


@app.post("/api/escalations/{escalation_id}/accept")
def accept_escalation(escalation_id: int, req: EscalationAcceptRequest) -> dict[str, Any]:
    """PHC doctor accepts handover and marks escalation ACCEPTED."""
    init_db()
    now = utc_now_iso()
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM escalations WHERE id = ?", (escalation_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Escalation not found.")
        conn.execute(
            "UPDATE escalations SET status = 'ACCEPTED', accepted_by = ?, accepted_at = ? WHERE id = ?",
            (req.doctor_name, now, escalation_id),
        )
        updated = dict(conn.execute("SELECT * FROM escalations WHERE id = ?", (escalation_id,)).fetchone())
        updated["fired_rules"] = json.loads(updated.pop("fired_rules_json", "[]"))
    return updated


@app.get("/api/patients")
def get_patients() -> dict[str, Any]:
    """List tokenized patients with latest deterministic triage summary."""
    patients = list_patients_summary()
    return {"count": len(patients), "patients": patients}


@app.get("/api/patients/{patient_token}/timeline")
def patient_timeline(patient_token: str) -> dict[str, Any]:
    """Return longitudinal Copi-style timeline for a tokenized patient."""
    data = get_patient_timeline(patient_token)
    if not data:
        raise HTTPException(status_code=404, detail="Patient token not found.")
    return data


@app.post("/api/ivr/step")
def ivr_dtmf_step(req: IvrStepRequest) -> dict[str, Any]:
    """Deterministic DTMF IVR flow (1=Yes, 2=No) for Vani-Swasthya feature-phone mode."""
    prompts = [
        {
            "key": "consent",
            "en": "Welcome to Gramin-Setu Vani-Swasthya. Do you give verbal consent to record health checkup? Press 1 for Yes, 2 for No.",
            "hi": "ग्रामीण-सेतु वाणी-स्वास्थ्य में स्वागत है। क्या आप जांच दर्ज करने की सहमति देती हैं? हां के लिए 1, ना के लिए 2 दबाएं।",
            "te": "గ్రామీణ-సేతు వాణి-స్వాస్థ్యకు స్వాగతం. ఆరోగ్య తనిఖీ నమోదుకు మీరు సమ్మతిస్తున్నారా? అవును కోసం 1, కాదు కోసం 2 నొక్కండి.",
            "or": "ଗ୍ରାମୀଣ-ସେତୁ ବାଣୀ-ସ୍ୱାସ୍ଥ୍ୟକୁ ସ୍ୱାଗତ। ଯାଞ୍ଚ ରେକର୍ଡ କରିବାକୁ ସମ୍ମତି ଦେଉଛନ୍ତି କି? ହଁ ପାଇଁ 1, ନା ପାଇଁ 2 ଦବାନ୍ତୁ।",
        },
        {
            "key": "severe_headache_vision",
            "en": "Do you have severe headache or blurred vision today? Press 1 for Yes, 2 for No, 3 if Unsure.",
            "hi": "क्या आज आपको तेज सिरदर्द या धुंधला दिखाई दे रहा है? हां के लिए 1, ना के लिए 2, अनिश्चित के लिए 3 दबाएं।",
            "te": "ఈ రోజు మీకు తీవ్రమైన తలనొప్పి లేదా మసక చూపు ఉందా? అవును 1, కాదు 2, సందేహం 3 నొక్కండి.",
            "or": "ଆଜି ଆପଣଙ୍କୁ ତୀବ୍ର ମୁଣ୍ଡବିନ୍ଧା କିମ୍ବା ଝାପସା ଦେଖାଯାଉଛି କି? ହଁ 1, ନା 2, ଅନିଶ୍ଚିତ 3 ଦବାନ୍ତୁ।",
        },
        {
            "key": "swelling_or_dizziness",
            "en": "Do you have swelling in feet/face or dizziness? Press 1 for Yes, 2 for No, 3 if Unsure.",
            "hi": "क्या आपके पैरों या चेहरे में सूजन या चक्कर आ रहे हैं? हां के लिए 1, ना के लिए 2, अनिश्चित के लिए 3 दबाएं।",
            "te": "మీ పాదాలు లేదా ముఖంలో వాపు లేదా తలతిరగడం ఉందా? అవును 1, కాదు 2, సందేహం 3 నొక్కండి.",
            "or": "ଆପଣଙ୍କ ପାଦ କିମ୍ବା ମୁହଁ ଫୁଲିଛି କିମ୍ବା ମୁଣ୍ଡ ବୁଲାଉଛି କି? ହଁ 1, ନା 2, ଅନିଶ୍ଚିତ 3 ଦବାନ୍ତୁ।",
        },
        {
            "key": "bleeding_or_fever",
            "en": "Do you have bleeding or high fever? Press 1 for Yes, 2 for No, 3 if Unsure.",
            "hi": "क्या आपको रक्तस्राव या तेज बुखार है? हां के लिए 1, ना के लिए 2, अनिश्चित के लिए 3 दबाएं।",
            "te": "మీకు రక్తస్రావం లేదా అధిక జ్వరం ఉందా? అవును 1, కాదు 2, సందేహం 3 నొక్కండి.",
            "or": "ଆପଣଙ୍କୁ ରକ୍ତସ୍ରାବ କିମ୍ବା ଅଧିକ ଜ୍ୱର ଅଛି କି? ହଁ 1, ନା 2, ଅନିଶ୍ଚିତ 3 ଦବାନ୍ତୁ।",
        },
    ]
    lang = req.language if req.language in {"en", "hi", "te", "or"} else "hi"
    answers = dict(req.answers)

    if req.step == 0 and req.dtmf_digit is None:
        return {
            "completed": False,
            "step": 0,
            "prompt": prompts[0][lang],
            "answers": answers,
        }

    idx = min(req.step, len(prompts) - 1)
    valid_digits = {"1", "2"} if idx == 0 else {"1", "2", "3"}
    if req.dtmf_digit not in valid_digits:
        return {
            "completed": False,
            "step": idx,
            "prompt": f"Invalid key. {prompts[idx][lang]}",
            "answers": answers,
        }

    # Record answer for current step
    current_key = prompts[idx]["key"]
    answers[current_key] = req.dtmf_digit

    # Consent denied -> end call cleanly without recording data
    if current_key == "consent" and req.dtmf_digit == "2":
        return {
            "completed": True,
            "consent_denied": True,
            "step": 0,
            "prompt": "Consent declined. No personal or clinical data was saved. Call ended.",
            "answers": answers,
        }

    next_step = req.step + 1
    if next_step < len(prompts):
        return {
            "completed": False,
            "step": next_step,
            "prompt": prompts[next_step][lang],
            "answers": answers,
        }

    # Final step reached -> map DTMF responses to deterministic symptoms & persist
    symptoms: list[str] = []
    uncertain_count = 0
    if answers.get("severe_headache_vision") == "1":
        symptoms.extend(["severe_headache", "blurred_vision"])
    elif answers.get("severe_headache_vision") == "3":
        uncertain_count += 1
    if answers.get("swelling_or_dizziness") == "1":
        symptoms.extend(["pedal_edema", "dizziness"])
    elif answers.get("swelling_or_dizziness") == "3":
        uncertain_count += 1
    if answers.get("bleeding_or_fever") == "1":
        symptoms.extend(["bleeding", "fever"])
    elif answers.get("bleeding_or_fever") == "3":
        uncertain_count += 1

    consent = create_consent_record(language=lang, short_code=req.short_code)
    triage_req = TriageRequest(
        consent_token=consent["consent_token"],
        symptoms=symptoms,
        asr_confidence=0.65 if uncertain_count > 0 else 1.0,
        input_mode="ivr_dtmf",
        source_channel="vani_swasthya_ivr",
        language=lang,
        generate_sms=True,
    )
    outcome = _process_triage_submission(
        consent=consent,
        payload=triage_req,
        source_channel="vani_swasthya_ivr",
        generate_sms=True,
    )
    return {
        "completed": True,
        "step": next_step,
        "answers": answers,
        "prompt": outcome["localized_guidance"],
        "triage_outcome": outcome,
    }


@app.post("/api/asr/whisper-stub")
def whisper_stub(language: str = "hi", audio_filename: str = "voice_note.webm") -> dict[str, Any]:
    """Expose stubbed Whisper ASR fallback endpoint."""
    return whisper_asr_fallback_stub(language=language, audio_filename=audio_filename)


# Serve frontend PWA when present (Phase 2 & 3)
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
