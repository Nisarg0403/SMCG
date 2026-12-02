import { X } from "lucide-react";

const MAX_LENGTH = 2000;

export default function DescriptionInput({
  value,
  onChange,
  isOptional,
  error,
  disabled,
}) {
  const charCount = value.length;
  const isNearLimit = charCount >= MAX_LENGTH * 0.9;

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <label
          htmlFor="caption-description"
          className="text-sm font-medium text-zinc-300 flex items-center gap-2"
        >
          <span>Description</span>
          {isOptional ? (
            <span className="text-xs font-normal text-zinc-400 bg-surface-elevated px-2 py-0.5 rounded-md border border-surface-border">
              Optional with image
            </span>
          ) : (
            <span className="text-xs font-normal text-violet-300 bg-violet-500/10 px-2 py-0.5 rounded-md border border-violet-500/20">
              Required
            </span>
          )}
        </label>

        {value.length > 0 && (
          <button
            type="button"
            disabled={disabled}
            onClick={() => onChange("")}
            className="inline-flex items-center gap-1 text-xs text-zinc-400 hover:text-zinc-200 transition-colors disabled:opacity-50"
          >
            <X className="w-3.5 h-3.5" />
            Clear
          </button>
        )}
      </div>

      <div className="relative">
        <textarea
          id="caption-description"
          rows={4}
          maxLength={MAX_LENGTH}
          disabled={disabled}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Describe your moment, experience, product, photo or content..."
          className={`w-full rounded-xl bg-surface-card border px-4 py-3.5 text-sm text-zinc-100 placeholder:text-zinc-500 focus:outline-none focus:ring-2 transition-all resize-y min-h-[120px] ${
            error
              ? "border-rose-500/70 focus:ring-rose-500/30"
              : "border-surface-border focus:border-violet-500/70 focus:ring-violet-500/20"
          } disabled:opacity-60`}
        />
      </div>

      <div className="flex items-center justify-between text-xs">
        <div>
          {error && <span className="text-rose-400">{error}</span>}
        </div>
        <span
          className={`tabular-nums ${
            isNearLimit ? "text-amber-400" : "text-zinc-500"
          }`}
        >
          {charCount} / {MAX_LENGTH}
        </span>
      </div>
    </div>
  );
}
