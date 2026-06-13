import { useRef, useEffect, useState, useCallback } from "react";
import WaveSurfer from "wavesurfer.js";
import RegionsPlugin from "wavesurfer.js/dist/plugins/regions.esm.js";
import { Play, Pause, MagnifyingGlassPlus, MagnifyingGlassMinus, ArrowClockwise } from "@phosphor-icons/react";

/**
 * WaveformTimeline — canvas-based audio waveform + draggable segment regions.
 *
 * Props:
 *   audioUrl: string — URL to load waveform from (video or audio file)
 *   segments: array — list of { start, end, speaker, translated, original }
 *   actors: array — list of { id, gender, ... } (for color mapping)
 *   activeIdx: number — index of the segment currently highlighted
 *   onSeek: (time) => void — called when user clicks or drags the playhead
 *   onSegmentClick: (idx) => void — called when user clicks a region
 *   onSegmentResize: (idx, newStart, newEnd) => void — called when user drags a region edge
 *   onDropAudio: (idx, file) => void — called when user drops an audio file onto a region
 *   currentTime: number — current playback time (for sync)
 *   isDark: boolean
 */
const SPEAKER_COLORS = [
  "rgba(6, 182, 212, 0.35)",   // cyan
  "rgba(236, 72, 153, 0.35)",  // pink
  "rgba(245, 158, 11, 0.35)",  // amber
  "rgba(16, 185, 129, 0.35)",  // emerald
  "rgba(168, 85, 247, 0.35)",  // purple
  "rgba(244, 63, 94, 0.35)",   // rose
];
const SPEAKER_COLORS_ACTIVE = [
  "rgba(6, 182, 212, 0.65)",
  "rgba(236, 72, 153, 0.65)",
  "rgba(245, 158, 11, 0.65)",
  "rgba(16, 185, 129, 0.65)",
  "rgba(168, 85, 247, 0.65)",
  "rgba(244, 63, 94, 0.65)",
];

const fmtTime = (s) => {
  if (!s || isNaN(s)) return "0:00.0";
  const m = Math.floor(s / 60);
  const sec = (s % 60).toFixed(1);
  return `${m}:${sec.padStart(4, "0")}`;
};

