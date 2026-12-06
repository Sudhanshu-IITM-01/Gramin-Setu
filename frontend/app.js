/* Gramin-Setu Frontend Controller (Phase 2: View 1 + View 2) */

const API_BASE =
  window.location.protocol === "file:" ? "http://127.0.0.1:8000" : "";

const I18N = {
  en: {
    appTitle: "Gramin-Setu | Rural AI Health Bridge",
    offlineToggleLabel: "Offline Mode",
    syncBtn: "Sync Queue",
    consentHeading: "1. Verbal Consent & Tokenized Identity",
    consentSub:
      "Verbal consent (timestamp + token) must be logged BEFORE any vitals or OCR data is captured. Raw PII is masked/hashed and never persisted.",
    consentCheckLabel: "Patient gave informed verbal consent in local language",
    ocrHeading: "2. MCP Card / Prescription OCR",
    voiceHeading: "3. Zero-Typing Voice Symptom Input",
    vitalsHeading: "4. Vitals & Deterministic ICMR Triage",
    speechLang: "en-IN",
    fallbackReadback:
      "Low voice confidence. Please confirm symptoms on screen: severe headache, swelling, or bleeding.",
  },
  hi: {
    appTitle: "ग्रामीण-सेतु | Gramin-Setu",
    offlineToggleLabel: "ऑफलाइन मोड",
    syncBtn: "कतार सिंक",
    consentHeading: "1. मौखिक सहमति और टोकन पहचान",
    consentSub:
      "डेटा दर्ज करने से पहले मौखिक सहमति (समय + टोकन) अनिवार्य है। नाम/ABDM ID मास्क किए जाते हैं।",
    consentCheckLabel: "रोगी ने स्थानीय भाषा में मौखिक सहमति दी है",
    ocrHeading: "2. एमसीपी कार्ड / पर्ची OCR",
    voiceHeading: "3. बिना टाइप किए आवाज़ से लक्षण दर्ज करें",
    vitalsHeading: "4. जांच मान और ICMR ट्राइएज",
    speechLang: "hi-IN",
    fallbackReadback:
      "आवाज़ स्पष्ट नहीं है। कृपया बड़े आइकन बटन दबाएं: तेज सिरदर्द, पैरों में सूजन, या रक्तस्राव।",
  },
  te: {
    appTitle: "గ్రామీణ-సేతు | Gramin-Setu",
    offlineToggleLabel: "ఆఫ్‌లైన్ మోడ్",
    syncBtn: "క్యూ సింక్",
    consentHeading: "1. మౌఖిక సమ్మతి & టోకెన్ గుర్తింపు",
    consentSub:
      "వివరాలు నమోదు చేసే ముందు మౌखిక సమ్మతి తప్పనిసరి. పేరు/ABDM ID మాస్క్ చేయబడతాయి.",
    consentCheckLabel: "రోగి స్థానిక భాషలో మౌఖిక సమ్మతి ఇచ్చారు",
    ocrHeading: "2. MCP కార్డ్ / ప్రిస్క్రిప్షన్ OCR",
    voiceHeading: "3. టైపింగ్ లేకుండా వాయిస్ లక్షణాలు",
    vitalsHeading: "4. వైటల్స్ & ICMR ట్రయేజ్",
    speechLang: "te-IN",
    fallbackReadback:
      "వాయిస్ స్పష్టంగా లేదు. దయచేసి పెద్ద బటన్లను నొక్కండి: తలనొప్పి, వాపు, లేదా రక్తస్రావం.",
  },
  or: {
    appTitle: "ଗ୍ରାମୀଣ-ସେତୁ | Gramin-Setu",
    offlineToggleLabel: "ଅଫଲାଇନ୍ ମୋଡ୍",
    syncBtn: "ସିଙ୍କ୍ କରନ୍ତୁ",
    consentHeading: "1. ମୌଖିକ ସମ୍ମତି ଓ ଟୋକେନ୍ ପରିଚୟ",
    consentSub:
      "ତଥ୍ୟ ସଂଗ୍ରହ ପୂର୍ବରୁ ମୌଖିକ ସମ୍ମତି ବାଧ୍ୟତାମୂଳକ। ନାମ ଓ ABDM ID ମାସ୍କ୍ କରାଯାଏ।",
    consentCheckLabel: "ରୋଗୀ ସ୍ଥାନୀୟ ଭାଷାରେ ମୌଖିକ ସମ୍ମତି ଦେଇଛନ୍ତି",
    ocrHeading: "2. MCP କାର୍ଡ / ପ୍ରେସକ୍ରିପସନ୍ OCR",
    voiceHeading: "3. ବିନା ଟାଇପିଂରେ ଭଏସ୍ ଲକ୍ଷଣ",
    vitalsHeading: "4. ଭାଇଟାଲ୍ସ ଓ ICMR ଟ୍ରାଇଏଜ୍",
    speechLang: "or-IN",
    fallbackReadback:
      "ସ୍ୱର ସ୍ପଷ୍ଟ ନୁହେଁ। ଦୟାକରି ବଡ଼ ଆଇକନ୍ ବଟନ୍ ଚୟନ କରନ୍ତୁ: ମୁଣ୍ଡବିନ୍ଧା, ଫୁଲା, କିମ୍ବା ରକ୍ତସ୍ରାବ।",
  },
};

const state = {
  lang: "en",
  patientType: "general",
  offlineMode: false,
  consentToken: null,
  patientToken: null,
  grantedAt: null,
  asrConfidence: 0.92,
  isSubmitting: false,
  lastGuidanceText: "",
  selectedPatientToken: null,
  selectedEscalationId: null,
  selectedAudioSummary: "",
  ivr: {
    active: false,
    step: 0,
    answers: {},
    history: [],
  },
};

const OFFLINE_STORAGE_KEY = "gramin_setu_offline_queue_v1";
const OFFLINE_SMS_KEY = "gramin_setu_offline_sms_v1";

