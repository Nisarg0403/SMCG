import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Loader2, LogOut, Save, Trash2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import {
  AUDIENCE_OPTIONS,
  EMOJI_OPTIONS,
  LANGUAGE_OPTIONS,
  LENGTH_OPTIONS,
  TONE_OPTIONS,
} from "../components/PersonalizationPanel";
import { deleteAccount, fetchPreferences, fetchUsage, updatePreferences } from "../services/api";

export default function AccountSettings() {
  const { user, accessToken, signOut } = useAuth();
  const [prefs, setPrefs] = useState({
    default_tone: "casual",
    default_language: "english",
    default_audience: "general",
    emoji_preference: "auto",
    caption_length: "medium",
  });
  const [usage, setUsage] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [savedMsg, setSavedMsg] = useState("");

  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (!accessToken) return;
    setLoading(true);
    Promise.all([
      fetchPreferences(accessToken),
      fetchUsage(accessToken).catch(() => null),
    ])
      .then(([data, usageData]) => {
        setPrefs({
          default_tone: data.default_tone || "casual",
          default_language: data.default_language || "english",
          default_audience: data.default_audience || "general",
          emoji_preference: data.emoji_preference || "auto",
          caption_length: data.caption_length || "medium",
        });
        if (usageData) setUsage(usageData);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [accessToken]);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setSavedMsg("");
    try {
      await updatePreferences(prefs, accessToken);
      setSavedMsg("Preferences saved! They will be used as defaults in the generator.");
    } catch (err) {
      setError(err.message || "Failed to save preferences.");
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteAccount = async () => {
    setDeleting(true);
    setError("");
    try {
      await deleteAccount(accessToken);
      await signOut();
    } catch (err) {
      setError(err.message || "Failed to delete account.");
      setDeleting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Account Settings</h1>
        <p className="text-xs sm:text-sm text-zinc-400 mt-1">
          Manage your profile, daily usage, and default personalization preferences.
        </p>
      </div>

      {/* Account Card */}
      <div className="rounded-2xl border border-surface-border bg-surface-card p-5 flex items-center justify-between gap-4">
        <div>
          <p className="text-xs text-zinc-400">Signed in email</p>
          <p className="text-sm font-medium text-white mt-0.5">{user?.email}</p>
        </div>
        <button
          type="button"
          onClick={() => signOut()}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-medium bg-surface-elevated hover:bg-zinc-700/70 text-zinc-200 border border-surface-border"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign Out
        </button>
      </div>

      {/* Daily Usage Card */}
      {usage && (
        <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-2.5">
          <div className="flex items-center justify-between text-xs">
            <span className="font-medium text-zinc-200">Daily Generation Usage</span>
            <span className="text-zinc-400 tabular-nums">
              {usage.used_today} / {usage.daily_limit} used today
            </span>
          </div>
          <div className="w-full h-2 rounded-full bg-surface-elevated overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-violet-500 to-fuchsia-500 transition-all"
              style={{
                width: `${Math.min(
                  100,
                  Math.round((usage.used_today / Math.max(1, usage.daily_limit)) * 100)
                )}%`,
              }}
            />
          </div>
          <p className="text-[11px] text-zinc-500">
            {usage.remaining_today} generations remaining today.
          </p>
        </div>
      )}

      {/* Default Preferences Form */}
      <form
        onSubmit={handleSave}
        className="rounded-2xl border border-surface-border bg-surface-card p-6 space-y-5"
      >
        <h2 className="text-base font-semibold text-white">
          Default Personalization Preferences
        </h2>

        {loading ? (
          <div className="flex items-center gap-2 text-xs text-zinc-400 py-4">
            <Loader2 className="w-4 h-4 animate-spin text-violet-400" />
            Loading preferences...
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="block text-xs text-zinc-400">Default Tone</label>
              <select
                value={prefs.default_tone}
                onChange={(e) => setPrefs({ ...prefs, default_tone: e.target.value })}
                className="w-full rounded-xl bg-surface-elevated border border-surface-border px-3 py-2.5 text-xs text-zinc-100"
              >
                {TONE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs text-zinc-400">Default Language</label>
              <select
                value={prefs.default_language}
                onChange={(e) => setPrefs({ ...prefs, default_language: e.target.value })}
                className="w-full rounded-xl bg-surface-elevated border border-surface-border px-3 py-2.5 text-xs text-zinc-100"
              >
                {LANGUAGE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs text-zinc-400">Default Audience</label>
              <select
                value={prefs.default_audience}
                onChange={(e) => setPrefs({ ...prefs, default_audience: e.target.value })}
                className="w-full rounded-xl bg-surface-elevated border border-surface-border px-3 py-2.5 text-xs text-zinc-100"
              >
                {AUDIENCE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs text-zinc-400">Emoji Preference</label>
              <select
                value={prefs.emoji_preference}
                onChange={(e) => setPrefs({ ...prefs, emoji_preference: e.target.value })}
                className="w-full rounded-xl bg-surface-elevated border border-surface-border px-3 py-2.5 text-xs text-zinc-100"
              >
                {EMOJI_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1.5 sm:col-span-2">
              <label className="block text-xs text-zinc-400">Default Caption Length</label>
              <select
                value={prefs.caption_length}
                onChange={(e) => setPrefs({ ...prefs, caption_length: e.target.value })}
                className="w-full rounded-xl bg-surface-elevated border border-surface-border px-3 py-2.5 text-xs text-zinc-100"
              >
                {LENGTH_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
            {error}
          </div>
        )}

        {savedMsg && (
          <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-200 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>{savedMsg}</span>
          </div>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving || loading}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-xs font-semibold bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white disabled:opacity-50"
          >
            {saving ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
            Save Preferences
          </button>
        </div>
      </form>

      {/* Danger Zone: Account Deletion */}
      <div className="rounded-2xl border border-rose-500/30 bg-rose-500/5 p-5 space-y-3">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
          <div className="space-y-1">
            <h3 className="text-sm font-semibold text-rose-200">Delete Account</h3>
            <p className="text-xs text-zinc-400">
              Permanently delete your account, saved generations, favorite captions,
              and preferences. This action cannot be undone.
            </p>
          </div>
        </div>

        {!confirmDelete ? (
          <button
            type="button"
            onClick={() => setConfirmDelete(true)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-medium bg-rose-500/15 hover:bg-rose-500/25 text-rose-300 border border-rose-500/30"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Delete My Account
          </button>
        ) : (
          <div className="flex flex-wrap items-center gap-2.5 pt-1">
            <button
              type="button"
              disabled={deleting}
              onClick={handleDeleteAccount}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold bg-rose-600 hover:bg-rose-500 text-white disabled:opacity-50"
            >
              {deleting && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
              Confirm Permanent Deletion
            </button>
            <button
              type="button"
              disabled={deleting}
              onClick={() => setConfirmDelete(false)}
              className="px-3.5 py-2 rounded-xl text-xs bg-surface-card border border-surface-border text-zinc-300"
            >
              Cancel
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
