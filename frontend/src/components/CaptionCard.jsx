import { useState } from "react";
import { Check, Copy, Hash, Heart, RefreshCw } from "lucide-react";
import { trackEvent } from "../services/analytics";

export default function CaptionCard({
  index,
  platform,
  item,
  onRegenerate,
  isRegenerating,
  isFavorited = false,
  onToggleFavorite,
}) {
  const [copiedType, setCopiedType] = useState(null);

  const hashtagsText = item.hashtags.join(" ");
  const fullText = hashtagsText
    ? `${item.caption}\n\n${hashtagsText}`
    : item.caption;

  const totalChars = hashtagsText
    ? `${item.caption} ${hashtagsText}`.length
    : item.caption.length;

  const isXOverLimit = platform === "x" && totalChars > 280;

  const handleCopy = async (type, text) => {
    try {
      await navigator.clipboard.writeText(text);
      trackEvent("caption_copied", { platform, copy_type: type });
      setCopiedType(type);
      setTimeout(() => setCopiedType(null), 1800);
    } catch {
      // Fallback ignored if clipboard blocked
    }
  };

  return (
    <div className="rounded-xl border border-surface-border bg-surface-card p-5 flex flex-col justify-between gap-4 hover:border-zinc-600/80 transition-colors">
      <div className="space-y-3.5">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-medium text-violet-300 bg-violet-500/10 border border-violet-500/20 px-2.5 py-0.5 rounded-full">
            Option {index + 1}
          </span>
          <div className="flex items-center gap-2">
            <span
              className={`text-xs tabular-nums ${
                isXOverLimit ? "text-amber-400" : "text-zinc-400"
              }`}
              title="Total character count including hashtags"
            >
              {item.caption.length} chars ({totalChars} w/ tags)
            </span>
            {onToggleFavorite && (
              <button
                type="button"
                onClick={() => onToggleFavorite(platform, item)}
                title={isFavorited ? "Remove from favorites" : "Save to favorites"}
                className={`p-1.5 rounded-lg border transition-colors ${
                  isFavorited
                    ? "bg-rose-500/15 border-rose-500/40 text-rose-400"
                    : "bg-surface-elevated border-surface-border text-zinc-400 hover:text-rose-300"
                }`}
              >
                <Heart
                  className={`w-3.5 h-3.5 ${isFavorited ? "fill-rose-400" : ""}`}
                />
              </button>
            )}
          </div>
        </div>

        <p className="text-sm text-zinc-100 leading-relaxed whitespace-pre-line">
          {item.caption}
        </p>

        {item.hashtags.length > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-1">
            {item.hashtags.map((tag, idx) => (
              <span
                key={`${tag}-${idx}`}
                className="text-xs text-fuchsia-300/90 bg-fuchsia-500/10 border border-fuchsia-500/20 px-2.5 py-0.5 rounded-full"
              >
                {tag}
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="pt-3 border-t border-surface-border/70 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => handleCopy("caption", item.caption)}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium bg-surface-elevated hover:bg-zinc-700/80 text-zinc-200 border border-surface-border transition-colors"
          >
            {copiedType === "caption" ? (
              <>
                <Check className="w-3.5 h-3.5 text-emerald-400" />
                <span className="text-emerald-400">Copied</span>
              </>
            ) : (
              <>
                <Copy className="w-3.5 h-3.5" />
                <span>Copy Caption</span>
              </>
            )}
          </button>

          {item.hashtags.length > 0 && (
            <button
              type="button"
              onClick={() => handleCopy("hashtags", hashtagsText)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium bg-surface-elevated hover:bg-zinc-700/80 text-zinc-200 border border-surface-border transition-colors"
            >
              {copiedType === "hashtags" ? (
                <>
                  <Check className="w-3.5 h-3.5 text-emerald-400" />
                  <span className="text-emerald-400">Copied</span>
                </>
              ) : (
                <>
                  <Hash className="w-3.5 h-3.5" />
                  <span>Copy Hashtags</span>
                </>
              )}
            </button>
          )}

          <button
            type="button"
            onClick={() => handleCopy("all", fullText)}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium bg-violet-500/15 hover:bg-violet-500/25 text-violet-200 border border-violet-500/30 transition-colors"
          >
            {copiedType === "all" ? (
              <>
                <Check className="w-3.5 h-3.5 text-emerald-400" />
                <span className="text-emerald-400">Copied All</span>
              </>
            ) : (
              <>
                <Copy className="w-3.5 h-3.5" />
                <span>Copy All</span>
              </>
            )}
          </button>
        </div>

        {onRegenerate && (
          <button
            type="button"
            disabled={isRegenerating}
            onClick={() => onRegenerate(platform)}
            title={`Regenerate ${platform} captions`}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium text-zinc-400 hover:text-zinc-100 hover:bg-surface-elevated transition-colors disabled:opacity-50"
          >
            <RefreshCw
              className={`w-3.5 h-3.5 ${isRegenerating ? "animate-spin" : ""}`}
            />
            <span>Regenerate</span>
          </button>
        )}
      </div>
    </div>
  );
}
