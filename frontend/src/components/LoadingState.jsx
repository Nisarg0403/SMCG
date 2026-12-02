import { Sparkles } from "lucide-react";

export default function LoadingState({ message }) {
  return (
    <div className="rounded-2xl border border-surface-border bg-surface-card p-8 text-center space-y-5">
      <div className="relative mx-auto w-14 h-14 flex items-center justify-center">
        <div className="absolute inset-0 rounded-full bg-violet-500/20 animate-ping" />
        <div className="relative w-12 h-12 rounded-full bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center shadow-lg shadow-violet-500/25">
          <Sparkles className="w-6 h-6 text-white animate-pulse" />
        </div>
      </div>

      <div className="space-y-1.5">
        <h3 className="text-base font-semibold text-white">
          Generating Tailored Captions...
        </h3>
        <p className="text-sm text-zinc-400 max-w-md mx-auto">
          {message ||
            "Analyzing your content and crafting unique, platform-specific captions and hashtags."}
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
        {[1, 2, 3].map((idx) => (
          <div
            key={idx}
            className="rounded-xl border border-surface-border bg-surface-elevated/50 p-4 space-y-3 animate-pulse text-left"
          >
            <div className="h-3 w-20 bg-zinc-700/70 rounded" />
            <div className="space-y-2">
              <div className="h-3 w-full bg-zinc-700/50 rounded" />
              <div className="h-3 w-5/6 bg-zinc-700/50 rounded" />
              <div className="h-3 w-2/3 bg-zinc-700/50 rounded" />
            </div>
            <div className="flex gap-2 pt-2">
              <div className="h-5 w-16 bg-zinc-700/60 rounded-full" />
              <div className="h-5 w-20 bg-zinc-700/60 rounded-full" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
