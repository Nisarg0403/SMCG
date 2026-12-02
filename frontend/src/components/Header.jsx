import { useState } from "react";
import {
  Bookmark,
  History,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  Sparkles,
  User,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { id: "dashboard", label: "Home", icon: LayoutDashboard },
  { id: "generate", label: "Generate Captions", icon: Sparkles },
  { id: "history", label: "History", icon: History },
  { id: "saved", label: "Saved Captions", icon: Bookmark },
  { id: "settings", label: "Account Settings", icon: Settings },
];

export default function Header({ currentPage, onNavigate, isAdmin = false }) {
  const { user, signOut } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleNav = (pageId) => {
    onNavigate(pageId);
    setMobileMenuOpen(false);
  };

  return (
    <header className="border-b border-surface-border/80 bg-[#121212]/95 backdrop-blur-md sticky top-0 z-40">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3.5 flex items-center justify-between gap-4">
        <button
          type="button"
          onClick={() => handleNav("generate")}
          className="flex items-center gap-3 text-left shrink-0"
        >
          <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center shadow-lg shadow-violet-500/20">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <span className="text-base font-semibold tracking-tight text-white block leading-tight">
              CaptionCraft AI
            </span>
            <span className="text-[11px] text-zinc-400 hidden sm:block">
              Multimodal Caption Studio
            </span>
          </div>
        </button>

        {/* Desktop Nav */}
        <nav className="hidden lg:flex items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = currentPage === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNav(item.id)}
                className={`inline-flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-medium transition-colors ${
                  active
                    ? "bg-violet-500/15 text-violet-200 border border-violet-500/30"
                    : "text-zinc-400 hover:text-zinc-100 hover:bg-surface-card"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{item.label}</span>
              </button>
            );
          })}
          {isAdmin && (
            <button
              type="button"
              onClick={() => handleNav("admin")}
              className={`inline-flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-medium transition-colors ${
                currentPage === "admin"
                  ? "bg-amber-500/15 text-amber-200 border border-amber-500/30"
                  : "text-amber-300/80 hover:text-amber-200 hover:bg-surface-card"
              }`}
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>Admin</span>
            </button>
          )}
        </nav>

        {/* User / Auth Controls */}
        <div className="hidden lg:flex items-center gap-2.5 shrink-0">
          {user ? (
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => handleNav("settings")}
                className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-surface-card border border-surface-border text-xs text-zinc-200 hover:border-zinc-600 transition-colors"
              >
                <User className="w-3.5 h-3.5 text-violet-400" />
                <span className="max-w-[140px] truncate">{user.email}</span>
              </button>
              <button
                type="button"
                onClick={() => signOut()}
                title="Sign out"
                className="p-2 rounded-xl bg-surface-card border border-surface-border text-zinc-400 hover:text-rose-300 hover:border-rose-500/40 transition-colors"
              >
                <LogOut className="w-3.5 h-3.5" />
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={() => handleNav("auth")}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-medium bg-violet-600 hover:bg-violet-500 text-white transition-colors"
            >
              <LogIn className="w-3.5 h-3.5" />
              <span>Sign In</span>
            </button>
          )}
        </div>

        {/* Mobile Hamburger */}
        <button
          type="button"
          onClick={() => setMobileMenuOpen((v) => !v)}
          className="lg:hidden p-2 rounded-xl bg-surface-card border border-surface-border text-zinc-300"
          aria-label="Toggle navigation"
        >
          {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Mobile Nav Drawer */}
      {mobileMenuOpen && (
        <div className="lg:hidden border-t border-surface-border bg-[#151519] px-4 py-3 space-y-1.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = currentPage === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleNav(item.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm font-medium ${
                  active
                    ? "bg-violet-500/15 text-violet-200 border border-violet-500/30"
                    : "text-zinc-300 hover:bg-surface-card"
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{item.label}</span>
              </button>
            );
          })}
          {isAdmin && (
            <button
              type="button"
              onClick={() => handleNav("admin")}
              className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-sm font-medium text-amber-300 hover:bg-surface-card"
            >
              <ShieldCheck className="w-4 h-4" />
              <span>Admin Dashboard</span>
            </button>
          )}
          <div className="pt-2 border-t border-surface-border">
            {user ? (
              <div className="flex items-center justify-between gap-2 px-2 py-1">
                <span className="text-xs text-zinc-400 truncate">{user.email}</span>
                <button
                  type="button"
                  onClick={() => {
                    signOut();
                    setMobileMenuOpen(false);
                  }}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs text-rose-300 bg-rose-500/10 border border-rose-500/20"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  Sign Out
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => handleNav("auth")}
                className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium bg-violet-600 text-white"
              >
                <LogIn className="w-4 h-4" />
                Sign In / Register
              </button>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
