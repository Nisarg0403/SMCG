import { FileText, Film, Image as ImageIcon, Layers, Video } from "lucide-react";

const INPUT_MODES = [
  {
    id: "text",
    label: "Text Description",
    description: "Describe your moment",
    icon: FileText,
  },
  {
    id: "image",
    label: "Image",
    description: "Analyze a photo",
    icon: ImageIcon,
  },
  {
    id: "image_description",
    label: "Image + Description",
    description: "Photo + context",
    icon: Layers,
  },
  {
    id: "video",
    label: "Video",
    description: "Analyze a video clip",
    icon: Video,
  },
  {
    id: "video_description",
    label: "Video + Description",
    description: "Video + context",
    icon: Film,
  },
];

export default function InputModeSelector({ mode, onChange, disabled }) {
  return (
    <div className="space-y-2.5">
      <label className="block text-sm font-medium text-zinc-300">
        1. Choose Input Mode
      </label>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
        {INPUT_MODES.map((item) => {
          const Icon = item.icon;
          const isSelected = mode === item.id;
          return (
            <button
              key={item.id}
              type="button"
              disabled={disabled}
              onClick={() => onChange(item.id)}
              className={`group text-left p-3.5 rounded-xl border transition-all duration-200 ${
                isSelected
                  ? "bg-gradient-to-br from-violet-500/15 to-fuchsia-500/10 border-violet-500/70 shadow-md shadow-violet-500/10"
                  : "bg-surface-card border-surface-border hover:border-zinc-600 hover:bg-surface-elevated/70"
              } ${disabled ? "opacity-60 cursor-not-allowed" : "cursor-pointer"}`}
            >
              <div className="flex items-center gap-2.5">
                <div
                  className={`p-2 rounded-lg shrink-0 transition-colors ${
                    isSelected
                      ? "bg-violet-500/20 text-violet-300"
                      : "bg-surface-elevated text-zinc-400 group-hover:text-zinc-200"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                </div>
                <div className="min-w-0">
                  <div
                    className={`text-xs font-medium truncate ${
                      isSelected ? "text-white" : "text-zinc-200"
                    }`}
                  >
                    {item.label}
                  </div>
                  <div className="text-[11px] text-zinc-400 truncate mt-0.5">
                    {item.description}
                  </div>
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
