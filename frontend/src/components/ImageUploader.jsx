import { useRef, useState } from "react";
import { ImagePlus, RefreshCw, Trash2, UploadCloud, Loader2 } from "lucide-react";

const ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];
const ALLOWED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"];
const MAX_SIZE_BYTES = 10 * 1024 * 1024;

export default function ImageUploader({
  imageFile,
  previewUrl,
  onSelectFile,
  onRemoveFile,
  error,
  onValidationError,
  disabled,
}) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isProcessingPreview, setIsProcessingPreview] = useState(false);

  const validateAndAccept = (file) => {
    if (!file) return;

    const fileNameLower = file.name.toLowerCase();
    const hasValidExt = ALLOWED_EXTENSIONS.some((ext) =>
      fileNameLower.endsWith(ext)
    );
    const hasValidMime = !file.type || ALLOWED_TYPES.includes(file.type);

    if (!hasValidExt || !hasValidMime) {
      onValidationError(
        "Unsupported image format. Please upload a JPG, JPEG, PNG, or WEBP file."
      );
      return;
    }

    if (file.size > MAX_SIZE_BYTES) {
      onValidationError("Image size exceeds the 10 MB limit.");
      return;
    }

    setIsProcessingPreview(true);
    onValidationError("");
    onSelectFile(file);
    setTimeout(() => setIsProcessingPreview(false), 180);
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
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <label className="text-sm font-medium text-zinc-300">
          Upload Image
        </label>
        <span className="text-xs text-zinc-500">
          JPG, JPEG, PNG, WEBP up to 10 MB
        </span>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
        onChange={handleFileChange}
        className="hidden"
        disabled={disabled}
      />

      {!imageFile ? (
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
              <UploadCloud className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-zinc-200">
                Drag & drop your image here, or{" "}
                <span className="text-violet-400 underline underline-offset-2">
                  browse files
                </span>
              </p>
              <p className="text-xs text-zinc-500 mt-1">
                Processed securely in memory — never permanently stored
              </p>
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-surface-border bg-surface-card p-4">
          <div className="flex flex-col sm:flex-row items-start sm:items-center gap-4">
            <div className="relative w-full sm:w-36 h-36 rounded-lg overflow-hidden bg-surface-elevated border border-surface-border shrink-0 flex items-center justify-center">
              {isProcessingPreview ? (
                <Loader2 className="w-6 h-6 text-violet-400 animate-spin" />
              ) : (
                <img
                  src={previewUrl}
                  alt="Uploaded preview"
                  className="w-full h-full object-cover"
                />
              )}
            </div>

            <div className="flex-1 min-w-0 space-y-3">
              <div>
                <div className="flex items-center gap-2">
                  <ImagePlus className="w-4 h-4 text-violet-400 shrink-0" />
                  <p className="text-sm font-medium text-zinc-100 truncate">
                    {imageFile.name}
                  </p>
                </div>
                <p className="text-xs text-zinc-400 mt-1">
                  {formatBytes(imageFile.size)} • Ready for multimodal analysis
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2.5">
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => inputRef.current?.click()}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-surface-elevated hover:bg-zinc-700/70 text-zinc-200 border border-surface-border transition-colors disabled:opacity-50"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  Replace Image
                </button>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={onRemoveFile}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 border border-rose-500/20 transition-colors disabled:opacity-50"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Remove
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {error && <p className="text-xs text-rose-400">{error}</p>}
    </div>
  );
}
