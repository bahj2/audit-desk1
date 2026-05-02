import { useEffect, useState, useRef, useCallback } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X, Play, Stop, MagnifyingGlass, SpeakerHigh, GenderMale, GenderFemale, Globe, CaretDown } from "@phosphor-icons/react";
import axios from "axios";
import { API } from "./constants";

// Fallback hardcoded voices (used if API fails)
const FALLBACK_VOICES = {
  km: { name: "Khmer", male: [{ id: "dara", name: "Piseth (Male)", code: "km-KH-PisethNeural" }, { id: "mms_khmer", name: "Meta AI (Male)", code: "mms-tts-khm" }], female: [{ id: "sophea", name: "Sreymom (Female)", code: "km-KH-SreymomNeural" }, { id: "mms_khmer_f", name: "Meta AI (Female)", code: "mms-tts-khm-f" }] },
  en: { name: "English", male: [{ id: "en_m1", name: "Guy (Male)", code: "en-US-GuyNeural" }], female: [{ id: "en_f1", name: "Jenny (Female)", code: "en-US-JennyNeural" }] },
  th: { name: "Thai", male: [{ id: "th_m1", name: "Niwat (Male)", code: "th-TH-NiwatNeural" }], female: [{ id: "th_f1", name: "Premwadee (Female)", code: "th-TH-PremwadeeNeural" }] },
};

// Language display names
const LANG_NAMES = {
  km: "Khmer", en: "English", zh: "Chinese", ja: "Japanese", ko: "Korean", th: "Thai",
  vi: "Vietnamese", es: "Spanish", fr: "French", de: "German", hi: "Hindi", id: "Indonesian",
  pt: "Portuguese", ru: "Russian", ar: "Arabic", it: "Italian", ms: "Malay", lo: "Lao",
  my: "Myanmar", tl: "Filipino", nl: "Dutch", pl: "Polish", tr: "Turkish", sv: "Swedish",
  da: "Danish", fi: "Finnish", nb: "Norwegian", cs: "Czech", el: "Greek", he: "Hebrew",
  hu: "Hungarian", ro: "Romanian", sk: "Slovak", uk: "Ukrainian", bg: "Bulgarian",
  hr: "Croatian", lt: "Lithuanian", lv: "Latvian", et: "Estonian", sl: "Slovenian",
  sr: "Serbian", ca: "Catalan", eu: "Basque", gl: "Galician", ta: "Tamil", te: "Telugu",
  bn: "Bengali", gu: "Gujarati", kn: "Kannada", ml: "Malayalam", mr: "Marathi", pa: "Punjabi",
  ur: "Urdu", fa: "Persian", sw: "Swahili", am: "Amharic", ne: "Nepali", si: "Sinhala",
  af: "Afrikaans", cy: "Welsh", ga: "Irish", mt: "Maltese", is: "Icelandic", mk: "Macedonian",
  bs: "Bosnian", sq: "Albanian", az: "Azerbaijani", ka: "Georgian", hy: "Armenian",
  uz: "Uzbek", kk: "Kazakh", mn: "Mongolian", ps: "Pashto", so: "Somali", zu: "Zulu",
  jv: "Javanese", su: "Sundanese", fil: "Filipino", wuu: "Wu Chinese", yue: "Cantonese",
};

