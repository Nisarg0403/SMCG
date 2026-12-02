import { SlidersHorizontal } from "lucide-react";

export const TONE_OPTIONS = [
  { value: "casual", label: "Casual" },
  { value: "funny", label: "Funny" },
  { value: "witty", label: "Witty" },
  { value: "aesthetic", label: "Aesthetic" },
  { value: "emotional", label: "Emotional" },
  { value: "inspirational", label: "Inspirational" },
  { value: "professional", label: "Professional" },
  { value: "storytelling", label: "Storytelling" },
  { value: "bold", label: "Bold" },
  { value: "minimalist", label: "Minimalist" },
];

export const LANGUAGE_OPTIONS = [
  { value: "english", label: "English" },
  { value: "hindi", label: "Hindi" },
  { value: "gujarati", label: "Gujarati" },
  { value: "hinglish", label: "Hinglish" },
];

export const AUDIENCE_OPTIONS = [
  { value: "general", label: "General audience" },
  { value: "friends_family", label: "Friends & family" },
  { value: "professionals", label: "Professionals" },
  { value: "customers", label: "Customers" },
  { value: "students", label: "Students" },
  { value: "content_creators", label: "Content creators" },
  { value: "travel_enthusiasts", label: "Travel enthusiasts" },
];

export const EMOJI_OPTIONS = [
  { value: "auto", label: "Auto" },
  { value: "yes", label: "Use emojis" },
  { value: "no", label: "No emojis" },
];

export const LENGTH_OPTIONS = [
  { value: "short", label: "Short" },
  { value: "medium", label: "Medium" },
  { value: "detailed", label: "Detailed" },
];

export default function PersonalizationPanel({ settings, onChange, disabled }) {
  const updateField = (field, value) => {
    onChange({ ...settings, [field]: value });
  };

  return (
    <div className="rounded-xl border border-surface-border bg-surface-card/70 p-4 sm:p-5 space-y-4">
      <div className="flex items-center gap-2 text-sm font-medium text-zinc-200">
        <SlidersHorizontal className="w-4 h-4 text-violet-400" />
        <span>Personalization Settings</span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {/* Tone */}
        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-zinc-400">Tone</label>
          <select
            disabled={disabled}
            value={settings.tone}
            onChange={(e) => updateField("tone", e.target.value)}
            className="w-full rounded-lg bg-surface-elevated border border-surface-border px-3 py-2 text-xs text-zinc-100 focus:outline-none focus:border-violet-500"
          >
            {TONE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        {/* Language */}
        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-zinc-400">Language</label>
          <select
            disabled={disabled}
            value={settings.language}
            onChange={(e) => updateField("language", e.target.value)}
            className="w-full rounded-lg bg-surface-elevated border border-surface-border px-3 py-2 text-xs text-zinc-100 focus:outline-none focus:border-violet-500"
          >
            {LANGUAGE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        {/* Target Audience */}
        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-zinc-400">Target Audience</label>
          <select
            disabled={disabled}
            value={settings.audience}
            onChange={(e) => updateField("audience", e.target.value)}
            className="w-full rounded-lg bg-surface-elevated border border-surface-border px-3 py-2 text-xs text-zinc-100 focus:outline-none focus:border-violet-500"
          >
            {AUDIENCE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        {/* Emoji Preference */}
        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-zinc-400">Emoji Preference</label>
          <div className="grid grid-cols-3 gap-1.5">
            {EMOJI_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                disabled={disabled}
                onClick={() => updateField("emoji_preference", opt.value)}
                className={`py-2 px-2 rounded-lg text-xs font-medium border transition-colors ${
                  settings.emoji_preference === opt.value
                    ? "bg-violet-500/20 border-violet-500/60 text-violet-200"
                    : "bg-surface-elevated border-surface-border text-zinc-400 hover:text-zinc-200"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {/* Caption Length */}
        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-zinc-400">Caption Length</label>
          <div className="grid grid-cols-3 gap-1.5">
            {LENGTH_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                disabled={disabled}
                onClick={() => updateField("caption_length", opt.value)}
                className={`py-2 px-2 rounded-lg text-xs font-medium border transition-colors ${
                  settings.caption_length === opt.value
                    ? "bg-violet-500/20 border-violet-500/60 text-violet-200"
                    : "bg-surface-elevated border-surface-border text-zinc-400 hover:text-zinc-200"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {/* Custom CTA */}
        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-zinc-400">
            Call to Action (optional)
          </label>
          <input
            type="text"
            maxLength={200}
            disabled={disabled}
            value={settings.cta || ""}
            onChange={(e) => updateField("cta", e.target.value)}
            placeholder="e.g. What do you think?"
            className="w-full rounded-lg bg-surface-elevated border border-surface-border px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:outline-none focus:border-violet-500"
          />
        </div>
      </div>
    </div>
  );
}
