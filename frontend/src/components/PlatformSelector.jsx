import { Check, Instagram, Linkedin } from "lucide-react";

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

const PLATFORMS = [
  {
    id: "instagram",
    name: "Instagram",
    description: "Creative, conversational & 5–8 hashtags",
    icon: Instagram,
    accent: "from-pink-500/20 to-amber-500/10 border-pink-500/60",
    iconColor: "text-pink-400",
  },
  {
    id: "linkedin",
    name: "LinkedIn",
    description: "Professional insights & 3–5 hashtags",
    icon: Linkedin,
    accent: "from-sky-500/20 to-blue-500/10 border-sky-500/60",
    iconColor: "text-sky-400",
  },
  {
    id: "x",
    name: "X (Twitter)",
    description: "Punchy, ≤280 chars & 1–2 hashtags",
    icon: XIcon,
    accent: "from-zinc-400/20 to-zinc-600/10 border-zinc-400/60",
    iconColor: "text-zinc-200",
  },
];

export default function PlatformSelector({
  selectedPlatforms,
  onToggle,
  error,
  disabled,
}) {
  return (
    <div className="space-y-2.5">
      <div className="flex items-center justify-between">
        <label className="text-sm font-medium text-zinc-300">
          2. Select Target Platforms
        </label>
        <span className="text-xs text-zinc-500">
          Select one or more
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {PLATFORMS.map((platform) => {
          const Icon = platform.icon;
          const isSelected = selectedPlatforms.includes(platform.id);

          return (
            <button
              key={platform.id}
              type="button"
              disabled={disabled}
              onClick={() => onToggle(platform.id)}
              className={`relative text-left p-4 rounded-xl border transition-all duration-200 ${
                isSelected
                  ? `bg-gradient-to-br ${platform.accent} shadow-md`
                  : "bg-surface-card border-surface-border hover:border-zinc-600 hover:bg-surface-elevated/60"
              } ${disabled ? "opacity-60 cursor-not-allowed" : "cursor-pointer"}`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-surface-elevated border border-surface-border">
                    <Icon className={`w-4 h-4 ${platform.iconColor}`} />
                  </div>
                  <div>
                    <div className="text-sm font-medium text-white">
                      {platform.name}
                    </div>
                    <div className="text-xs text-zinc-400 mt-0.5 leading-relaxed">
                      {platform.description}
                    </div>
                  </div>
                </div>

                <div
                  className={`w-5 h-5 rounded-md flex items-center justify-center border shrink-0 transition-colors ${
                    isSelected
                      ? "bg-violet-500 border-violet-500 text-white"
                      : "border-zinc-600 bg-surface-elevated"
                  }`}
                >
                  {isSelected && <Check className="w-3.5 h-3.5 stroke-[2.5]" />}
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {error && <p className="text-xs text-rose-400">{error}</p>}
    </div>
  );
}
