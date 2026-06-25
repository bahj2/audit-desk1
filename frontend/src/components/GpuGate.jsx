import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { motion } from "framer-motion";
import { GraphicsCard, CheckCircle, XCircle, Spinner, Plugs, Question, DownloadSimple, SignOut } from "@phosphor-icons/react";
import { useAuth, ThemeToggle } from "./AuthContext";
import { API } from "./constants";

/**
 * Mandatory full-screen gate. A user MUST connect their OWN live Colab GPU
 * before they can use VoxiDub — all heavy work runs on the user's GPU, never
 * on the owner's server. Shown by ProtectedRoute whenever gpuStatus.connected
 * is false. There is no "skip" — the only way forward is a live connection.
 */
const GpuGate = ({ onConnected, lastError }) => {
  const { token, isDark, logout, user } = useAuth();
  const d = isDark;

  const [url, setUrl] = useState("");
  const [secret, setSecret] = useState("");
  const [hasSecret, setHasSecret] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [showHelp, setShowHelp] = useState(false);

  const authHeader = { headers: { Authorization: `Bearer ${token}` } };

  useEffect(() => {
    let alive = true;
    axios
      .get(`${API}/user/colab-settings`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => {
        if (!alive) return;
        setUrl(r.data.colab_gpu_url || "");
        setHasSecret(!!r.data.has_secret);
      })
      .catch(() => {})
      .finally(() => alive && setLoading(false));
    return () => { alive = false; };
  }, [token]);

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

  const saveAndContinue = async () => {
    setSaving(true);
    try {
      await axios.post(
        `${API}/user/colab-settings`,
        { colab_gpu_url: url.trim(), colab_gpu_secret: secret.trim() },
        authHeader
      );
      // Re-verify against the backend gate (must be LIVE) before unlocking.
      const ok = await onConnected?.();
      if (ok) toast.success("GPU connected — you're in!");
      else toast.error("Saved, but the GPU is not reachable. Open your Colab and try again.");
    } catch {
      toast.error("Could not save GPU settings");
    } finally {
      setSaving(false);
    }
  };

  const card = d ? "bg-zinc-900 border-zinc-800 text-zinc-100" : "bg-white border-black/10 text-zinc-900";
  const input = d
    ? "bg-zinc-950 border-zinc-700 text-zinc-100 placeholder-zinc-600 focus:border-sky-500"
    : "bg-white border-zinc-300 text-zinc-900 placeholder-zinc-400 focus:border-sky-500";
  const label = d ? "text-zinc-400" : "text-zinc-500";

  const canContinue = testResult?.connected;

  return (
    <div className={`min-h-screen w-full flex flex-col items-center justify-center p-4 ${d ? "bg-zinc-950" : "bg-zinc-50"}`} data-testid="gpu-gate">
      <div className="absolute top-4 right-4 flex items-center gap-2">
        <ThemeToggle />
        <button
          onClick={logout}
          data-testid="gpu-gate-logout"
          className={`flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md ${d ? "bg-zinc-800 text-zinc-200 hover:bg-zinc-700" : "bg-zinc-100 text-zinc-700 hover:bg-zinc-200"}`}
        >
          <SignOut className="w-4 h-4" /> Sign out
        </button>
      </div>

      <motion.div
        initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
        className={`w-full max-w-lg rounded-xl border shadow-xl ${card}`}
      >
        <div className={`px-6 pt-6 pb-4 text-center border-b ${d ? "border-zinc-800" : "border-black/10"}`}>
          <div className="flex justify-center mb-3">
            <div className={`w-12 h-12 rounded-full flex items-center justify-center ${d ? "bg-sky-900/40" : "bg-sky-50"}`}>
              <GraphicsCard className="w-6 h-6 text-sky-500" weight="duotone" />
            </div>
          </div>
          <h1 className="text-xl font-bold" style={{ fontFamily: "'Outfit', sans-serif" }}>Connect your GPU to continue</h1>
          <p className={`text-sm mt-2 ${label}`}>
            VoxiDub runs the heavy AI work (vocal removal, speaker detection) on <b>your own free Google Colab GPU</b>.
            Connect it once to unlock the app.
          </p>
          {user?.email && <p className={`text-[11px] mt-1 ${label}`}>Signed in as {user.email}</p>}
        </div>

        <div className="px-6 py-5 space-y-4">
          {lastError && (
            <div className={`flex items-center gap-2 text-xs px-3 py-2 rounded-md ${d ? "bg-amber-900/30 text-amber-300" : "bg-amber-50 text-amber-700"}`} data-testid="gpu-gate-lasterror">
              <XCircle className="w-4 h-4 shrink-0" weight="fill" /> {lastError}
            </div>
          )}

          <div className={`rounded-md border ${d ? "border-zinc-800" : "border-black/10"}`}>
            <button
              onClick={() => setShowHelp((v) => !v)}
              data-testid="gpu-gate-help-toggle"
              className={`w-full flex items-center justify-between px-3 py-2 text-xs font-medium ${d ? "text-sky-300 hover:bg-zinc-800/50" : "text-sky-700 hover:bg-sky-50"}`}
            >
              <span className="flex items-center gap-1.5"><Question className="w-4 h-4" /> How do I get my Colab URL? (free)</span>
              <span>{showHelp ? "−" : "+"}</span>
            </button>
            {showHelp && (
              <div className={`px-3 pb-3 pt-1 text-xs space-y-1.5 ${label}`} data-testid="gpu-gate-help-steps">
                <ol className="list-decimal ml-4 space-y-1">
                  <li>Make a free <a href="https://dashboard.ngrok.com/signup" target="_blank" rel="noreferrer" className="text-sky-500 underline">ngrok account</a> and copy your <b>auth token</b>. <span className="text-amber-500">Required.</span></li>
                  <li><b>Recommended:</b> claim your <a href="https://dashboard.ngrok.com/domains" target="_blank" rel="noreferrer" className="text-sky-500 underline">free static domain</a> so your URL <b>never changes</b>.</li>
                  <li>Download the notebook below, open it at <a href="https://colab.research.google.com" target="_blank" rel="noreferrer" className="text-sky-500 underline">colab.research.google.com</a> (File → Upload notebook).</li>
                  <li>In Colab: <b>Runtime → Change runtime type → GPU (T4)</b>.</li>
                  <li>Paste your <b>NGROK_AUTHTOKEN</b>, <b>NGROK_DOMAIN</b>, set your secret, then <b>Runtime → Run all</b> (~90s).</li>
                  <li>Copy the printed <b>URL</b>, paste it below with the same secret, then Test &amp; Continue.</li>
                </ol>
                <a
                  href="/voxidub_gpu.ipynb" download
                  data-testid="gpu-gate-notebook-download"
                  className={`inline-flex items-center gap-1.5 mt-1 px-3 py-1.5 rounded-md font-medium ${d ? "bg-zinc-800 text-zinc-100 hover:bg-zinc-700" : "bg-zinc-100 text-zinc-900 hover:bg-zinc-200"}`}
                >
                  <DownloadSimple className="w-4 h-4" /> Download Colab notebook
                </a>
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
                  data-testid="gpu-gate-url-input"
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
                  data-testid="gpu-gate-secret-input"
                  className={`w-full px-3 py-2 text-sm rounded-md border outline-none transition-colors ${input}`}
                />
              </div>

              {testResult && (
                <div className={`flex items-center gap-2 text-xs px-3 py-2 rounded-md ${
                  testResult.connected
                    ? (d ? "bg-emerald-900/30 text-emerald-300" : "bg-emerald-50 text-emerald-700")
                    : (d ? "bg-red-900/30 text-red-300" : "bg-red-50 text-red-700")
                }`} data-testid="gpu-gate-test-result">
                  {testResult.connected
                    ? <><CheckCircle className="w-4 h-4" weight="fill" /> Connected — {testResult.gpu || testResult.device || "GPU ready"}</>
                    : <><XCircle className="w-4 h-4" weight="fill" /> {testResult.error || "Not connected"}</>}
                </div>
              )}

              <div className="flex items-center gap-2 pt-1">
                <button
                  onClick={testConnection} disabled={testing || !url.trim()}
                  data-testid="gpu-gate-test-btn"
                  className={`flex-1 flex items-center justify-center gap-1.5 px-4 py-2 text-sm font-medium rounded-md border transition-colors disabled:opacity-50 ${
                    d ? "border-sky-700 text-sky-300 hover:bg-sky-900/30" : "border-sky-300 text-sky-700 hover:bg-sky-50"
                  }`}>
                  {testing ? <Spinner className="w-4 h-4 animate-spin" /> : <Plugs className="w-4 h-4" />}
                  Test connection
                </button>
                <button
                  onClick={saveAndContinue} disabled={saving || !canContinue}
                  data-testid="gpu-gate-continue-btn"
                  title={canContinue ? "" : "Test a live connection first"}
                  className={`flex-1 flex items-center justify-center gap-1.5 px-4 py-2 text-sm font-semibold rounded-md transition-colors disabled:opacity-40 ${
                    d ? "bg-white text-zinc-950 hover:bg-zinc-200" : "bg-zinc-950 text-white hover:bg-zinc-800"
                  }`}>
                  {saving ? <Spinner className="w-4 h-4 animate-spin" /> : <CheckCircle className="w-4 h-4" weight="fill" />}
                  Save &amp; Continue
                </button>
              </div>
              <p className={`text-[10px] text-center ${label}`}>
                Your GPU must be <b>online</b> right now. If it sleeps later, you&apos;ll be asked to reconnect.
              </p>
            </>
          )}
        </div>
      </motion.div>
    </div>
  );
};

export default GpuGate;