// ---------------------------------------------------------------------------
// IndexedDB + localStorage Offline Queue Helpers
// ---------------------------------------------------------------------------
function openOfflineDb() {
  return new Promise((resolve, reject) => {
    if (!window.indexedDB) {
      resolve(null);
      return;
    }
    const req = window.indexedDB.open("gramin_setu_offline_db", 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains("queue")) {
        db.createObjectStore("queue", { keyPath: "local_id" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => resolve(null);
  });
}

async function getOfflineQueue() {
  try {
    const db = await openOfflineDb();
    if (db) {
      return await new Promise((resolve) => {
        const tx = db.transaction("queue", "readonly");
        const req = tx.objectStore("queue").getAll();
        req.onsuccess = () => resolve(req.result || []);
        req.onerror = () => resolve([]);
      });
    }
  } catch {
    // fallback below
  }
  try {
    return JSON.parse(localStorage.getItem(OFFLINE_STORAGE_KEY) || "[]");
  } catch {
    return [];
  }
}

async function enqueueOfflineItem(item) {
  const entry = { ...item, local_id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}` };
  try {
    const db = await openOfflineDb();
    if (db) {
      await new Promise((resolve) => {
        const tx = db.transaction("queue", "readwrite");
        tx.objectStore("queue").put(entry);
        tx.oncomplete = () => resolve();
        tx.onerror = () => resolve();
      });
    }
  } catch {
    // ignore and mirror to localStorage
  }
  const existing = JSON.parse(localStorage.getItem(OFFLINE_STORAGE_KEY) || "[]");
  existing.push(entry);
  localStorage.setItem(OFFLINE_STORAGE_KEY, JSON.stringify(existing));
  await refreshOfflineQueueCount();
  return entry;
}

async function clearOfflineQueue() {
  try {
    const db = await openOfflineDb();
    if (db) {
      await new Promise((resolve) => {
        const tx = db.transaction("queue", "readwrite");
        tx.objectStore("queue").clear();
        tx.oncomplete = () => resolve();
        tx.onerror = () => resolve();
      });
    }
  } catch {
    // ignore
  }
  localStorage.setItem(OFFLINE_STORAGE_KEY, "[]");
  localStorage.setItem(OFFLINE_SMS_KEY, "[]");
  await refreshOfflineQueueCount();
}

async function refreshOfflineQueueCount() {
  const queue = await getOfflineQueue();
  document.getElementById("offlineQueueCount").textContent = String(queue.length);
}

// ---------------------------------------------------------------------------
// UI Helpers
// ---------------------------------------------------------------------------
function showToast(message, variant = "info") {
  const el = document.getElementById("globalToast");
  const styles = {
    info: "bg-sky-50 border-sky-300 text-sky-900",
    success: "bg-emerald-50 border-emerald-300 text-emerald-900",
    warn: "bg-amber-50 border-amber-300 text-amber-900",
    error: "bg-rose-50 border-rose-300 text-rose-900",
  };
  el.className = `rounded-xl border px-4 py-3 text-sm font-medium ${styles[variant] || styles.info}`;
  el.textContent = message;
  el.classList.remove("hidden");
}

function checkTtsVoiceAvailability(lang = state.lang) {
  if (!("speechSynthesis" in window)) {
    return { checked: true, available: false, targetLang: lang };
  }
  const voices = window.speechSynthesis.getVoices() || [];
  if (!voices.length) {
    return { checked: false, available: true, targetLang: lang };
  }
  const speechTag = (I18N[lang] && I18N[lang].speechLang) || "en-IN";
  const langPrefix = speechTag.split("-")[0].toLowerCase();
  const available = voices.some((v) => {
    const vLang = (v.lang || "").toLowerCase();
    return (
      vLang === speechTag.toLowerCase() ||
      vLang.startsWith(`${langPrefix}-`) ||
      vLang === langPrefix
    );
  });
  return { checked: true, available, targetLang: speechTag };
}

function updateTtsVoiceNotice() {
  const status = checkTtsVoiceAvailability(state.lang);
  const msg = "Voice audio not available for this language on this device — text prompts still work.";
  const showWarning = status.checked && !status.available;
  ["headerTtsNotice", "ivrTtsNotice"].forEach((id) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = showWarning ? msg : "";
    el.classList.toggle("hidden", !showWarning);
  });
}

function speakText(text, langCode = null) {
  if (!("speechSynthesis" in window) || !text) return;
  try {
    updateTtsVoiceNotice();
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = langCode || (I18N[state.lang] && I18N[state.lang].speechLang) || "en-IN";
    utter.rate = 0.95;
    window.speechSynthesis.speak(utter);
  } catch {
    // browser TTS unavailable
  }
}

function applyLanguage(lang) {
  state.lang = I18N[lang] ? lang : "en";
  const dict = I18N[state.lang];
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    const active = btn.getAttribute("data-lang") === state.lang;
    btn.className = active
      ? "lang-btn px-2.5 py-1 text-xs font-bold rounded-md bg-white text-teal-900"
      : "lang-btn px-2.5 py-1 text-xs font-bold rounded-md text-teal-100 hover:bg-teal-700";
  });
  updateTtsVoiceNotice();
}

function setTab(tabId) {
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("hidden", p.id !== tabId);
  });
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    const active = btn.getAttribute("data-tab") === tabId;
    btn.className = `tab-btn px-4 py-2 rounded-lg text-sm font-semibold tap-target flex items-center gap-2 ${
      active ? "tab-btn-active" : "tab-btn-inactive"
    }`;
  });
  if (tabId === "view2") {
    loadSmsPackets();
  } else if (tabId === "view3") {
    loadDoctorDashboard();
  }
}

function updateAsrConfidenceUI(conf) {
  state.asrConfidence = Number(conf);
  document.getElementById("asrConfidenceSlider").value = state.asrConfidence.toFixed(2);
  document.getElementById("asrSliderVal").textContent = state.asrConfidence.toFixed(2);

  const badge = document.getElementById("asrConfidenceBadge");
  const fallbackPanel = document.getElementById("lowAsrFallbackPanel");

  if (state.asrConfidence < 0.75) {
    badge.textContent = `ASR Confidence: ${state.asrConfidence.toFixed(2)} (< 0.75)`;
    badge.className = "px-2.5 py-1 rounded-full text-xs font-bold bg-amber-200 text-amber-950";
    if (fallbackPanel.classList.contains("hidden")) {
      fallbackPanel.classList.remove("hidden");
      speakText(I18N[state.lang].fallbackReadback);
    }
  } else {
    badge.textContent = `ASR Confidence: ${state.asrConfidence.toFixed(2)}`;
    badge.className = "px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800";
    fallbackPanel.classList.add("hidden");
  }
}

function collectSelectedSymptoms() {
  const set = new Set();
  document.querySelectorAll(".symptom-cb:checked").forEach((cb) => set.add(cb.value));
  const fallbackVisible = !document.getElementById("lowAsrFallbackPanel").classList.contains("hidden");
  if (fallbackVisible) {
    document.querySelectorAll(".icon-symptom-btn.selected").forEach((btn) => {
      set.add(btn.getAttribute("data-symptom"));
    });
  }
  return Array.from(set);
}

function syncSymptomsToUi(symptoms) {
  const norm = new Set((symptoms || []).map((s) => String(s).toLowerCase()));
  document.querySelectorAll(".symptom-cb").forEach((cb) => {
    cb.checked = norm.has(cb.value);
  });
  document.querySelectorAll(".icon-symptom-btn").forEach((btn) => {
    const code = btn.getAttribute("data-symptom");
    btn.classList.toggle("selected", norm.has(code));
  });
}

const HIGH_DANGER_SYMPTOMS_CLIENT = new Set([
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
]);

const SYMPTOM_ABBR_CLIENT = {
  bleeding: "BLD",
  vaginal_bleeding: "VBL",
  convulsions: "CNV",
  seizures: "SZR",
  unconscious: "UNC",
  blurred_vision: "BLR",
  severe_headache: "SHD",
  chest_pain: "CHP",
  breathlessness: "BRH",
  reduced_fetal_movement: "RFM",
  high_fever_rigors: "HFR",
  pedal_edema: "PED",
  swelling: "SWL",
  dizziness: "DIZ",
  fever: "FEV",
  vomiting: "VOM",
  vomiting_diarrhea: "VDR",
  diarrhea: "DIA",
  fatigue: "FTG",
  persistent_cough: "CGH",
  weakness: "WKN",
  abdominal_pain: "ABD",
  joint_pain: "JNT",
  headache: "HED",
};

function applyPatientTypeUI(patientType) {
  const norm = ["general", "pregnancy", "elderly"].includes(patientType) ? patientType : "general";
  state.patientType = norm;
  const selectEl = document.getElementById("patientTypeSelect");
  if (selectEl && selectEl.value !== norm) selectEl.value = norm;

  const isPregnancy = norm === "pregnancy";
  const gwWrap = document.getElementById("gestationalWeeksWrapper");
  const maternalGroup = document.getElementById("maternalSymptomsGroup");
  if (gwWrap) gwWrap.classList.toggle("hidden", !isPregnancy);
  if (maternalGroup) maternalGroup.classList.toggle("hidden", !isPregnancy);

  if (!isPregnancy) {
    document.querySelectorAll(".maternal-symptom-cb").forEach((cb) => {
      cb.checked = false;
    });
  }
  const ageEl = document.getElementById("patientAgeInput");
  if (ageEl && norm === "elderly" && (parseInt(ageEl.value, 10) || 0) < 60) {
    ageEl.value = "68";
  }
}

function abbreviateSymptomClient(sym) {
  const norm = String(sym || "").trim().toLowerCase().replace(/[-\s]+/g, "_");
  if (SYMPTOM_ABBR_CLIENT[norm]) return SYMPTOM_ABBR_CLIENT[norm];
  const parts = norm.split("_").filter(Boolean);
  if (parts.length >= 2) {
    let code = parts[0][0] + parts.slice(1).map((p) => p[0]).join("");
    if (code.length < 3) code += parts[0].slice(1);
    return code.slice(0, 3).toUpperCase();
  }
  return (norm.replace(/[^a-z0-9]/gi, "").slice(0, 3) || "SYM").toUpperCase();
}

function buildCompactSmsClient(code, hb, sys, dia, risk, symptoms) {
  const cleanCode = String(code || "000").replace(/[^A-Za-z0-9]/g, "").slice(0, 8) || "000";
  const parts = ["GS", `ID:${cleanCode}`];
  if (hb !== null && hb !== undefined && !Number.isNaN(Number(hb))) {
    parts.push(`HB:${Number(hb).toFixed(1)}`);
  }
  if (sys && dia) {
    parts.push(`BP:${sys}/${dia}`);
  }
  parts.push(`RISK:${risk}`);
  const basePayload = parts.join("|");
  let payload = basePayload;
  if (symptoms && symptoms.length) {
    const unique = Array.from(new Set(symptoms.map((s) => String(s).trim().toLowerCase().replace(/[-\s]+/g, "_")).filter(Boolean)));
    unique.sort((a, b) => (HIGH_DANGER_SYMPTOMS_CLIENT.has(a) ? 0 : 1) - (HIGH_DANGER_SYMPTOMS_CLIENT.has(b) ? 0 : 1));
    const codes = [];
    for (const sym of unique) {
      const abbr = abbreviateSymptomClient(sym);
      if (!codes.includes(abbr)) {
        const candidate = `${basePayload}|SYM:${[...codes, abbr].join(",")}`;
        if (candidate.length <= 159) {
          codes.push(abbr);
          payload = candidate;
        } else {
          break;
        }
      }
    }
  }
  return payload;
}

function renderTriageResult(data) {
  const card = document.getElementById("triageResultCard");
  card.classList.remove("hidden");

  const t = data.triage;
  const riskBadge = document.getElementById("resultRiskBadge");
  riskBadge.textContent = `${t.risk_level} RISK`;
  riskBadge.className = `px-3 py-1 rounded-full text-xs font-extrabold uppercase risk-badge-${t.risk_level}`;

  document.getElementById("resultReferralBadge").textContent = `Refer: ${t.referral_target}`;
  state.lastGuidanceText = data.localized_guidance || t.clinical_summary;
  document.getElementById("resultLocalizedGuidance").textContent = state.lastGuidanceText;

  const haltBanner = document.getElementById("resultHaltBanner");
  haltBanner.classList.toggle("hidden", !t.automation_halted);

  const rulesList = document.getElementById("resultRulesList");
  rulesList.innerHTML = "";
  (t.fired_rules || []).forEach((r) => {
    const li = document.createElement("li");
    li.className = "bg-slate-50 border border-slate-200 rounded-lg px-2.5 py-1.5";
    li.innerHTML = `<span class="font-mono font-bold text-slate-900">${r.rule_id}</span> <span class="text-slate-600">— ${r.description}</span>`;
    rulesList.appendChild(li);
  });

  const smsBox = document.getElementById("resultSmsBox");
  if (data.sms_packet && data.sms_packet.payload) {
    smsBox.classList.remove("hidden");
    document.getElementById("resultSmsPayload").textContent = data.sms_packet.payload;
    document.getElementById("resultSmsChars").textContent = `${data.sms_packet.char_count || data.sms_packet.payload.length}/160 chars`;
  } else {
    smsBox.classList.add("hidden");
  }
}

// ---------------------------------------------------------------------------
// API Calls
// ---------------------------------------------------------------------------
async function apiFetch(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(body.detail || `Request failed (${res.status})`);
    err.status = res.status;
    err.isHttpError = true;
    throw err;
  }
  return body;
}

async function checkBackendHealth() {
  const pill = document.getElementById("backendStatusPill");
  if (state.offlineMode) {
    pill.textContent = "Offline Mode Active";
    pill.className = "px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/20 text-amber-100 border border-amber-300/40";
    return;
  }
  try {
    const health = await apiFetch("/api/health");
    pill.textContent = `API Online · ${health.patients_count} Patients`;
    pill.className = "px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-100 border border-emerald-400/40";
    document.getElementById("pendingEscBadge").textContent = String(health.pending_escalations || 0);
  } catch {
    pill.textContent = "API Unreachable (Queue Local)";
    pill.className = "px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-500/20 text-rose-100 border border-rose-400/40";
  }
}

// ---------------------------------------------------------------------------
// Consent + Purge
// ---------------------------------------------------------------------------
async function handleGrantConsent() {
  const checked = document.getElementById("verbalConsentCheckbox").checked;
  if (!checked) {
    showToast("Please confirm verbal consent checkbox before unlocking data capture.", "warn");
    return;
  }
  const shortCode = document.getElementById("shortCodeInput").value.trim() || "405";
  const rawName = document.getElementById("rawNameInput").value.trim();
  const rawAbdm = document.getElementById("rawAbdmInput").value.trim();
  const patientType = document.getElementById("patientTypeSelect").value || "general";
  const ageVal = parseInt(document.getElementById("patientAgeInput").value, 10);
  const age = Number.isNaN(ageVal) ? null : ageVal;
  const gw =
    patientType === "pregnancy"
      ? parseInt(document.getElementById("gestationalWeeksInput").value, 10) || null
      : null;

  if (state.offlineMode) {
    state.consentToken = `CONSENT-${shortCode}-OFFLINE-${Date.now().toString().slice(-4)}`;
    state.patientToken = `GS-${shortCode}`;
    state.grantedAt = new Date().toISOString();
    activateConsentUI();
    showToast("Offline verbal consent token issued locally. Ready to queue assessment.", "warn");
    return;
  }

  try {
    const res = await apiFetch("/api/consent", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        verbal_confirmed: true,
        language: state.lang,
        short_code: shortCode,
        raw_name: rawName || null,
        raw_abdm_id: rawAbdm || null,
        patient_type: patientType,
        age,
        age_band: age !== null && age >= 60 ? "60+" : "20-49",
        gestational_weeks: gw,
      }),
    });
    state.consentToken = res.consent_token;
    state.patientToken = res.patient_token;
    state.grantedAt = res.granted_at;
    activateConsentUI();
    showToast(`Consent logged (${res.consent_token}). Raw PII masked and excluded from SQLite.`, "success");
    checkBackendHealth();
  } catch (err) {
    showToast(`Consent error: ${err.message}`, "error");
  }
}

function activateConsentUI() {
  document.getElementById("clinicalCaptureWrapper").classList.remove("opacity-60", "pointer-events-none");
  document.getElementById("consentStatusBox").classList.remove("hidden");
  document.getElementById("activeConsentToken").textContent = state.consentToken;
  document.getElementById("activePatientToken").textContent = state.patientToken;
  document.getElementById("activeConsentTime").textContent = state.grantedAt;
  document.getElementById("revokePurgeBtn").disabled = false;
}

async function handleRevokePurge() {
  if (!state.consentToken) return;
  const targetToken = state.consentToken;
  try {
    if (!state.offlineMode && !targetToken.includes("OFFLINE")) {
      const res = await apiFetch(`/api/consent/${encodeURIComponent(targetToken)}`, {
        method: "DELETE",
      });
      showToast(
        `Consent revoked & PII purged from SQLite: ${JSON.stringify(res.deleted_rows)}`,
        "success"
      );
    } else {
      showToast("Offline consent token revoked and local visit state cleared.", "warn");
    }
  } catch (err) {
    showToast(`Purge error: ${err.message}`, "error");
  }

  state.consentToken = null;
  state.patientToken = null;
  state.grantedAt = null;
  document.getElementById("verbalConsentCheckbox").checked = false;
  document.getElementById("rawNameInput").value = "";
  document.getElementById("rawAbdmInput").value = "";
  syncSymptomsToUi([]);
  document.getElementById("clinicalCaptureWrapper").classList.add("opacity-60", "pointer-events-none");
  document.getElementById("consentStatusBox").classList.add("hidden");
  document.getElementById("triageResultCard").classList.add("hidden");
  document.getElementById("revokePurgeBtn").disabled = true;
  checkBackendHealth();
  loadSmsPackets();
  loadDoctorDashboard();
}

// ---------------------------------------------------------------------------
// OCR (Tesseract.js + Backend Masking/Extraction)
// ---------------------------------------------------------------------------
async function processMcpImage(file) {
  if (!file) return;
  const wrap = document.getElementById("ocrPreviewWrap");
  const imgEl = document.getElementById("mcpImagePreview");
  const progressEl = document.getElementById("ocrProgressLabel");
  const textOut = document.getElementById("ocrTextOutput");

  wrap.classList.remove("hidden");
  imgEl.src = URL.createObjectURL(file);
  progressEl.textContent = "Running Tesseract.js OCR...";
  textOut.value = "";

  let clientText = "";
  try {
    if (window.Tesseract) {
      const workerResult = await window.Tesseract.recognize(file, "eng", {
        logger: (m) => {
          if (m.status === "recognizing text" && typeof m.progress === "number") {
            progressEl.textContent = `OCR ${Math.round(m.progress * 100)}%`;
          }
        },
      });
      clientText = (workerResult.data && workerResult.data.text) || "";
    }
  } catch {
    clientText = "";
  }

  if (state.offlineMode) {
    textOut.value = clientText || "Offline OCR text unavailable.";
    progressEl.textContent = "Done (Offline)";
    return;
  }

  try {
    progressEl.textContent = "Masking PII & parsing JSON...";
    const form = new FormData();
    form.append("file", file);
    form.append("client_ocr_text", clientText);
    form.append("raw_name", document.getElementById("rawNameInput").value.trim());
    form.append("raw_abdm_id", document.getElementById("rawAbdmInput").value.trim());
    form.append("target_language", state.lang);

    const res = await fetch(`${API_BASE}/api/ocr`, { method: "POST", body: form });
    const data = await res.json();
    const maskedText = (data.ocr && data.ocr.extracted_text) || clientText;
    textOut.value = maskedText;

    const extracted = data.structured_extraction && data.structured_extraction.data;
    if (extracted) {
      if (extracted.hb !== null && extracted.hb !== undefined) {
        document.getElementById("hbInput").value = extracted.hb;
      }
      if (extracted.bp_systolic) document.getElementById("bpSysInput").value = extracted.bp_systolic;
      if (extracted.bp_diastolic) document.getElementById("bpDiaInput").value = extracted.bp_diastolic;
      if (extracted.gestational_weeks) {
        applyPatientTypeUI("pregnancy");
        document.getElementById("gestationalWeeksInput").value = extracted.gestational_weeks;
      }
      if (Array.isArray(extracted.symptoms)) syncSymptomsToUi(extracted.symptoms);
    }
    validateVitalsForm();
    progressEl.textContent = `Done (${(data.structured_extraction && data.structured_extraction.provider) || "OCR"})`;
    showToast("MCP Card OCR completed; PII masked and clinical values populated.", "success");
  } catch (err) {
    textOut.value = clientText;
    progressEl.textContent = "Local OCR only";
    showToast(`Backend OCR parse note: ${err.message}`, "warn");
  }
}

function generateSampleMcpCardFile() {
  const canvas = document.createElement("canvas");
  canvas.width = 680;
  canvas.height = 360;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.strokeStyle = "#0f766e";
  ctx.lineWidth = 4;
  ctx.strokeRect(12, 12, 656, 336);

  ctx.fillStyle = "#0f172a";
  ctx.font = "bold 24px Arial";
  ctx.fillText("MCP ANTENATAL HEALTH CARD", 32, 54);
  ctx.font = "20px monospace";
  ctx.fillText("Name: Kavita Devi   ABDM: 14-2233-4455-6677", 32, 102);
  ctx.fillText("Gestation: 28 weeks", 32, 146);
  ctx.fillText("HB: 7.1 g/dL", 32, 190);
  ctx.fillText("BP: 155/95 mmHg", 32, 234);
  ctx.fillText("Symptoms: severe headache, blurred vision, swelling", 32, 278);

  return new Promise((resolve) => {
    canvas.toBlob((blob) => {
      resolve(new File([blob], "sample_mcp_card.png", { type: "image/png" }));
    }, "image/png");
  });
}

// ---------------------------------------------------------------------------
// Voice (Web Speech API) + Structured Extraction
// ---------------------------------------------------------------------------
function startWebSpeechInput() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    showToast("Web Speech API not supported in this browser. Type transcript or use Whisper stub / confidence slider.", "warn");
    return;
  }
  const recognition = new SpeechRec();
  recognition.lang = I18N[state.lang].speechLang;
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;

  const btn = document.getElementById("startVoiceBtn");
  btn.textContent = "Listening...";
  recognition.onresult = (event) => {
    const res = event.results[0][0];
    document.getElementById("voiceTranscriptInput").value = res.transcript || "";
    const conf = typeof res.confidence === "number" && res.confidence > 0 ? res.confidence : 0.85;
    updateAsrConfidenceUI(conf);
    btn.textContent = "Speak Symptoms (Web Speech)";
  };
  recognition.onerror = (event) => {
    btn.textContent = "Speak Symptoms (Web Speech)";
    showToast(`Speech recognition error: ${event.error}`, "warn");
  };
  recognition.onend = () => {
    btn.textContent = "Speak Symptoms (Web Speech)";
  };
  recognition.start();
}

async function handleWhisperStub() {
  try {
    const res = await apiFetch(`/api/asr/whisper-stub?language=${state.lang}`, { method: "POST" });
    showToast(`Whisper interface: ${res.status} — ${res.note}`, "info");
  } catch {
    showToast("Whisper fallback interface is stubbed for zero-cost mode; use Web Speech or icon buttons.", "info");
  }
}

async function handleExtractTranscript() {
  const rawText = document.getElementById("voiceTranscriptInput").value.trim();
  if (!rawText) {
    showToast("Enter or speak symptoms first before running JSON extractor.", "warn");
    return;
  }
  try {
    const res = await apiFetch("/api/extract", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        raw_text: rawText,
        raw_name: document.getElementById("rawNameInput").value.trim() || null,
        raw_abdm_id: document.getElementById("rawAbdmInput").value.trim() || null,
        target_language: state.lang,
        mode: "extract",
      }),
    });
    const d = res.data || {};
    if (d.hb !== null && d.hb !== undefined) document.getElementById("hbInput").value = d.hb;
    if (d.bp_systolic) document.getElementById("bpSysInput").value = d.bp_systolic;
    if (d.bp_diastolic) document.getElementById("bpDiaInput").value = d.bp_diastolic;
    if (Array.isArray(d.symptoms)) syncSymptomsToUi(d.symptoms);
    validateVitalsForm();
    showToast(`Structured JSON extracted (${res.provider}); PII masked before call.`, "success");
  } catch (err) {
    showToast(`Extraction error: ${err.message}`, "error");
  }
}

// ---------------------------------------------------------------------------
// Triage Submission, Vitals Range Validation & Offline Queue Sync
// ---------------------------------------------------------------------------
const VITALS_RULES = [
  { id: "hbInput", errId: "hbError", label: "Hemoglobin", min: 3, max: 20, unit: "g/dL" },
  { id: "bpSysInput", errId: "bpSysError", label: "BP Systolic", min: 60, max: 250, unit: "mmHg" },
  { id: "bpDiaInput", errId: "bpDiaError", label: "BP Diastolic", min: 40, max: 150, unit: "mmHg" },
  { id: "tempInput", errId: "tempError", label: "Temperature", min: 34, max: 43, unit: "°C" },
  { id: "spo2Input", errId: "spo2Error", label: "SpO2", min: 0, max: 100, unit: "%" },
];

function validateVitalsForm() {
  const errors = [];
  const parsed = {};

  for (const rule of VITALS_RULES) {
    const inputEl = document.getElementById(rule.id);
    const errEl = document.getElementById(rule.errId);
    const raw = inputEl.value.trim();
    let msg = "";

    if (raw !== "") {
      const val = Number(raw);
      if (Number.isNaN(val) || val < rule.min || val > rule.max) {
        msg = `${rule.label} must be ${rule.min}–${rule.max} ${rule.unit}.`;
      } else {
        parsed[rule.id] = val;
      }
    }

    if (msg) {
      errors.push(msg);
      errEl.textContent = msg;
      errEl.classList.remove("hidden");
      inputEl.classList.add("border-rose-500", "bg-rose-50");
      inputEl.classList.remove("border-slate-300");
    } else {
      errEl.textContent = "";
      errEl.classList.add("hidden");
      inputEl.classList.remove("border-rose-500", "bg-rose-50");
      inputEl.classList.add("border-slate-300");
    }
  }

  if (
    parsed.bpSysInput !== undefined &&
    parsed.bpDiaInput !== undefined &&
    parsed.bpDiaInput >= parsed.bpSysInput
  ) {
    const bpOrderMsg = "BP Diastolic must be lower than BP Systolic.";
    errors.push(bpOrderMsg);
    const diaErrEl = document.getElementById("bpDiaError");
    const diaInputEl = document.getElementById("bpDiaInput");
    diaErrEl.textContent = bpOrderMsg;
    diaErrEl.classList.remove("hidden");
    diaInputEl.classList.add("border-rose-500", "bg-rose-50");
    diaInputEl.classList.remove("border-slate-300");
  }

  const summaryEl = document.getElementById("vitalsValidationError");
  const submitBtn = document.getElementById("submitTriageBtn");
  if (errors.length > 0) {
    summaryEl.textContent = `Fix invalid vitals before running triage: ${errors.join(" ")}`;
    summaryEl.classList.remove("hidden");
    submitBtn.disabled = true;
    return false;
  }

  summaryEl.textContent = "";
  summaryEl.classList.add("hidden");
  submitBtn.disabled = false;
  return true;
}

async function handleSubmitTriage() {
  if (state.isSubmitting) return;

  const isOffline = Boolean(document.getElementById("offlineToggle").checked);
  state.offlineMode = isOffline;

  if (!state.consentToken) {
    showToast("Log verbal consent first before running triage.", "warn");
    return;
  }
  if (!validateVitalsForm()) {
    showToast("Please fix out-of-range vitals values before submitting.", "error");
    return;
  }

  const submitBtn = document.getElementById("submitTriageBtn");
  state.isSubmitting = true;
  submitBtn.disabled = true;
  submitBtn.textContent = "Saving...";

  try {
    const hbVal = parseFloat(document.getElementById("hbInput").value);
    const sysVal = parseInt(document.getElementById("bpSysInput").value, 10);
    const diaVal = parseInt(document.getElementById("bpDiaInput").value, 10);
    const tempVal = parseFloat(document.getElementById("tempInput").value);
    const spo2Val = parseInt(document.getElementById("spo2Input").value, 10);
    const patientType = document.getElementById("patientTypeSelect").value || "general";
    const ageVal = parseInt(document.getElementById("patientAgeInput").value, 10);
    const age = Number.isNaN(ageVal) ? null : ageVal;
    const gwVal =
      patientType === "pregnancy"
        ? parseInt(document.getElementById("gestationalWeeksInput").value, 10) || null
        : null;
    const symptoms = collectSelectedSymptoms();
    const shortCode = document.getElementById("shortCodeInput").value.trim() || "405";

    // If user previously created an offline-only consent token (e.g. during Drill 1) and is now Online,
    // register a real backend consent token before posting to /api/triage.
    if (!isOffline && state.consentToken.includes("OFFLINE") && document.getElementById("verbalConsentCheckbox").checked) {
      try {
        const consentRes = await apiFetch("/api/consent", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            verbal_confirmed: true,
            language: state.lang,
            short_code: shortCode,
            raw_name: document.getElementById("rawNameInput").value.trim() || null,
            raw_abdm_id: document.getElementById("rawAbdmInput").value.trim() || null,
            patient_type: patientType,
            age,
            gestational_weeks: gwVal,
          }),
        });
        state.consentToken = consentRes.consent_token;
        state.patientToken = consentRes.patient_token;
        state.grantedAt = consentRes.granted_at;
        activateConsentUI();
      } catch {
        // handled cleanly by /api/triage network error handling below
      }
    }

    const payload = {
      consent_token: state.consentToken,
      patient_type: patientType,
      age,
      hb: Number.isNaN(hbVal) ? null : hbVal,
      bp_systolic: Number.isNaN(sysVal) ? null : sysVal,
      bp_diastolic: Number.isNaN(diaVal) ? null : diaVal,
      temp_c: Number.isNaN(tempVal) ? null : tempVal,
      spo2: Number.isNaN(spo2Val) ? null : spo2Val,
      gestational_weeks: gwVal,
      symptoms,
      asr_confidence: state.asrConfidence,
      input_mode: state.asrConfidence < 0.75 ? "icon_buttons" : "voice",
      source_channel: "asha_app",
      language: state.lang,
      offline_mode: isOffline,
      generate_sms: isOffline,
    };

    if (isOffline) {
      await queueOfflineAssessment(payload, shortCode);
      return;
    }

    try {
      const res = await apiFetch("/api/triage", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      renderTriageResult(res);
      showToast(`Triage saved to SQLite: ${res.triage.risk_level} RISK (${res.patient_token}).`, "success");
      checkBackendHealth();
      if (res.escalation) {
        loadDoctorDashboard(res.patient_token, res.escalation.escalation_id);
      }
    } catch (err) {
      if (err && err.isHttpError) {
        // Backend responded with 4xx/5xx (e.g., missing/revoked consent or validation error) — do NOT silently queue offline.
        showToast(`Server rejected triage (${err.status}): ${err.message}`, "error");
        return;
      }
      showToast(`Network unreachable (${err.message}); queuing offline + generating SMS payload.`, "warn");
      await queueOfflineAssessment(payload, shortCode);
    }
  } finally {
    state.isSubmitting = false;
    submitBtn.textContent = "Run Deterministic ICMR Triage & Save";
    validateVitalsForm();
  }
}

async function queueOfflineAssessment(payload, shortCode) {
  const syms = payload.symptoms || [];
  const pType = payload.patient_type || "general";
  const hasHighDangerSym =
    pType === "pregnancy"
      ? syms.some((s) => HIGH_DANGER_SYMPTOMS_CLIENT.has(s))
      : syms.some((s) => ["bleeding", "convulsions", "seizures", "unconscious", "breathlessness"].includes(s));
  const hasPreeclampsiaSign = syms.some((s) =>
    ["severe_headache", "blurred_vision", "pedal_edema", "swelling", "convulsions"].includes(s)
  );
  const hasFever = syms.includes("fever") || (payload.temp_c !== null && payload.temp_c >= 38.0);
  const hasRespRisk = pType !== "pregnancy" && hasFever && payload.spo2 !== null && payload.spo2 < 94 && syms.includes("persistent_cough");
  const hasCardiacRisk =
    pType !== "pregnancy" &&
    syms.includes("chest_pain") &&
    ((payload.bp_systolic !== null && payload.bp_systolic > 160) || (payload.age !== null && payload.age > 50) || pType === "elderly");
  const hasGiLoss = syms.some((s) => ["vomiting_diarrhea", "vomiting", "diarrhea"].includes(s));
  const hasSevereDehydration =
    pType !== "pregnancy" && hasGiLoss && ((payload.bp_systolic !== null && payload.bp_systolic < 90) || (payload.bp_diastolic !== null && payload.bp_diastolic < 60));
  const hasModDehydration =
    pType !== "pregnancy" && !hasSevereDehydration && hasGiLoss && ((payload.bp_systolic !== null && payload.bp_systolic < 100) || (payload.bp_diastolic !== null && payload.bp_diastolic < 65));

  const isHigh =
    (payload.hb !== null && (payload.hb < 7.0 || (pType === "pregnancy" && payload.hb <= 7.5 && (payload.gestational_weeks || (payload.bp_systolic >= 140))))) ||
    (payload.bp_systolic >= 160 || payload.bp_diastolic >= 110) ||
    (pType === "pregnancy" && ((payload.bp_systolic >= 155 || payload.bp_diastolic >= 95) || ((payload.bp_systolic >= 140 || payload.bp_diastolic >= 90) && hasPreeclampsiaSign))) ||
    hasHighDangerSym ||
    hasRespRisk ||
    hasCardiacRisk ||
    hasSevereDehydration ||
    (payload.spo2 !== null && payload.spo2 < 92) ||
    (payload.temp_c !== null && payload.temp_c >= 39.0);

  const isModerate =
    !isHigh &&
    (payload.asr_confidence < 0.75 ||
      hasModDehydration ||
      (payload.hb !== null && payload.hb < 11.0) ||
      (payload.bp_systolic >= 140 || payload.bp_diastolic >= 90) ||
      (payload.temp_c !== null && payload.temp_c >= 38.0) ||
      syms.length > 0);

  const approxRisk = isHigh ? "HIGH" : isModerate ? "MODERATE" : "LOW";

  const smsPayload = buildCompactSmsClient(
    shortCode,
    payload.hb,
    payload.bp_systolic,
    payload.bp_diastolic,
    approxRisk,
    payload.symptoms
  );

  const localSms = JSON.parse(localStorage.getItem(OFFLINE_SMS_KEY) || "[]");
  const nowMs = Date.now();
  const isDupSms = localSms.some(
    (s) =>
      s.patient_token === `GS-${shortCode}` &&
      s.payload === smsPayload &&
      Math.abs(nowMs - Date.parse(s.created_at || 0)) <= 5000
  );
  if (!isDupSms) {
    await enqueueOfflineItem({
      ...payload,
      verbal_confirmed: true,
      short_code: shortCode,
      recorded_at: new Date().toISOString(),
    });
    localSms.unshift({
      patient_token: `GS-${shortCode}`,
      payload: smsPayload,
      char_count: smsPayload.length,
      direction: "QUEUED_OFFLINE_SMS",
      created_at: new Date().toISOString(),
    });
    localStorage.setItem(OFFLINE_SMS_KEY, JSON.stringify(localSms));
  }

  renderTriageResult({
    triage: {
      risk_level: approxRisk,
      referral_target: approxRisk === "HIGH" ? "DISTRICT_HOSPITAL" : approxRisk === "MODERATE" ? "PHC" : "HOME_ASHA",
      automation_halted: approxRisk === "HIGH",
      fired_rules: [
        {
          rule_id: "OFFLINE_QUEUE_ENCRYPTED_SMS",
          description: "Stored in IndexedDB/localStorage queue; SMS fallback payload compressed <160 chars.",
        },
      ],
    },
    localized_guidance: `Offline queued (${approxRisk}). Press Sync Queue when back online.`,
    sms_packet: { payload: smsPayload, char_count: smsPayload.length },
  });
}

async function handleSyncQueue() {
  const queue = await getOfflineQueue();
  if (!queue.length) {
    showToast("Offline queue is empty.", "info");
    return;
  }
  if (state.offlineMode) {
    showToast("Turn off Offline Mode before syncing queued records to FastAPI.", "warn");
    return;
  }

  try {
    const items = queue.map(({ local_id, ...rest }) => rest);
    const res = await apiFetch("/api/sync", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ items }),
    });
    await clearOfflineQueue();
    if (res.synced && res.synced.length) {
      renderTriageResult(res.synced[res.synced.length - 1]);
    }
    showToast(`Synced ${res.synced_count} offline record(s) to SQLite.`, "success");
    checkBackendHealth();
    loadSmsPackets();
  } catch (err) {
    showToast(`Sync failed: ${err.message}`, "error");
  }
}

// ---------------------------------------------------------------------------
// View 2: Vani-Swasthya IVR Simulator & SMS Monitor
// ---------------------------------------------------------------------------
const LOCAL_IVR_PROMPTS = [
  {
    key: "consent",
    prompt: "Welcome to Gramin-Setu Vani-Swasthya. Do you give verbal consent to record health checkup? Press 1 for Yes, 2 for No.",
  },
  {
    key: "severe_headache_vision",
    prompt: "Do you have severe headache or blurred vision today? Press 1 for Yes, 2 for No, 3 if Unsure.",
  },
  {
    key: "swelling_or_dizziness",
    prompt: "Do you have swelling in feet/face or dizziness? Press 1 for Yes, 2 for No, 3 if Unsure.",
  },
  {
    key: "bleeding_or_fever",
    prompt: "Do you have bleeding or high fever? Press 1 for Yes, 2 for No, 3 if Unsure.",
  },
];

function getIvrShortCode() {
  const val = document.getElementById("shortCodeInput").value.trim();
  return val || "406";
}

function showIvrCompletion(riskLevel, smsPayload, consentDenied = false) {
  const box = document.getElementById("ivrCompletionBox");
  const title = document.getElementById("ivrCompletionTitle");
  const payloadEl = document.getElementById("ivrCompletionPayload");
  box.classList.remove("hidden");
  if (consentDenied) {
    title.textContent = "Call Complete — Consent Declined (No Data Saved)";
    title.className = "text-amber-300 font-bold";
    payloadEl.textContent = "Zero PII or clinical packets emitted.";
    return;
  }
  title.textContent = `Call Complete — Risk: ${riskLevel}, SMS Packet Sent`;
  title.className = riskLevel === "HIGH" ? "text-rose-400 font-bold" : "text-emerald-300 font-bold";
  payloadEl.textContent = smsPayload || "SMS packet logged in Niramaya Gateway.";
}

async function startIvrCall() {
  state.ivr = { active: true, busy: false, step: 0, answers: {}, history: [] };
  document.getElementById("ivrCompletionBox").classList.add("hidden");
  document.getElementById("ivrStatusLine").textContent = "CALL CONNECTED";
  document.getElementById("ivrStepCounter").textContent = "Step 0";
  document.getElementById("ivrLogLine").textContent = "DTMF History: Connected";

  if (state.offlineMode) {
    document.getElementById("ivrPromptScreen").textContent = LOCAL_IVR_PROMPTS[0].prompt;
    if (document.getElementById("ivrTtsToggle").checked) speakText(LOCAL_IVR_PROMPTS[0].prompt);
    return;
  }

  try {
    const res = await apiFetch("/api/ivr/step", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: "web-ivr",
        step: 0,
        dtmf_digit: null,
        language: state.lang,
        short_code: getIvrShortCode(),
        answers: {},
      }),
    });
    document.getElementById("ivrPromptScreen").textContent = res.prompt;
    if (document.getElementById("ivrTtsToggle").checked) speakText(res.prompt);
  } catch (err) {
    document.getElementById("ivrPromptScreen").textContent = LOCAL_IVR_PROMPTS[0].prompt;
  }
}

async function completeIvrOffline(shortCode, answers) {
  const symptoms = [];
  let uncertain = 0;
  if (answers.severe_headache_vision === "1") symptoms.push("severe_headache", "blurred_vision");
  else if (answers.severe_headache_vision === "3") uncertain += 1;
  if (answers.swelling_or_dizziness === "1") symptoms.push("pedal_edema", "dizziness");
  else if (answers.swelling_or_dizziness === "3") uncertain += 1;
  if (answers.bleeding_or_fever === "1") symptoms.push("bleeding", "fever");
  else if (answers.bleeding_or_fever === "3") uncertain += 1;

  const isHigh = symptoms.some((s) => HIGH_DANGER_SYMPTOMS_CLIENT.has(s));
  const isMod = !isHigh && (symptoms.length > 0 || uncertain > 0);
  const risk = isHigh ? "HIGH" : isMod ? "MODERATE" : "LOW";
  const smsPayload = buildCompactSmsClient(shortCode, null, null, null, risk, symptoms);

  await enqueueOfflineItem({
    consent_token: `CONSENT-${shortCode}-IVR-${Date.now().toString().slice(-4)}`,
    verbal_confirmed: true,
    short_code: shortCode,
    language: state.lang,
    symptoms,
    asr_confidence: uncertain > 0 ? 0.65 : 1.0,
    input_mode: "ivr_dtmf",
    recorded_at: new Date().toISOString(),
  });

  const localSms = JSON.parse(localStorage.getItem(OFFLINE_SMS_KEY) || "[]");
  localSms.unshift({
    patient_token: `GS-${shortCode}`,
    payload: smsPayload,
    char_count: smsPayload.length,
    direction: "QUEUED_IVR_SMS",
    created_at: new Date().toISOString(),
  });
  localStorage.setItem(OFFLINE_SMS_KEY, JSON.stringify(localSms));
  return { risk, smsPayload };
}

async function sendIvrDtmf(digit) {
  if (!state.ivr.active) {
    showToast("Press 'Start Missed-Call IVR' first to connect the call.", "info");
    return;
  }
  if (state.ivr.busy) return;
  state.ivr.busy = true;

  state.ivr.history.push(digit);
  document.getElementById("ivrLogLine").textContent = `DTMF History: ${state.ivr.history.join(" -> ")}`;
  const shortCode = getIvrShortCode();

  try {
    if (state.offlineMode) {
      const idx = Math.min(state.ivr.step, LOCAL_IVR_PROMPTS.length - 1);
      const valid = idx === 0 ? ["1", "2"] : ["1", "2", "3"];
      if (!valid.includes(digit)) {
        document.getElementById("ivrPromptScreen").textContent = `Invalid key. ${LOCAL_IVR_PROMPTS[idx].prompt}`;
        return;
      }
      const key = LOCAL_IVR_PROMPTS[idx].key;
      state.ivr.answers[key] = digit;
      if (key === "consent" && digit === "2") {
        state.ivr.active = false;
        document.getElementById("ivrStatusLine").textContent = "ENDED (NO CONSENT)";
        document.getElementById("ivrPromptScreen").textContent = "Consent declined. No data saved. Call ended.";
        showIvrCompletion("NONE", "", true);
        return;
      }
      const nextStep = state.ivr.step + 1;
      if (nextStep < LOCAL_IVR_PROMPTS.length) {
        state.ivr.step = nextStep;
        document.getElementById("ivrStepCounter").textContent = `Step ${nextStep}`;
        document.getElementById("ivrPromptScreen").textContent = LOCAL_IVR_PROMPTS[nextStep].prompt;
        if (document.getElementById("ivrTtsToggle").checked) speakText(LOCAL_IVR_PROMPTS[nextStep].prompt);
        return;
      }
      const { risk, smsPayload } = await completeIvrOffline(shortCode, state.ivr.answers);
      state.ivr.active = false;
      document.getElementById("ivrStatusLine").textContent = `COMPLETED · ${risk}`;
      document.getElementById("ivrPromptScreen").textContent = `Offline IVR complete (${risk}). Queued SMS packet.`;
      showIvrCompletion(risk, smsPayload, false);
      await loadSmsPackets();
      return;
    }

    const res = await apiFetch("/api/ivr/step", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: "web-ivr",
        step: state.ivr.step,
        dtmf_digit: digit,
        language: state.lang,
        short_code: shortCode,
        answers: state.ivr.answers,
      }),
    });

    state.ivr.step = res.step;
    state.ivr.answers = res.answers || {};
    document.getElementById("ivrStepCounter").textContent = `Step ${res.step}`;
    document.getElementById("ivrPromptScreen").textContent = res.prompt;
    if (document.getElementById("ivrTtsToggle").checked) speakText(res.prompt);

    if (res.completed) {
      state.ivr.active = false;
      const risk = res.triage_outcome?.triage?.risk_level || "DONE";
      const smsPayload = res.triage_outcome?.sms_packet?.payload || "";
      document.getElementById("ivrStatusLine").textContent = res.consent_denied
        ? "ENDED (NO CONSENT)"
        : `COMPLETED · ${risk}`;
      showIvrCompletion(risk, smsPayload, Boolean(res.consent_denied));
      await loadSmsPackets();
      await checkBackendHealth();
      if (res.triage_outcome?.escalation) {
        await loadDoctorDashboard(
          res.triage_outcome.patient_token,
          res.triage_outcome.escalation.escalation_id
        );
      }
    }
  } catch (err) {
    document.getElementById("ivrPromptScreen").textContent = `IVR step error: ${err.message}`;
  } finally {
    state.ivr.busy = false;
  }
}

function resetIvrCall() {
  // Interrupt any active TTS utterance immediately before resetting call state
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
  state.ivr = { active: false, busy: false, step: 0, answers: {}, history: [] };
  document.getElementById("ivrCompletionBox").classList.add("hidden");
  document.getElementById("ivrStatusLine").textContent = "IDLE — READY";
  document.getElementById("ivrStepCounter").textContent = "Step 0";
  document.getElementById("ivrPromptScreen").textContent =
    'Press "Start Missed-Call IVR" below to trigger automated voice callback (1 = Yes, 2 = No).';
  document.getElementById("ivrLogLine").textContent = "DTMF History: —";
}

async function loadSmsPackets() {
  const container = document.getElementById("smsPacketList");
  let packets = [];
  try {
    const localSms = JSON.parse(localStorage.getItem(OFFLINE_SMS_KEY) || "[]");
    packets = [...localSms];
  } catch {
    packets = [];
  }

  try {
    const res = await apiFetch("/api/sms?limit=25");
    packets = [...packets, ...(res.packets || [])];
  } catch {
    // offline or backend unavailable
  }

  // Always show newest SMS packets first so newly completed IVR calls appear immediately at the top
  packets.sort((a, b) => (Date.parse(b.created_at || 0) || 0) - (Date.parse(a.created_at || 0) || 0));

  if (!packets.length) {
    container.innerHTML = `<p class="text-xs text-slate-500">No SMS packets recorded yet.</p>`;
    return;
  }

  container.innerHTML = packets
    .map((pkt) => {
      const len = pkt.char_count || pkt.payload.length;
      const isHigh = pkt.payload.includes("RISK:HIGH");
      const badgeClass = isHigh
        ? "bg-rose-100 text-rose-800 border-rose-300"
        : pkt.payload.includes("RISK:MODERATE")
        ? "bg-amber-100 text-amber-800 border-amber-300"
        : "bg-emerald-100 text-emerald-800 border-emerald-300";

      const dir = pkt.direction || "SMS";
      const channelClass =
        dir === "QUEUED_IVR_SMS"
          ? "bg-sky-100 text-sky-900 border-sky-300"
          : dir.includes("OFFLINE")
          ? "bg-amber-100 text-amber-900 border-amber-300"
          : "bg-emerald-100 text-emerald-900 border-emerald-300";

      return `
        <div class="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-1.5">
          <div class="flex flex-wrap items-center justify-between gap-2 text-[11px]">
            <div class="flex items-center gap-2">
              <span class="font-bold text-slate-900">${pkt.patient_token}</span>
              <span class="px-2 py-0.5 rounded border font-bold ${channelClass}">${dir}</span>
            </div>
            <span class="px-2 py-0.5 rounded-full border font-bold ${badgeClass}">${len}/160 chars</span>
          </div>
          <div class="font-mono text-xs bg-slate-900 text-emerald-300 px-3 py-2 rounded-lg break-all font-semibold">
            ${pkt.payload}
          </div>
          <div class="text-[11px] text-slate-500">${pkt.created_at || ""}</div>
        </div>
      `;
    })
    .join("");
}

// ---------------------------------------------------------------------------
// View 3: Sehat-Setu PHC Doctor Dashboard + Copi-style Longitudinal Timeline
// ---------------------------------------------------------------------------
async function loadDoctorDashboard(preferredPatientToken = null, preferredEscalationId = null) {
  const queueEl = document.getElementById("escalationQueueList");
  const dirEl = document.getElementById("patientDirectoryList");

  try {
    const [escRes, patRes] = await Promise.all([
      apiFetch("/api/escalations"),
      apiFetch("/api/patients"),
    ]);

    const escalations = escRes.escalations || [];
    const pendingCount = escalations.filter((e) => e.status === "PENDING").length;
    document.getElementById("pendingEscBadge").textContent = String(pendingCount);

    if (!escalations.length) {
      queueEl.innerHTML = `<p class="text-xs text-slate-500">No active escalations in queue.</p>`;
    } else {
      queueEl.innerHTML = escalations
        .map((esc) => {
          const isPending = esc.status === "PENDING";
          const conf = Number(esc.asr_confidence ?? 1.0);
          const confClass =
            conf < 0.75
              ? "bg-amber-100 text-amber-900 border-amber-300"
              : "bg-emerald-100 text-emerald-800 border-emerald-300";
          const statusClass = isPending
            ? "bg-rose-600 text-white"
            : "bg-emerald-600 text-white";

          return `
            <div class="rounded-xl border ${isPending ? "border-rose-300 bg-rose-50/40" : "border-slate-200 bg-slate-50"} p-3 space-y-2 cursor-pointer hover:border-teal-500 transition esc-card"
                 data-patient="${esc.patient_token}" data-esc-id="${esc.id}">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex items-center gap-2">
                  <span class="font-bold text-sm text-slate-900">${esc.patient_token}</span>
                  <span class="px-2 py-0.5 rounded-full text-[11px] font-bold ${statusClass}">${esc.status}</span>
                </div>
                <span class="px-2 py-0.5 rounded-full text-[11px] font-bold border ${confClass}">
                  ASR: ${conf.toFixed(2)}
                </span>
              </div>
              <p class="text-xs text-slate-700">${esc.reason}</p>
              <div class="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                <span>${esc.created_at}</span>
                ${
                  isPending
                    ? `<button type="button" data-accept-id="${esc.id}" data-patient="${esc.patient_token}"
                         class="accept-esc-inline-btn px-2.5 py-1 rounded-lg bg-teal-700 hover:bg-teal-800 text-white font-bold">
                         Accept Handover &amp; Call
                       </button>`
                    : `<span class="text-emerald-700 font-semibold">Accepted by ${esc.accepted_by || "PHC Doctor"}</span>`
                }
              </div>
            </div>
          `;
        })
        .join("");
    }

    const patients = patRes.patients || [];
    if (!patients.length) {
      dirEl.innerHTML = `<p class="text-xs text-slate-500">No tokenized patients stored.</p>`;
    } else {
      dirEl.innerHTML = patients
        .map((p) => {
          const lv = p.latest_vitals;
          const risk = lv ? lv.risk_level : "LOW";
          return `
            <button type="button" data-patient="${p.patient_token}"
              class="pat-dir-btn w-full text-left rounded-xl border border-slate-200 hover:border-teal-500 bg-slate-50 p-2.5 flex items-center justify-between gap-2 transition">
              <div>
                <div class="text-xs font-bold text-slate-900">${p.patient_token} · ${p.masked_label}</div>
                <div class="text-[11px] text-slate-500">
                  ${p.patient_type === "elderly" ? "Elderly" : p.patient_type === "pregnancy" ? "Pregnancy" : "General"} · Lang: ${(p.language || "hi").toUpperCase()} · ${lv ? `HB ${lv.hb ?? "NA"} | BP ${lv.bp_systolic ?? "NA"}/${lv.bp_diastolic ?? "NA"}` : "No vitals"}
                </div>
              </div>
              <span class="px-2 py-0.5 rounded-full text-[11px] font-bold risk-badge-${risk}">${risk}</span>
            </button>
          `;
        })
        .join("");
    }

    queueEl.querySelectorAll(".esc-card").forEach((card) => {
      card.addEventListener("click", (ev) => {
        if (ev.target.closest(".accept-esc-inline-btn")) return;
        loadPatientTimeline(
          card.getAttribute("data-patient"),
          Number(card.getAttribute("data-esc-id"))
        );
      });
    });

    queueEl.querySelectorAll(".accept-esc-inline-btn").forEach((btn) => {
      btn.addEventListener("click", async (ev) => {
        ev.stopPropagation();
        const escId = Number(btn.getAttribute("data-accept-id"));
        const pTok = btn.getAttribute("data-patient");
        await acceptEscalation(escId, pTok);
      });
    });

    dirEl.querySelectorAll(".pat-dir-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        loadPatientTimeline(btn.getAttribute("data-patient"), null);
      });
    });

    // Auto-select preferred patient or top escalation/patient
    const targetToken =
      preferredPatientToken ||
      state.selectedPatientToken ||
      (escalations[0] && escalations[0].patient_token) ||
      (patients[0] && patients[0].patient_token);

    if (targetToken) {
      const matchingEsc =
        preferredEscalationId ||
        (escalations.find((e) => e.patient_token === targetToken && e.status === "PENDING") || {}).id ||
        null;
      await loadPatientTimeline(targetToken, matchingEsc);
    }
  } catch (err) {
    queueEl.innerHTML = `<p class="text-xs text-rose-600">Unable to load dashboard: ${err.message}</p>`;
  }
}

async function loadPatientTimeline(patientToken, escalationId = null) {
  try {
    const data = await apiFetch(`/api/patients/${encodeURIComponent(patientToken)}/timeline`);
    state.selectedPatientToken = patientToken;
    const timeline = data.timeline || [];
    const latest = timeline[timeline.length - 1] || null;
    const escalations = data.escalations || [];
    const pendingEsc = escalations.find((e) => e.status === "PENDING") || null;
    const activeEscId = escalationId || (pendingEsc ? pendingEsc.id : null);
    state.selectedEscalationId = activeEscId;

    document.getElementById("timelineEmptyState").classList.add("hidden");
    document.getElementById("patientTimelineContent").classList.remove("hidden");

    document.getElementById("tlPatientToken").textContent = data.patient.patient_token;
    const risk = latest ? latest.risk_level : "LOW";
    const riskBadge = document.getElementById("tlRiskBadge");
    riskBadge.textContent = `${risk} RISK`;
    riskBadge.className = `px-2.5 py-0.5 rounded-full text-xs font-extrabold uppercase risk-badge-${risk}`;

    const conf = latest ? Number(latest.asr_confidence ?? 1.0) : 1.0;
    const confBadge = document.getElementById("tlConfidenceBadge");
    confBadge.textContent = `ASR Confidence: ${conf.toFixed(2)}${conf < 0.75 ? " (Low — Icon Verified)" : ""}`;
    confBadge.className =
      conf < 0.75
        ? "px-2.5 py-0.5 rounded-full text-xs font-bold bg-amber-100 text-amber-900 border border-amber-300"
        : "px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 border border-emerald-300";

    const pType = data.patient.patient_type || "general";
    const typeLabel =
      pType === "pregnancy" ? "Pregnancy-Related" : pType === "elderly" ? "Elderly" : "General Adult";
    const metaParts = [data.patient.masked_label, `Type: ${typeLabel}`];
    if (pType === "pregnancy" && data.patient.gestational_weeks) {
      metaParts.push(`Gestation: ${data.patient.gestational_weeks} wks`);
    } else if (data.patient.age) {
      metaParts.push(`Age: ${data.patient.age} yrs`);
    }
    metaParts.push(`Consent Token: ${data.patient.consent_token}`);
    document.getElementById("tlMetaSubtitle").textContent = metaParts.join(" · ");

    document.getElementById("tlReferralTarget").textContent = latest
      ? `${latest.referral_target} — ${latest.guidance_summary}`
      : "No referral recorded";
    document.getElementById("tlFollowupDue").textContent = latest
      ? `Next check due: ${latest.followup_due_at}`
      : "24-hour follow-up pending";

    const escForAudio = escalations[0];
    document.getElementById("tlAudioRef").textContent = escForAudio
      ? escForAudio.audio_note_stub
      : `audio://stub/${patientToken}/visit.wav (TTS Handover Ready)`;

    state.selectedAudioSummary = latest
      ? `Clinical handover for ${patientToken}. Risk level ${latest.risk_level}. Hemoglobin ${latest.hb ?? "not recorded"}, blood pressure ${latest.bp_systolic ?? "NA"} over ${latest.bp_diastolic ?? "NA"}. Symptoms: ${(latest.symptoms || []).join(", ") || "none"}. Referral: ${latest.referral_target}.`
      : `Patient ${patientToken} registered.`;

    const acceptBtn = document.getElementById("tlAcceptHandoverBtn");
    if (pendingEsc) {
      state.selectedEscalationId = pendingEsc.id;
      acceptBtn.classList.remove("hidden");
    } else {
      acceptBtn.classList.add("hidden");
    }

    const visitsEl = document.getElementById("tlVisitsList");
    visitsEl.innerHTML = timeline.length
      ? timeline
          .slice()
          .reverse()
          .map(
            (v) => `
          <div class="rounded-xl border border-slate-200 bg-slate-50 p-3 space-y-1.5">
            <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span class="font-bold text-slate-900">${v.recorded_at} · Channel: ${v.source_channel} (${v.input_mode})</span>
              <span class="px-2 py-0.5 rounded-full font-bold risk-badge-${v.risk_level}">${v.risk_level}</span>
            </div>
            <div class="text-xs text-slate-800 font-mono">
              HB: ${v.hb ?? "NA"} g/dL · BP: ${v.bp_systolic ?? "NA"}/${v.bp_diastolic ?? "NA"} · Temp: ${v.temp_c ?? "NA"} °C · SpO2: ${v.spo2 ?? "NA"}%
            </div>
            <div class="text-xs text-slate-700">
              Symptoms: <span class="font-semibold">${(v.symptoms || []).join(", ") || "None"}</span>
            </div>
            <div class="text-[11px] text-slate-600">
              Rules Fired: ${(v.fired_rules || []).map((r) => r.rule_id).join(", ")}
            </div>
          </div>
        `
          )
          .join("")
      : `<p class="text-xs text-slate-500">No vitals visits logged yet.</p>`;

    const smsEl = document.getElementById("tlSmsList");
    const pkts = data.sms_packets || [];
    smsEl.innerHTML = pkts.length
      ? pkts
          .map(
            (s) => `
          <div class="font-mono text-xs bg-slate-900 text-emerald-300 px-3 py-2 rounded-lg flex items-center justify-between gap-2">
            <span class="break-all">${s.payload}</span>
            <span class="text-[11px] text-slate-400 whitespace-nowrap">${s.char_count}/160</span>
          </div>
        `
          )
          .join("")
      : `<p class="text-xs text-slate-500">No SMS packets for this patient.</p>`;
  } catch (err) {
    document.getElementById("timelineEmptyState").classList.remove("hidden");
    document.getElementById("patientTimelineContent").classList.add("hidden");
    showToast(`Timeline error: ${err.message}`, "error");
  }
}

async function acceptEscalation(escId, patientToken = null) {
  if (!escId) return;
  try {
    const res = await apiFetch(`/api/escalations/${escId}/accept`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ doctor_name: "Dr. PHC Duty Officer" }),
    });
    showToast(
      `Handover ACCEPTED for ${res.patient_token} by ${res.accepted_by}. Calling patient & ASHA now.`,
      "success"
    );
    await loadDoctorDashboard(patientToken || res.patient_token, null);
    checkBackendHealth();
  } catch (err) {
    showToast(`Accept handover error: ${err.message}`, "error");
  }
}

