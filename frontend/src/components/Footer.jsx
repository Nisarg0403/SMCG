export function Footer({ onNavigate }) {
  return (
    <footer className="border-t border-surface-border/80 bg-[#121212] mt-16">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-zinc-400">
        <div className="text-center sm:text-left">
          <span className="font-semibold text-zinc-200">CaptionCraft AI</span> — Social
          Media Caption Generator
        </div>

        <div className="flex flex-wrap items-center justify-center gap-5">
          <button
            type="button"
            onClick={() => onNavigate("privacy")}
            className="hover:text-zinc-200 transition-colors"
          >
            Privacy Policy
          </button>
          <button
            type="button"
            onClick={() => onNavigate("terms")}
            className="hover:text-zinc-200 transition-colors"
          >
            Terms of Service
          </button>
          <button
            type="button"
            onClick={() => onNavigate("contact")}
            className="hover:text-zinc-200 transition-colors"
          >
            Contact
          </button>
        </div>
      </div>
    </footer>
  );
}
