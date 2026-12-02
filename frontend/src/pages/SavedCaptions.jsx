import { useEffect, useState } from "react";
import { Check, Copy, HeartOff, Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { deleteFavorite, fetchFavorites } from "../services/api";

export default function SavedCaptions() {
  const { accessToken } = useAuth();
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 12;

  const [platformFilter, setPlatformFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [copiedId, setCopiedId] = useState("");

  const loadFavorites = async (targetPage = page) => {
    if (!accessToken) return;
    setLoading(true);
    setError("");
    try {
      const data = await fetchFavorites(
        {
          platform: platformFilter || undefined,
          page: targetPage,
          pageSize,
        },
        accessToken
      );
      setItems(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.message || "Failed to load saved captions.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFavorites(page);
  }, [accessToken, platformFilter, page]);

  const handleRemove = async (id) => {
    try {
      await deleteFavorite(id, accessToken);
      loadFavorites(page);
    } catch (err) {
      setError(err.message || "Failed to remove caption.");
    }
  };

  const handleCopy = async (id, item) => {
    const full = item.hashtags?.length
      ? `${item.caption_text}\n\n${item.hashtags.join(" ")}`
      : item.caption_text;
    await navigator.clipboard.writeText(full);
    setCopiedId(id);
    setTimeout(() => setCopiedId(""), 1500);
  };

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Saved Captions</h1>
          <p className="text-xs sm:text-sm text-zinc-400 mt-1">
            Your favorite individual captions ready to copy and publish.
          </p>
        </div>

        <select
          value={platformFilter}
          onChange={(e) => {
            setPlatformFilter(e.target.value);
            setPage(1);
          }}
          className="rounded-xl bg-surface-card border border-surface-border px-3.5 py-2 text-xs text-zinc-100"
        >
          <option value="">All Platforms</option>
          <option value="instagram">Instagram</option>
          <option value="linkedin">LinkedIn</option>
          <option value="x">X (Twitter)</option>
        </select>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-12 text-zinc-400 gap-2 text-sm">
          <Loader2 className="w-4 h-4 animate-spin text-violet-400" />
          <span>Loading saved captions...</span>
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-surface-border bg-surface-card p-10 text-center text-sm text-zinc-400">
          No saved captions yet.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((item) => (
            <div
              key={item.id}
              className="rounded-2xl border border-surface-border bg-surface-card p-5 flex flex-col justify-between gap-4"
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="px-2.5 py-0.5 rounded-full bg-fuchsia-500/10 text-fuchsia-300 border border-fuchsia-500/20 capitalize font-medium">
                    {item.platform}
                  </span>
                  <span className="text-[11px] text-zinc-500">
                    {new Date(item.created_at).toLocaleDateString()}
                  </span>
                </div>

                <p className="text-sm text-zinc-100 whitespace-pre-line leading-relaxed">
                  {item.caption_text}
                </p>

                {item.hashtags?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {item.hashtags.map((tag, idx) => (
                      <span
                        key={`${tag}-${idx}`}
                        className="text-[11px] text-violet-300 bg-violet-500/10 px-2 py-0.5 rounded-full"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex items-center justify-between pt-3 border-t border-surface-border/70">
                <button
                  type="button"
                  onClick={() => handleCopy(item.id, item)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-surface-elevated hover:bg-zinc-700/70 text-zinc-200 border border-surface-border"
                >
                  {copiedId === item.id ? (
                    <>
                      <Check className="w-3.5 h-3.5 text-emerald-400" />
                      <span className="text-emerald-400">Copied</span>
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5" />
                      <span>Copy All</span>
                    </>
                  )}
                </button>

                <button
                  type="button"
                  onClick={() => handleRemove(item.id)}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs text-rose-300 hover:bg-rose-500/10"
                >
                  <HeartOff className="w-3.5 h-3.5" />
                  Remove
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-3 pt-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="px-3 py-1.5 rounded-lg text-xs bg-surface-card border border-surface-border text-zinc-300 disabled:opacity-40"
          >
            Previous
          </button>
          <span className="text-xs text-zinc-400">
            Page {page} of {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="px-3 py-1.5 rounded-lg text-xs bg-surface-card border border-surface-border text-zinc-300 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
