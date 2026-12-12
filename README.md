# Gramin-Setu (ग्रामीण-सेतु)

### AI for Bharat — Offline-First Rural Healthcare Access, Triage and Escalation Platform

**Code Relay 5.0 — IIT Bhubaneswar | Web2 Track: AI for Bharat — Healthcare, Education & Rural Livelihoods**

> **Bridging rural communities, ASHA workers, basic-phone households and primary healthcare centres.**

Gramin-Setu is an offline-first, multilingual rural healthcare access and triage platform designed to improve communication between rural patients and India's primary healthcare infrastructure.

The platform combines assisted healthcare intake, voice-based interaction, feature-phone IVR, offline electronic health records, deterministic health-risk flagging and human-doctor escalation.

Maternal healthcare is a flagship demonstrated use case, but the architecture supports general symptom-and-vitals-based healthcare workflows.

**Core principle: No automated diagnosis. No unnecessary barriers. Human healthcare professionals remain responsible for clinical decisions.**

---

# 1. Project Overview

Accessing healthcare in rural India involves several challenges:

- Limited or unreliable internet connectivity.
- Low digital and reading literacy.
- Language barriers.
- Limited smartphone availability.
- Difficulty communicating symptoms.
- Lack of structured health records.
- Delays in connecting patients with healthcare professionals.
- Limited access to regular follow-up.

Gramin-Setu addresses these challenges through a unified healthcare communication ecosystem.

The platform is designed around three primary user groups:

| User | Primary need |
|---|---|
| Patients | Accessible healthcare interaction without complicated forms |
| ASHA workers | Assisted patient intake, health information capture and follow-up |
| PHC doctors | Structured clinical handovers and escalation management |

The system also supports households using basic feature phones through its IVR and SMS communication layer.

## Vision

Build an accessible and reliable digital healthcare bridge that connects every rural household to primary healthcare services, irrespective of literacy, language, device capability or network availability.

## Mission

1. Make healthcare interaction accessible through voice and visual interfaces.
2. Enable ASHA workers to assist patients digitally.
3. Support basic-phone households through IVR and SMS.
4. Improve communication between patients and PHC doctors.
5. Provide offline-first health information capture.
6. Identify predefined warning signs using transparent rules.
7. Escalate concerning cases to qualified healthcare professionals.
8. Protect patient information through consent-based workflows.

---

# 2. Product Ecosystem — Five Core Mechanisms

Gramin-Setu brings together five interconnected mechanisms.

## 2.1 ASHA Sahayak — Assisted Healthcare Intake

**Primary users:** ASHA workers and assisted patients.

ASHA Sahayak is the field-level interface for collecting patient information and facilitating healthcare communication.

### Features

- Patient registration and consent management.
- Tokenized patient identification.
- Verbal consent recording.
- Multilingual speech input.
- Zero-typing symptom reporting.
- Visual symptom selection.
- MCP health card and prescription OCR.
- Blood pressure and other vitals entry.
- Structured health information extraction.
- Deterministic risk flagging.
- Patient history and referral information.
- Offline message queueing.

### OCR workflow

The system supports:

- Browser-side OCR using Tesseract.js.
- Optional server-side OCR using pytesseract.
- Structured extraction of available health information.
- PII masking before external language-model processing.

The OCR functionality is intended to reduce manual data entry, not replace verification of medical measurements.

## 2.2 Vani-Swasthya — IVR and SMS Healthcare Access

**Primary users:** Rural households using basic feature phones.

Vani-Swasthya extends Gramin-Setu to households without smartphones.

### Features

- Missed-call IVR simulation.
- DTMF keypad navigation.
- Voice-guided healthcare interaction.
- Basic-phone symptom reporting.
- SMS-based information exchange.
- Compressed healthcare messages.
- Low-bandwidth communication.
- Regional-language voice prompts.

### Example IVR navigation

| Key | Action |
|---|---|
| 1 | Yes |
| 2 | No |
| 3 | General healthcare information |
| 0 | Return to previous menu |

The prototype demonstrates keypad interaction and IVR workflows. Actual telecom integration is a future extension.

## 2.3 Niramaya Offline EHR — Offline Health Records

Niramaya is the offline-first health information and synchronization mechanism.

### Features

- Tokenized patient records.
- IndexedDB-based offline storage.
- localStorage-based prototype queueing.
- Vitals compression.
- SMS fallback generation.
- Pending synchronization queue.
- Offline status monitoring.
- Health information history.

