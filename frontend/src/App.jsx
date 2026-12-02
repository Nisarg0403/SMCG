import { Suspense, lazy, useEffect, useState } from "react";
import { Analytics } from "@vercel/analytics/react";
import { Loader2 } from "lucide-react";
import ErrorBoundary from "./components/ErrorBoundary";
import { Footer } from "./components/Footer";
import Header from "./components/Header";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Home from "./pages/Home";
import LandingPage from "./pages/LandingPage";
import { trackPageView } from "./services/analytics";
import { checkAdminStatus } from "./services/api";

const Dashboard = lazy(() => import("./pages/Dashboard"));
const History = lazy(() => import("./pages/History"));
const SavedCaptions = lazy(() => import("./pages/SavedCaptions"));
const AccountSettings = lazy(() => import("./pages/AccountSettings"));
const AuthPage = lazy(() => import("./pages/AuthPage"));
const LegalPages = lazy(() => import("./pages/LegalPages"));
const AdminDashboard = lazy(() => import("./pages/AdminDashboard"));

const PROTECTED_PAGES = new Set(["dashboard", "history", "saved", "settings", "admin"]);

function AppShell() {
  const { user, accessToken, loading } = useAuth();
  const [currentPage, setCurrentPage] = useState("landing");
  const [reuseText, setReuseText] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);

  useEffect(() => {
    trackPageView(currentPage);
  }, [currentPage]);

  useEffect(() => {
    if (!accessToken) {
      setIsAdmin(false);
      return;
    }
    checkAdminStatus(accessToken).then(setIsAdmin);
  }, [accessToken]);

  const navigate = (page) => {
    setCurrentPage(page);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const renderContent = () => {
    if (loading) {
      return (
        <div className="flex items-center justify-center py-20 text-zinc-400 gap-2 text-sm">
          <Loader2 className="w-5 h-5 animate-spin text-violet-400" />
          <span>Loading session...</span>
        </div>
      );
    }

    if (PROTECTED_PAGES.has(currentPage) && !user) {
      if (currentPage === "dashboard") {
        return (
          <LandingPage
            onStartCreating={() => navigate("generate")}
            onNavigateAuth={() => navigate("auth")}
          />
        );
      }
      return <AuthPage onSuccess={() => navigate(currentPage)} />;
    }

    switch (currentPage) {
      case "landing":
        return (
          <LandingPage
            onStartCreating={() => navigate("generate")}
            onNavigateAuth={() => navigate("auth")}
          />
        );
      case "dashboard":
        return <Dashboard onNavigate={navigate} />;
      case "history":
        return (
          <History
            onReuseText={(text) => {
              setReuseText(text);
              navigate("generate");
            }}
          />
        );
      case "saved":
        return <SavedCaptions />;
      case "settings":
        return <AccountSettings />;
      case "admin":
        return isAdmin ? (
          <AdminDashboard />
        ) : (
          <div className="max-w-md mx-auto py-16 text-center space-y-2">
            <h1 className="text-xl font-bold text-white">Access Denied</h1>
            <p className="text-xs text-zinc-400">
              Administrator privileges are required to view this page.
            </p>
          </div>
        );
      case "auth":
        return <AuthPage onSuccess={() => navigate("dashboard")} />;
      case "privacy":
      case "terms":
      case "contact":
        return <LegalPages page={currentPage} onBack={() => navigate("landing")} />;
      case "generate":
      default:
        return (
          <Home
            initialDescription={reuseText}
            onRequireAuth={() => navigate("auth")}
          />
        );
    }
  };

  return (
    <div className="min-h-screen bg-[#121212] text-zinc-100 flex flex-col">
      <Header currentPage={currentPage} onNavigate={navigate} isAdmin={isAdmin} />
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-10">
        <Suspense
          fallback={
            <div className="flex items-center justify-center py-20 text-zinc-400 gap-2 text-sm">
              <Loader2 className="w-5 h-5 animate-spin text-violet-400" />
              <span>Loading view...</span>
            </div>
          }
        >
          {renderContent()}
        </Suspense>
      </main>
      <Footer onNavigate={navigate} />
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <AppShell />
        <Analytics />
      </AuthProvider>
    </ErrorBoundary>
  );
}
