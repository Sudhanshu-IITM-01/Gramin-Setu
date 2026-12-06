# Gramin-Setu (ग्रामीण-सेतु)

> **Code Relay 5.0 — IIT Bhubaneswar (Web2 Track: AI for Bharat — Healthcare, Education & Rural Livelihoods)**

**Gramin-Setu is a general rural health triage and escalation platform, with maternal health as a flagship demonstrated use-case due to its outsized impact on rural health outcomes in India. The architecture supports any symptom-and-vitals-based deterministic triage workflow.**

An offline-first, voice-assisted rural primary-care triage PWA unifying **5 mechanisms** in a zero-build-step web app:
1. **ASHA Sahayak** — Assisted intake with MCP card/prescription OCR (`Tesseract.js` + `pytesseract`) and multilingual speech input (`EN`/`HI`/`TE`/`OR`, zero typing for the patient).
2. **Vani-Swasthya** — Feature-phone missed-call IVR simulator using DTMF keypad (`1 = Yes`, `2 = No`).
3. **Niramaya Offline EHR** — Offline-first IndexedDB + `localStorage` queue that auto-compresses vitals into `<160`-char SMS packets (e.g., `GS|ID:402|HB:7.1|BP:155/95|RISK:HIGH`).
4. **Copi-style Timeline** — Longitudinal tokenized patient timeline + automated 24-hour follow-up scheduler.
5. **Sehat-Setu Triage** — Two-sided handover: local-language referral guidance for the patient/ASHA and a 1-page clinical handover + escalation queue for the PHC Doctor.

---

## Hard Clinical & Privacy Guarantees

- **Zero LLM Diagnosis**: All `LOW` / `MODERATE` / `HIGH` risk scoring is computed exclusively by `backend/triage_engine.py` (`icmr_deterministic_triage_tool`) using deterministic ICMR thresholds (`if/else`), never by an LLM.
- **Constrained LLM Scope**: Groq (`llama-3.1-8b-instant`) is used **only** for structured JSON extraction from masked OCR/speech text and translation of already-triaged output (with automatic deterministic regex fallback if `GROQ_API_KEY` is unset).
- **Consent-Before-Capture & PII Masking**: Verbal consent (`timestamp + consent_token`) must be logged before any clinical data is persisted (`403` enforced otherwise). Raw names, ABDM IDs, Aadhaar patterns, and phone numbers are masked (`mask_pii_text`) before any LLM call and excluded from SQLite (`patients` stores tokenized `GS-XXX` IDs + SHA-256 hash prefix only).
- **Real PII Purge**: Clicking **Revoke Consent & Purge PII** executes SQL `DELETE` across `escalations`, `sms_packets`, `vitals`, `patients`, and `consent_log`.

---

## Architecture

```mermaid
flowchart LR
    subgraph Frontend["Frontend PWA (HTML + Tailwind CDN + Vanilla JS)"]
        T1["Tab 1: ASHA Sahayak & Niramaya Offline EHR"]
        T2["Tab 2: Vani-Swasthya IVR & SMS Monitor"]
        T3["Tab 3: Sehat-Setu PHC Doctor Dashboard & Timeline"]
        FD["Persistent Failure Drill Bar (Net Drop / Low ASR / High Risk)"]
        OQ["IndexedDB / localStorage Offline Queue"]
        T1 -->|"Offline fallback"| OQ
        FD --> T1
        FD --> T2
        FD --> T3
    end

    subgraph API["FastAPI Backend (backend/main.py)"]
        EP_C["POST /api/consent & DELETE /api/consent/{token}"]
        EP_O["POST /api/ocr & /api/extract"]
        EP_T["POST /api/triage & /api/ivr/step"]
        EP_S["POST /api/sync & GET /api/sms"]
        EP_E["GET /api/escalations & POST /api/escalations/{id}/accept"]
    end

    subgraph Core["Deterministic Core & Separated Tools"]
        TE["triage_engine.py (icmr_deterministic_triage_tool)"]
        OCR["tools.py (ocr_mcp_card_tool + groq_structured_extract_tool)"]
        SMS["tools.py (sms_fallback_encoder_tool <160 chars)"]
        ESC["tools.py (human_doctor_escalation_tool)"]
    end

    subgraph DB["SQLite (backend/models.py)"]
        TBL["patients (tokenized ID) | vitals | consent_log | escalations | sms_packets"]
    end

    T1 --> EP_C
    T1 --> EP_O
    T1 --> EP_T
    OQ -->|"Sync Queue"| EP_S
    T2 --> EP_T
    T2 --> EP_S
    T3 --> EP_E
    T3 --> EP_C

    EP_C --> TBL
    EP_O --> OCR
    EP_T --> TE
    EP_S --> TE
    EP_S --> SMS

    TE -->|"LOW / MODERATE"| TBL
    TE -->|"HIGH Risk -> Halt Automation"| ESC
    TE -->|"Offline / Low-Bandwidth"| SMS
    ESC --> TBL
    SMS --> TBL
    TBL --> EP_E
```

