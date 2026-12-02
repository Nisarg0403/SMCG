import { useEffect, useState } from "react";
import {
  Check,
  Copy,
  Eye,
  Heart,
  Loader2,
  RefreshCw,
  Search,
  Trash2,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { deleteHistoryItem, fetchHistory, saveFavorite } from "../services/api";

export default function History({ onReuseText }) {
  const { accessToken } = useAuth();
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 9;

  const [platformFilter, setPlatformFilter] = useState("");
  const [modeFilter, setModeFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedItem, setSelectedItem] = useState(null);
  const [copiedId, setCopiedId] = useState("");
  const [favMessage, setFavMessage] = useState("");

  const loadHistory = async (targetPage = page) => {
    if (!accessToken) return;
    setLoading(true);
    setError("");
    try {
      const data = await fetchHistory(
        {
          platform: platformFilter || undefined,
          inputMode: modeFilter || undefined,
          search: search || undefined,
          page: targetPage,
          pageSize,
        },
        accessToken
      );
      setItems(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.message || "Failed to load history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      loadHistory(page);
    }, 300);
    return () => clearTimeout(timer);
  }, [accessToken, platformFilter, modeFilter, search, page]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    loadHistory(1);
  };

  const handleDelete = async (id) => {
    try {
      await deleteHistoryItem(id, accessToken);
      if (selectedItem?.id === id) setSelectedItem(null);
      loadHistory(page);
    } catch (err) {
      setError(err.message || "Failed to delete generation.");
    }
  };

  const handleCopy = async (key, text) => {
    await navigator.clipboard.writeText(text);
    setCopiedId(key);
    setTimeout(() => setCopiedId(""), 1500);
  };

  const handleSaveFav = async (generationId, platform, captionObj) => {
    try {
      await saveFavorite(
        {
          generationId,
          platform,
          captionText: captionObj.caption,
          hashtags: captionObj.hashtags || [],
        },
        accessToken
      );
      setFavMessage("Saved caption to favorites!");
      setTimeout(() => setFavMessage(""), 2000);
    } catch (err) {
      setError(err.message);
    }
  };

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Generation History</h1>
        <p className="text-xs sm:text-sm text-zinc-400 mt-1">
          Browse, search, and reuse your previously saved caption generations.
        </p>
      </div>

      {/* Filters */}
      <form
        onSubmit={handleSearchSubmit}
        className="rounded-2xl border border-surface-border bg-surface-card p-4 flex flex-col md:flex-row gap-3"
      >
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by description..."
            className="w-full rounded-xl bg-surface-elevated border border-surface-border pl-9 pr-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:outline-none focus:border-violet-500"
          />
        </div>

        <select
          value={platformFilter}
          onChange={(e) => {
            setPlatformFilter(e.target.value);
            setPage(1);
          }}
          className="rounded-xl bg-surface-elevated border border-surface-border px-3 py-2 text-xs text-zinc-100"
        >
          <option value="">All Platforms</option>
          <option value="instagram">Instagram</option>
          <option value="linkedin">LinkedIn</option>
          <option value="x">X (Twitter)</option>
        </select>

        <select
          value={modeFilter}
          onChange={(e) => {
            setModeFilter(e.target.value);
            setPage(1);
          }}
          className="rounded-xl bg-surface-elevated border border-surface-border px-3 py-2 text-xs text-zinc-100"
        >
          <option value="">All Input Types</option>
          <option value="text">Text</option>
          <option value="image">Image</option>
          <option value="video">Video</option>
        </select>

        <button
          type="submit"
          className="px-4 py-2 rounded-xl text-xs font-medium bg-violet-600 hover:bg-violet-500 text-white"
        >
          Search
        </button>
      </form>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-12 text-zinc-400 gap-2 text-sm">
          <Loader2 className="w-4 h-4 animate-spin text-violet-400" />
          <span>Loading history...</span>
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-surface-border bg-surface-card p-10 text-center text-sm text-zinc-400">
          No generation records match your filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((item) => {
            const tone = item.generation_settings?.tone || "casual";
            const language = item.generation_settings?.language || "english";
            return (
              <div
                key={item.id}
                className="rounded-2xl border border-surface-border bg-surface-card p-4 flex flex-col justify-between gap-4"
              >
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between text-[11px] text-zinc-400">
                    <span className="px-2 py-0.5 rounded-full bg-violet-500/15 text-violet-300 border border-violet-500/20 uppercase">
                      {item.input_mode.replace("_", " + ")}
                    </span>
                    <span>{new Date(item.created_at).toLocaleDateString()}</span>
                  </div>

                  <p className="text-xs text-zinc-200 line-clamp-3 leading-relaxed">
                    {item.description || item.media_summary || "Media-based generation"}
                  </p>

                  <div className="flex flex-wrap gap-1.5 text-[11px]">
                    {item.platforms.map((p) => (
                      <span
                        key={p}
                        className="px-2 py-0.5 rounded-md bg-surface-elevated border border-surface-border text-zinc-300 capitalize"
                      >
                        {p}
                      </span>
                    ))}
                    <span className="px-2 py-0.5 rounded-md bg-surface-elevated text-zinc-400 capitalize">
                      {tone} • {language}
                    </span>
                  </div>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-surface-border/70">
                  <button
                    type="button"
                    onClick={() => setSelectedItem(item)}
                    className="inline-flex items-center gap-1.5 text-xs font-medium text-violet-300 hover:text-violet-200"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    Open
                  </button>

                  <button
                    type="button"
                    onClick={() => handleDelete(item.id)}
                    className="inline-flex items-center gap-1 text-xs text-zinc-400 hover:text-rose-300"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    Delete
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Pagination */}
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

      {/* Detail Modal */}
      {selectedItem && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-surface-card border border-surface-border rounded-2xl max-w-3xl w-full max-h-[85vh] overflow-y-auto p-6 space-y-5">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h3 className="text-lg font-semibold text-white">
                  Generation Details
                </h3>
                <p className="text-xs text-zinc-400 mt-0.5">
                  {new Date(selectedItem.created_at).toLocaleString()} •{" "}
                  {selectedItem.input_mode.replace("_", " + ")}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedItem(null)}
                className="p-1.5 rounded-lg bg-surface-elevated text-zinc-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {selectedItem.media_type !== "none" && (
              <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
                Original {selectedItem.media_type} is not stored for privacy. To regenerate with media, please re-upload the file.
              </div>
            )}

            {selectedItem.description && (
              <div className="flex items-center justify-between gap-3 rounded-xl bg-surface-elevated p-3.5 border border-surface-border">
                <p className="text-xs text-zinc-200">{selectedItem.description}</p>
                {onReuseText && (
                  <button
                    type="button"
                    onClick={() => {
                      onReuseText(selectedItem.description);
                      setSelectedItem(null);
                    }}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-violet-600 text-white shrink-0"
                  >
                    <RefreshCw className="w-3 h-3" />
                    Reuse Text
                  </button>
                )}
              </div>
            )}

            {favMessage && (
              <div className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-3 py-2">
                {favMessage}
              </div>
            )}

            <div className="space-y-4">
              {Object.entries(selectedItem.generated_results || {}).map(
                ([plat, res]) => (
                  <div key={plat} className="space-y-2.5">
                    <h4 className="text-sm font-semibold text-violet-300 capitalize">
                      {plat}
                    </h4>
                    <div className="space-y-2">
                      {(res.captions || []).map((c, idx) => {
                        const key = `${plat}-${idx}`;
                        const full = `${c.caption}\n\n${(c.hashtags || []).join(" ")}`;
                        return (
                          <div
                            key={key}
                            className="rounded-xl border border-surface-border bg-surface-elevated/50 p-3.5 space-y-2"
                          >
                            <p className="text-xs text-zinc-100 whitespace-pre-line">
                              {c.caption}
                            </p>
                            <p className="text-[11px] text-fuchsia-300">
                              {(c.hashtags || []).join(" ")}
                            </p>
                            <div className="flex items-center gap-2 pt-1">
                              <button
                                type="button"
                                onClick={() => handleCopy(key, full)}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] bg-surface-card border border-surface-border text-zinc-200"
                              >
                                {copiedId === key ? (
                                  <Check className="w-3 h-3 text-emerald-400" />
                                ) : (
                                  <Copy className="w-3 h-3" />
                                )}
                                Copy
                              </button>
                              <button
                                type="button"
                                onClick={() => handleSaveFav(selectedItem.id, plat, c)}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] bg-rose-500/10 border border-rose-500/20 text-rose-300"
                              >
                                <Heart className="w-3 h-3" />
                                Save Caption
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
