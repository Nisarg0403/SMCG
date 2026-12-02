import { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Cpu,
  DollarSign,
  Globe,
  HeartPulse,
  LayoutDashboard,
  Loader2,
  Search,
  Settings,
  ShieldCheck,
  Users,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import {
  fetchAdminActivityLogs,
  fetchAdminAIUsage,
  fetchAdminAnalytics,
  fetchAdminModelPerformance,
  fetchAdminOverview,
  fetchAdminSystemHealth,
  fetchAdminUsers,
} from "../services/api";

const SECTIONS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "analytics", label: "Website Analytics", icon: Globe },
  { id: "users", label: "User Management", icon: Users },
  { id: "ai_usage", label: "AI Usage & Costs", icon: DollarSign },
  { id: "models", label: "Model Performance", icon: Cpu },
  { id: "health", label: "System Health", icon: HeartPulse },
  { id: "logs", label: "Activity Logs", icon: Activity },
  { id: "settings", label: "Admin Settings", icon: Settings },
];

const RANGES = [
  { id: "today", label: "Today" },
  { id: "7d", label: "Last 7 days" },
  { id: "30d", label: "Last 30 days" },
  { id: "90d", label: "Last 90 days" },
  { id: "custom", label: "Custom" },
];

function StatCard({ label, value, subtext }) {
  return (
    <div className="rounded-2xl border border-surface-border bg-surface-card p-4 space-y-1">
      <p className="text-xs text-zinc-400">{label}</p>
      <p className="text-2xl font-bold text-white tabular-nums">{value ?? "—"}</p>
      {subtext && <p className="text-[11px] text-zinc-500">{subtext}</p>}
    </div>
  );
}

