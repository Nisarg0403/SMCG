import {
  ArrowRight,
  Bookmark,
  FileText,
  Globe,
  Image as ImageIcon,
  Layers,
  LogIn,
  SlidersHorizontal,
  Sparkles,
  UserPlus,
  Video,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const FEATURES = [
  {
    icon: FileText,
    title: "Text-Based Generation",
    description: "Turn short ideas, notes, or moments into three distinct captions per platform.",
  },
  {
    icon: ImageIcon,
    title: "Image Understanding",
    description: "Upload photos to automatically capture scenery, objects, activities, and visual mood.",
  },
  {
    icon: Video,
    title: "Video Understanding",
    description: "Analyze full video clips via native video AI or chronological FFmpeg frame sampling.",
  },
  {
    icon: Layers,
    title: "Platform-Specific Writing",
    description: "Independent prompts tailored for Instagram, LinkedIn, and X (Twitter) limits.",
  },
  {
    icon: SlidersHorizontal,
    title: "10 Tones & Custom CTAs",
    description: "Dial in Casual, Funny, Aesthetic, Professional, Storytelling, and more.",
  },
  {
    icon: Globe,
    title: "Multilingual Output",
    description: "Generate natural captions in English, Hindi, Gujarati, and Hinglish.",
  },
  {
    icon: Bookmark,
    title: "Saved Captions & History",
    description: "Keep a private, searchable library of your favorite captions and past generations.",
  },
];

const HOW_IT_WORKS = [
  "Upload media or describe your content",
  "Select your social platform(s)",
  "Customize your writing style & language",
  "Generate 3 unique captions per platform",
  "Copy, save, and share",
];

export default function LandingPage({ onStartCreating, onNavigateAuth }) {
  const { user } = useAuth();

  const scrollToFeatures = () => {
    document.getElementById("features-section")?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div className="space-y-20 pb-8">
      {/* Hero Section */}
      <section className="pt-4 sm:pt-10 text-center max-w-3xl mx-auto space-y-6">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-violet-500/10 border border-violet-500/30 text-xs font-medium text-violet-300">
          <Sparkles className="w-3.5 h-3.5" />
          <span>Social Media Caption Generator</span>
        </div>

        <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-white leading-tight">
          Multimodal AI Captions for{" "}
          <span className="bg-gradient-to-r from-violet-400 to-fuchsia-400 bg-clip-text text-transparent">
            Every Post & Video
          </span>
        </h1>

        <p className="text-sm sm:text-base text-zinc-400 leading-relaxed max-w-2xl mx-auto">
          Upload an image, share a short video, or write a quick description.
          CaptionCraft AI crafts three unique, platform-ready captions and relevant
          hashtags for Instagram, LinkedIn, and X in seconds.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
          <button
            type="button"
            onClick={onStartCreating}
            className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl text-sm font-semibold bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white shadow-lg shadow-violet-500/25 transition-all"
          >
            <span>Start Creating</span>
            <ArrowRight className="w-4 h-4" />
          </button>

          <button
            type="button"
            onClick={scrollToFeatures}
            className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl text-sm font-medium bg-surface-card hover:bg-surface-elevated text-zinc-200 border border-surface-border transition-colors"
          >
            <span>Explore Features</span>
          </button>
        </div>

        {!user && (
          <div className="flex items-center justify-center gap-4 pt-2 text-xs text-zinc-400">
            <button
              type="button"
              onClick={onNavigateAuth}
              className="inline-flex items-center gap-1.5 text-zinc-300 hover:text-white transition-colors"
            >
              <LogIn className="w-3.5 h-3.5 text-violet-400" />
              Login
            </button>
            <span>•</span>
            <button
              type="button"
              onClick={onNavigateAuth}
              className="inline-flex items-center gap-1.5 text-zinc-300 hover:text-white transition-colors"
            >
              <UserPlus className="w-3.5 h-3.5 text-fuchsia-400" />
              Create Free Account
            </button>
          </div>
        )}
      </section>

      {/* Features Grid */}
      <section id="features-section" className="space-y-8">
        <div className="text-center space-y-2">
          <h2 className="text-2xl sm:text-3xl font-bold text-white">
            Built for Modern Creators
          </h2>
          <p className="text-xs sm:text-sm text-zinc-400">
            Everything you need to go from raw media to publish-ready captions.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <div
                key={feat.title}
                className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-3 hover:border-zinc-600/80 transition-colors"
              >
                <div className="w-10 h-10 rounded-xl bg-violet-500/15 border border-violet-500/25 flex items-center justify-center text-violet-300">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-sm font-semibold text-white">{feat.title}</h3>
                <p className="text-xs text-zinc-400 leading-relaxed">
                  {feat.description}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works */}
      <section className="rounded-2xl border border-surface-border bg-gradient-to-b from-surface-card to-[#16161A] p-6 sm:p-8 space-y-6">
        <div className="text-center space-y-1.5">
          <h2 className="text-xl sm:text-2xl font-bold text-white">How It Works</h2>
          <p className="text-xs text-zinc-400">Five simple steps to your next post</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
          {HOW_IT_WORKS.map((step, index) => (
            <div
              key={step}
              className="rounded-xl border border-surface-border bg-surface-elevated/50 p-4 space-y-2"
            >
              <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-violet-600 text-white text-xs font-semibold">
                {index + 1}
              </span>
              <p className="text-xs text-zinc-200 font-medium leading-relaxed">
                {step}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