### Example compressed SMS

```text
GS|ID:402|HB:7.1|BP:155/95|RISK:HIGH
```

The SMS encoder is designed around compact payloads under 160 characters.

The payload format is a prototype communication format, not a complete secure clinical messaging protocol.

## 2.4 Copi-Style Timeline — Longitudinal Patient History

This mechanism maintains a structured history of patient interactions.

### Features

- Tokenized patient timeline.
- Previous measurements.
- Historical risk flags.
- Healthcare follow-up records.
- Appointment information.
- 24-hour follow-up scheduling workflow.
- Patient history visibility for authorized healthcare professionals.

The objective is to make relevant patient history available during subsequent healthcare interactions.

## 2.5 Sehat-Setu — Deterministic Triage and Human Handover

Sehat-Setu connects patient-side healthcare information with the PHC doctor workflow.

### Patient / ASHA side

- Local-language referral guidance.
- Symptom and vitals summary.
- Risk category.
- Explanation of the rule that fired.
- Emergency escalation guidance.

### PHC doctor side

- Escalation queue.
- HIGH and MODERATE risk cases.
- One-page clinical handover.
- Patient timeline.
- Structured health information.
- Follow-up actions.
- Doctor acceptance workflow.

**Human handover is mandatory for high-risk cases.** The system does not independently diagnose, prescribe or replace clinical assessment.

---

# 3. Three Core Product Surfaces

The five mechanisms are exposed through three primary product surfaces.

| Product surface | Main users | Purpose |
|---|---|---|
| Gramin-Setu | Patients and ASHA workers | Healthcare intake and assisted patient interaction |
| Vani-Swasthya | Basic-phone households | IVR and SMS access |
| Sahari-Setu / Sehat-Setu | PHC doctors | Clinical review and escalation dashboard |

The doctor-side interface is referred to as Sehat-Setu in the original implementation and Sahari-Setu in the redesigned interface concept.

---

# 4. Redesigned Gramin-Setu Patient Web Application

The redesigned patient interface introduces a dedicated, accessible healthcare experience while retaining the original ecosystem's offline-first principles.

### Design objectives

- Formal healthcare-oriented visual identity.
- Minimal and understandable navigation.
- Voice and picture-based interaction.
- Accessibility for non-literate users.
- Large touch-friendly controls.
- Responsive desktop and mobile layouts.
- Multilingual navigation.
- Dark-mode support.
- Clear HIGH / MEDIUM / LOW risk labels.

### Visual design system

| Element | Design |
|---|---|
| Primary green | `#1F6B3A` |
| Saffron accent | `#E8801A` |
| Background | `#FFF8EC` |
| Card background | `#FFFFFF` |
| Border | `#E4DFD2` |
| Typography | Clean, readable sans-serif |
| Cards | 16px rounded corners |
| Button height | Minimum 48px |
| Body text | Minimum 16px |

The visual language should be formal and institutional, using professional typography, a consistent wordmark and simple line icons rather than cartoon illustrations.

## 4.1 Login and Sign Up

- Log in and sign-up tabs.
- Synthetic identity verification flow.
- Twelve-digit Aadhaar field demonstration.
- Required consent checkbox.
- Six-digit demo OTP.
- Masked patient token generation.
- No persistent storage of raw Aadhaar numbers.

**Prototype OTP:** `123456`

**Important:** Real Aadhaar e-KYC requires UIDAI-authorized access. ABHA/ABDM integration is the recommended healthcare identity route.

## 4.2 Home Dashboard

Primary shortcuts:

- Start a Health Scan.
- Book a Doctor.
- Emergency Help.

Additional sections:

- Upcoming appointment.
- Sample ANC visit reminder.
- Healthcare accessibility information.
- Offline communication information.

## 4.3 Health Scan

Patients can select eight predefined symptom categories:

1. Bad headache or blurry sight.
2. Bleeding.
3. Hard to breathe.
4. Chest pain.
5. Swollen feet or face.
6. Fever.
7. Cough over two weeks.
8. Dizzy or weak.

Optional measurements:

- Blood pressure.
- Temperature in Celsius.

Additional functionality:

- Speech recognition.
- English, Hindi and Odia keyword matching.
- Confidence threshold of 0.75.
- Visual input fallback.
- Simulated on-device health-card OCR.
- Deterministic risk flagging.
- Compressed SMS generation.