export default function AdminDashboard() {
  const { accessToken } = useAuth();
  const [section, setSection] = useState("overview");
  const [range, setRange] = useState("7d");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [overview, setOverview] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [usersData, setUsersData] = useState({ items: [], total: 0, page: 1, page_size: 20 });
  const [userSearch, setUserSearch] = useState("");
  const [aiUsage, setAiUsage] = useState(null);
  const [modelPerf, setModelPerf] = useState(null);
  const [sysHealth, setSysHealth] = useState(null);
  const [logsData, setLogsData] = useState({ items: [], total: 0, page: 1, page_size: 25 });
  const [logStatus, setLogStatus] = useState("");

  const rangeParams = { range, startDate, endDate };

  const loadSection = async (targetSection = section) => {
    if (!accessToken) return;
    if (range === "custom" && (!startDate || !endDate)) return;

    setLoading(true);
    setError("");
    try {
      if (targetSection === "overview" || targetSection === "settings") {
        setOverview(await fetchAdminOverview(rangeParams, accessToken));
      } else if (targetSection === "analytics") {
        setAnalytics(await fetchAdminAnalytics(rangeParams, accessToken));
      } else if (targetSection === "users") {
        setUsersData(
          await fetchAdminUsers(
            { page: usersData.page, pageSize: 20, search: userSearch },
            accessToken
          )
        );
      } else if (targetSection === "ai_usage") {
        setAiUsage(await fetchAdminAIUsage(rangeParams, accessToken));
      } else if (targetSection === "models") {
        setModelPerf(await fetchAdminModelPerformance(rangeParams, accessToken));
      } else if (targetSection === "health") {
        setSysHealth(await fetchAdminSystemHealth(accessToken));
      } else if (targetSection === "logs") {
        setLogsData(
          await fetchAdminActivityLogs(
            { ...rangeParams, status: logStatus, page: logsData.page, pageSize: 25 },
            accessToken
          )
        );
      }
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || "Failed to load admin data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSection(section);
  }, [section, range, startDate, endDate, logStatus, usersData.page, logsData.page]);

  const formatCost = (val) => (val === null || val === undefined ? "Unavailable" : `$${val.toFixed(6)}`);

  return (
    <div className="space-y-6">
      {/* Header + Date Filter */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-violet-500/15 border border-violet-500/30 text-violet-300">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Internal Admin Dashboard</h1>
            <p className="text-xs text-zinc-400">
              Operational monitoring, PostHog analytics, and OpenRouter usage & cost tracking
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {RANGES.map((r) => (
            <button
              key={r.id}
              type="button"
              onClick={() => setRange(r.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                range === r.id
                  ? "bg-violet-600 border-violet-500 text-white"
                  : "bg-surface-card border-surface-border text-zinc-400 hover:text-white"
              }`}
            >
              {r.label}
            </button>
          ))}
          {range === "custom" && (
            <div className="flex items-center gap-1.5">
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="rounded-lg bg-surface-card border border-surface-border px-2.5 py-1 text-xs text-zinc-100"
              />
              <span className="text-xs text-zinc-500">to</span>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="rounded-lg bg-surface-card border border-surface-border px-2.5 py-1 text-xs text-zinc-100"
              />
            </div>
          )}
        </div>
      </div>

      {/* 8-Section Sidebar/Tabs */}
      <div className="flex items-center gap-1.5 overflow-x-auto pb-1 border-b border-surface-border">
        {SECTIONS.map((s) => {
          const Icon = s.icon;
          const active = section === s.id;
          return (
            <button
              key={s.id}
              type="button"
              onClick={() => setSection(s.id)}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-t-xl text-xs font-medium whitespace-nowrap border-b-2 transition-colors ${
                active
                  ? "border-violet-500 text-white bg-surface-card"
                  : "border-transparent text-zinc-400 hover:text-zinc-200"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{s.label}</span>
            </button>
          );
        })}
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-xs text-rose-200">
          {error}
        </div>
      )}

      {loading && (
        <div className="flex items-center justify-center py-12 text-zinc-400 gap-2 text-sm">
          <Loader2 className="w-4 h-4 animate-spin text-violet-400" />
          <span>Loading metrics...</span>
        </div>
      )}

      {/* 1. OVERVIEW */}
      {!loading && section === "overview" && overview && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              label="Total Website Visitors (Sessions)"
              value={overview.website.configured ? overview.website.total_visitors : "Not Configured"}
            />
            <StatCard
              label="Unique Visitors"
              value={overview.website.configured ? overview.website.unique_visitors : "Not Configured"}
            />
            <StatCard
              label="Total Page Views"
              value={overview.website.configured ? overview.website.total_page_views : "Not Configured"}
            />
            <StatCard
              label="Registered Users"
              value={overview.users.registered_users}
              subtext={`${overview.users.new_registrations} new in selected range`}
            />
            <StatCard
              label="Total AI Requests"
              value={overview.generations.total_generations}
              subtext={`${overview.generations.successful_generations} succeeded • ${overview.generations.failed_generations} failed`}
            />
            <StatCard
              label="Total AI Expenditure"
              value={formatCost(overview.costs.total_ai_expenditure_usd)}
              subtext={
                overview.costs.total_ai_expenditure_inr !== null
                  ? `≈ ₹${overview.costs.total_ai_expenditure_inr} (at 1 USD = ₹${overview.costs.usd_to_inr_rate})`
                  : "Actual cost unavailable for free/unreported calls"
              }
            />
            <StatCard
              label="Avg Cost / Successful Call"
              value={formatCost(overview.costs.avg_cost_per_success_usd)}
            />
            <StatCard
              label="Active Primary AI Model"
              value={overview.active_model.split("/").pop()}
              subtext={`Backup: ${overview.backup_model.split("/").pop()}`}
            />
          </div>
        </div>
      )}

      {/* 2. WEBSITE ANALYTICS */}
      {!loading && section === "analytics" && analytics && (
        <div className="space-y-5">
          {!analytics.configured && (
            <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-xs text-amber-200">
              {analytics.message}
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <StatCard label="Sessions" value={analytics.sessions ?? "—"} />
            <StatCard label="Unique Visitors" value={analytics.unique_visitors ?? "—"} />
            <StatCard label="Page Views" value={analytics.total_page_views ?? "—"} />
            <StatCard
              label="Generations Started (PostHog)"
              value={analytics.event_counts?.generation_started ?? 0}
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-3">
              <h3 className="text-sm font-semibold text-white">Traffic Sources</h3>
              {(analytics.traffic_sources || []).length === 0 ? (
                <p className="text-xs text-zinc-500">No traffic source data yet.</p>
              ) : (
                analytics.traffic_sources.map((s) => (
                  <div key={s.source} className="flex justify-between text-xs text-zinc-300">
                    <span className="truncate">{s.source}</span>
                    <span className="font-semibold text-white">{s.visitors}</span>
                  </div>
                ))
              )}
            </div>

            <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-3">
              <h3 className="text-sm font-semibold text-white">Device Categories</h3>
              {(analytics.device_categories || []).length === 0 ? (
                <p className="text-xs text-zinc-500">No device data yet.</p>
              ) : (
                analytics.device_categories.map((d) => (
                  <div key={d.device} className="flex justify-between text-xs text-zinc-300">
                    <span>{d.device}</span>
                    <span className="font-semibold text-white">{d.visitors}</span>
                  </div>
                ))
              )}
            </div>

            <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-3">
              <h3 className="text-sm font-semibold text-white">Product Funnel Events</h3>
              {[
                "user_signed_up",
                "user_logged_in",
                "generation_started",
                "generation_succeeded",
                "generation_failed",
                "caption_copied",
                "caption_saved",
              ].map((ev) => (
                <div key={ev} className="flex justify-between text-xs text-zinc-300">
                  <span className="font-mono text-[11px]">{ev}</span>
                  <span className="font-semibold text-white">
                    {analytics.event_counts?.[ev] ?? 0}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* 3. USER MANAGEMENT */}
      {!loading && section === "users" && (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <p className="text-xs text-zinc-400">
              Total registered accounts: <strong className="text-white">{usersData.total}</strong>
            </p>
            <div className="flex items-center gap-2">
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={userSearch}
                  onChange={(e) => setUserSearch(e.target.value)}
                  placeholder="Filter by email..."
                  className="rounded-xl bg-surface-card border border-surface-border pl-8 pr-3 py-1.5 text-xs text-zinc-100"
                />
              </div>
              <button
                type="button"
                onClick={() => loadSection("users")}
                className="px-3 py-1.5 rounded-xl text-xs bg-violet-600 text-white"
              >
                Search
              </button>
            </div>
          </div>

          <div className="rounded-2xl border border-surface-border bg-surface-card overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-surface-border text-zinc-400">
                <tr>
                  <th className="p-3.5">Email</th>
                  <th className="p-3.5">Status</th>
                  <th className="p-3.5">Registered</th>
                  <th className="p-3.5">Last Sign-In</th>
                  <th className="p-3.5 text-right">Saved Generations</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-border/60 text-zinc-200">
                {usersData.items.map((u) => (
                  <tr key={u.id}>
                    <td className="p-3.5 font-medium">{u.email}</td>
                    <td className="p-3.5">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] ${
                          u.status === "verified"
                            ? "bg-emerald-500/15 text-emerald-300"
                            : "bg-amber-500/15 text-amber-300"
                        }`}
                      >
                        {u.status}
                      </span>
                    </td>
                    <td className="p-3.5 text-zinc-400">
                      {u.created_at ? new Date(u.created_at).toLocaleDateString() : "—"}
                    </td>
                    <td className="p-3.5 text-zinc-400">
                      {u.last_sign_in_at ? new Date(u.last_sign_in_at).toLocaleString() : "—"}
                    </td>
                    <td className="p-3.5 text-right tabular-nums">{u.generation_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 4. AI USAGE & COSTS */}
      {!loading && section === "ai_usage" && aiUsage && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <StatCard label="AI API Requests" value={aiUsage.total_requests} />
            <StatCard label="Failed Requests" value={aiUsage.failed_requests} />
            <StatCard
              label="Total Cost (USD)"
              value={formatCost(aiUsage.total_cost_usd)}
              subtext={
                aiUsage.total_cost_inr !== null
                  ? `≈ ₹${aiUsage.total_cost_inr} (1 USD = ₹${aiUsage.usd_to_inr_rate})`
                  : "No billable cost reported by OpenRouter"
              }
            />
            <StatCard label="Avg Cost / Request" value={formatCost(aiUsage.avg_cost_per_request_usd)} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-2.5">
              <h3 className="text-sm font-semibold text-white">Cost by Model</h3>
              {aiUsage.cost_by_model.length === 0 ? (
                <p className="text-xs text-zinc-500">No actual cost records in this range.</p>
              ) : (
                aiUsage.cost_by_model.map((m) => (
                  <div key={m.model} className="flex justify-between text-xs text-zinc-300">
                    <span className="truncate">{m.model}</span>
                    <span className="font-mono text-white">${m.cost_usd.toFixed(6)}</span>
                  </div>
                ))
              )}
            </div>

            <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-2.5">
              <h3 className="text-sm font-semibold text-white">Cost by Modality</h3>
              {aiUsage.cost_by_modality.length === 0 ? (
                <p className="text-xs text-zinc-500">No actual cost records in this range.</p>
              ) : (
                aiUsage.cost_by_modality.map((m) => (
                  <div key={m.modality} className="flex justify-between text-xs text-zinc-300">
                    <span className="capitalize">{m.modality.replace("_", " + ")}</span>
                    <span className="font-mono text-white">${m.cost_usd.toFixed(6)}</span>
                  </div>
                ))
              )}
            </div>

            <div className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-2.5">
              <h3 className="text-sm font-semibold text-white">Cost by Platform</h3>
              {aiUsage.cost_by_platform.length === 0 ? (
                <p className="text-xs text-zinc-500">No actual cost records in this range.</p>
              ) : (
                aiUsage.cost_by_platform.map((p) => (
                  <div key={p.platform} className="flex justify-between text-xs text-zinc-300">
                    <span className="capitalize">{p.platform}</span>
                    <span className="font-mono text-white">${p.cost_usd.toFixed(6)}</span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* 5. MODEL PERFORMANCE */}
      {!loading && section === "models" && modelPerf && (
        <div className="space-y-5">
          <div className="rounded-2xl border border-surface-border bg-surface-card p-4 flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs text-zinc-300">
              <BarChart3 className="w-4 h-4 text-violet-400" />
              <span>Most-used model:</span>
              <strong className="text-white">{modelPerf.most_used_model}</strong>
            </div>
            <span className="text-[11px] text-zinc-500">
              Production model switching remains administrator-controlled
            </span>
          </div>

          <div className="grid grid-cols-1 gap-4">
            {modelPerf.models.length === 0 ? (
              <div className="rounded-2xl border border-surface-border bg-surface-card p-8 text-center text-xs text-zinc-400">
                No model telemetry recorded in this date range yet.
              </div>
            ) : (
              modelPerf.models.map((m) => (
                <div
                  key={m.model_name}
                  className="rounded-2xl border border-surface-border bg-surface-card p-5 space-y-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-white">{m.model_name}</h3>
                    <span className="text-xs text-zinc-400">
                      {m.requests} requests • Avg Latency: {m.avg_latency_ms} ms
                    </span>
                  </div>

                  {/* Comparison Bar */}
                  <div className="w-full h-2.5 rounded-full bg-surface-elevated overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-emerald-500 to-violet-500"
                      style={{ width: `${m.success_rate}%` }}
                    />
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs text-zinc-300 pt-1">
                    <div>Success: <strong className="text-emerald-300">{m.success_rate}%</strong></div>
                    <div>Failure: <strong className="text-rose-300">{m.failure_rate}%</strong></div>
                    <div>Fallbacks: <strong className="text-white">{m.fallback_count}</strong></div>
                    <div>Tokens: <strong className="text-white">{m.prompt_tokens + m.completion_tokens}</strong></div>
                    <div>Actual Cost: <strong className="text-white">{formatCost(m.actual_cost_usd)}</strong></div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* 6. SYSTEM HEALTH */}
      {!loading && section === "health" && sysHealth && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard label="FastAPI Status" value={sysHealth.fastapi_status.toUpperCase()} />
          <StatCard label="Backend Readiness" value={sysHealth.readiness.toUpperCase()} />
          <StatCard label="Supabase Connected" value={sysHealth.supabase_connected ? "YES" : "NO"} />
          <StatCard label="OpenRouter Configured" value={sysHealth.openrouter_configured ? "YES" : "NO"} />
          <StatCard label="FFmpeg Available" value={sysHealth.ffmpeg_available ? "YES" : "NO"} />
          <StatCard label="AI API Failures (7d)" value={sysHealth.ai_api_failures_7d} />
          <StatCard label="Rate-Limit Failures (7d)" value={sysHealth.rate_limit_failures_7d} />
          <StatCard
            label="Avg Response Latency (7d)"
            value={`${sysHealth.avg_response_latency_ms} ms`}
            subtext={`Video errors (7d): ${sysHealth.video_errors_7d}`}
          />
        </div>
      )}

      {/* 7. ACTIVITY LOGS */}
      {!loading && section === "logs" && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <p className="text-xs text-zinc-400">Showing {logsData.total} AI request records</p>
            <select
              value={logStatus}
              onChange={(e) => setLogStatus(e.target.value)}
              className="rounded-xl bg-surface-card border border-surface-border px-3 py-1.5 text-xs text-zinc-100"
            >
              <option value="">All Statuses</option>
              <option value="success">Success</option>
              <option value="failed">Failed</option>
            </select>
          </div>

          <div className="rounded-2xl border border-surface-border bg-surface-card overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-surface-border text-zinc-400">
                <tr>
                  <th className="p-3">Time</th>
                  <th className="p-3">Model</th>
                  <th className="p-3">Mode</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Latency</th>
                  <th className="p-3">Tokens</th>
                  <th className="p-3">Cost (USD)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-border/60 text-zinc-200">
                {logsData.items.map((row) => (
                  <tr key={row.id}>
                    <td className="p-3 text-zinc-400 whitespace-nowrap">
                      {new Date(row.created_at).toLocaleString()}
                    </td>
                    <td className="p-3 font-mono text-[11px]">{row.model_name}</td>
                    <td className="p-3 capitalize">{String(row.input_type).replace("_", " + ")}</td>
                    <td className="p-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] ${
                          row.status === "success"
                            ? "bg-emerald-500/15 text-emerald-300"
                            : "bg-rose-500/15 text-rose-300"
                        }`}
                      >
                        {row.status}
                      </span>
                    </td>
                    <td className="p-3 tabular-nums">{row.latency_ms} ms</td>
                    <td className="p-3 tabular-nums">{row.total_tokens ?? "—"}</td>
                    <td className="p-3 font-mono text-[11px]">
                      {row.cost_usd !== null && row.cost_is_actual
                        ? `$${Number(row.cost_usd).toFixed(6)}`
                        : "Unavailable"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 8. ADMIN SETTINGS */}
      {!loading && section === "settings" && overview && (
        <div className="rounded-2xl border border-surface-border bg-surface-card p-6 space-y-4 text-xs text-zinc-300">
          <h3 className="text-base font-semibold text-white">Operational Configuration</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="rounded-xl bg-surface-elevated p-4 border border-surface-border space-y-1">
              <p className="text-zinc-400">Primary Model</p>
              <p className="font-mono text-white">{overview.active_model}</p>
            </div>
            <div className="rounded-xl bg-surface-elevated p-4 border border-surface-border space-y-1">
              <p className="text-zinc-400">Backup Model</p>
              <p className="font-mono text-white">{overview.backup_model}</p>
            </div>
            <div className="rounded-xl bg-surface-elevated p-4 border border-surface-border space-y-1">
              <p className="text-zinc-400">USD to INR Exchange Rate</p>
              <p className="text-white">
                1 USD = ₹{overview.costs.usd_to_inr_rate}{" "}
                ({overview.costs.rate_source === "live" ? "live exchange rate" : "configured fallback"})
              </p>
            </div>
            <div className="rounded-xl bg-surface-elevated p-4 border border-surface-border space-y-1">
              <p className="text-zinc-400">PostHog Backend Integration</p>
              <p className="text-white">
                {overview.website.configured ? "Connected" : "Not configured (set POSTHOG_PERSONAL_API_KEY & POSTHOG_PROJECT_ID)"}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
