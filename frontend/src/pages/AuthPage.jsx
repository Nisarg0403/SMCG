import { useState } from "react";
import { AlertCircle, CheckCircle2, KeyRound, Loader2, LogIn, UserPlus } from "lucide-react";
import { useAuth } from "../context/AuthContext";

export default function AuthPage({ onSuccess }) {
  const { signIn, signUp, resetPassword, isConfigured } = useAuth();
  const [tab, setTab] = useState("login"); // login | register | forgot
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccessMsg("");

    if (!email.trim()) {
      setError("Please enter your email address.");
      return;
    }
    if (tab !== "forgot" && password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }

    setLoading(true);
    try {
      if (tab === "login") {
        await signIn(email.trim(), password);
        onSuccess?.();
      } else if (tab === "register") {
        const data = await signUp(email.trim(), password);
        if (data?.session) {
          onSuccess?.();
        } else {
          setSuccessMsg(
            "Registration successful! Please check your email to verify your account before signing in."
          );
        }
      } else {
        await resetPassword(email.trim());
        setSuccessMsg("Password reset link sent! Please check your inbox.");
      }
    } catch (err) {
      setError(err?.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto py-8 px-4">
      <div className="rounded-2xl border border-surface-border bg-surface-card p-6 sm:p-8 shadow-2xl space-y-6">
        <div className="text-center space-y-1.5">
          <h1 className="text-2xl font-bold text-white">
            {tab === "login"
              ? "Welcome Back"
              : tab === "register"
              ? "Create Account"
              : "Reset Password"}
          </h1>
          <p className="text-xs text-zinc-400">
            Sign in to save generations, manage history, and sync preferences.
          </p>
        </div>

        {!isConfigured && (
          <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3.5 text-xs text-amber-200">
            Supabase Auth is not configured in <code className="text-amber-100">frontend/.env</code>.
            Add <code className="text-amber-100">VITE_SUPABASE_URL</code> and{" "}
            <code className="text-amber-100">VITE_SUPABASE_PUBLISHABLE_KEY</code> to enable login.
          </div>
        )}

        {/* Mode Tabs */}
        <div className="grid grid-cols-3 gap-1.5 p-1 rounded-xl bg-surface-elevated border border-surface-border">
          {[
            { id: "login", label: "Login" },
            { id: "register", label: "Register" },
            { id: "forgot", label: "Reset" },
          ].map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                setTab(item.id);
                setError("");
                setSuccessMsg("");
              }}
              className={`py-2 rounded-lg text-xs font-medium transition-colors ${
                tab === item.id
                  ? "bg-violet-600 text-white"
                  : "text-zinc-400 hover:text-zinc-200"
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-zinc-300">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full rounded-xl bg-surface-elevated border border-surface-border px-3.5 py-2.5 text-sm text-zinc-100 placeholder:text-zinc-500 focus:outline-none focus:border-violet-500"
            />
          </div>

          {tab !== "forgot" && (
            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-zinc-300">Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 6 characters"
                className="w-full rounded-xl bg-surface-elevated border border-surface-border px-3.5 py-2.5 text-sm text-zinc-100 placeholder:text-zinc-500 focus:outline-none focus:border-violet-500"
              />
            </div>
          )}

          {error && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200 flex items-start gap-2">
              <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {successMsg && (
            <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-200 flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
              <span>{successMsg}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={loading || !isConfigured}
            className="w-full inline-flex items-center justify-center gap-2 py-3 rounded-xl text-sm font-semibold bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white disabled:opacity-50"
          >
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : tab === "login" ? (
              <LogIn className="w-4 h-4" />
            ) : tab === "register" ? (
              <UserPlus className="w-4 h-4" />
            ) : (
              <KeyRound className="w-4 h-4" />
            )}
            <span>
              {tab === "login"
                ? "Sign In"
                : tab === "register"
                ? "Create Account"
                : "Send Reset Link"}
            </span>
          </button>
        </form>
      </div>
    </div>
  );
}