const WaveformTimeline = ({
  audioUrl,
  filmstripUrl,
  segments = [],
  actors = [],
  activeIdx = -1,
  currentTime = 0,
  onSeek,
  onSegmentClick,
  onSegmentResize,
  onDropAudio,
  isDark = false,
}) => {
  const containerRef = useRef(null);
  const wsRef = useRef(null);
  const regionsRef = useRef(null);
  const regionMapRef = useRef({}); // segmentIdx -> region
  const suppressSyncRef = useRef(false);
  const zoomRef = useRef(50);
  const [ready, setReady] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [zoom, setZoom] = useState(50); // pixels per second
  const [scrollPx, setScrollPx] = useState(0); // wavesurfer horizontal scroll (px)
  const [loadError, setLoadError] = useState(null);
  const [wsDuration, setWsDuration] = useState(0);
  const [dropTargetIdx, setDropTargetIdx] = useState(-1);

  const getSpeakerColorIdx = useCallback(
    (speakerId) => {
      const i = actors.findIndex((a) => a.id === speakerId);
      return i >= 0 ? i % SPEAKER_COLORS.length : 0;
    },
    [actors]
  );

  // Init WaveSurfer once
  useEffect(() => {
    if (!containerRef.current || !audioUrl) return;

    // Clean up any existing instance
    if (wsRef.current) {
      try { wsRef.current.destroy(); } catch (e) { /* noop */ }
      wsRef.current = null;
    }

    const regions = RegionsPlugin.create();
    regionsRef.current = regions;

    const ws = WaveSurfer.create({
      container: containerRef.current,
      height: 64,
      waveColor: isDark ? "#52525b" : "#a1a1aa",
      progressColor: isDark ? "#06b6d4" : "#0891b2",
      cursorColor: "#ef4444",
      cursorWidth: 2,
      barWidth: 2,
      barGap: 1,
      barRadius: 2,
      normalize: true,
      interact: true,
      minPxPerSec: zoom,
      fillParent: false,
      plugins: [regions],
    });
    wsRef.current = ws;

    ws.load(audioUrl).catch((e) => {
      // Aborted / CORS errors are fine during quick unmounts
      if (e && e.name !== "AbortError") setLoadError(e.message || String(e));
    });

    ws.on("ready", () => {
      setReady(true);
      setLoadError(null);
      setWsDuration(ws.getDuration() || 0);
    });
    ws.on("play", () => setPlaying(true));
    ws.on("pause", () => setPlaying(false));
    ws.on("finish", () => setPlaying(false));
    // Keep the face filmstrip aligned with the waveform as it scrolls/zooms.
    ws.on("scroll", (visibleStartTime) => {
      setScrollPx(Math.max(0, (visibleStartTime || 0) * zoomRef.current));
    });
    ws.on("interaction", () => {
      // User clicked the waveform to seek
      const t = ws.getCurrentTime();
      if (onSeek) onSeek(t);
    });
    ws.on("error", (e) => setLoadError(String(e && e.message ? e.message : e)));

    return () => {
      try { ws.destroy(); } catch (e) { /* noop */ }
      wsRef.current = null;
      regionsRef.current = null;
      regionMapRef.current = {};
      setReady(false);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [audioUrl, isDark]);

  // Zoom changes
  useEffect(() => {
    zoomRef.current = zoom;
    if (wsRef.current && ready) {
      try { wsRef.current.zoom(zoom); } catch (e) { /* noop */ }
    }
  }, [zoom, ready]);

  // Rebuild regions when segments/actors change (or on ready)
  useEffect(() => {
    if (!regionsRef.current || !ready) return;
    const regions = regionsRef.current;

    // Clear previous
    try { regions.clearRegions(); } catch (e) { /* noop */ }
    regionMapRef.current = {};

    segments.forEach((seg, idx) => {
      const colorIdx = getSpeakerColorIdx(seg.speaker);
      const isActive = idx === activeIdx;
      const color = isActive
        ? SPEAKER_COLORS_ACTIVE[colorIdx]
        : SPEAKER_COLORS[colorIdx];
      const region = regions.addRegion({
        id: `seg-${idx}`,
        start: Math.max(0, seg.start || 0),
        end: Math.max((seg.start || 0) + 0.1, seg.end || 0),
        color,
        drag: true,
        resize: true,
        content: `${idx + 1}`,
      });

      // Click on region → notify parent
      region.on("click", (e) => {
        if (e && typeof e.stopPropagation === "function") e.stopPropagation();
        if (onSegmentClick) onSegmentClick(idx);
      });

      // Live scrub while dragging/resizing → seek the <video> so the user sees
      // the actor's face/mouth at this moment and can line the voice up to it.
      region.on("update", () => {
        suppressSyncRef.current = true;
        if (onSeek) onSeek(region.start);
      });

      // On drag/resize end → save new start/end
      region.on("update-end", () => {
        if (onSegmentResize) {
          suppressSyncRef.current = true;
          onSegmentResize(idx, region.start, region.end);
          setTimeout(() => { suppressSyncRef.current = false; }, 300);
        }
      });

      regionMapRef.current[idx] = region;
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [segments, actors, activeIdx, ready]);

  // Sync external currentTime (from <video> playback) → waveform cursor
  useEffect(() => {
    if (!wsRef.current || !ready || suppressSyncRef.current) return;
    try {
      const ws = wsRef.current;
      if (ws.isPlaying && ws.isPlaying()) return; // let ws own the cursor while it's playing its own audio
      const dur = wsDuration || ws.getDuration() || 1;
      const seekTo = Math.max(0, Math.min(1, currentTime / dur));
      // seekTo is 0-1 progress — only reposition if difference > 0.05s to avoid jitter
      const wsTime = ws.getCurrentTime();
      if (Math.abs(wsTime - currentTime) > 0.15) {
        ws.seekTo(seekTo);
      }
    } catch (e) { /* noop */ }
  }, [currentTime, ready, wsDuration]);

  const togglePlay = () => {
    if (!wsRef.current || !ready) return;
    try {
      if (wsRef.current.isPlaying()) wsRef.current.pause();
      else wsRef.current.play();
    } catch (e) { /* noop */ }
  };

  const handleZoomIn = () => setZoom((z) => Math.min(500, z * 1.5));
  const handleZoomOut = () => setZoom((z) => Math.max(10, z / 1.5));
  const handleZoomReset = () => setZoom(50);

  // Compute which segment index the pointer is over (used for drag-drop audio).
  const getSegmentAtPointer = useCallback(
    (clientX) => {
      if (!containerRef.current || !wsRef.current) return -1;
      const wrapper = containerRef.current;
      const rect = wrapper.getBoundingClientRect();
      const relX = clientX - rect.left + wrapper.scrollLeft;
      const dur = wsDuration || wsRef.current.getDuration() || 0;
      if (!dur) return -1;
      // wavesurfer canvas width = dur * zoom (approx). Use content width.
      const contentWidth = dur * zoom;
      const t = (relX / contentWidth) * dur;
      for (let i = 0; i < segments.length; i++) {
        const s = segments[i];
        if (t >= (s.start || 0) && t <= (s.end || 0)) return i;
      }
      return -1;
    },
    [segments, wsDuration, zoom]
  );

  const handleDragOver = (e) => {
    if (!onDropAudio) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = "copy";
    const idx = getSegmentAtPointer(e.clientX);
    if (idx !== dropTargetIdx) setDropTargetIdx(idx);
  };

  const handleDragLeave = (e) => {
    // only clear if leaving the container (not child)
    if (e.currentTarget === e.target) setDropTargetIdx(-1);
  };

  const handleDrop = (e) => {
    if (!onDropAudio) return;
    e.preventDefault();
    const idx = getSegmentAtPointer(e.clientX);
    setDropTargetIdx(-1);
    if (idx < 0) return;
    const file = e.dataTransfer.files && e.dataTransfer.files[0];
    if (!file) return;
    if (!file.type.startsWith("audio/") && !/\.(mp3|wav|m4a|ogg|flac|aac|webm)$/i.test(file.name)) {
      return;
    }
    onDropAudio(idx, file);
  };

  if (!audioUrl) return null;

  const hintText = filmstripUrl
    ? "Drag segment body to move · drag edges to resize · the filmstrip helps you line voice up with the mouth"
    : "Drag segment body to move · drag edges to resize";

  return (
    <div className={`rounded-md border ${isDark ? "bg-zinc-900/60 border-zinc-800" : "bg-white border-black/10"} p-2`}>
      <div className="flex items-center justify-between mb-1.5 gap-2">
        <div className="flex items-center gap-1.5 min-w-0">
          <button
            onClick={togglePlay}
            disabled={!ready}
            data-testid="waveform-play-btn"
            title={playing ? "Pause" : "Play"}
            className={`w-7 h-7 rounded-md flex items-center justify-center transition-all ${
              isDark
                ? "bg-zinc-800 hover:bg-zinc-700 text-zinc-100"
                : "bg-zinc-100 hover:bg-zinc-200 text-zinc-900"
            } disabled:opacity-40`}
          >
            {playing ? <Pause className="w-3.5 h-3.5" weight="fill" /> : <Play className="w-3.5 h-3.5" weight="fill" />}
          </button>
          <span
            className={`text-[10px] font-mono tabular-nums px-1.5 py-0.5 rounded ${
              isDark ? "bg-zinc-800/60 text-zinc-300" : "bg-zinc-100 text-zinc-600"
            }`}
          >
            {fmtTime(currentTime)} <span className="opacity-40">/</span> {fmtTime(wsDuration)}
          </span>
          <span
            title={hintText}
            className={`hidden sm:inline-flex w-4 h-4 items-center justify-center text-[10px] rounded-full cursor-help ${
              isDark ? "bg-zinc-800 text-zinc-500 hover:text-zinc-300" : "bg-zinc-100 text-zinc-400 hover:text-zinc-700"
            }`}
            aria-label="Timeline help"
            data-testid="waveform-help"
          >
            ?
          </span>
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={handleZoomOut}
            data-testid="waveform-zoom-out"
            title="Zoom out"
            className={`w-6 h-6 rounded-md flex items-center justify-center ${
              isDark ? "hover:bg-zinc-800 text-zinc-400" : "hover:bg-zinc-100 text-zinc-500"
            }`}
          >
            <MagnifyingGlassMinus className="w-3 h-3" />
          </button>
          <button
            onClick={handleZoomReset}
            data-testid="waveform-zoom-reset"
            title="Fit"
            className={`w-6 h-6 rounded-sm flex items-center justify-center ${
              isDark ? "hover:bg-zinc-800 text-zinc-400" : "hover:bg-zinc-100 text-zinc-500"
            }`}
          >
            <ArrowClockwise className="w-3 h-3" />
          </button>
          <button
            onClick={handleZoomIn}
            data-testid="waveform-zoom-in"
            title="Zoom in"
            className={`w-6 h-6 rounded-sm flex items-center justify-center ${
              isDark ? "hover:bg-zinc-800 text-zinc-400" : "hover:bg-zinc-100 text-zinc-500"
            }`}
          >
            <MagnifyingGlassPlus className="w-3 h-3" />
          </button>
        </div>
      </div>
      {filmstripUrl && (
        <div
          className={`relative w-full overflow-hidden rounded-sm mb-1 border ${isDark ? "bg-zinc-950 border-zinc-800" : "bg-zinc-100 border-black/10"}`}
          style={{ height: 46 }}
          title="Actors' faces across the video — drag a segment below to line the voice up with the mouth"
        >
          <div
            style={{
              width: Math.max(1, (wsDuration || 0) * zoom),
              height: "100%",
              transform: `translateX(${-scrollPx}px)`,
              backgroundImage: `url("${filmstripUrl}")`,
              backgroundSize: "100% 100%",
              backgroundRepeat: "no-repeat",
            }}
          />
          {/* Red playhead marker aligned with the waveform cursor */}
          <div
            className="absolute top-0 bottom-0 w-0.5 bg-red-500 pointer-events-none"
            style={{ left: Math.max(0, (currentTime * zoom) - scrollPx) }}
          />
        </div>
      )}
      <div
        ref={containerRef}
        data-testid="waveform-canvas"
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`relative w-full overflow-x-auto rounded-sm ${isDark ? "bg-zinc-950" : "bg-zinc-50"} ${
          dropTargetIdx >= 0 ? "ring-2 ring-cyan-400 ring-offset-0" : ""
        }`}
        style={{ minHeight: 72 }}
      />
      {dropTargetIdx >= 0 && (
        <p className={`text-[10px] mt-1 font-semibold ${isDark ? "text-cyan-400" : "text-cyan-700"}`}>
          Drop audio here → Segment {dropTargetIdx + 1}
        </p>
      )}
      {!ready && !loadError && (
        <p className={`text-[10px] ${isDark ? "text-zinc-500" : "text-zinc-400"} mt-1`}>
          Loading waveform…
        </p>
      )}
      {loadError && (
        <p className="text-[10px] text-amber-600 mt-1">
          Waveform couldn't load ({loadError}). Click the simple timeline or segment rows to navigate.
        </p>
      )}
    </div>
  );
};

export default WaveformTimeline;
