import { useEffect, useState, useRef, useCallback } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X, Play, Stop, MagnifyingGlass, SpeakerHigh, GenderMale, GenderFemale, Globe, CaretDown } from "@phosphor-icons/react";
import axios from "axios";
import { API } from "./constants";

// Fallback hardcoded voices (used if API fails)
const FALLBACK_VOICES = {
  km: { name: "Khmer", male: [{ id: "dara", name: "Piseth (Boy)", code: "km-KH-PisethNeural" }, { id: "mms_khmer", name: "Meta AI (Boy)", code: "mms-tts-khm" }], female: [{ id: "sophea", name: "Sreymom (Girl)", code: "km-KH-SreymomNeural" }, { id: "mms_khmer_f", name: "Meta AI (Girl)", code: "mms-tts-khm-f" }] },
  en: { name: "English", male: [{ id: "en_m1", name: "Guy (Boy)", code: "en-US-GuyNeural" }], female: [{ id: "en_f1", name: "Jenny (Girl)", code: "en-US-JennyNeural" }] },
  th: { name: "Thai", male: [{ id: "th_m1", name: "Niwat (Boy)", code: "th-TH-NiwatNeural" }], female: [{ id: "th_f1", name: "Premwadee (Girl)", code: "th-TH-PremwadeeNeural" }] },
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
    { id: "mms_khmer", name: "Meta AI (Boy)", voice: "mms-tts-khm", isMMS: true },
    { id: "mms_khmer_f", name: "Meta AI (Girl)", voice: "mms-tts-khm-f", isMMS: true },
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
                {/* My Voice Clones (KiriTTS custom-cloned voices the user added by voice ID) */}
                {kiriEnabled && (
                  <div>
                    <div className={`flex items-center justify-between px-3 py-2 rounded-sm ${d ? 'bg-zinc-900' : 'bg-zinc-50'} border ${d ? 'border-zinc-800' : 'border-black/10'}`}>
                      <div className="flex items-center gap-2">
                        <SpeakerHigh className={`w-3.5 h-3.5 ${d ? 'text-pink-400' : 'text-pink-600'}`} weight="fill" />
                        <span className={`text-xs font-bold uppercase tracking-wider ${d ? 'text-pink-300' : 'text-pink-700'}`}>
                          My voice clones
                        </span>
                        <span className={`text-[10px] px-1.5 py-0.5 rounded ${d ? 'bg-pink-900/40 text-pink-400' : 'bg-pink-50 text-pink-700'}`}>
                          {customClones.length}
                        </span>
                        <span className={`text-[9px] font-semibold uppercase tracking-wider ${d ? 'text-zinc-500' : 'text-zinc-400'}`}>
                          Kiri clone voices
                        </span>
                      </div>
                      <button
                        data-testid="add-kiri-clone-btn"
                        onClick={() => setCloneInputOpen((v) => !v)}
                        className={`text-[10px] font-bold px-2 py-0.5 rounded ${d ? 'bg-pink-500/20 text-pink-300 hover:bg-pink-500/30' : 'bg-pink-100 text-pink-700 hover:bg-pink-200'}`}
                      >
                        {cloneInputOpen ? '× Close' : '+ Add clone'}
                      </button>
                    </div>

                    {cloneInputOpen && (
                      <div className={`px-3 py-2 space-y-1.5 border-t-0 border rounded-b-sm ${d ? 'bg-zinc-900/50 border-zinc-800' : 'bg-white border-black/10'}`} data-testid="kiri-clone-input-panel">
                        <p className={`text-[10px] ${d ? 'text-zinc-400' : 'text-zinc-600'}`}>
                          1. ទៅ <a href="https://www.kiritts.com/dashboard" target="_blank" rel="noreferrer" className="text-pink-500 underline">kiritts.com/dashboard</a> → បង្កើត voice clone ថ្មី<br/>
                          2. Copy <b>voice name/ID</b> → បិទភ្ជាប់ខាងក្រោម
                        </p>
                        <input
                          type="text"
                          placeholder="Kiri voice name / ID (e.g., my_voice_01)"
                          value={cloneIdInput}
                          onChange={(e) => setCloneIdInput(e.target.value)}
                          data-testid="kiri-clone-id-input"
                          className={`w-full text-[11px] px-2 py-1.5 rounded-sm border ${d ? 'bg-zinc-900 border-zinc-700 text-zinc-100' : 'bg-white border-black/20 text-zinc-900'} focus:outline-none focus:ring-1 focus:ring-pink-500/50`}
                        />
                        <input
                          type="text"
                          placeholder="Friendly label (ឧ. សំឡេងខ្ញុំ)"
                          value={cloneLabelInput}
                          onChange={(e) => setCloneLabelInput(e.target.value)}
                          data-testid="kiri-clone-label-input"
                          className={`w-full text-[11px] px-2 py-1.5 rounded-sm border ${d ? 'bg-zinc-900 border-zinc-700 text-zinc-100' : 'bg-white border-black/20 text-zinc-900'} focus:outline-none focus:ring-1 focus:ring-pink-500/50`}
                        />
                        <div className="flex items-center gap-1.5">
                          <select
                            value={cloneGenderInput}
                            onChange={(e) => setCloneGenderInput(e.target.value)}
                            data-testid="kiri-clone-gender-input"
                            className={`text-[11px] px-2 py-1 rounded-sm border ${d ? 'bg-zinc-900 border-zinc-700 text-zinc-100' : 'bg-white border-black/20 text-zinc-900'}`}
                          >
                            <option value="MALE">Male</option>
                            <option value="FEMALE">Female</option>
                          </select>
                          <button
                            onClick={addKiriClone}
                            data-testid="kiri-clone-save-btn"
                            disabled={!cloneIdInput.trim()}
                            className={`flex-1 text-[11px] font-bold px-2 py-1 rounded-sm ${d ? 'bg-pink-500/20 text-pink-300 hover:bg-pink-500/30 disabled:opacity-40' : 'bg-pink-500 text-white hover:bg-pink-600 disabled:opacity-40'}`}
                          >
                            Save clone voice
                          </button>
                        </div>
                      </div>
                    )}

                    {customClones.length > 0 && (
                      <div className="grid grid-cols-2 gap-1.5 px-2 py-2">
                        {customClones.map(v => {
                          const isMale = v.gender === "MALE";
                          const displayName = v.khmer_name && v.khmer_name !== v.name
                            ? `${v.khmer_name} · ${v.name}`
                            : v.name;
                          return (
                            <div key={`clone-${v.name}`} className="relative group">
                              <VoiceButton
                                voice={{ id: `kiri_${v.name}`, name: `${displayName} — Clone`, voice: v.name }}
                                isMale={isMale}
                                d={d}
                                isPlaying={playingVoice === v.name}
                                isLoading={previewLoading === v.name}
                                onSelect={() => onSelect({ provider: "kiri", voiceId: v.name, voiceName: displayName, gender: isMale ? "male" : "female" })}
                                onPreview={() => previewVoice(v.name, "kiri")}
                                isKiri
                              />
                              <button
                                onClick={() => removeKiriClone(v.name)}
                                data-testid={`kiri-clone-remove-${v.name}`}
                                className={`absolute -top-1 -right-1 opacity-0 group-hover:opacity-100 transition-opacity w-4 h-4 rounded-full flex items-center justify-center text-[10px] font-bold ${d ? 'bg-rose-500 text-white hover:bg-rose-600' : 'bg-rose-500 text-white hover:bg-rose-600'}`}
                                title="Remove this clone from the list"
                              >×</button>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}

                {/* Kiri TTS voices — Khmer-native (best Khmer quality) */}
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