Low-confidence speech must not automatically populate symptoms.

## 4.4 Health Scan Results

The result displays:

- HIGH, MEDIUM or LOW risk.
- The exact rule that fired.
- A clear explanation.
- Doctor-review guidance.
- Appropriate next actions.
- Compressed SMS packet.
- Health-record entry.

The system communicates that the result comes from fixed rules, not an AI diagnosis.

## 4.5 Doctor Appointment

- Synthetic doctor directory.
- General medicine.
- Women's health.
- Child health.
- Video call.
- Phone call.
- Visit PHC.
- With my ASHA.
- Date and time selection.
- Booking code.
- SMS confirmation simulation.

## 4.6 Mother and Child

- Pregnancy check-up tracking.
- ANC visit reminders.
- Baby vaccination schedule.
- Voice and SMS reminder concepts.
- Maternal warning-sign information.

## 4.7 Medicines

- Daily medicine schedule.
- Browser text-to-speech.
- Medicine instructions.
- Reminder-call preference controls.

## 4.8 Health Records

- Token-linked scan history.
- Risk category.
- Fired rule.
- Previous health measurements.
- Sample ANC records.
- Patient record visibility information.

## 4.9 Emergency

- Ambulance 108 telephone link.
- Emergency 112 telephone link.
- Sample nearby healthcare centres.
- ASHA assistance request.
- Offline message queueing.

## 4.10 Privacy and Consent

- Share risk information with doctor.
- Allow ASHA assistance.
- Anonymous research consent.
- Patient data visibility information.
- In-page data deletion confirmation.

---

# 5. System Architecture

Gramin-Setu follows a layered architecture combining client applications, edge intelligence, backend services and structured storage.

## 5.1 High-Level Architecture

```mermaid
flowchart TB

    subgraph CLIENT["CLIENT AND FIELD INTERFACES"]
        A["Gramin-Setu<br/>ASHA Field Application"]
        B["Gramin-Setu<br/>Patient Web Interface"]
        C["Vani-Swasthya<br/>IVR and SMS"]
        D["Sahari-Setu / Sehat-Setu<br/>PHC Doctor Dashboard"]
    end

    subgraph EDGE["EDGE INTELLIGENCE AND OFFLINE LAYER"]
        E["Consent and Privacy Gateway"]
        F["Multilingual Speech Input"]
        G["OCR and Structured Extraction"]
        H["Visual Symptom Input"]
        I["Deterministic Triage Engine"]
        J["Offline Cache and Queue"]
        K["SMS Packet Encoder"]
    end

    subgraph API["BACKEND SERVICES - FASTAPI"]
        L["Consent API"]
        M["OCR and Extraction API"]
        N["Triage and IVR API"]
        O["Synchronization API"]
        P["Escalation API"]
    end

    subgraph CORE["CORE TOOLS"]
        Q["triage_engine.py"]
        R["OCR and Extraction Tools"]
        S["SMS Fallback Encoder"]
        T["Human Doctor Escalation Tool"]
    end

    subgraph DB["DATABASE - SQLITE"]
        U["Patients"]
        V["Vitals"]
        W["Consent Log"]
        X["Escalations"]
        Y["SMS Packets"]
    end

    A --> E
    B --> E
    C --> N
    D --> P

    E --> F
    E --> G
    E --> H

    F --> I
    G --> I
    H --> I

    I --> Q
    I --> J
    J --> K
    J --> O

    A --> L
    A --> M
    A --> N
    C --> O
    D --> P

    L --> U
    M --> R
    N --> Q
    O --> S
    P --> T

    Q --> V
    Q --> X
    S --> Y
    T --> X

    P --> U
```

The architecture above represents the overall system design. The redesigned React patient interface is an additional frontend direction; its integration with the original backend must be completed and tested.

## 5.2 Architecture Layers

### Layer 1 — Client Applications

- ASHA field application.
- Patient web application.
- Feature-phone IVR simulator.
- PHC doctor dashboard.

### Layer 2 — Edge Intelligence

- Consent verification.
- Speech recognition.
- OCR.
- Structured extraction.
- Visual symptom selection.
- Deterministic triage.
- Offline queue management.
- SMS encoding.

### Layer 3 — Backend

- FastAPI endpoints.
- Consent management.
- OCR processing.
- Triage processing.
- IVR workflow.
- Synchronization.
- Escalation management.

