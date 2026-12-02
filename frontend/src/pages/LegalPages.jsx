import { ArrowLeft } from "lucide-react";

export default function LegalPages({ page, onBack }) {
  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <button
        type="button"
        onClick={onBack}
        className="inline-flex items-center gap-1.5 text-xs text-zinc-400 hover:text-white transition-colors"
      >
        <ArrowLeft className="w-3.5 h-3.5" />
        Back
      </button>

      {page === "privacy" && (
        <article className="rounded-2xl border border-surface-border bg-surface-card p-6 sm:p-8 space-y-4 text-sm text-zinc-300 leading-relaxed">
          <h1 className="text-2xl font-bold text-white">Privacy Policy & AI Disclosure</h1>
          <p className="text-xs text-zinc-400">Last updated: December 2026</p>
          <p>
            <strong>AI Processing Disclosure:</strong> Text descriptions, images, and
            representative video frames submitted for caption generation are sent to an
            external AI provider (OpenRouter and configured model providers) solely to
            analyze visual/textual context and generate captions. Third-party AI provider
            data-handling practices apply to submitted content.
          </p>
          <p>
            <strong>Media Retention:</strong> Uploaded images and videos are processed
            temporarily in memory or isolated temporary directories and are automatically
            cleaned up immediately after processing. Raw uploaded media is not permanently
            retained by this application.
          </p>
          <p>
            <strong>Account & Saved Data:</strong> When you create an account, your email,
            saved generations, favorite captions, and personalization preferences are stored
            securely in Supabase PostgreSQL with Row Level Security (RLS). You may delete
            individual records or permanently delete your account and all associated data
            at any time from <strong>Account Settings</strong>.
          </p>
        </article>
      )}

      {page === "terms" && (
        <article className="rounded-2xl border border-surface-border bg-surface-card p-6 sm:p-8 space-y-4 text-sm text-zinc-300 leading-relaxed">
          <h1 className="text-2xl font-bold text-white">Terms of Service</h1>
          <p className="text-xs text-zinc-400">Last updated: December 2026</p>
          <p>
            By using Social Media Caption Generator (CaptionCraft AI), you agree to submit
            only content that you have the right to use and that complies with applicable
            laws and platform policies.
          </p>
          <p>
            Generated captions are provided as creative suggestions. You are responsible
            for reviewing and editing all generated content before publishing to Instagram,
            LinkedIn, X, or any other platform.
          </p>
          <p>
            To protect service availability and free-tier AI quotas, automated scraping,
            abusive high-volume requests, or attempts to bypass rate limits are prohibited.
          </p>
        </article>
      )}

      {page === "contact" && (
        <article className="rounded-2xl border border-surface-border bg-surface-card p-6 sm:p-8 space-y-4 text-sm text-zinc-300 leading-relaxed">
          <h1 className="text-2xl font-bold text-white">Contact & Support</h1>
          <p>
            For bug reports, feature requests, or privacy/account inquiries, please open
            an issue in the project repository or contact the application administrator
            through the deployment support channel.
          </p>
        </article>
      )}
    </div>
  );
}
