// =============================================================================
//  stocksense / frontend / src / pages / Dashboard.jsx
//  Main dashboard - portfolio summary cards, charts, top performers.
// =============================================================================

import { useState } from "react";
import {
  AreaChart, Area,
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
  XAxis, YAxis, CartesianGrid
} from "recharts";
import { usePortfolio, useAnalytics } from "../hooks/usePortfolio";
import { useAuth } from "../context/AuthContext";
import { TrendingUp, TrendingDown, DollarSign, BarChart2, Award, AlertTriangle, Info } from "lucide-react";

const SECTOR_COLOURS = [
  "#3B82F6", "#8B5CF6", "#10B981", "#F59E0B",
  "#EF4444", "#06B6D4", "#F97316", "#84CC16", "#EC4899"
];

function SummaryCard({ title, value, sub, icon: Icon, positive }) {
  const colour = positive === null ? "text-slate-100"
               : positive ? "text-emerald-400"
               : "text-rose-400";
  const chip = positive === null ? "bg-blue-500/10 text-blue-400 border-blue-500/20"
             : positive ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
             : "bg-rose-500/10 text-rose-400 border-rose-500/20";
  return (
    <div className="bg-slate-900/90 rounded-2xl p-5 border border-slate-800/90 shadow-lg shadow-black/20 hover:border-slate-700 transition-colors">
      <div className="flex items-center justify-between mb-3">
        <span className="text-slate-400 text-[11px] font-semibold uppercase tracking-wider">{title}</span>
        <div className={`p-2 rounded-xl border ${chip}`}>
          <Icon size={16} />
        </div>
      </div>
      <div className={`text-2xl font-bold tabular-nums tracking-tight ${colour}`}>{value}</div>
      {sub && <div className="text-slate-500 text-xs mt-1.5 tabular-nums">{sub}</div>}
    </div>
  );
}

const fmt = (n, decimals = 2) =>
  n == null ? "-" : `$${Number(n).toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`;

const fmtPct = (n) =>
  n == null ? "-" : `${n >= 0 ? "+" : ""}${Number(n).toFixed(2)}%`;

