import { useRef, useState } from "react";
import { Film, Loader2, RefreshCw, Trash2, UploadCloud } from "lucide-react";

const ALLOWED_TYPES = ["video/mp4", "video/quicktime", "video/webm"];
const ALLOWED_EXTENSIONS = [".mp4", ".mov", ".webm"];
const MAX_SIZE_BYTES = 25 * 1024 * 1024;
const MAX_DURATION_SECONDS = 60;

export default function VideoUploader({
  videoFile,
  previewUrl,
  onSelectFile,
  onRemoveFile,
  error,
  onValidationError,
  disabled,
}) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isInspecting, setIsInspecting] = useState(false);
  const [durationSec, setDurationSec] = useState(null);

  const validateAndAccept = (file) => {
    if (!file) return;

    const fileNameLower = file.name.toLowerCase();
    const hasValidExt = ALLOWED_EXTENSIONS.some((ext) => fileNameLower.endsWith(ext));
    const hasValidMime = !file.type || ALLOWED_TYPES.includes(file.type);

    if (!hasValidExt || !hasValidMime) {
      onValidationError(
        "Unsupported video format. Please upload an MP4, MOV, or WEBM file."
      );
      return;
    }

    if (file.size > MAX_SIZE_BYTES) {
      onValidationError(
        "Video size exceeds the 25 MB limit. Please compress or trim the video."
      );
      return;
    }

    setIsInspecting(true);
    setDurationSec(null);
    onValidationError("");

    const tempUrl = URL.createObjectURL(file);
    const probeVideo = document.createElement("video");
    probeVideo.preload = "metadata";
    probeVideo.onloadedmetadata = () => {
      const dur = probeVideo.duration;
      URL.revokeObjectURL(tempUrl);
      setIsInspecting(false);
      if (Number.isFinite(dur) && dur > MAX_DURATION_SECONDS) {
        onValidationError(
          `Video duration (${dur.toFixed(1)}s) exceeds the ${MAX_DURATION_SECONDS}-second limit. Please trim your video.`
        );
        return;
      }
      setDurationSec(Number.isFinite(dur) ? dur : null);
      onSelectFile(file);
    };
    probeVideo.onerror = () => {
      URL.revokeObjectURL(tempUrl);
      setIsInspecting(false);
      // Let backend perform authoritative FFmpeg metadata check
      onSelectFile(file);
    };
    probeVideo.src = tempUrl;
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) validateAndAccept(file);
    e.target.value = "";
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (disabled) return;
    const file = e.dataTransfer.files?.[0];
    if (file) validateAndAccept(file);
  };

  const formatBytes = (bytes) => {
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const formatDuration = (secs) => {
    if (secs == null) return "Inspecting...";
    const m = Math.floor(secs / 60);
    const s = Math.round(secs % 60);
    return `${m}:${String(s).padStart(2, "0")}`;
  };

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <label className="text-sm font-medium text-zinc-300">Upload Video</label>
        <span className="text-xs text-zinc-500">
          MP4, MOV, WEBM • Max 25 MB • Max 60s
        </span>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".mp4,.mov,.webm,video/mp4,video/quicktime,video/webm"
        onChange={handleFileChange}
        className="hidden"
        disabled={disabled}
      />

      {!videoFile ? (
        <div
          onDragOver={(e) => {
            e.preventDefault();
            if (!disabled) setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          onClick={() => !disabled && inputRef.current?.click()}
          className={`rounded-xl border-2 border-dashed p-8 text-center transition-all duration-200 ${
            isDragging
              ? "border-violet-500 bg-violet-500/10"
              : error
              ? "border-rose-500/60 bg-surface-card hover:border-rose-400"
              : "border-surface-border bg-surface-card hover:border-zinc-500 hover:bg-surface-elevated/40"
          } ${disabled ? "opacity-60 cursor-not-allowed" : "cursor-pointer"}`}
        >
          <div className="flex flex-col items-center gap-3">
            <div className="p-3 rounded-full bg-surface-elevated text-violet-400 border border-surface-border">
              {isInspecting ? (
                <Loader2 className="w-6 h-6 animate-spin" />
              ) : (
                <UploadCloud className="w-6 h-6" />
              )}
            </div>
            <div>
              <p className="text-sm font-medium text-zinc-200">
                {isInspecting ? (
                  "Inspecting video metadata..."
                ) : (
                  <>
                    Drag & drop your video here, or{" "}
                    <span className="text-violet-400 underline underline-offset-2">
                      browse files
                    </span>
                  </>
                )}
              </p>
              <p className="text-xs text-zinc-500 mt-1">
                Visual scene analysis across the entire clip — cleaned up immediately after processing
              </p>
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-surface-border bg-surface-card p-4 space-y-3">
          <div className="rounded-lg overflow-hidden bg-black border border-surface-border">
            <video
              src={previewUrl}
              controls
              className="w-full max-h-64 mx-auto"
            />
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <Film className="w-4 h-4 text-violet-400 shrink-0" />
                <p className="text-sm font-medium text-zinc-100 truncate">
                  {videoFile.name}
                </p>
              </div>
              <p className="text-xs text-zinc-400 mt-0.5">
                {formatBytes(videoFile.size)} • Duration: {formatDuration(durationSec)} • Visual analysis ready
              </p>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              <button
                type="button"
                disabled={disabled}
                onClick={() => inputRef.current?.click()}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-surface-elevated hover:bg-zinc-700/70 text-zinc-200 border border-surface-border transition-colors disabled:opacity-50"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                Replace
              </button>
              <button
                type="button"
                disabled={disabled}
                onClick={() => {
                  setDurationSec(null);
                  onRemoveFile();
                }}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 border border-rose-500/20 transition-colors disabled:opacity-50"
              >
                <Trash2 className="w-3.5 h-3.5" />
                Remove
              </button>
            </div>
          </div>
        </div>
      )}

      {error && <p className="text-xs text-rose-400">{error}</p>}
    </div>
  );
}
