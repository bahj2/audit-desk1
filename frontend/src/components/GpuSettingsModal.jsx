import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { motion, AnimatePresence } from "framer-motion";
import { X, GraphicsCard, CheckCircle, XCircle, Spinner, Plugs, Question, DownloadSimple } from "@phosphor-icons/react";
import { useAuth } from "./AuthContext";
import { API } from "./constants";

/**
 * "Bring Your Own GPU" settings. Each user pastes their OWN Colab GPU URL +
 * secret. Their videos then run vocal-removal / speaker-detection on their own
 * Colab instead of the server. URL can be changed any time (free Colab URLs
 * change on every restart).
 */
const GpuSettingsModal = ({ open, onClose }) => {
  const { token, isDark } = useAuth();
  const d = isDark;

  const [url, setUrl] = useState("");
  const [secret, setSecret] = useState("");
  const [hasSecret, setHasSecret] = useState(false);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null); // {connected, device, gpu, error}
  const [showHelp, setShowHelp] = useState(false);

  const authHeader = { headers: { Authorization: `Bearer ${token}` } };

  useEffect(() => {
    if (!open) return;
    setTestResult(null);
    setLoading(true);
    axios
      .get(`${API}/user/colab-settings`, authHeader)
      .then((r) => {
        setUrl(r.data.colab_gpu_url || "");
        setHasSecret(!!r.data.has_secret);
        setSecret("");
      })
      .catch(() => toast.error("Could not load GPU settings"))
      .finally(() => setLoading(false));
  }, [open]);

  const testConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const r = await axios.post(
        `${API}/user/colab-settings/test`,
        { colab_gpu_url: url.trim(), colab_gpu_secret: secret.trim() },
        authHeader
      );
      setTestResult(r.data);
      if (r.data.connected) toast.success(`Connected! ${r.data.gpu || r.data.device || "GPU"} ready`);
      else toast.error(r.data.error || "Connection failed");
    } catch {
      setTestResult({ connected: false, error: "Test request failed" });
      toast.error("Test request failed");
    } finally {
      setTesting(false);
    }
  };

  const save = async () => {
    setSaving(true);
    try {
      const r = await axios.post(
        `${API}/user/colab-settings`,
        { colab_gpu_url: url.trim(), colab_gpu_secret: secret.trim() },
        authHeader
      );
      setHasSecret(!!r.data.has_secret);
      setSecret("");
      toast.success("GPU settings saved");
      onClose?.();
    } catch {
      toast.error("Could not save GPU settings");
    } finally {
      setSaving(false);
    }
  };

  if (!open) return null;

  const card = d ? "bg-zinc-900 border-zinc-800 text-zinc-100" : "bg-white border-black/10 text-zinc-900";
  const input = d
    ? "bg-zinc-950 border-zinc-700 text-zinc-100 placeholder-zinc-600 focus:border-sky-500"
    : "bg-white border-zinc-300 text-zinc-900 placeholder-zinc-400 focus:border-sky-500";
  const label = d ? "text-zinc-400" : "text-zinc-500";

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
        className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm"
        onClick={onClose}
      >
        <motion.div
          initial={{ scale: 0.95, y: 10 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.95, y: 10 }}
          className={`w-full max-w-lg rounded-lg border shadow-xl ${card}`}
          onClick={(e) => e.stopPropagation()}
          data-testid="gpu-settings-modal"
        >
          <div className={`flex items-center justify-between px-5 py-4 border-b ${d ? "border-zinc-800" : "border-black/10"}`}>
            <div className="flex items-center gap-2">
              <GraphicsCard className="w-5 h-5 text-sky-500" weight="duotone" />
              <h2 className="text-base font-semibold" style={{ fontFamily: "'Outfit', sans-serif" }}>Your GPU (Colab)</h2>
            </div>
            <button onClick={onClose} data-testid="gpu-settings-close" className={`p-1 rounded ${d ? "hover:bg-zinc-800" : "hover:bg-zinc-100"}`}>
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="px-5 py-4 space-y-4">
            <p className={`text-xs leading-relaxed ${label}`}>
              Add your own Google Colab GPU link. Your videos will use <b>your</b> GPU for vocal removal
              and speaker detection. The link changes each time you restart Colab — just paste the new one
              and test it again.
            </p>

            <div className={`rounded-md border ${d ? "border-zinc-800" : "border-black/10"}`}>
              <button
                onClick={() => setShowHelp((v) => !v)}
                data-testid="gpu-help-toggle"
                className={`w-full flex items-center justify-between px-3 py-2 text-xs font-medium ${d ? "text-sky-300 hover:bg-zinc-800/50" : "text-sky-700 hover:bg-sky-50"}`}
              >
                <span className="flex items-center gap-1.5"><Question className="w-4 h-4" /> How do I get my Colab URL? (free)</span>
                <span>{showHelp ? "−" : "+"}</span>
              </button>
              {showHelp && (
                <div className={`px-3 pb-3 pt-1 text-xs space-y-1.5 ${label}`} data-testid="gpu-help-steps">
                  <ol className="list-decimal ml-4 space-y-1">
                    <li>Make a free <a href="https://dashboard.ngrok.com/signup" target="_blank" rel="noreferrer" className="text-sky-500 underline">ngrok account</a>, then copy your own <b>auth token</b> (Dashboard → Your Authtoken). <span className="text-amber-500">Required.</span></li>
                    <li><b>Recommended:</b> claim your <a href="https://dashboard.ngrok.com/domains" target="_blank" rel="noreferrer" className="text-sky-500 underline">free static domain</a> (1 free per account) so your URL <b>never changes</b> — set it here once and you are done.</li>
                    <li>Download the notebook below, then open it at <a href="https://colab.research.google.com" target="_blank" rel="noreferrer" className="text-sky-500 underline">colab.research.google.com</a> (File → Upload notebook).</li>
                    <li>In Colab: <b>Runtime → Change runtime type → GPU (T4)</b>.</li>
                    <li>In the first cell, paste your <b>NGROK_AUTHTOKEN</b>, your <b>NGROK_DOMAIN</b> (your free static domain, or leave blank for a random URL), and set your own secret. Then <b>Runtime → Run all</b> (~90s).</li>
                    <li>Copy the printed <b>URL</b> and paste it above (use the same secret you set), then Test &amp; Save.</li>
                  </ol>
                  <p className="text-[10px]">Everything is on <b>your own</b> free Google + ngrok accounts — nothing shared.</p>
                  <a
                    href="/voxidub_gpu.ipynb" download
                    data-testid="gpu-notebook-download"
                    className={`inline-flex items-center gap-1.5 mt-1 px-3 py-1.5 rounded-md font-medium ${d ? "bg-zinc-800 text-zinc-100 hover:bg-zinc-700" : "bg-zinc-100 text-zinc-900 hover:bg-zinc-200"}`}
                  >
                    <DownloadSimple className="w-4 h-4" /> Download Colab notebook
                  </a>
                  <p className="text-[10px] pt-1">No static domain? Free ngrok gives a new URL each restart — just paste the new one and Test again.</p>
                </div>
              )}
            </div>

            {loading ? (
              <div className="flex justify-center py-8"><Spinner className="w-7 h-7 text-zinc-400 animate-spin" /></div>
            ) : (
              <>
                <div>
                  <label className={`block text-xs font-medium mb-1 ${label}`}>Colab GPU URL</label>
                  <input
                    type="text" value={url} onChange={(e) => { setUrl(e.target.value); setTestResult(null); }}
                    placeholder="https://xxxx.ngrok-free.dev"
                    data-testid="gpu-url-input"
                    className={`w-full px-3 py-2 text-sm rounded-md border outline-none transition-colors ${input}`}
                  />
                </div>

                <div>
                  <label className={`block text-xs font-medium mb-1 ${label}`}>
                    Secret key {hasSecret && <span className="text-emerald-500">(saved — leave blank to keep)</span>}
                  </label>
                  <input
                    type="password" value={secret} onChange={(e) => { setSecret(e.target.value); setTestResult(null); }}
                    placeholder={hasSecret ? "••••••••" : "your-colab-secret"}
                    data-testid="gpu-secret-input"
                    className={`w-full px-3 py-2 text-sm rounded-md border outline-none transition-colors ${input}`}
                  />
                </div>

                {testResult && (
                  <div className={`flex items-center gap-2 text-xs px-3 py-2 rounded-md ${
                    testResult.connected
                      ? (d ? "bg-emerald-900/30 text-emerald-300" : "bg-emerald-50 text-emerald-700")
                      : (d ? "bg-red-900/30 text-red-300" : "bg-red-50 text-red-700")
                  }`} data-testid="gpu-test-result">
                    {testResult.connected
                      ? <><CheckCircle className="w-4 h-4" weight="fill" /> Connected — {testResult.gpu || testResult.device || "GPU ready"}</>
                      : <><XCircle className="w-4 h-4" weight="fill" /> {testResult.error || "Not connected"}</>}
                  </div>
                )}

                <div className="flex items-center gap-2 pt-1">
                  <button
                    onClick={testConnection} disabled={testing || !url.trim()}
                    data-testid="gpu-test-btn"
                    className={`flex-1 flex items-center justify-center gap-1.5 px-4 py-2 text-sm font-medium rounded-md border transition-colors disabled:opacity-50 ${
                      d ? "border-sky-700 text-sky-300 hover:bg-sky-900/30" : "border-sky-300 text-sky-700 hover:bg-sky-50"
                    }`}>
                    {testing ? <Spinner className="w-4 h-4 animate-spin" /> : <Plugs className="w-4 h-4" />}
                    Test connection
                  </button>
                  <button
                    onClick={save} disabled={saving}
                    data-testid="gpu-save-btn"
                    className={`flex-1 flex items-center justify-center gap-1.5 px-4 py-2 text-sm font-semibold rounded-md transition-colors disabled:opacity-50 ${
                      d ? "bg-white text-zinc-950 hover:bg-zinc-200" : "bg-zinc-950 text-white hover:bg-zinc-800"
                    }`}>
                    {saving ? <Spinner className="w-4 h-4 animate-spin" /> : null}
                    Save
                  </button>
                </div>

                <p className={`text-[10px] ${label}`}>
                  Tip: leave the URL empty and Save to go back to the default server processing.
                </p>
              </>
            )}
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  );
};

export default GpuSettingsModal;
