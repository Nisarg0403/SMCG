import { useEffect, useState } from "react";
import {
  AlertTriangle,
  BookmarkCheck,
  BookmarkPlus,
  Film,
  Instagram,
  Linkedin,
  Loader2,
  RefreshCw,
} from "lucide-react";
import CaptionCard from "./CaptionCard";

function XIcon({ className }) {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="currentColor"
      className={className}
      aria-hidden="true"
    >
      <path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z" />
    </svg>
  );
}

const PLATFORM_META = {
  instagram: { label: "Instagram", icon: Instagram },
  linkedin: { label: "LinkedIn", icon: Linkedin },
  x: { label: "X", icon: XIcon },
};

export default function ResultTabs({
  selectedPlatforms,
  resultsData,
  onRegenerateAll,
  onRegeneratePlatform,
  regeneratingPlatform,
  onSaveGeneration,
  saveStatus,
  saveError,
  favoriteKeys = new Set(),
  onToggleFavorite,
}) {
  const availableTabs = selectedPlatforms.filter(
    (p) => resultsData?.results?.[p]
  );
  const [activeTab, setActiveTab] = useState(availableTabs[0] || "instagram");

  useEffect(() => {
    if (availableTabs.length > 0 && !availableTabs.includes(activeTab)) {
      setActiveTab(availableTabs[0]);
    }
  }, [availableTabs, activeTab]);

  if (!resultsData || availableTabs.length === 0) {
    return null;
  }

  const activeResult = resultsData.results[activeTab];
  const isPartialSuccess = resultsData.status === "partial_success";

  return (
    <section className="space-y-5 pt-2">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="text-lg sm:text-xl font-semibold text-white">
              Generated Captions
            </h2>
            {resultsData.video_processing_mode && (
              <span className="inline-flex items-center gap-1.5 text-[11px] font-medium px-2.5 py-0.5 rounded-full bg-violet-500/15 text-violet-200 border border-violet-500/30">
                <Film className="w-3 h-3" />
                {resultsData.video_processing_mode === "native"
                  ? "Native Video Analysis"
                  : "FFmpeg Frame Sampling"}
              </span>
            )}
          </div>
          <p className="text-xs text-zinc-400">
            Model: <span className="text-zinc-300">{resultsData.model_name}</span>
            {resultsData.media_summary ? ` • ${resultsData.media_summary}` : ""}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={onRegenerateAll}
            disabled={Boolean(regeneratingPlatform)}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-medium bg-surface-card hover:bg-surface-elevated text-zinc-200 border border-surface-border transition-colors disabled:opacity-50"
          >
            <RefreshCw
              className={`w-3.5 h-3.5 ${
                regeneratingPlatform === "all" ? "animate-spin" : ""
              }`}
            />
            Generate Again
          </button>

          <button
            type="button"
            onClick={onSaveGeneration}
            disabled={saveStatus === "saving" || saveStatus === "saved"}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-medium transition-all ${
              saveStatus === "saved"
                ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                : "bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white shadow-md shadow-violet-500/20"
            } disabled:opacity-70`}
          >
            {saveStatus === "saving" ? (
              <>
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                <span>Saving...</span>
              </>
            ) : saveStatus === "saved" ? (
              <>
                <BookmarkCheck className="w-3.5 h-3.5" />
                <span>Saved to History</span>
              </>
            ) : (
              <>
                <BookmarkPlus className="w-3.5 h-3.5" />
                <span>Save Generation</span>
              </>
            )}
          </button>
        </div>
      </div>

      {saveError && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-300 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{saveError}</span>
        </div>
      )}

      {isPartialSuccess && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200 flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 text-amber-400" />
          <span>{resultsData.message}</span>
        </div>
      )}

      {/* Platform Tabs */}
      <div className="flex items-center gap-2 border-b border-surface-border pb-px overflow-x-auto">
        {availableTabs.map((platformKey) => {
          const meta = PLATFORM_META[platformKey];
          const Icon = meta.icon;
          const isActive = activeTab === platformKey;
          const platformFailed =
            resultsData.results[platformKey]?.status === "failed";

          return (
            <button
              key={platformKey}
              type="button"
              onClick={() => setActiveTab(platformKey)}
              className={`inline-flex items-center gap-2 px-4 py-2.5 text-sm font-medium rounded-t-xl border-b-2 transition-all whitespace-nowrap ${
                isActive
                  ? "border-violet-500 text-white bg-surface-card/70"
                  : "border-transparent text-zinc-400 hover:text-zinc-200 hover:bg-surface-card/30"
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{meta.label}</span>
              {platformFailed && (
                <span className="w-2 h-2 rounded-full bg-rose-400" />
              )}
            </button>
          );
        })}
      </div>

      {/* Active Platform Content */}
      {activeResult?.status === "failed" ? (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 text-center space-y-3">
          <AlertTriangle className="w-6 h-6 text-rose-400 mx-auto" />
          <div className="space-y-1">
            <p className="text-sm font-medium text-rose-200">
              {PLATFORM_META[activeTab]?.label} generation failed
            </p>
            <p className="text-xs text-rose-300/80">
              {activeResult.error || "An unexpected error occurred."}
            </p>
          </div>
          <button
            type="button"
            disabled={Boolean(regeneratingPlatform)}
            onClick={() => onRegeneratePlatform(activeTab)}
            className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-medium bg-rose-500/20 hover:bg-rose-500/30 text-rose-100 border border-rose-500/30 transition-colors"
          >
            <RefreshCw
              className={`w-3.5 h-3.5 ${
                regeneratingPlatform === activeTab ? "animate-spin" : ""
              }`}
            />
            Retry {PLATFORM_META[activeTab]?.label}
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {(activeResult?.captions || []).map((item, index) => {
            const favKey = `${activeTab}::${item.caption}`;
            return (
              <CaptionCard
                key={`${activeTab}-${index}`}
                index={index}
                platform={activeTab}
                item={item}
                onRegenerate={onRegeneratePlatform}
                isRegenerating={
                  regeneratingPlatform === activeTab ||
                  regeneratingPlatform === "all"
                }
                isFavorited={favoriteKeys.has(favKey)}
                onToggleFavorite={onToggleFavorite}
              />
            );
          })}
        </div>
      )}
    </section>
  );
}