async function purgePatientFromTimeline() {
  const token = state.selectedPatientToken;
  if (!token) return;
  try {
    const res = await apiFetch(`/api/consent/${encodeURIComponent(token)}`, {
      method: "DELETE",
    });
    state.selectedPatientToken = null;
    state.selectedEscalationId = null;
    document.getElementById("patientTimelineContent").classList.add("hidden");
    document.getElementById("timelineEmptyState").classList.remove("hidden");
    showToast(`Revoked consent & purged ${token} from SQLite: ${JSON.stringify(res.deleted_rows)}`, "success");
    await loadDoctorDashboard();
    loadSmsPackets();
    checkBackendHealth();
  } catch (err) {
    showToast(`Purge error: ${err.message}`, "error");
  }
}

// ---------------------------------------------------------------------------
// Persistent 3-Button Failure Drill Bar (Live Execution)
// ---------------------------------------------------------------------------
function setDrillStatus(text) {
  document.getElementById("drillStatusText").textContent = text;
}

async function triggerNetworkDropDrill() {
  state.offlineMode = true;
  document.getElementById("offlineToggle").checked = true;
  checkBackendHealth();

  if (!state.consentToken) {
    const code = document.getElementById("shortCodeInput").value.trim() || "407";
    document.getElementById("shortCodeInput").value = code;
    document.getElementById("verbalConsentCheckbox").checked = true;
    state.consentToken = `CONSENT-${code}-OFFLINE-${Date.now().toString().slice(-4)}`;
    state.patientToken = `GS-${code}`;
    state.grantedAt = new Date().toISOString();
    activateConsentUI();
  }

  document.getElementById("hbInput").value = "7.4";
  document.getElementById("bpSysInput").value = "150";
  document.getElementById("bpDiaInput").value = "94";
  syncSymptomsToUi(["dizziness"]);

  await handleSubmitTriage();
  loadSmsPackets();
  const queue = await getOfflineQueue();
  setDrillStatus(
    `DRILL 1 ACTIVE: Network dropped -> Offline queue (${queue.length}) -> <160-char SMS packet generated.`
  );
  showToast("Failure Drill 1: Network dropped! Queued to IndexedDB/localStorage & generated <160-char SMS.", "warn");
}