---

## Setup & Run Instructions

### 1. Prerequisites
- **Python 3.10+** (verified on Python 3.15)
- Modern browser (Chrome / Edge recommended for Web Speech API & SpeechSynthesis TTS)
- Optional: Free Groq API key (`https://console.groq.com`) for `llama-3.1-8b-instant` JSON extraction
- Optional: Local Tesseract binary (`tesseract --version`) if using server-side `pytesseract` (browser-side `Tesseract.js` works with zero local binary)

### 2. Install Dependencies
```powershell
cd C:\Users\sudhanshu\.gemini\antigravity\scratch\gramin-setu

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --prefer-binary -r requirements.txt
```
*(Linux/macOS: `source .venv/bin/activate && pip install -r requirements.txt`)*

### 3. Configure Environment Variables (Optional)
```powershell
copy .env.example .env
# Edit .env to add GROQ_API_KEY=... if desired (works out-of-the-box without it)
```

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GROQ_API_KEY` | Optional | *(empty)* | Free Groq API key for structured JSON extraction/translation (`llama-3.1-8b-instant`); falls back to local deterministic regex parser if unset. |
| `GROQ_MODEL` | Optional | `llama-3.1-8b-instant` | Groq model ID for masked JSON extraction. |
| `GRAMIN_SETU_DB_PATH` | Optional | `backend/gramin_setu.db` (or `/tmp/gramin_setu.db` when `VERCEL` is set) | Override SQLite database path. |

> On Vercel, set these in Project Settings → Environment Variables instead of a `.env` file.

### 4. Seed Synthetic Benchmark Data & Run Tests
```powershell
cd backend
..\.venv\Scripts\python.exe seed_data.py
..\.venv\Scripts\pytest.exe -v
```
Seeded benchmark cases:
- `GS-401`: Normal antenatal (`LOW` risk, maternal)
- `GS-402`: High-risk pregnancy anemia + preeclampsia (`HIGH` risk, `HB: 7.1`, `BP: 155/95`, 2 longitudinal visits, mandatory escalation, `<160`-char SMS)
- `GS-403`: Low-ASR-confidence uncertain case (`asr_confidence = 0.58 < 0.75`, `MODERATE` risk + icon fallback flag)
- `GS-404`: Elderly respiratory emergency (`HIGH` risk, non-pregnancy `patient_type="elderly"`, `Fever` + `Persistent Cough` + `SpO2: 90%`, fires `ICMR_RESPIRATORY_RISK` & `ICMR_HYPOXIA_CRITICAL`)

### 5. Launch the App
```powershell
# From backend/
..\.venv\Scripts\uvicorn.exe main:app --reload
```
Open **`http://127.0.0.1:8000`** in your browser.

---

## Scripted 3-Minute Demo Walkthrough (Read Aloud)

> **Setup before starting**: Have `http://127.0.0.1:8000` open on Tab 1 (`EN` or `HI` selected).

### Part A — Happy Path: Consent, OCR & Deterministic Triage (0:00 – 1:25)
1. **Intro (0:00–0:15)**: *"Gramin-Setu unifies ASHA voice/OCR intake, feature-phone IVR, offline `<160`-char SMS EHR, longitudinal timelines, and PHC doctor handover. Crucially, no LLM ever diagnoses—all risk scoring comes from deterministic ICMR rules in Python."*
2. **Consent Gate (0:15–0:35)**: Point out the locked clinical panel. Enter Name `Kavita Devi` and ABDM `14-2233-4455-6677`, check **Patient gave informed verbal consent**, and click **Log Verbal Consent & Unlock Visit**. *"Notice our backend returns a timestamped consent token and tokenized ID `GS-405`—raw PII is masked and never written to SQLite."*
3. **OCR + Masking (0:35–1:00)**: Click **Load Sample MCP Card**. Watch `Tesseract.js` extract the text, watch the **Masked OCR Text** box replace the name/ABDM ID with `[MASKED_PII]`/`[MASKED_ABDM]`, and watch `HB: 7.1`, `BP: 155/95`, and symptoms auto-fill.
4. **Deterministic Triage & View 2 IVR (1:00–1:25)**: Click **Run Deterministic ICMR Triage & Save** to show `HIGH RISK`, exact fired ICMR rule IDs (`ICMR_PREECLAMPSIA_ALERT`, `ICMR_MATERNAL_HIGH_RISK_ANEMIA`), and the `<160`-char SMS payload. Briefly switch to **Tab 2 (Vani-Swasthya)**, click **Start Missed-Call IVR**, and press `1` / `2` to show feature-phone triage + the live SMS Gateway log.

