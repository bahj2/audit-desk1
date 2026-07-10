import { useEffect, useState } from "react";
import { toast } from "sonner";
import { motion, AnimatePresence } from "framer-motion";
import { X, Key, Eye, EyeSlash, ArrowSquareOut } from "@phosphor-icons/react";
import { useAuth } from "./AuthContext";

/**
 * Desktop-only (.exe) first-run setup: the CLIENT pastes their OWN API keys.
 * - Gemini API key (required): buys/creates at https://aistudio.google.com/apikey
 *   → passed to the backend as GEMINI_API_KEY → all AI translation/analysis
 *   goes DIRECTLY to Google with the client's key (no Emergent key needed).
 * - HuggingFace token (optional): higher rate limits for model downloads.
 * Keys are stored locally by Electron (electron-store) and injected into the
 * backend process env. Saving restarts the bundled backend automatically.
 * Renders nothing in the web app (no window.electronAPI).
 */
const isDesktop = () => typeof window !== "undefined" && window.electronAPI?.isDesktop;

const DesktopSetupModal = ({ open, onClose }) => {
  const { isDark } = useAuth();
  const d = isDark;
  const [geminiKey, setGeminiKey] = useState("");
  const [hfToken, setHfToken] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open || !isDesktop()) return;
    window.electronAPI.getSettings().then((s) => {
      setGeminiKey(s?.geminiKey || "");
      setHfToken(s?.hfToken || "");
    }).catch(() => {});
  }, [open]);

  if (!isDesktop()) return null;

  const save = async () => {
    if (!geminiKey.trim()) {
      toast.error("Please paste your Gemini API key");
      return;
    }
    setSaving(true);
    try {
      await window.electronAPI.saveSettings({ geminiKey: geminiKey.trim(), hfToken: hfToken.trim() });
      toast.success("Saved — restarting AI engine…");
      onClose?.();
    } catch (e) {
      toast.error("Could not save settings");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4"
          onClick={(e) => e.target === e.currentTarget && onClose?.()}>
          <motion.div initial={{ scale: 0.96, y: 10 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.96, y: 10 }}
            className={`w-full max-w-md rounded-sm border shadow-xl ${d ? "bg-zinc-900 border-zinc-700" : "bg-white border-black/10"}`}>
            <div className={`flex items-center justify-between px-5 py-3.5 border-b ${d ? "border-zinc-800" : "border-black/10"}`}>
              <div className="flex items-center gap-2">
                <Key className={`w-4.5 h-4.5 ${d ? "text-amber-400" : "text-amber-600"}`} weight="duotone" />
                <h2 className={`text-sm font-semibold ${d ? "text-white" : "text-zinc-950"}`} style={{ fontFamily: "'Outfit', sans-serif" }}>
                  Your API Keys
                </h2>
              </div>
              <button onClick={onClose} data-testid="desktop-setup-close" className={d ? "text-zinc-500 hover:text-white" : "text-zinc-400 hover:text-zinc-950"}>
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="px-5 py-4 space-y-4">
              <div>
                <label className={`block text-xs font-semibold mb-1.5 ${d ? "text-zinc-300" : "text-zinc-700"}`}>
                  Google Gemini API key <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <input type={showKey ? "text" : "password"} value={geminiKey} onChange={(e) => setGeminiKey(e.target.value)}
                    placeholder="AIzaSy..." data-testid="desktop-gemini-key-input"
                    className={`w-full px-3 py-2 pr-9 text-xs rounded-sm border outline-none font-mono ${d ? "bg-zinc-950 border-zinc-700 text-white focus:border-zinc-500" : "bg-white border-zinc-300 text-zinc-950 focus:border-zinc-500"}`} />
                  <button onClick={() => setShowKey(!showKey)} className={`absolute right-2.5 top-1/2 -translate-y-1/2 ${d ? "text-zinc-500" : "text-zinc-400"}`}>
                    {showKey ? <EyeSlash className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  </button>
                </div>
                <a href="https://aistudio.google.com/apikey" target="_blank" rel="noreferrer"
                  className={`inline-flex items-center gap-1 mt-1.5 text-[11px] ${d ? "text-sky-400 hover:text-sky-300" : "text-sky-600 hover:text-sky-700"}`}>
                  Get a free key at aistudio.google.com/apikey <ArrowSquareOut className="w-3 h-3" />
                </a>
                <p className={`mt-1 text-[11px] leading-relaxed ${d ? "text-zinc-500" : "text-zinc-400"}`}>
                  Used for AI translation and analysis. You pay Google directly (free tier available).
                </p>
              </div>

              <div>
                <label className={`block text-xs font-semibold mb-1.5 ${d ? "text-zinc-300" : "text-zinc-700"}`}>
                  HuggingFace token <span className={d ? "text-zinc-600" : "text-zinc-400"}>(optional)</span>
                </label>
                <input type="password" value={hfToken} onChange={(e) => setHfToken(e.target.value)}
                  placeholder="hf_..." data-testid="desktop-hf-token-input"
                  className={`w-full px-3 py-2 text-xs rounded-sm border outline-none font-mono ${d ? "bg-zinc-950 border-zinc-700 text-white focus:border-zinc-500" : "bg-white border-zinc-300 text-zinc-950 focus:border-zinc-500"}`} />
                <p className={`mt-1 text-[11px] ${d ? "text-zinc-500" : "text-zinc-400"}`}>
                  Faster model downloads. Free at huggingface.co/settings/tokens
                </p>
              </div>
            </div>

            <div className={`px-5 py-3.5 border-t flex justify-end gap-2 ${d ? "border-zinc-800" : "border-black/10"}`}>
              <button onClick={onClose} className={`px-4 py-2 text-xs font-medium rounded-sm ${d ? "text-zinc-400 hover:text-white" : "text-zinc-500 hover:text-zinc-950"}`}>
                Cancel
              </button>
              <button onClick={save} disabled={saving} data-testid="desktop-setup-save-btn"
                className={`px-5 py-2 text-xs font-semibold rounded-sm transition-colors disabled:opacity-50 ${d ? "bg-white text-zinc-950 hover:bg-zinc-200" : "bg-zinc-950 text-white hover:bg-zinc-800"}`}>
                {saving ? "Saving…" : "Save & Restart Engine"}
              </button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
};

export { isDesktop };
export default DesktopSetupModal;