async function triggerLowAsrDrill() {
  setTab("view1");
  if (!state.consentToken) {
    const code = document.getElementById("shortCodeInput").value.trim() || "403";
    document.getElementById("shortCodeInput").value = code;
    document.getElementById("verbalConsentCheckbox").checked = true;
    if (!state.offlineMode) {
      try {
        const res = await apiFetch("/api/consent", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ verbal_confirmed: true, language: state.lang, short_code: code }),
        });
        state.consentToken = res.consent_token;
        state.patientToken = res.patient_token;
        state.grantedAt = res.granted_at;
      } catch {
        state.consentToken = `CONSENT-${code}-OFFLINE-${Date.now().toString().slice(-4)}`;
        state.patientToken = `GS-${code}`;
        state.grantedAt = new Date().toISOString();
      }
    } else {
      state.consentToken = `CONSENT-${code}-OFFLINE-${Date.now().toString().slice(-4)}`;
      state.patientToken = `GS-${code}`;
      state.grantedAt = new Date().toISOString();
    }
    activateConsentUI();
  }
  document.getElementById("voiceTranscriptInput").value = "[noisy rural audio — unclear dialect]";
  updateAsrConfidenceUI(0.54);
  speakText(I18N[state.lang].fallbackReadback);
  setDrillStatus("DRILL 2 ACTIVE: ASR confidence 0.54 < 0.75 -> Auto-switched to 3 large icon buttons + TTS readback.");
  showToast("Failure Drill 2: ASR confidence dropped to 0.54 (< 0.75). Switched to 3 large icon buttons + TTS!", "warn");
}

