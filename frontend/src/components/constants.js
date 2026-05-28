const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';
export const API = BACKEND_URL ? `${BACKEND_URL}/api` : '/api';

export const UPLOAD_TIMEOUT_MS = 300000;
export const GENERATE_TIMEOUT_MS = 300000;
export const AUTO_PROCESS_TIMEOUT_MS = 600000;
export const AUTOSAVE_DELAY_MS = 2000;
export const PROGRESS_POLL_MS = 1500;

export const OUTPUT_LANGUAGES = {
  km: { name: "Khmer", male: [{ id: "mms_khmer", name: "Meta AI (Male)" }], female: [{ id: "mms_khmer_f", name: "Meta AI (Female)" }] },
  th: { name: "Thai", male: [{ id: "th_m1", name: "Niwat (Male)" }], female: [{ id: "th_f1", name: "Premwadee (Female)" }] },
  vi: { name: "Vietnamese", male: [{ id: "vi_m1", name: "NamMinh (Male)" }], female: [{ id: "vi_f1", name: "HoaiMy (Female)" }] },
  ko: { name: "Korean", male: [{ id: "ko_m1", name: "InJoon (Male)" }], female: [{ id: "ko_f1", name: "SunHi (Female)" }] },
  ja: { name: "Japanese", male: [{ id: "ja_m1", name: "Keita (Male)" }], female: [{ id: "ja_f1", name: "Nanami (Female)" }] },
  en: { name: "English", male: [{ id: "en_m1", name: "Guy (Male)" }], female: [{ id: "en_f1", name: "Jenny (Female)" }] },
  zh: { name: "Chinese", male: [{ id: "zh_m1", name: "YunXi (Male)" }], female: [{ id: "zh_f1", name: "XiaoXiao (Female)" }] },
  id: { name: "Indonesian", male: [{ id: "id_m1", name: "Ardi (Male)" }], female: [{ id: "id_f1", name: "Gadis (Female)" }] },
  hi: { name: "Hindi", male: [{ id: "hi_m1", name: "Madhur (Male)" }], female: [{ id: "hi_f1", name: "Swara (Female)" }] },
  es: { name: "Spanish", male: [{ id: "es_m1", name: "Alvaro (Male)" }], female: [{ id: "es_f1", name: "Elvira (Female)" }] },
  fr: { name: "French", male: [{ id: "fr_m1", name: "Henri (Male)" }], female: [{ id: "fr_f1", name: "Denise (Female)" }] },
  tl: { name: "Filipino", male: [{ id: "tl_m1", name: "Angelo (Male)" }], female: [{ id: "tl_f1", name: "Blessica (Female)" }] },
  de: { name: "German", male: [{ id: "de_m1", name: "Conrad (Male)" }], female: [{ id: "de_f1", name: "Katja (Female)" }] },
  pt: { name: "Portuguese", male: [{ id: "pt_m1", name: "Antonio (Male)" }], female: [{ id: "pt_f1", name: "Francisca (Female)" }] },
  ru: { name: "Russian", male: [{ id: "ru_m1", name: "Dmitry (Male)" }], female: [{ id: "ru_f1", name: "Svetlana (Female)" }] },
  ar: { name: "Arabic", male: [{ id: "ar_m1", name: "Hamed (Male)" }], female: [{ id: "ar_f1", name: "Zariyah (Female)" }] },
  it: { name: "Italian", male: [{ id: "it_m1", name: "Diego (Male)" }], female: [{ id: "it_f1", name: "Elsa (Female)" }] },
  ms: { name: "Malay", male: [{ id: "ms_m1", name: "Osman (Male)" }], female: [{ id: "ms_f1", name: "Yasmin (Female)" }] },
  lo: { name: "Lao", male: [{ id: "lo_m1", name: "Chanthavong (Male)" }], female: [{ id: "lo_f1", name: "Keomany (Female)" }] },
  my: { name: "Burmese", male: [{ id: "my_m1", name: "Thiha (Male)" }], female: [{ id: "my_f1", name: "Nilar (Female)" }] },
};
