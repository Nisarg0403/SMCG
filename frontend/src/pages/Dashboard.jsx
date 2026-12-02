import { useEffect, useState } from "react";
import { ArrowRight, Bookmark, History, Loader2, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { fetchFavorites, fetchHistory } from "../services/api";

export default function Dashboard({ onNavigate }) {
  const { user, accessToken } = useAuth();
  const [loading, setLoading] = useState(true);
  const [historyData, setHistoryData] = useState({ items: [], total: 0 });
  const [favoritesData, setFavoritesData] = useState({ items: [], total: 0 });
  const [error, setError] = useState("");

  useEffect(() => {
    if (!accessToken) return;
    let cancelled = false;
    setLoading(true);
    Promise.all([
      fetchHistory({ page: 1, pageSize: 4 }, accessToken),
      fetchFavorites({ page: 1, pageSize: 4 }, accessToken),
    ])
      .then(([hist, favs]) => {
        if (!cancelled) {
          setHistoryData(hist);
          setFavoritesData(favs);
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || "Failed to load dashboard.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [accessToken]);

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white">
            Creator Dashboard
          </h1>
          <p className="text-xs sm:text-sm text-zinc-400 mt-1">
            Signed in as <span className="text-zinc-200">{user?.email}</span>
          </p>
        </div>
        <button
          type="button"
          onClick={() => onNavigate("generate")}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-semibold bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white shadow-lg shadow-violet-500/20"
        >
          <Sparkles className="w-4 h-4" />
          <span>New Caption Generation</span>
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-xs text-rose-200">
          {error}
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-1">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>Total Saved Generations</span>
            <History className="w-4 h-4 text-violet-400" />
          </div>
          <p className="text-3xl font-bold text-white tabular-nums">
            {loading ? "—" : historyData.total}
          </p>
        </div>

        <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-1">
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span>Saved Favorite Captions</span>
            <Bookmark className="w-4 h-4 text-fuchsia-400" />
          </div>
          <p className="text-3xl font-bold text-white tabular-nums">
            {loading ? "—" : favoritesData.total}
          </p>
        </div>

        <button
          type="button"
          onClick={() => onNavigate("settings")}
          className="text-left rounded-2xl border border-surface-border bg-gradient-to-br from-violet-500/10 to-fuchsia-500/10 hover:border-violet-500/50 p-5 flex flex-col justify-between transition-colors"
        >
          <span className="text-xs text-violet-300 font-medium">Personalization</span>
          <div className="flex items-center justify-between pt-2">
            <span className="text-sm font-semibold text-white">Default Tone & Language</span>
            <ArrowRight className="w-4 h-4 text-violet-300" />
          </div>
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-12 text-zinc-400 gap-2 text-sm">
          <Loader2 className="w-4 h-4 animate-spin text-violet-400" />
          <span>Loading your workspace...</span>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Recent Generations */}
          <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white">Recent Saved Generations</h2>
              <button
                type="button"
                onClick={() => onNavigate("history")}
                className="text-xs text-violet-400 hover:text-violet-300"
              >
                View all
              </button>
            </div>
            {historyData.items.length === 0 ? (
              <p className="text-xs text-zinc-500 py-6 text-center">
                No saved generations yet. Generate captions and click &quot;Save Generation&quot;.
              </p>
            ) : (
              <div className="space-y-2.5">
                {historyData.items.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border border-surface-border bg-surface-elevated/50 p-3.5 space-y-1.5"
                  >
                    <div className="flex items-center justify-between text-[11px] text-zinc-400">
                      <span className="uppercase tracking-wide text-violet-300">
                        {item.input_mode.replace("_", " + ")}
                      </span>
                      <span>{new Date(item.created_at).toLocaleDateString()}</span>
                    </div>
                    <p className="text-xs text-zinc-200 line-clamp-2">
                      {item.description || item.media_summary || "Media-based generation"}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Recently Saved Captions */}
          <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white">Recently Saved Captions</h2>
              <button
                type="button"
                onClick={() => onNavigate("saved")}
                className="text-xs text-violet-400 hover:text-violet-300"
              >
                View all
              </button>
            </div>
            {favoritesData.items.length === 0 ? (
              <p className="text-xs text-zinc-500 py-6 text-center">
                No favorite captions yet. Click the heart icon on any generated caption.
              </p>
            ) : (
              <div className="space-y-2.5">
                {favoritesData.items.map((fav) => (
                  <div
                    key={fav.id}
                    className="rounded-xl border border-surface-border bg-surface-elevated/50 p-3.5 space-y-1.5"
                  >
                    <div className="flex items-center justify-between text-[11px] text-zinc-400">
                      <span className="capitalize text-fuchsia-300 font-medium">
                        {fav.platform}
                      </span>
                      <span>{new Date(fav.created_at).toLocaleDateString()}</span>
                    </div>
                    <p className="text-xs text-zinc-200 line-clamp-2">{fav.caption_text}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