async function triggerHighRiskDrill() {
  state.offlineMode = false;
  document.getElementById("offlineToggle").checked = false;
  await checkBackendHealth();

  const shortCode = "408";
  applyPatientTypeUI("pregnancy");
  document.getElementById("shortCodeInput").value = shortCode;
  document.getElementById("verbalConsentCheckbox").checked = true;

  try {
    const consentRes = await apiFetch("/api/consent", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        verbal_confirmed: true,
        language: state.lang,
        short_code: shortCode,
        patient_type: "pregnancy",
        gestational_weeks: 30,
      }),
    });
    state.consentToken = consentRes.consent_token;
    state.patientToken = consentRes.patient_token;
    state.grantedAt = consentRes.granted_at;
    activateConsentUI();

    document.getElementById("hbInput").value = "6.8";
    document.getElementById("bpSysInput").value = "162";
    document.getElementById("bpDiaInput").value = "102";
    syncSymptomsToUi(["severe_headache", "blurred_vision"]);

    const triageRes = await apiFetch("/api/triage", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        consent_token: state.consentToken,
        patient_type: "pregnancy",
        hb: 6.8,
        bp_systolic: 162,
        bp_diastolic: 102,
        gestational_weeks: 30,
        symptoms: ["severe_headache", "blurred_vision"],
        asr_confidence: 0.91,
        input_mode: "voice",
        source_channel: "failure_drill",
        language: state.lang,
        generate_sms: true,
        force_high_risk_drill: true,
      }),
    });

    renderTriageResult(triageRes);
    setTab("view3");
    await loadDoctorDashboard(
      triageRes.patient_token,
      triageRes.escalation ? triageRes.escalation.escalation_id : null
    );
    await checkBackendHealth();
    setDrillStatus(
      `DRILL 3 ACTIVE: HIGH-risk flag halted automation -> Escalation #${triageRes.escalation?.escalation_id || ""} live in View 3!`
    );
    showToast(
      `Failure Drill 3: Automation HALTED on ${triageRes.patient_token}! Mandatory escalation live in View 3.`,
      "error"
    );
  } catch (err) {
    showToast(`Drill 3 failed (ensure FastAPI server is running): ${err.message}`, "error");
  }
}