### Part B — Live Failure Drills & Privacy Purge (1:25 – 3:00)
1. **Failure Drill 1 — Network Drop (1:25–1:55)**: Click **1. Force Network-Drop (Offline + SMS)** in the top dark bar. *"When rural connectivity drops, Gramin-Setu switches to IndexedDB/localStorage offline queueing and compresses vitals into a sub-160-character SMS packet."* Point to the incremented queue badge and SMS packet. Toggle **Offline Mode** off and click **Sync Queue** to flush to SQLite.
2. **Failure Drill 2 — Low ASR Confidence (1:55–2:20)**: Click **2. Force ASR < 0.75 (Icon + TTS)**. *"When dialect noise drops speech confidence below 0.75, Gramin-Setu automatically replaces voice input with 3 large icon symptom buttons and speaks TTS confirmation."*
3. **Failure Drill 3 — HIGH-Risk Escalation & Handover (2:20–2:45)**: Click **3. Force HIGH-Risk (Halt + Escalate)**. *"Any HIGH-risk flag halts automation and routes a mandatory 1-page clinical handover to Tab 3, the Sehat-Setu PHC Doctor Dashboard, showing the Copi-style longitudinal timeline, 24h follow-up schedule, and audio handover preview."* Click **Accept Handover & Call Patient** to transition status to `ACCEPTED`.
4. **Privacy Verification (2:45–3:00)**: Click **Revoke Consent & Purge PII** on the patient timeline. *"Clicking Revoke Consent hard-deletes the patient, vitals, SMS, and escalation rows directly from SQLite. Thank you."*

---

## Screenshots

- **[Placeholder]** View 1 — ASHA Sahayak Consent Gate, Masked OCR & Deterministic Triage Output
- **[Placeholder]** View 2 — Vani-Swasthya Feature-Phone IVR Simulator & `<160`-char SMS Gateway
- **[Placeholder]** View 3 — Sehat-Setu PHC Doctor Dashboard, Copi Timeline & Escalation Queue
- **[Placeholder]** Persistent Failure Drill Bar — Live Network-Drop, Low-ASR Icon Fallback & High-Risk Halt

---

## Known Limitations

- On Vercel, SQLite data in /tmp is not persistent across cold starts — this is acceptable for demo purposes since data is auto-reseeded on startup, but any judge-added data during live testing will not survive a cold start. For a persistent demo, consider running locally or using a hosted DB (e.g. Supabase free tier) instead.
- TTS voice availability for Telugu/Odia depends on the user's device/browser having those voice packs installed; text-based UI and prompts work in all 4 languages regardless. A production version would use a cloud TTS service (e.g. Google Cloud TTS) to guarantee voice support across all languages.

## Honest Limitations & Remaining TODOs

1. **SMS Telecom Transport**: `sms_fallback_encoder_tool` generates authentic `<160`-char payloads (`GS|ID:...|HB:...|BP:...|RISK:...`) and stores them in SQLite / `localStorage`, but does not transmit over a live GSM modem or paid SMS gateway (Twilio/MSG91).
2. **Whisper ASR Fallback**: `whisper_asr_fallback_stub` (`POST /api/asr/whisper-stub`) is intentionally stubbed for zero-cost deployment; live voice capture relies on the browser-native Web Speech API (requires Chrome/Edge and online browser speech service).
3. **Doctor Audio Handover**: View 3 references an `audio_note_stub` URI (`audio://stub/...wav`) and plays the structured handover summary via browser `SpeechSynthesis` TTS rather than streaming recorded `.wav`/`.webm` audio blobs.
4. **Server-Side OCR Binary**: `pytesseract` requires the `tesseract` OS binary on `PATH`; when absent, OCR runs locally in the browser via `Tesseract.js` CDN (note: first-time `Tesseract.js` load requires internet unless cached by the Service Worker).
5. **Groq API Key**: When `GROQ_API_KEY` is not set in `.env`, `groq_structured_extract_tool` automatically uses a local deterministic regex extractor (`provider: deterministic_regex_fallback`).
6. **SMS Payload Encryption**: The prototype produces compact pipe-delimited ASCII SMS payloads (`<160` chars); adding lightweight symmetric payload encryption/MAC (e.g., ChaCha20/AES-CCM + Base64 within 160 chars) before SMS transmission is a production TODO.