export default function Dashboard() {
  const [period, setPeriod] = useState("1y");
  const { user } = useAuth();
  const { data: portfolio, loading: portfolioLoading } = usePortfolio();
  const { sectorData, historyData, topPerformers, diversification, loading: analyticsLoading } = useAnalytics(period);

  const isDemo = Boolean(user?.is_demo || user?.email === "demo@stocksense.example");
  const isReferenceQuotes = portfolio?.price_source === "reference";

  if (portfolioLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500" />
      </div>
    );
  }

  const pnlPositive = portfolio?.total_pnl >= 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-slate-400 text-sm mt-1">Portfolio overview and analytics</p>
        </div>
        {portfolio?.holdings_count > 0 && (
          <span
            className={`inline-flex items-center gap-1.5 text-xs font-medium px-3 py-1 rounded-full border ${
              isReferenceQuotes
                ? "bg-amber-500/10 border-amber-500/30 text-amber-300"
                : "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
            }`}
          >
            <span className={`w-1.5 h-1.5 rounded-full ${isReferenceQuotes ? "bg-amber-400" : "bg-emerald-400"}`} />
            {isReferenceQuotes ? "Reference snapshot (Yahoo rate-limited)" : "Live Yahoo Finance quotes"}
          </span>
        )}
      </div>

      {isDemo && (
        <div className="flex items-center gap-2.5 bg-blue-500/10 border border-blue-500/25 rounded-xl px-4 py-2.5 text-xs text-blue-200">
          <Info size={15} className="text-blue-400 shrink-0" />
          <span>
            Viewing the sandboxed <strong>demo_investor</strong> portfolio stored in Neon PostgreSQL.
            Feel free to buy, sell, or edit the watchlist, then click <strong>Reset Demo Data</strong> in the sidebar anytime.
          </span>
        </div>
      )}

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <SummaryCard
          title="Current Value"
          value={fmt(portfolio?.current_value)}
          sub={`${portfolio?.holdings_count || 0} holdings`}
          icon={DollarSign}
          positive={null}
        />
        <SummaryCard
          title="Total Invested"
          value={fmt(portfolio?.total_invested)}
          sub="at avg buy price"
          icon={BarChart2}
          positive={null}
        />
        <SummaryCard
          title="Total P&L"
          value={fmt(portfolio?.total_pnl)}
          sub={fmtPct(portfolio?.total_pnl_pct)}
          icon={pnlPositive ? TrendingUp : TrendingDown}
          positive={pnlPositive}
        />
        <SummaryCard
          title="Today's Change"
          value={fmt(portfolio?.day_change)}
          sub={fmtPct(portfolio?.day_change_pct)}
          icon={portfolio?.day_change >= 0 ? TrendingUp : TrendingDown}
          positive={portfolio?.day_change >= 0}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-slate-900/90 rounded-2xl p-5 border border-slate-800/90 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-white font-semibold">Portfolio Value</h2>
            <div className="flex gap-2">
              {["1mo", "3mo", "6mo", "1y", "2y"].map((p) => (
                <button
                  key={p}
                  onClick={() => setPeriod(p)}
                  className={`px-3 py-1 rounded text-xs font-medium transition-colors ${
                    period === p
                      ? "bg-blue-600 text-white"
                      : "bg-slate-700 text-slate-400 hover:bg-slate-600"
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
          {analyticsLoading ? (
            <div className="h-48 flex items-center justify-center text-slate-500">Loading...</div>
          ) : historyData.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={historyData}>
                <defs>
                  <linearGradient id="portfolioGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="date" tick={{ fill: "#94A3B8", fontSize: 11 }}
                       tickFormatter={(d) => d.slice(5)} interval="preserveStartEnd" />
                <YAxis domain={[(dataMin) => Math.floor((dataMin * 0.96) / 500) * 500, (dataMax) => Math.ceil((dataMax * 1.03) / 500) * 500]}
                       tick={{ fill: "#64748B", fontSize: 11 }}
                       axisLine={false} tickLine={false} width={52}
                       tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
                <Tooltip
                  contentStyle={{ background: "#0F172A", border: "1px solid #334155", borderRadius: 10 }}
                  labelStyle={{ color: "#94A3B8" }}
                  formatter={(v) => [`$${v.toLocaleString()}`, "Value"]}
                />
                <Area type="monotone" dataKey="value" stroke="#3B82F6"
                      fill="url(#portfolioGradient)" strokeWidth={2} dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-48 flex items-center justify-center text-slate-500 text-sm">
              Add holdings to see portfolio history
            </div>
          )}
        </div>

        <div className="bg-slate-900/90 rounded-2xl p-5 border border-slate-800/90 shadow-lg shadow-black/20">
          <h2 className="text-white font-semibold mb-4">Sector Allocation</h2>
          {sectorData.length > 0 ? (
            <>
              <div className="relative h-[168px]">
                <ResponsiveContainer width="100%" height={168}>
                  <PieChart>
                    <Pie data={sectorData} dataKey="value" nameKey="sector"
                         cx="50%" cy="50%" innerRadius={48} outerRadius={72}
                         paddingAngle={3} cornerRadius={4} stroke="none">
                      {sectorData.map((_, i) => (
                        <Cell key={i} fill={SECTOR_COLOURS[i % SECTOR_COLOURS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ background: "#0F172A", border: "1px solid #334155", borderRadius: 10, fontSize: 12 }}
                      itemStyle={{ color: "#E2E8F0" }}
                      formatter={(v, n) => [`$${Number(v).toLocaleString("en-US", { maximumFractionDigits: 0 })}`, n]}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                  <span className="text-sm font-bold text-white tabular-nums">
                    ${((portfolio?.current_value || 0) / 1000).toFixed(1)}k
                  </span>
                  <span className="text-[10px] text-slate-500 uppercase tracking-wide">
                    {sectorData.length} sectors
                  </span>
                </div>
              </div>
              <div className="space-y-1.5 mt-3">
                {sectorData.slice(0, 5).map((s, i) => (
                  <div key={s.sector} className="flex items-center justify-between text-xs gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <div className="w-2 h-2 rounded-full shrink-0" style={{ background: SECTOR_COLOURS[i % SECTOR_COLOURS.length] }} />
                      <span className="text-slate-400 truncate">{s.sector}</span>
                    </div>
                    <span className="text-slate-200 font-medium tabular-nums shrink-0">{Number(s.percentage).toFixed(2)}%</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="h-48 flex items-center justify-center text-slate-500 text-sm">No data</div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-slate-900/90 rounded-2xl p-5 border border-slate-800/90 shadow-lg shadow-black/20">
          <div className="flex items-center gap-2 mb-4">
            <Award size={18} className="text-yellow-400" />
            <h2 className="text-white font-semibold">Top Performers</h2>
          </div>
          <div className="space-y-2">
            {(topPerformers.best || []).map((h) => (
              <div key={h.symbol} className="flex items-center justify-between bg-slate-950/60 border border-slate-800/80 rounded-xl px-3 py-2">
                <div>
                  <span className="text-white font-medium text-sm">{h.symbol}</span>
                  <span className="text-slate-500 text-xs ml-2">{h.company_name}</span>
                </div>
                <span className={`text-sm font-semibold tabular-nums ${h.pnl_pct >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                  {h.pnl_pct >= 0 ? "+" : ""}{h.pnl_pct}%
                </span>
              </div>
            ))}
            {(topPerformers.worst || []).map((h) => (
              <div key={h.symbol} className="flex items-center justify-between bg-slate-950/60 border border-slate-800/80 rounded-xl px-3 py-2">
                <div>
                  <span className="text-white font-medium text-sm">{h.symbol}</span>
                  <span className="text-slate-500 text-xs ml-2">{h.company_name}</span>
                </div>
                <span className={`text-sm font-semibold tabular-nums ${h.pnl_pct >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                  {h.pnl_pct >= 0 ? "+" : ""}{h.pnl_pct}%
                </span>
              </div>
            ))}
            {!topPerformers.best?.length && !topPerformers.worst?.length && (
              <p className="text-slate-500 text-sm">Add holdings to see performers</p>
            )}
          </div>
        </div>

        <div className="bg-slate-900/90 rounded-2xl p-5 border border-slate-800/90 shadow-lg shadow-black/20">
          <div className="flex items-center gap-2 mb-4">
            <AlertTriangle size={18} className="text-orange-400" />
            <h2 className="text-white font-semibold">Diversification Score</h2>
          </div>
          {diversification ? (
            <>
              <div className="flex items-center gap-4 mb-4">
                <div className={`text-5xl font-black ${
                  diversification.grade === "A" ? "text-emerald-400" :
                  diversification.grade === "B" ? "text-blue-400" :
                  diversification.grade === "C" ? "text-yellow-400" : "text-red-400"
                }`}>
                  {diversification.grade}
                </div>
                <div>
                  <div className="text-2xl font-bold text-white tabular-nums">{diversification.score}/100</div>
                  <div className="text-slate-400 text-xs">Diversification Score</div>
                </div>
              </div>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-400">Holdings</span>
                  <span className="text-white">{diversification.breakdown?.num_holdings}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Sectors</span>
                  <span className="text-white">{diversification.breakdown?.num_sectors}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Largest concentration</span>
                  <span className="text-white">{diversification.breakdown?.max_concentration}%</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Dominant sector</span>
                  <span className="text-white">{diversification.breakdown?.largest_sector}</span>
                </div>
              </div>
            </>
          ) : (
            <p className="text-slate-500 text-sm">Add holdings to see diversification score</p>
          )}
        </div>
      </div>
    </div>
  );
}