### Layer 4 — Core Processing

- Deterministic triage engine.
- OCR tools.
- Structured extraction tools.
- SMS fallback encoder.
- Human escalation tools.

### Layer 5 — Database

- Patient token records.
- Vitals.
- Consent logs.
- Escalation records.
- SMS packets.

---

# 6. Technology Stack

## Original Implementation

| Technology | Purpose |
|---|---|
| HTML5 | Frontend structure |
| Tailwind CSS CDN | Styling |
| Vanilla JavaScript | Frontend functionality |
| Python 3.10+ | Backend |
| FastAPI | REST API |
| SQLite | Database |
| IndexedDB | Offline storage |
| localStorage | Prototype offline queue |
| Tesseract.js | Browser OCR |
| pytesseract | Server-side OCR |
| Web Speech API | Speech recognition |
| SpeechSynthesis API | Text-to-speech |
| Groq API | Optional structured extraction and translation |
| llama-3.1-8b-instant | Configured language model |
| SHA-256 | Hashing and token-related processing |
| pytest | Backend testing |

## Redesigned Frontend Direction

| Technology | Purpose |
|---|---|
| React | Component-based UI |
| TypeScript | Type safety |
| Tailwind CSS | Responsive design |
| SVG | Professional line icons |
| React state | In-memory prototype state |
| Web Speech API | Voice input |
| SpeechSynthesis API | Voice output |

The React redesign and original Vanilla JavaScript frontend are separate implementation stages until integration is completed.

## Proposed Future Technologies

- PostgreSQL or managed database infrastructure.
- Secure API authentication.
- Service Workers.
- Persistent IndexedDB synchronization.
- Authorized SMS gateway.
- IVR telecom integration.
- ABDM/ABHA integration.

---

# 7. Backend API Architecture

The original FastAPI backend exposes the following API workflows.

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/consent` | POST | Record patient consent |
| `/api/consent/{token}` | DELETE | Revoke consent and purge associated data |
| `/api/ocr` | POST | Process health-card OCR |
| `/api/extract` | POST | Structured information extraction |
| `/api/triage` | POST | Deterministic risk assessment |
| `/api/ivr/step` | POST | Process IVR interaction |
| `/api/sync` | POST | Synchronize queued information |
| `/api/sms` | GET | Retrieve SMS packet information |
| `/api/escalations` | GET | Retrieve escalation queue |
| `/api/escalations/{id}/accept` | POST | Accept doctor handover |

The exact request and response schemas should be maintained in the backend API documentation.

---

# 8. Deterministic Clinical Triage Engine

Gramin-Setu does not use an LLM to calculate health-risk categories.

Risk assessment is handled by:

`backend/triage_engine.py`

The original implementation identifies its deterministic processing function as:

`icmr_deterministic_triage_tool`

The system uses predefined clinical rules and thresholds rather than generative AI.

## 8.1 Risk Categories

The original implementation uses:

- LOW
- MODERATE
- HIGH

The redesigned patient interface presents these as:

- LOW
- MEDIUM
- HIGH

The terminology should be standardized across all interfaces during integration.

## 8.2 Risk Assessment Workflow

```mermaid
flowchart TD
    A["Patient symptoms and vitals"] --> B["Input validation"]
    B --> C["Deterministic triage engine"]
    C --> D{"Risk category"}
    D -->|LOW| E["Routine guidance"]
    D -->|MODERATE| F["Doctor advice and follow-up"]
    D -->|HIGH| G["Halt automated handling"]
    G --> H["Mandatory human escalation"]
    H --> I["PHC doctor review"]