// ---------------------------------------------------------------------------
// Event Wiring & Initialization
// ---------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  if ("serviceWorker" in navigator && window.location.protocol !== "file:") {
    navigator.serviceWorker.register("sw.js").catch(() => null);
  }

  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => setTab(btn.getAttribute("data-tab")));
  });

  // Language switcher
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => applyLanguage(btn.getAttribute("data-lang")));
  });

  // Offline toggle
  document.getElementById("offlineToggle").addEventListener("change", (e) => {
    state.offlineMode = e.target.checked;
    checkBackendHealth();
    showToast(
      state.offlineMode
        ? "Offline Mode ON: Triage submissions will queue locally and generate <160-char SMS payloads."
        : "Offline Mode OFF: Connected to FastAPI backend.",
      state.offlineMode ? "warn" : "info"
    );
  });

  document.getElementById("syncQueueBtn").addEventListener("click", handleSyncQueue);
  document.getElementById("patientTypeSelect").addEventListener("change", (e) => {
    applyPatientTypeUI(e.target.value);
  });
  document.getElementById("grantConsentBtn").addEventListener("click", handleGrantConsent);
  document.getElementById("revokePurgeBtn").addEventListener("click", handleRevokePurge);

  // OCR handlers
  document.getElementById("mcpFileInput").addEventListener("change", (e) => {
    if (e.target.files && e.target.files[0]) processMcpImage(e.target.files[0]);
  });
  document.getElementById("sampleMcpBtn").addEventListener("click", async () => {
    const file = await generateSampleMcpCardFile();
    processMcpImage(file);
  });

  // Voice + ASR gate handlers
  document.getElementById("startVoiceBtn").addEventListener("click", startWebSpeechInput);
  document.getElementById("whisperStubBtn").addEventListener("click", handleWhisperStub);
  document.getElementById("extractTranscriptBtn").addEventListener("click", handleExtractTranscript);
  document.getElementById("asrConfidenceSlider").addEventListener("input", (e) => {
    updateAsrConfidenceUI(parseFloat(e.target.value));
  });
  document.getElementById("ttsReadbackFallbackBtn").addEventListener("click", () => {
    speakText(I18N[state.lang].fallbackReadback);
  });
  document.querySelectorAll(".icon-symptom-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.classList.toggle("selected");
      const selectedIcons = Array.from(
        document.querySelectorAll(".icon-symptom-btn.selected")
      ).map((b) => b.getAttribute("data-symptom"));
      const checkedBoxes = Array.from(
        document.querySelectorAll(".symptom-cb:checked")
      ).map((cb) => cb.value);
      const code = btn.getAttribute("data-symptom");
      const merged = new Set([...checkedBoxes, ...selectedIcons]);
      if (!btn.classList.contains("selected")) merged.delete(code);
      syncSymptomsToUi(Array.from(merged));
    });
  });
  document.querySelectorAll(".symptom-cb").forEach((cb) => {
    cb.addEventListener("change", () => {
      document.querySelectorAll(`.icon-symptom-btn[data-symptom="${cb.value}"]`).forEach((btn) => {
        btn.classList.toggle("selected", cb.checked);
      });
    });
  });

  // Vitals live validation + Triage + TTS guidance
  document.querySelectorAll(".vitals-input").forEach((el) => {
    el.addEventListener("input", validateVitalsForm);
    el.addEventListener("change", validateVitalsForm);
  });
  document.getElementById("submitTriageBtn").addEventListener("click", handleSubmitTriage);
  document.getElementById("speakGuidanceBtn").addEventListener("click", () => {
    speakText(state.lastGuidanceText);
  });

  // View 2 IVR & SMS
  document.getElementById("startIvrCallBtn").addEventListener("click", startIvrCall);
  document.getElementById("resetIvrCallBtn").addEventListener("click", resetIvrCall);
  document.getElementById("ivrTtsToggle").addEventListener("change", (e) => {
    if (!e.target.checked && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
  });
  if ("speechSynthesis" in window) {
    window.speechSynthesis.addEventListener("voiceschanged", updateTtsVoiceNotice);
  }
  document.getElementById("refreshSmsBtn").addEventListener("click", loadSmsPackets);
  document.getElementById("clearLocalSmsBtn").addEventListener("click", async () => {
    await clearOfflineQueue();
    await loadSmsPackets();
    showToast("Cleared local browser offline queue & cached SMS entries.", "info");
  });
  document.querySelectorAll(".dtmf-key").forEach((btn) => {
    btn.addEventListener("click", () => sendIvrDtmf(btn.getAttribute("data-dtmf")));
  });

  // View 3 Doctor Dashboard
  document.getElementById("refreshDashboardBtn").addEventListener("click", () => loadDoctorDashboard());
  document.getElementById("tlAcceptHandoverBtn").addEventListener("click", () => {
    acceptEscalation(state.selectedEscalationId, state.selectedPatientToken);
  });
  document.getElementById("tlPurgePatientBtn").addEventListener("click", purgePatientFromTimeline);
  document.getElementById("tlPlayAudioStubBtn").addEventListener("click", () => {
    speakText(state.selectedAudioSummary, "en-IN");
    showToast("Playing audio handover stub via browser SpeechSynthesis.", "info");
  });

  // Persistent Failure Drill Bar
  document.getElementById("drillNetworkDropBtn").addEventListener("click", triggerNetworkDropDrill);
  document.getElementById("drillLowAsrBtn").addEventListener("click", triggerLowAsrDrill);
  document.getElementById("drillHighRiskBtn").addEventListener("click", triggerHighRiskDrill);

  applyLanguage("en");
  applyPatientTypeUI("general");
  updateAsrConfidenceUI(0.92);
  validateVitalsForm();
  refreshOfflineQueueCount();
  checkBackendHealth();
  loadSmsPackets();
  loadDoctorDashboard();
});
