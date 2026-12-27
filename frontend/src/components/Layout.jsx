// =============================================================================
//  stocksense / frontend / src / components / Layout.jsx
//  App shell - sidebar navigation + main content area.
// =============================================================================

import { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { LayoutDashboard, Briefcase, Eye, TrendingUp, LogOut, User, RotateCcw } from "lucide-react";

const NAV_ITEMS = [
  { to: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/portfolio", icon: Briefcase, label: "Portfolio" },
  { to: "/watchlist", icon: Eye, label: "Watchlist" },
];

export default function Layout({ children }) {
  const { user, logout, resetDemo } = useAuth();
  const navigate = useNavigate();
  const [resetting, setResetting] = useState(false);

  const isDemo = Boolean(user?.is_demo || user?.email === "demo@stocksense.example");

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const handleResetDemo = async () => {
    setResetting(true);
    try {
      await resetDemo();
      window.location.reload();
    } catch {
      setResetting(false);
    }
  };

  return (
    <div className="flex h-screen bg-slate-950 overflow-hidden">
      <aside className="w-60 bg-slate-950 border-r border-slate-800/80 flex flex-col shrink-0">
        <div className="flex items-center gap-2.5 px-5 py-5 border-b border-slate-800/80">
          <div className="bg-gradient-to-br from-blue-500 to-emerald-400 p-1.5 rounded-xl shadow-lg shadow-blue-500/20"><TrendingUp size={18} className="text-slate-950" /></div>
          <div>
            <span className="text-white font-bold text-base tracking-tight block leading-none">StockSense</span>
            <span className="text-[10px] text-slate-500 uppercase tracking-widest font-medium">Portfolio Intel</span>
          </div>
        </div>
        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
            <NavLink key={to} to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive ? "bg-blue-600/20 text-blue-400 border border-blue-500/30"
                           : "text-slate-400 hover:text-white hover:bg-slate-900"}`}>
              <Icon size={18} />{label}
            </NavLink>
          ))}
        </nav>
        <div className="p-3 border-t border-slate-800/80">
          {isDemo && (
            <div className="mb-2 rounded-lg bg-emerald-500/10 border border-emerald-500/30 p-2.5">
              <div className="text-[11px] font-semibold text-emerald-300 uppercase tracking-wide mb-1">
                Demo Sandbox
              </div>
              <button
                onClick={handleResetDemo}
                disabled={resetting}
                className="w-full flex items-center justify-center gap-2 px-2.5 py-1.5 rounded-md bg-emerald-600/20 hover:bg-emerald-600/35 text-emerald-200 text-xs font-medium transition-colors disabled:opacity-50"
              >
                <RotateCcw size={13} className={resetting ? "animate-spin" : ""} />
                {resetting ? "Resetting..." : "Reset Demo Data"}
              </button>
            </div>
          )}
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg bg-slate-900/90 border border-slate-800/80 mb-2">
            <div className="bg-blue-600 rounded-full p-1.5"><User size={14} className="text-white" /></div>
            <div className="flex-1 min-w-0">
              <div className="text-white text-sm font-medium truncate">{user?.username}</div>
              <div className="text-slate-500 text-xs truncate">{user?.email}</div>
            </div>
          </div>
          <button onClick={handleLogout}
            className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-slate-400 hover:text-red-400 hover:bg-red-900/20 text-sm transition-colors">
            <LogOut size={16} />Sign out
          </button>
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto">
        <div className="max-w-7xl mx-auto p-6">{children}</div>
      </main>
    </div>
  );
}