```

## 8.3 Demonstrated Rule Scenarios

The original benchmark data includes:

- Maternal health risk.
- Pregnancy-related anemia.
- Blood-pressure warning thresholds.
- Respiratory symptoms.
- Low oxygen saturation.
- Low speech-recognition confidence.

Example benchmark rules include:

`ICMR_PREECLAMPSIA_ALERT`

`ICMR_MATERNAL_HIGH_RISK_ANEMIA`

`ICMR_RESPIRATORY_RISK`

`ICMR_HYPOXIA_CRITICAL`

These identifiers are part of the original prototype's rule implementation.

**Clinical disclaimer:** The prototype's rules are not independently validated clinical guidelines. Clinical thresholds and escalation pathways must be reviewed and validated by qualified medical professionals before real-world deployment.

A LOW result does not establish that a patient is healthy. Emergency symptoms must not be delayed while waiting for an application response or network synchronization.

---

# 9. Restricted LLM Usage

Gramin-Setu uses a constrained language-model integration in the original backend.

Configured provider:

**Groq — `llama-3.1-8b-instant`**

### Permitted prototype functions

1. Structured JSON extraction from masked OCR or speech text.
2. Translation of already-triaged output.

### Prohibited functions

- Medical diagnosis.
- Independent risk classification.
- Prescription generation.
- Replacing doctor decisions.

### Fallback mechanism

When `GROQ_API_KEY` is unavailable, the system uses a deterministic regex-based extraction fallback.

The fallback is designed to allow the prototype to operate without requiring a paid or external language-model dependency.

---

# 10. Offline-First Communication

Reliable healthcare access should not depend on continuous internet connectivity.

Gramin-Setu uses offline storage and message compression to support low-connectivity environments.

## 10.1 Offline Workflow

```mermaid
flowchart TD
    A["Patient or ASHA action"] --> B["Local input processing"]
    B --> C["Deterministic rule evaluation"]
    C --> D["Generate health summary"]
    D --> E{"Connectivity available?"}
    E -->|Yes| F["Send to backend"]
    E -->|No| G["Store in offline queue"]
    G --> H["Generate compact SMS packet"]
    H --> I["Wait for connectivity"]
    I --> J["Synchronize pending records"]
    J --> K["Receive acknowledgement"]