const VoicePickerModal = ({ open, onClose, onSelect, actorGender, actorName, targetLanguage, isDark, token }) => {
  const d = isDark;
  const [allVoices, setAllVoices] = useState(null);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState("");
  const [expandedLang, setExpandedLang] = useState(null);
  const [playingVoice, setPlayingVoice] = useState(null);
  const [previewLoading, setPreviewLoading] = useState(null);
  const [geminiVoices, setGeminiVoices] = useState([]);
  const [geminiExpanded, setGeminiExpanded] = useState(true);
  const [kiriVoices, setKiriVoices] = useState([]);
  const [kiriEnabled, setKiriEnabled] = useState(false);
  const [kiriExpanded, setKiriExpanded] = useState(true);
  // VoxCPM2 state
  const [voxcpmExpanded, setVoxcpmExpanded] = useState(true);
  const [voxcpmInstruction, setVoxcpmInstruction] = useState("");
  const [voxcpmRefFile, setVoxcpmRefFile] = useState(null);
  const [voxcpmUploading, setVoxcpmUploading] = useState(false);
  const voxcpmFileRef = useRef(null);
  // KiriTTS OAuth session (for voice clones). Stored in localStorage.
  const [kiriSession, setKiriSession] = useState(() => {
    try {
      const raw = localStorage.getItem("voxidub_kiri_session");
      return raw ? JSON.parse(raw) : null;
    } catch { return null; }
  });
  const [kiriLoginOpen, setKiriLoginOpen] = useState(false);
  const [kiriEmail, setKiriEmail] = useState("");
  const [kiriPassword, setKiriPassword] = useState("");
  const [kiriLoggingIn, setKiriLoggingIn] = useState(false);
  const [kiriLoginErr, setKiriLoginErr] = useState("");
  const [customClones, setCustomClones] = useState(() => {
    // Load user-added Kiri voice clone IDs from localStorage (survives reloads)
    try {
      const raw = localStorage.getItem("voxidub_kiri_clones");
      return raw ? JSON.parse(raw) : [];
    } catch { return []; }
  });
  const [cloneInputOpen, setCloneInputOpen] = useState(false);
  const [cloneIdInput, setCloneIdInput] = useState("");
  const [cloneLabelInput, setCloneLabelInput] = useState("");
  const [cloneGenderInput, setCloneGenderInput] = useState("MALE");
  const audioRef = useRef(null);

  // Fetch all Edge TTS voices + Gemini voices + Kiri voices from API
  const fetchAllVoices = useCallback(async () => {
    setLoading(true);
    try {
      const [edgeRes, gemRes, kiriRes] = await Promise.allSettled([
        axios.get(`${API}/edge-voices`),
        axios.get(`${API}/gemini-voices`),
        axios.get(`${API}/kiri-voices`),
      ]);
      if (edgeRes.status === "fulfilled") setAllVoices(edgeRes.value.data);
      else setAllVoices(null);
      if (gemRes.status === "fulfilled") setGeminiVoices(gemRes.value.data.voices || []);
      else setGeminiVoices([]);
      if (kiriRes.status === "fulfilled" && kiriRes.value.data.enabled) {
        setKiriVoices(kiriRes.value.data.voices || []);
        setKiriEnabled(true);
      } else {
        setKiriVoices([]);
        setKiriEnabled(false);
      }
      // Auto-expand target language or Khmer
      const targetLang = targetLanguage?.split("-")[0] || "km";
      setExpandedLang(targetLang);
    } finally {
      setLoading(false);
    }
  }, [targetLanguage]);

  useEffect(() => {
    if (open) fetchAllVoices();
  }, [open, fetchAllVoices]);

  const stopPreview = () => {
    if (audioRef.current) { audioRef.current.pause(); audioRef.current = null; }
    setPlayingVoice(null);
    setPreviewLoading(null);
  };

  const addKiriClone = () => {
    const id = cloneIdInput.trim();
    if (!id) return;
    const label = cloneLabelInput.trim() || id;
    const next = [...customClones, { name: id, khmer_name: label, gender: cloneGenderInput, style: "My clone" }];
    setCustomClones(next);
    try { localStorage.setItem("voxidub_kiri_clones", JSON.stringify(next)); } catch { /* noop */ }
    setCloneIdInput(""); setCloneLabelInput(""); setCloneInputOpen(false);
  };
  const removeKiriClone = (voiceId) => {
    const next = customClones.filter(c => c.name !== voiceId);
    setCustomClones(next);
    try { localStorage.setItem("voxidub_kiri_clones", JSON.stringify(next)); } catch { /* noop */ }
  };

  // Login to KiriTTS and cache JWT + clone list in localStorage.
  const connectKiriAccount = async () => {
    if (!kiriEmail.trim() || !kiriPassword) return;
    setKiriLoggingIn(true); setKiriLoginErr("");
    try {
      const r = await axios.post(
        `${API}/kiri-login`,
        { email: kiriEmail.trim(), password: kiriPassword },
        { headers: { Authorization: `Bearer ${token}` }, timeout: 20000 }
      );
      const session = {
        jwt: r.data.jwt,
        clones: r.data.clones || [],
        connectedAt: Date.now(),
        email: kiriEmail.trim(),
      };
      setKiriSession(session);
      try { localStorage.setItem("voxidub_kiri_session", JSON.stringify(session)); } catch { /* noop */ }
      setKiriLoginOpen(false);
      setKiriEmail(""); setKiriPassword("");
    } catch (e) {
      setKiriLoginErr(e.response?.data?.detail || e.message || "Login failed");
    } finally {
      setKiriLoggingIn(false);
    }
  };

  const disconnectKiri = () => {
    setKiriSession(null);
    try { localStorage.removeItem("voxidub_kiri_session"); } catch { /* noop */ }
  };

  // Preview a Kiri clone voice (uses JWT + clone id)
  const previewKiriClone = async (cloneId) => {
    if (!kiriSession?.jwt) return;
    const key = `kiri_clone_${cloneId}`;
    if (playingVoice === key) { stopPreview(); return; }
    stopPreview();
    setPreviewLoading(key);
    try {
      const r = await axios.post(
        `${API}/kiri-clone-preview`,
        { text: "សួស្តី! នេះ​ជា​សម្លេង​ក្លូន​ប្រើ​បាន​ល្អ។", voice_clone_id: cloneId, jwt: kiriSession.jwt },
        { responseType: "blob", timeout: 60000 }
      );
      const url = URL.createObjectURL(r.data);
      const audio = new Audio(url);
      audioRef.current = audio;
      setPlayingVoice(key);
      setPreviewLoading(null);
      audio.onended = () => { setPlayingVoice(null); URL.revokeObjectURL(url); };
      audio.play();
    } catch {
      setPreviewLoading(null);
      setPlayingVoice(null);
    }
  };

  const previewVoice = async (voiceName, provider = "edge") => {
    if (playingVoice === voiceName) { stopPreview(); return; }
    stopPreview();
    setPreviewLoading(voiceName);
    try {
      let r;
      if (provider === "gemini") {
        r = await axios.post(`${API}/gemini-tts-preview`, {
          text: "Hello, this is a voice preview.",
          voice_name: voiceName,
        }, { responseType: "blob", timeout: 20000 });
      } else if (provider === "kiri") {
        r = await axios.post(`${API}/kiri-tts-preview`, {
          text: "សួស្តី! នេះជាសំឡេងសាកល្បង។",
          voice_name: voiceName,
        }, { responseType: "blob", timeout: 20000 });
      } else if (provider === "voxcpm") {
        const formData = new FormData();
        formData.append("text", "សួស្តី! នេះជាសំឡេង VoxCPM clone សាកល្បង។");
        formData.append("control_instruction", voiceName || "");
        formData.append("cfg_value", "2.0");
        if (voxcpmRefFile) {
          formData.append("reference_audio", voxcpmRefFile);
          r = await axios.post(`${API}/voxcpm-clone-preview`, formData, {
            headers: { Authorization: `Bearer ${token}`, "Content-Type": "multipart/form-data" },
            responseType: "blob", timeout: 60000
          });
        } else {
          r = await axios.post(`${API}/voxcpm-preview`, {
            text: "សួស្តី! នេះជាសំឡេង VoxCPM សាកល្បង។",
            control_instruction: voiceName,
            cfg_value: 2.0,
          }, { headers: { Authorization: `Bearer ${token}` }, responseType: "blob", timeout: 60000 });
        }
      } else {
        r = await axios.post(`${API}/edge-tts-preview`, {
          text: "Hello, this is a voice preview test.",
          voice: voiceName,
        }, { responseType: "blob", timeout: 15000 });
      }
      const url = URL.createObjectURL(r.data);
      const audio = new Audio(url);
      audioRef.current = audio;
      setPlayingVoice(voiceName);
      setPreviewLoading(null);
      audio.onended = () => { setPlayingVoice(null); URL.revokeObjectURL(url); };
      audio.play();
    } catch {
      setPreviewLoading(null);
      setPlayingVoice(null);
    }
  };

  useEffect(() => { return () => stopPreview(); }, []);

  if (!open) return null;

  // Build display data
  let languages = [];
  if (allVoices?.languages) {
    languages = allVoices.languages;
  } else {
    // Fallback to hardcoded
    languages = Object.entries(FALLBACK_VOICES).map(([code, lang]) => ({
      code,
      male: lang.male.map(v => ({ id: v.id, name: v.name, voice: v.code, locale: "" })),
      female: lang.female.map(v => ({ id: v.id, name: v.name, voice: v.code, locale: "" })),
    }));
  }

  // Search filter
  const searchLower = search.toLowerCase();
  const filtered = searchLower
    ? languages.filter(lang => {
        const langName = (LANG_NAMES[lang.code] || lang.code).toLowerCase();
        if (langName.includes(searchLower) || lang.code.includes(searchLower)) return true;
        const allV = [...(lang.male || []), ...(lang.female || [])];
        return allV.some(v => v.name.toLowerCase().includes(searchLower) || v.voice.toLowerCase().includes(searchLower));
      })
    : languages;

  // Add Khmer MMS voices at the top of km section
  const khmerMMS = [
    { id: "mms_khmer", name: "Meta AI (Male)", voice: "mms-tts-khm", isMMS: true },
    { id: "mms_khmer_f", name: "Meta AI (Female)", voice: "mms-tts-khm-f", isMMS: true },
  ];

  return (
    <AnimatePresence>
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
        className="fixed inset-0 z-50 bg-black/30 backdrop-blur-sm flex items-center justify-center"
        onClick={onClose}>
        <motion.div initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} exit={{ scale: 0.9, opacity: 0 }}
          className={`border rounded-sm max-w-2xl w-full mx-4 shadow-2xl max-h-[85vh] flex flex-col ${d ? 'bg-zinc-900 border-zinc-700' : 'bg-white border-black/10'}`}
          onClick={e => e.stopPropagation()}>
          
          {/* Header */}
          <div className={`flex items-center justify-between px-5 py-4 border-b ${d ? 'border-zinc-700' : 'border-black/10'}`}>
            <div className="flex items-center gap-2">
              <SpeakerHigh className={`w-5 h-5 ${d ? 'text-white' : 'text-zinc-950'}`} weight="fill" />
              <h2 className={`font-semibold text-base ${d ? 'text-white' : 'text-zinc-950'}`} style={{ fontFamily: "'Outfit', sans-serif" }}>
                Voice Picker
              </h2>
              {actorName && (
                <span className={`text-xs px-2 py-0.5 rounded-sm ${d ? 'bg-emerald-900/50 text-emerald-400' : 'bg-emerald-50 text-emerald-700'}`} data-testid="voice-picker-actor-name">
                  for {actorName}
                </span>
              )}
            </div>
            <button onClick={onClose} data-testid="voice-picker-close" className={`p-1.5 rounded-sm transition-colors ${d ? 'hover:bg-zinc-700 text-zinc-400' : 'hover:bg-zinc-100 text-zinc-500'}`}>
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Search */}
          <div className={`px-5 py-3 border-b ${d ? 'border-zinc-700' : 'border-black/10'}`}>
            <div className={`flex items-center gap-2 px-3 py-2 rounded-sm border ${d ? 'bg-zinc-800 border-zinc-700' : 'bg-zinc-50 border-black/10'}`}>
              <MagnifyingGlass className={`w-4 h-4 ${d ? 'text-zinc-500' : 'text-zinc-400'}`} />
              <input
                data-testid="voice-search-input"
                type="text"
                placeholder="Search language or voice name..."
                value={search}
                onChange={e => setSearch(e.target.value)}
                className={`bg-transparent text-sm flex-1 outline-none ${d ? 'text-white placeholder:text-zinc-500' : 'text-zinc-900 placeholder:text-zinc-400'}`}
              />
              {search && (
                <button onClick={() => setSearch("")} className="text-zinc-400 hover:text-zinc-300">
                  <X className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
            <div className="flex items-center justify-between mt-2">
              <p className={`text-[10px] ${d ? 'text-zinc-500' : 'text-zinc-400'}`}>
                {allVoices ? `${allVoices.total_voices} voices, ${allVoices.total_languages} languages` : 'Loading...'}
              </p>
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded-sm ${d ? 'bg-emerald-900/40 text-emerald-400' : 'bg-emerald-50 text-emerald-700'}`}>
                Open Source
              </span>
            </div>
          </div>

          {/* Voice List */}
          <div className="flex-1 overflow-y-auto px-5 py-3" style={{ maxHeight: '50vh' }}>
            {loading ? (
              <div className="flex items-center justify-center py-12">
                <div className={`animate-spin w-6 h-6 border-2 border-t-transparent rounded-full ${d ? 'border-emerald-400' : 'border-emerald-600'}`} />
                <span className={`ml-3 text-sm ${d ? 'text-zinc-400' : 'text-zinc-500'}`}>Loading all voices...</span>
              </div>
            ) : (
              <div className="space-y-1">
                {/* My Voice Clones — OAuth login required to use KiriTTS voice clones */}
                {kiriEnabled && (
                  <div>
                    <div className={`flex items-center justify-between px-3 py-2 rounded-sm ${d ? 'bg-zinc-900' : 'bg-zinc-50'} border ${d ? 'border-zinc-800' : 'border-black/10'}`}>
                      <div className="flex items-center gap-2">
                        <SpeakerHigh className={`w-3.5 h-3.5 ${d ? 'text-pink-400' : 'text-pink-600'}`} weight="fill" />
                        <span className={`text-xs font-bold uppercase tracking-wider ${d ? 'text-pink-300' : 'text-pink-700'}`}>
                          My voice clones
                        </span>
                        <span className={`text-[10px] px-1.5 py-0.5 rounded ${d ? 'bg-pink-900/40 text-pink-400' : 'bg-pink-50 text-pink-700'}`}>
                          {kiriSession?.clones?.length || 0}
                        </span>
                        {kiriSession?.email && (
                          <span className={`text-[9px] font-medium ${d ? 'text-zinc-400' : 'text-zinc-500'}`} title={kiriSession.email}>
                            · {kiriSession.email.split('@')[0]}
                          </span>
                        )}
                      </div>
                      {kiriSession ? (
                        <button
                          data-testid="kiri-disconnect-btn"
                          onClick={disconnectKiri}
                          className={`text-[10px] font-bold px-2 py-0.5 rounded ${d ? 'bg-zinc-800 text-zinc-300 hover:bg-zinc-700' : 'bg-zinc-200 text-zinc-700 hover:bg-zinc-300'}`}
                        >
                          × Disconnect
                        </button>
                      ) : (
                        <button
                          data-testid="kiri-connect-btn"
                          onClick={() => setKiriLoginOpen(v => !v)}
                          className={`text-[10px] font-bold px-2 py-0.5 rounded ${d ? 'bg-pink-500/20 text-pink-300 hover:bg-pink-500/30' : 'bg-pink-500 text-white hover:bg-pink-600'}`}
                        >
                          {kiriLoginOpen ? '× Close' : '🔐 Connect KiriTTS'}
                        </button>
                      )}
                    </div>

                    {kiriLoginOpen && !kiriSession && (
                      <div className={`px-3 py-2 space-y-1.5 border rounded-b-sm ${d ? 'bg-zinc-900/50 border-zinc-800' : 'bg-white border-black/10'}`} data-testid="kiri-login-panel">
                        <p className={`text-[10px] ${d ? 'text-zinc-400' : 'text-zinc-600'}`}>
                          Login with your <a href="https://www.kiritts.com/dashboard" target="_blank" rel="noreferrer" className="text-pink-500 underline">kiritts.com</a> account to use voice clones. Only the session token is saved — never your password.
                        </p>
                        <input
                          type="email"
                          placeholder="KiriTTS email"
                          value={kiriEmail}
                          onChange={(e) => setKiriEmail(e.target.value)}
                          data-testid="kiri-email-input"
                          className={`w-full text-[11px] px-2 py-1.5 rounded-sm border ${d ? 'bg-zinc-900 border-zinc-700 text-zinc-100' : 'bg-white border-black/20 text-zinc-900'} focus:outline-none focus:ring-1 focus:ring-pink-500/50`}
                        />
                        <input
                          type="password"
                          placeholder="KiriTTS password"
                          value={kiriPassword}
                          onChange={(e) => setKiriPassword(e.target.value)}
                          onKeyDown={(e) => { if (e.key === 'Enter') connectKiriAccount(); }}
                          data-testid="kiri-password-input"
                          className={`w-full text-[11px] px-2 py-1.5 rounded-sm border ${d ? 'bg-zinc-900 border-zinc-700 text-zinc-100' : 'bg-white border-black/20 text-zinc-900'} focus:outline-none focus:ring-1 focus:ring-pink-500/50`}
                        />
                        {kiriLoginErr && <p className={`text-[10px] ${d ? 'text-rose-400' : 'text-rose-600'}`}>{kiriLoginErr}</p>}
                        <button
                          onClick={connectKiriAccount}
                          disabled={kiriLoggingIn || !kiriEmail.trim() || !kiriPassword}
                          data-testid="kiri-login-submit-btn"
                          className={`w-full text-[11px] font-bold px-2 py-1.5 rounded-sm ${d ? 'bg-pink-500/20 text-pink-300 hover:bg-pink-500/30 disabled:opacity-40' : 'bg-pink-500 text-white hover:bg-pink-600 disabled:opacity-40'}`}
                        >
                          {kiriLoggingIn ? 'Connecting…' : 'Connect & load clones'}
                        </button>
                      </div>
                    )}

                    {kiriSession?.clones?.length > 0 && (
                      <div className="grid grid-cols-2 gap-1.5 px-2 py-2">
                        {kiriSession.clones.map(v => {
                          const isMale = (v.gender || "MALE") === "MALE";
                          const pvKey = `kiri_clone_${v.id}`;
                          return (
                            <VoiceButton
                              key={`clone-${v.id}`}
                              voice={{ id: `kiri_clone_${v.id}`, name: `${v.name} — Clone`, voice: String(v.id) }}
                              isMale={isMale}
                              d={d}
                              isPlaying={playingVoice === pvKey}
                              isLoading={previewLoading === pvKey}
                              onSelect={() => onSelect({
                                provider: "kiri",
                                voiceId: v.name,
                                voiceName: v.name,
                                gender: isMale ? "male" : "female",
                                kiri_clone_id: v.id,
                                kiri_clone_jwt: kiriSession.jwt,
                              })}
                              onPreview={() => previewKiriClone(v.id)}
                              isKiri
                            />
                          );
                        })}
                      </div>
                    )}
                    {kiriSession && (!kiriSession.clones || kiriSession.clones.length === 0) && (
                      <p className={`text-[10px] px-3 py-2 ${d ? 'text-zinc-500' : 'text-zinc-400'}`}>
                        Connected but no ready clones found. Create one at <a href="https://www.kiritts.com/dashboard" target="_blank" rel="noreferrer" className="text-pink-500 underline">kiritts.com</a>.
                      </p>
                    )}
                  </div>
                )}

                {/* Kiri TTS voices — Khmer-native (best Khmer quality) */}
                {/* VoxCPM2 — Free, 30 languages, voice design + cloning */}
                <div>
                  <button
                    data-testid="lang-toggle-voxcpm"
                    onClick={() => setVoxcpmExpanded(e => !e)}
                    className={`w-full flex items-center justify-between px-3 py-2 rounded-sm transition-colors ${
                      d ? 'hover:bg-zinc-800' : 'hover:bg-zinc-50'
                    } ${voxcpmExpanded ? (d ? 'bg-zinc-800' : 'bg-zinc-50') : ''}`}
                  >
                    <div className="flex items-center gap-2">
                      <SpeakerHigh className={`w-3.5 h-3.5 ${d ? 'text-teal-400' : 'text-teal-600'}`} weight="fill" />
                      <span className={`text-xs font-bold uppercase tracking-wider ${d ? 'text-teal-300' : 'text-teal-700'}`}>
                        VoxCPM2
                      </span>
                      <span className={`text-[10px] px-1.5 py-0.5 rounded ${d ? 'bg-teal-900/40 text-teal-400' : 'bg-teal-50 text-teal-700'}`}>
                        FREE
                      </span>
                      <span className={`text-[9px] font-semibold uppercase tracking-wider ${d ? 'text-zinc-500' : 'text-zinc-400'}`}>
                        30 languages · voice design · cloning
                      </span>
                    </div>
                    <CaretDown className={`w-3.5 h-3.5 transition-transform ${voxcpmExpanded ? 'rotate-180' : ''} ${d ? 'text-zinc-500' : 'text-zinc-400'}`} />
                  </button>
                  {voxcpmExpanded && (
                    <div className={`px-3 py-2 space-y-2 border rounded-b-sm ${d ? 'bg-zinc-900/50 border-zinc-800' : 'bg-white border-black/10'}`}>
                      {/* Voice Clone Upload */}
                      <div className={`rounded-sm border-2 border-dashed p-2 text-center cursor-pointer transition-colors ${
                        voxcpmRefFile
                          ? (d ? 'border-teal-500 bg-teal-900/20' : 'border-teal-400 bg-teal-50')
                          : (d ? 'border-zinc-700 hover:border-teal-600' : 'border-zinc-300 hover:border-teal-400')
                      }`}
                        onClick={() => voxcpmFileRef.current?.click()}
                        data-testid="voxcpm-upload-ref"
                      >
                        <input
                          ref={voxcpmFileRef}
                          type="file"
                          accept="audio/*"
                          className="hidden"
                          onChange={(e) => {
                            if (e.target.files?.[0]) setVoxcpmRefFile(e.target.files[0]);
                          }}
                        />
                        {voxcpmRefFile ? (
                          <div className="flex items-center justify-center gap-2">
                            <SpeakerHigh className={`w-4 h-4 ${d ? 'text-teal-400' : 'text-teal-600'}`} weight="fill" />
                            <span className={`text-[11px] font-bold ${d ? 'text-teal-300' : 'text-teal-700'}`}>
                              {voxcpmRefFile.name.slice(0, 30)}
                            </span>
                            <button onClick={(e) => { e.stopPropagation(); setVoxcpmRefFile(null); }}
                              className={`text-[10px] px-1.5 py-0.5 rounded ${d ? 'bg-zinc-800 text-zinc-400 hover:text-white' : 'bg-zinc-200 text-zinc-600 hover:text-zinc-900'}`}>
                              x
                            </button>
                          </div>
                        ) : (
                          <p className={`text-[11px] ${d ? 'text-zinc-500' : 'text-zinc-400'}`}>
                            Upload reference audio (3-10s) for voice cloning — or skip for voice design
                          </p>
                        )}
                      </div>

                      {/* Voice Instruction */}
                      <input
                        type="text"
                        placeholder={voxcpmRefFile ? 'Style control (optional): "cheerful", "slow and deep"' : 'Voice description: "A mature male voice with royal authority"'}
                        value={voxcpmInstruction}
                        onChange={(e) => setVoxcpmInstruction(e.target.value)}
                        data-testid="voxcpm-instruction-input"
                        className={`w-full text-[11px] px-2 py-1.5 rounded-sm border ${d ? 'bg-zinc-900 border-zinc-700 text-zinc-100 placeholder:text-zinc-600' : 'bg-white border-black/20 text-zinc-900 placeholder:text-zinc-400'} focus:outline-none focus:ring-1 focus:ring-teal-500/50`}
                      />

                      {/* Action buttons */}
                      <div className="grid grid-cols-2 gap-1.5">
                        <button
                          data-testid="voxcpm-preview-btn"
                          onClick={() => previewVoice(voxcpmInstruction || "A natural speaking voice", "voxcpm")}
                          disabled={previewLoading}
                          className={`text-[11px] font-bold px-2 py-1.5 rounded-sm flex items-center justify-center gap-1 ${d ? 'bg-teal-500/20 text-teal-300 hover:bg-teal-500/30 disabled:opacity-40' : 'bg-teal-50 text-teal-700 hover:bg-teal-100 disabled:opacity-40'}`}
                        >
                          <Play weight="fill" className="w-3 h-3" /> {voxcpmRefFile ? 'Preview Clone' : 'Preview Voice'}
                        </button>
                        <button
                          data-testid="voxcpm-select-btn"
                          onClick={async () => {
                            let refPath = null;
                            // Upload reference audio to server if provided
                            if (voxcpmRefFile) {
                              setVoxcpmUploading(true);
                              try {
                                const fd = new FormData();
                                fd.append("file", voxcpmRefFile);
                                const ur = await axios.post(`${API}/upload-voxcpm-reference`, fd, {
                                  headers: { Authorization: `Bearer ${token}`, "Content-Type": "multipart/form-data" },
                                  timeout: 30000
                                });
                                refPath = ur.data?.path || null;
                              } catch (e) { console.warn("Ref upload failed:", e); }
                              setVoxcpmUploading(false);
                            }
                            onSelect({
                              provider: "voxcpm",
                              voiceId: "voxcpm",
                              voiceName: voxcpmRefFile
                                ? `VoxCPM2 Clone (${voxcpmRefFile.name.slice(0, 20)})`
                                : `VoxCPM2${voxcpmInstruction ? ` (${voxcpmInstruction.slice(0, 25)})` : ''}`,
                              gender: actorGender || "female",
                              voxcpm_instruction: voxcpmInstruction || "",
                              voxcpm_cfg: 2.0,
                              voxcpm_reference_audio: refPath,
                            });
                          }}
                          disabled={voxcpmUploading}
                          className={`text-[11px] font-bold px-2 py-1.5 rounded-sm ${
                            voxcpmUploading ? 'opacity-50 cursor-wait' : ''
                          } ${d ? 'bg-teal-600 text-white hover:bg-teal-500' : 'bg-teal-600 text-white hover:bg-teal-700'}`}
                        >
                          {voxcpmUploading ? 'Uploading...' : voxcpmRefFile ? 'Use Clone Voice' : 'Use VoxCPM2'}
                        </button>
                      </div>

                      {/* Presets */}
                      {!voxcpmRefFile && (
                        <div className="grid grid-cols-3 gap-1">
                          {[
                            { label: "Royal Male", instruction: "A mature royal male voice, authoritative and commanding" },
                            { label: "Young Female", instruction: "A young sweet female voice, cheerful and energetic" },
                            { label: "Elder Male", instruction: "An elderly wise male voice, slow and deep" },
                            { label: "Gentle Female", instruction: "A gentle female voice, soft and warm" },
                            { label: "Angry Male", instruction: "An angry aggressive male voice, loud and intense" },
                            { label: "Sad Female", instruction: "A sad melancholic female voice, quiet and sorrowful" },
                          ].map(preset => (
                            <button
                              key={preset.label}
                              onClick={() => setVoxcpmInstruction(preset.instruction)}
                              className={`text-[9px] font-bold px-1.5 py-1 rounded-sm truncate ${
                                voxcpmInstruction === preset.instruction
                                  ? (d ? 'bg-teal-600 text-white' : 'bg-teal-600 text-white')
                                  : (d ? 'bg-zinc-800 text-zinc-400 hover:bg-zinc-700' : 'bg-zinc-100 text-zinc-600 hover:bg-zinc-200')
                              }`}
                            >
                              {preset.label}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {kiriVoices.length > 0 && (
                  (() => {
                    const kiriFiltered = searchLower
                      ? kiriVoices.filter(v =>
                          v.name.toLowerCase().includes(searchLower) ||
                          (v.khmer_name || "").toLowerCase().includes(searchLower) ||
                          (v.khmer_name || "").includes(search) ||
                          "kiri".includes(searchLower) ||
                          "khmer".includes(searchLower)
                        )
                      : kiriVoices;
                    if (kiriFiltered.length === 0) return null;
                    return (
                      <div>
                        <button
                          data-testid="lang-toggle-kiri"
                          onClick={() => setKiriExpanded(e => !e)}
                          className={`w-full flex items-center justify-between px-3 py-2 rounded-sm transition-colors ${
                            d ? 'hover:bg-zinc-800' : 'hover:bg-zinc-50'
                          } ${(kiriExpanded || !!searchLower) ? (d ? 'bg-zinc-800' : 'bg-zinc-50') : ''}`}
                        >
                          <div className="flex items-center gap-2">
                            <SpeakerHigh className={`w-3.5 h-3.5 ${d ? 'text-orange-400' : 'text-orange-600'}`} weight="fill" />
                            <span className={`text-xs font-bold uppercase tracking-wider ${d ? 'text-orange-300' : 'text-orange-700'}`}>
                              Kiri TTS
                            </span>
                            <span className={`text-[10px] px-1.5 py-0.5 rounded ${d ? 'bg-orange-900/40 text-orange-400' : 'bg-orange-50 text-orange-700'}`}>
                              {kiriFiltered.length}
                            </span>
                            <span className={`text-[9px] font-semibold uppercase tracking-wider ${d ? 'text-zinc-500' : 'text-zinc-400'}`}>
                              Khmer native · studio
                            </span>
                          </div>
                          <CaretDown className={`w-3.5 h-3.5 transition-transform ${(kiriExpanded || !!searchLower) ? 'rotate-180' : ''} ${d ? 'text-zinc-500' : 'text-zinc-400'}`} />
                        </button>
                        {(kiriExpanded || !!searchLower) && (
                          <div className="grid grid-cols-2 gap-1.5 px-2 py-2">
                            {kiriFiltered.map(v => {
                              const isMale = v.gender === "MALE";
                              const displayName = v.khmer_name
                                ? `${v.khmer_name} · ${v.name}`
                                : v.name;
                              const label = `${displayName}${v.style && v.style !== 'Standard' ? ' — ' + v.style : ''}`;
                              return (
                                <VoiceButton
                                  key={`kiri-${v.name}`}
                                  voice={{ id: `kiri_${v.name}`, name: label, voice: v.name }}
                                  isMale={isMale}
                                  d={d}
                                  isPlaying={playingVoice === v.name}
                                  isLoading={previewLoading === v.name}
                                  onSelect={() => onSelect({ provider: "kiri", voiceId: v.name, voiceName: displayName, gender: isMale ? "male" : "female" })}
                                  onPreview={() => previewVoice(v.name, "kiri")}
                                  isKiri
                                />
                              );
                            })}
                          </div>
                        )}
                      </div>
                    );
                  })()
                )}

                {/* Gemini 3.1 Flash TTS voices — supports Khmer + 70+ languages natively */}
                {geminiVoices.length > 0 && (
                  (() => {
                    const gemFiltered = searchLower
                      ? geminiVoices.filter(v =>
                          v.name.toLowerCase().includes(searchLower) ||
                          (v.khmer_name || "").toLowerCase().includes(searchLower) ||
                          (v.khmer_name || "").includes(search) ||
                          (v.style || "").toLowerCase().includes(searchLower) ||
                          "gemini".includes(searchLower)
                        )
                      : geminiVoices;
                    if (gemFiltered.length === 0) return null;
                    return (
                      <div>
                        <button
                          data-testid="lang-toggle-gemini"
                          onClick={() => setGeminiExpanded(e => !e)}
                          className={`w-full flex items-center justify-between px-3 py-2 rounded-sm transition-colors ${
                            d ? 'hover:bg-zinc-800' : 'hover:bg-zinc-50'
                          } ${(geminiExpanded || !!searchLower) ? (d ? 'bg-zinc-800' : 'bg-zinc-50') : ''}`}
                        >
                          <div className="flex items-center gap-2">
                            <SpeakerHigh className={`w-3.5 h-3.5 ${d ? 'text-purple-400' : 'text-purple-600'}`} weight="fill" />
                            <span className={`text-xs font-bold uppercase tracking-wider ${d ? 'text-purple-300' : 'text-purple-700'}`}>
                              Gemini 3.1 Flash TTS
                            </span>
                            <span className={`text-[10px] px-1.5 py-0.5 rounded ${d ? 'bg-purple-900/40 text-purple-400' : 'bg-purple-50 text-purple-700'}`}>
                              {gemFiltered.length}
                            </span>
                            <span className={`text-[9px] font-semibold uppercase tracking-wider ${d ? 'text-zinc-500' : 'text-zinc-400'}`}>
                              Khmer · 70+ languages
                            </span>
                          </div>
                          <CaretDown className={`w-3.5 h-3.5 transition-transform ${(geminiExpanded || !!searchLower) ? 'rotate-180' : ''} ${d ? 'text-zinc-500' : 'text-zinc-400'}`} />
                        </button>
                        {(geminiExpanded || !!searchLower) && (
                          <div className="grid grid-cols-2 gap-1.5 px-2 py-2">
                            {gemFiltered.map(v => {
                              const isMale = v.gender === "MALE";
                              const displayName = v.khmer_name
                                ? `${v.khmer_name} · ${v.name}`
                                : v.name;
                              const label = `${displayName} — ${v.style}`;
                              return (
                                <VoiceButton
                                  key={`gem-${v.name}`}
                                  voice={{ id: `gemini_${v.name}`, name: label, voice: v.name }}
                                  isMale={isMale}
                                  d={d}
                                  isPlaying={playingVoice === v.name}
                                  isLoading={previewLoading === v.name}
                                  onSelect={() => onSelect({ provider: "gemini", voiceId: v.name, voiceName: displayName, gender: isMale ? "male" : "female" })}
                                  onPreview={() => previewVoice(v.name, "gemini")}
                                  isGemini
                                />
                              );
                            })}
                          </div>
                        )}
                      </div>
                    );
                  })()
                )}

                {filtered.map(lang => {
                  const langName = LANG_NAMES[lang.code] || lang.code.toUpperCase();
                  const isExpanded = expandedLang === lang.code || !!searchLower;
                  const maleVoices = lang.male || [];
                  const femaleVoices = lang.female || [];
                  const totalCount = maleVoices.length + femaleVoices.length;
                  
                  // Inject MMS voices for Khmer
                  const extraMale = lang.code === "km" ? khmerMMS.filter(v => v.id === "mms_khmer") : [];
                  const extraFemale = lang.code === "km" ? khmerMMS.filter(v => v.id === "mms_khmer_f") : [];

                  return (
                    <div key={lang.code}>
                      <button
                        data-testid={`lang-toggle-${lang.code}`}
                        onClick={() => setExpandedLang(isExpanded && !searchLower ? null : lang.code)}
                        className={`w-full flex items-center justify-between px-3 py-2 rounded-sm transition-colors ${
                          d ? 'hover:bg-zinc-800' : 'hover:bg-zinc-50'
                        } ${isExpanded ? (d ? 'bg-zinc-800' : 'bg-zinc-50') : ''}`}
                      >
                        <div className="flex items-center gap-2">
                          <Globe className={`w-3.5 h-3.5 ${d ? 'text-zinc-500' : 'text-zinc-400'}`} />
                          <span className={`text-xs font-bold uppercase tracking-wider ${d ? 'text-zinc-300' : 'text-zinc-700'}`}>
                            {langName}
                          </span>
                          <span className={`text-[10px] px-1.5 py-0.5 rounded ${d ? 'bg-zinc-700 text-zinc-400' : 'bg-zinc-200 text-zinc-500'}`}>
                            {totalCount + (lang.code === "km" ? 2 : 0)}
                          </span>
                        </div>
                        <CaretDown className={`w-3.5 h-3.5 transition-transform ${isExpanded ? 'rotate-180' : ''} ${d ? 'text-zinc-500' : 'text-zinc-400'}`} />
                      </button>
                      
                      {isExpanded && (
                        <div className="grid grid-cols-2 gap-1.5 px-2 py-2">
                          {/* MMS voices first for Khmer */}
                          {extraMale.map(v => (
                            <VoiceButton key={v.id} voice={v} isMale d={d}
                              isPlaying={playingVoice === v.voice} isLoading={previewLoading === v.voice}
                              onSelect={() => onSelect({ provider: "mms", voiceId: v.id, voiceName: v.name, gender: "male" })}
                              onPreview={() => {}} isMMS />
                          ))}
                          {extraFemale.map(v => (
                            <VoiceButton key={v.id} voice={v} isMale={false} d={d}
                              isPlaying={playingVoice === v.voice} isLoading={previewLoading === v.voice}
                              onSelect={() => onSelect({ provider: "mms", voiceId: v.id, voiceName: v.name, gender: "female" })}
                              onPreview={() => {}} isMMS />
                          ))}
                          {/* Regular Edge voices */}
                          {[...maleVoices, ...femaleVoices].map(voice => {
                            const isMale = maleVoices.includes(voice);
                            return (
                              <VoiceButton key={voice.voice} voice={voice} isMale={isMale} d={d}
                                isPlaying={playingVoice === voice.voice} isLoading={previewLoading === voice.voice}
                                onSelect={() => onSelect({ provider: "edge", voiceId: voice.voice, voiceName: voice.name, gender: isMale ? "male" : "female" })}
                                onPreview={() => previewVoice(voice.voice)} />
                            );
                          })}
                        </div>
                      )}
                    </div>
                  );
                })}
                {filtered.length === 0 && (
                  <div className={`text-center py-8 text-sm ${d ? 'text-zinc-500' : 'text-zinc-400'}`}>
                    No voices found for "{search}"
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Footer */}
          <div className={`px-5 py-3 border-t flex items-center justify-between ${d ? 'border-zinc-700' : 'border-black/10'}`}>
            <p className={`text-[10px] ${d ? 'text-zinc-500' : 'text-zinc-400'}`}>
              Open source voices - All languages
            </p>
            <button onClick={onClose} data-testid="voice-picker-cancel" className={`px-4 py-1.5 text-xs font-semibold rounded-sm transition-colors ${d ? 'bg-zinc-800 text-white hover:bg-zinc-700' : 'bg-zinc-100 text-zinc-950 hover:bg-zinc-200'}`}>
              Cancel
            </button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
};

// Single voice button component
const VoiceButton = ({ voice, isMale, d, isPlaying, isLoading, onSelect, onPreview, isMMS, isGemini, isKiri }) => (
  <div className={`flex items-center gap-1.5 px-2.5 py-2 rounded-sm border text-left transition-all group ${
    d ? 'bg-zinc-800 border-zinc-700 hover:border-zinc-500' : 'bg-white border-black/10 hover:border-zinc-400'
  }`}>
    {isMale
      ? <GenderMale className="w-3 h-3 text-blue-500 shrink-0" weight="bold" />
      : <GenderFemale className="w-3 h-3 text-pink-500 shrink-0" weight="bold" />}
    <button
      data-testid={`voice-select-${voice.id || voice.voice}`}
      onClick={onSelect}
      className={`text-[11px] font-medium flex-1 truncate text-left ${d ? 'text-zinc-200' : 'text-zinc-700'}`}
      title={voice.voice}
    >
      {voice.name}
    </button>
    {isMMS ? (
      <span className="text-[9px] text-cyan-500 font-bold shrink-0">AI</span>
    ) : (
      <>
        <button
          data-testid={`voice-preview-${voice.voice}`}
          onClick={e => { e.stopPropagation(); onPreview(); }}
          className={`p-1 rounded transition-colors shrink-0 ${
            isPlaying ? (d ? 'bg-red-900/30 text-red-400' : 'bg-red-50 text-red-500')
              : (d ? 'hover:bg-zinc-700 text-zinc-500' : 'hover:bg-zinc-100 text-zinc-400')
          }`}
          title="Preview"
        >
          {isLoading ? (
            <div className="w-3 h-3 border border-t-transparent rounded-full animate-spin" />
          ) : isPlaying ? (
            <Stop className="w-3 h-3" weight="fill" />
          ) : (
            <Play className="w-3 h-3" weight="fill" />
          )}
        </button>
        <span className={`text-[8px] font-bold shrink-0 ${
          isKiri
            ? (d ? 'text-orange-400' : 'text-orange-600')
            : isGemini
            ? (d ? 'text-purple-400' : 'text-purple-600')
            : (d ? 'text-emerald-400' : 'text-emerald-500')
        }`}>{isKiri ? 'KIRI' : isGemini ? 'GEMINI' : 'EDGE'}</span>
      </>
    )}
  </div>
);

export default VoicePickerModal;