```

## 10.2 Offline Capabilities

- Local data capture.
- Offline health information queue.
- SMS packet generation.
- Pending synchronization status.
- Automatic synchronization workflow.
- Low-bandwidth communication.

The original implementation uses IndexedDB and localStorage for offline handling.

The redesigned React prototype uses in-memory state unless persistent storage is separately implemented.

## 10.3 SMS Payload

Example:

```text
GS|ID:402|HB:7.1|BP:155/95|RISK:HIGH
```

The original implementation generates compressed payloads under 160 characters.

A production implementation still requires:
- Secure message authentication.
- Recipient verification.
- Delivery acknowledgements.
- Retry management.
- Appropriate encryption or integrity protection.

---

# 11. Privacy and Security Architecture

Privacy is a core design requirement.

## 11.1 Consent Before Capture

The original backend implements a consent gate.

Clinical information persistence requires consent.

The consent record includes:
- Timestamp.
- Consent token.
- Tokenized patient identity.

The backend enforces the consent requirement before clinical information is persisted.

## 11.2 PII Masking

The original implementation includes:

`mask_pii_text`

It is designed to mask:
- Raw names.
- ABDM identifiers.
- Aadhaar patterns.
- Phone numbers.

Masked text is used before external language-model processing.

## 11.3 Patient Identification

The original implementation stores tokenized patient IDs in the form:

`GS-XXX`

It also uses a SHA-256 hash prefix for token-related processing.

A hash prefix alone is not sufficient to guarantee anonymization. Production identity management should use secure random identifiers and appropriately protected identity mappings.

## 11.4 Consent Revocation and Data Purge

The original prototype implements a consent revocation and deletion workflow.

The operation deletes associated records from:

- `escalations`
- `sms_packets`
- `vitals`
- `patients`
- `consent_log`

Production systems must also consider backups, external message providers, audit-retention requirements and applicable healthcare data regulations.

## 11.5 ABHA / ABDM

Real Aadhaar e-KYC requires UIDAI-authorized access.

ABHA/ABDM integration is the recommended route for healthcare identity and interoperability, subject to applicable authorization, consent and integration requirements.

---

# 12. Database Design

The original implementation uses SQLite.

Database module:

`backend/models.py`

### Main data entities

| Table | Purpose |
|---|---|
| `patients` | Tokenized patient information |
| `vitals` | Measurements and health information |
| `consent_log` | Consent records |
| `escalations` | Doctor escalation information |
| `sms_packets` | Compressed SMS payloads |

### Conceptual relationships

```mermaid
erDiagram
    PATIENTS ||--o{ VITALS : has
    PATIENTS ||--o{ CONSENT_LOG : authorizes
    PATIENTS ||--o{ ESCALATIONS : generates
    PATIENTS ||--o{ SMS_PACKETS : produces

    PATIENTS {
        string token_id
        string identity_hash
    }

    VITALS {
        int id
        string patient_token
        float blood_pressure
        float hemoglobin
    }

    CONSENT_LOG {
        int id
        string patient_token
        string consent_token
        datetime timestamp
    }

    ESCALATIONS {
        int id
        string patient_token
        string risk_level
        string status
    }

    SMS_PACKETS {
        int id
        string patient_token
        string payload
    }
```

This diagram represents the conceptual data model. Actual field names and constraints should follow the implemented SQLAlchemy models.

---

# 13. Synthetic Benchmark Data

The original project includes synthetic benchmark scenarios for demonstrating different healthcare workflows.

| Patient ID | Scenario | Demonstrated behaviour |
|---|---|---|
| GS-401 | Normal antenatal | LOW risk |
| GS-402 | High-risk pregnancy | HIGH risk, anemia and blood-pressure escalation |
| GS-403 | Low ASR confidence | MODERATE risk and visual fallback |
| GS-404 | Elderly respiratory case | HIGH risk, respiratory and hypoxia rules |

### GS-401 — Normal Antenatal

Demonstrates:
- Routine maternal healthcare workflow.
- Normal antenatal measurements.
- LOW-risk handling.

### GS-402 — High-Risk Pregnancy

Demonstrates:
- Hemoglobin: 7.1.
- Blood pressure: 155/95.
- Maternal risk rules.
- Longitudinal patient visits.
- Mandatory doctor escalation.
- SMS compression.

### GS-403 — Low Speech Confidence

Demonstrates:
- ASR confidence of 0.58.
- Confidence threshold of 0.75.
- Visual symptom fallback.
- MODERATE-risk scenario.

### GS-404 — Elderly Respiratory Case

Demonstrates:
- Fever.
- Persistent cough.
- SpO2: 90%.
- Respiratory-risk rule.
- Hypoxia-critical rule.
- HIGH-risk escalation.

All benchmark patient information is synthetic.

---

# 14. Project Directory Structure

The following represents a recommended consolidated structure for the original implementation and redesigned frontend. It is a target organization, not a claim that every listed file already exists.

```text
gramin-setu/
│
├── frontend/
│   ├── legacy/
│   │   ├── index.html
│   │   ├── css/
│   │   └── js/
│   │
│   └── patient-app/
│       ├── public/
│       ├── src/
│       │   ├── app/
│       │   ├── components/
│       │   ├── pages/
│       │   ├── modules/
│       │   ├── services/
│       │   ├── types/
│       │   ├── styles/
│       │   └── main.tsx
│       └── package.json
│
├── backend/
│   ├── main.py
│   ├── models.py
│   ├── triage_engine.py
│   ├── tools.py
│   ├── seed_data.py
│   ├── requirements.txt
│   └── gramin_setu.db
│
├── tests/
│   ├── test_triage.py
│   ├── test_consent.py
│   ├── test_sms.py
│   ├── test_ocr.py
│   └── test_escalation.py
│
├── docs/
│   ├── architecture.md
│   ├── api-documentation.md
│   ├── system-workflow.md
│   ├── triage-rules.md
│   ├── privacy-security.md
│   └── demo-walkthrough.md
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

# 15. Installation and Setup

## 15.1 Prerequisites

- Python 3.10+.
- Modern browser.
- Git.
- Visual Studio Code.
- Optional Groq API key.
- Optional local Tesseract installation for server-side OCR.

## 15.2 Clone Repository

```powershell
git clone https://github.com/YOUR_USERNAME/gramin-setu.git

cd gramin-setu
```

## 15.3 Create Virtual Environment

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python -m venv .venv

source .venv/bin/activate
```

## 15.4 Install Dependencies

```powershell
pip install --prefer-binary -r requirements.txt
```

## 15.5 Configure Environment Variables

```powershell
copy .env.example .env
```

Example configuration:

```env
GROQ_API_KEY=
GROQ_MODEL=llama-3.1-8b-instant
GRAMIN_SETU_DB_PATH=backend/gramin_setu.db
```

### Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `GROQ_API_KEY` | Optional | Structured extraction and translation |
| `GROQ_MODEL` | Optional | Language-model selection |
| `GRAMIN_SETU_DB_PATH` | Optional | SQLite database location |

The original extraction workflow includes a local deterministic fallback when no Groq API key is configured.

## 15.6 Seed Synthetic Data

```powershell
cd backend

..\.venv\Scripts\python.exe seed_data.py
```

## 15.7 Run Tests

```powershell
..\.venv\Scripts\pytest.exe -v
```

## 15.8 Launch Backend

From the `backend/` directory:

```powershell
..\.venv\Scripts\uvicorn.exe main:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

### Redesigned React Frontend

The React patient interface is a separate development target.

Once its frontend dependencies and scripts are configured:

```bash
cd frontend/patient-app

npm install

npm run dev
```

The React interface must be connected to the original FastAPI endpoints before it can be considered an integrated application.

---

# 16. Scripted Three-Minute Demo Walkthrough

The original Code Relay 5.0 demonstration is retained.

## Part A — Consent, OCR and Deterministic Triage

**Duration: 0:00–1:25**

### Step 1 — Introduction

Explain the five mechanisms and the three product surfaces.

Highlight that no LLM performs medical diagnosis or risk scoring.

### Step 2 — Consent Gate

- Enter synthetic patient information.
- Record verbal consent.
- Unlock the clinical panel.
- Show the timestamped consent token.
- Show the tokenized patient identifier.

### Step 3 — OCR and PII Masking

- Click Load Sample MCP Card.
- Demonstrate Tesseract.js extraction.
- Show masked OCR text.
- Display extracted measurements.
- Verify that the patient information is not passed unmasked to the language-model workflow.

### Step 4 — Deterministic Triage

- Click Run Deterministic ICMR Triage & Save.
- Show HIGH risk.
- Show the exact fired rule identifiers.
- Display the compressed SMS packet.

### Step 5 — Feature-Phone IVR

Switch to Vani-Swasthya.

- Start Missed-Call IVR.
- Press 1 or 2.
- Show keypad interaction.
- Display the SMS Gateway log.

## Part B — Failure Drills and Privacy

**Duration: 1:25–3:00**

### Failure Drill 1 — Network Drop

- Click Force Network-Drop.
- Demonstrate offline queueing.
- Show the SMS packet.
- Restore connectivity.
- Synchronize pending information.

### Failure Drill 2 — Low ASR Confidence

- Click Force ASR below 0.75.
- Demonstrate the visual symptom fallback.
- Show text-to-speech confirmation.

### Failure Drill 3 — HIGH-Risk Escalation

- Click Force HIGH-Risk.
- Show automated handling stopping.
- Open the PHC doctor dashboard.
- Show the clinical handover.
- Demonstrate Accept Handover & Call Patient.

### Privacy Verification

- Open the patient timeline.
- Click Revoke Consent & Purge PII.
- Demonstrate deletion of associated patient records.

---

# 17. Testing Strategy

## Functional Testing

- Patient consent validation.
- Patient token generation.
- OCR extraction.
- PII masking.
- Structured data extraction.
- Deterministic triage.
- IVR keypad navigation.
- SMS payload generation.
- Offline queueing.
- Synchronization.
- Doctor escalation.
- Consent revocation.

## Voice Testing

- English speech input.
- Hindi speech input.
- Telugu and Odia support in the original interface.
- Confidence threshold validation.
- Visual fallback.
- Text-to-speech output.

## Offline Testing

- Network disconnection.
- Local queue creation.
- Queue counter updates.
- Reconnection.
- Synchronization.
- Duplicate message handling.

## Privacy Testing

- Consent enforcement.
- Masking verification.
- Tokenized identity.
- Unauthorized access checks.
- Consent revocation.
- Associated data deletion.

## Accessibility Testing

- Keyboard navigation.
- Screen-reader compatibility.
- Large touch targets.
- Text scaling.
- Colour contrast.
- Multilingual display.
- Low-literacy usability.

---

# 18. Known Limitations

The following limitations are documented in the original project.

### 18.1 SMS Telecom Transport

The SMS fallback encoder generates compressed payloads and stores them locally or in SQLite.

It does not transmit messages through a live GSM modem or paid SMS gateway.

### 18.2 Whisper ASR

The Whisper fallback endpoint is stubbed.

Live speech capture relies on browser-native Web Speech API functionality.

Browser speech recognition may depend on browser support and external speech services.

### 18.3 Doctor Audio Handover

The original audio handover uses a stub URI and browser SpeechSynthesis rather than actual recorded audio files.

### 18.4 Server-Side OCR

pytesseract requires the local Tesseract binary.

Browser-side Tesseract.js is available as an alternative, but initial library loading may require network access.

### 18.5 Groq Integration

Without `GROQ_API_KEY`, structured extraction uses the local deterministic regex fallback.

### 18.6 SMS Encryption

The original prototype generates compact pipe-delimited SMS payloads.

Production encryption and message-integrity protection remain necessary.

### 18.7 Database Persistence

SQLite deployed in ephemeral environments such as Vercel `/tmp` is not guaranteed to survive cold starts.

A persistent database is required for production.

### 18.8 Redesigned React Interface

The redesigned patient-facing React interface is a separate frontend development direction. Its integration with the original FastAPI backend, persistent offline queue and original three-surface workflows remains to be completed and verified.

---

# 19. Development Roadmap

## Phase 1 — Original Working Prototype

- ASHA Sahayak.
- Vani-Swasthya.
- Niramaya Offline EHR.
- Copi-style timeline.
- Sehat-Setu doctor dashboard.
- Deterministic triage engine.
- OCR and structured extraction.
- SMS fallback.
- Failure drills.

## Phase 2 — Redesigned Patient Interface

- Formal Gramin-Setu branding.
- Responsive React + TypeScript frontend.
- Accessible patient dashboard.
- Health scan interface.
- Voice and picture-based input.
- Appointment booking.
- Mother and child module.
- Medicines.
- Health records.
- Emergency page.
- Privacy and consent.

## Phase 3 — Frontend and Backend Integration

- React to FastAPI communication.
- Patient token integration.
- Consent API integration.
- Triage API integration.
- Health record synchronization.
- Appointment persistence.
- Doctor escalation integration.

## Phase 4 — Offline-First Improvements

- Service Worker.
- IndexedDB persistence.
- Reliable synchronization.
- Message acknowledgements.
- Duplicate prevention.
- SMS delivery integration.

## Phase 5 — Vani-Swasthya Expansion

- Real IVR integration.
- Regional-language voice prompts.
- Telecom gateway integration.
- Feature-phone workflow testing.

## Phase 6 — Healthcare Integration

- Authorized ABHA/ABDM integration.
- Secure healthcare data exchange.
- Clinical validation.
- PHC pilot testing.
- Healthcare professional feedback.

---

# 20. Future Scope

Potential future developments include:

- More Indian regional languages.
- Improved multilingual voice recognition.
- On-device OCR.
- More comprehensive maternal and child healthcare workflows.
- Secure health-record interoperability.
- Telemedicine integration.
- Community healthcare analytics.
- Referral coordination.
- Healthcare-centre integration.
- Improved low-bandwidth communication.
- Better offline synchronization.

All additional clinical decision-support capabilities must be clinically validated and reviewed before deployment.

---

# 21. Ethical Principles and Healthcare Safety

Gramin-Setu is built around the following principles:

1. No AI-generated diagnosis.
2. No automated prescription generation.
3. Human doctor review for high-risk cases.
4. Consent before healthcare information is shared.
5. Minimal collection of personal information.
6. Clear explanations of risk flags.
7. Accessible communication regardless of literacy.
8. Emergency access without dependence on internet connectivity.
9. No assumption that LOW risk means absence of disease.
10. Transparent and auditable system behaviour.

---

# 22. Project Information

| Attribute | Details |
|---|---|
| Project | Gramin-Setu (ग्रामीण-सेतु) |
| Competition | Code Relay 5.0 |
| Institution | IIT Bhubaneswar |
| Track | Web2 — AI for Bharat |
| Domain | Rural Healthcare / HealthTech |
| Target Region | Rural India |
| Primary Users | Patients, ASHA workers and PHC doctors |
| Architecture | Offline-first, multilingual healthcare platform |
| Original Frontend | HTML, Tailwind CDN, Vanilla JavaScript |
| Redesigned Frontend | React, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | SQLite |
| OCR | Tesseract.js, pytesseract |
| Language Processing | Optional Groq integration |
| Triage | Deterministic rule engine |
| Data | Synthetic demonstration data |

---

# 23. Final Note

Gramin-Setu is built around a simple belief:

**Healthcare should not become inaccessible because someone cannot read a form, afford a smartphone or maintain an internet connection.**

Every patient deserves to be heard.

Every concerning case deserves human attention.

Every rural household deserves a bridge to healthcare.

---

<p align="center">

<strong>GRAMIN-SETU (ग्रामीण-सेतु)</strong>

*Bridging Rural Communities to Better Healthcare.*

**One Mission. Five Mechanisms. Three Product Surfaces.**

</p>
