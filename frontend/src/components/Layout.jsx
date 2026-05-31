// =============================================================================
//  stocksense / frontend / src / components / Layout.jsx
//  App shell — sidebar navigation + main content area.
// =============================================================================

import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { LayoutDashboard, Briefcase, Eye, TrendingUp, LogOut, User } from "lucide-react";

const NAV_ITEMS = [
  { to: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/portfolio",  icon: Briefcase,       label: "Portfolio"  },
  { to: "/watchlist",  icon: Eye,             label: "Watchlist"  },
];

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate         = useNavigate();
  const handleLogout = () => { logout(); navigate("/login"); };

  return (
    <div className="flex h-screen bg-slate-900 overflow-hidden">
      <aside className="w-60 bg-slate-800 border-r border-slate-700 flex flex-col shrink-0">
        <div className="flex items-center gap-2 px-5 py-5 border-b border-slate-700">
          <div className="bg-blue-600 p-1.5 rounded-lg"><TrendingUp size={18} className="text-white" /></div>
          <span className="text-white font-black text-lg tracking-tight">StockSense</span>
        </div>
        <nav className="flex-1 p-3 space-y-1">
          {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
            <NavLink key={to} to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive ? "bg-blue-600/20 text-blue-400 border border-blue-500/30"
                           : "text-slate-400 hover:text-white hover:bg-slate-700"}`}>
              <Icon size={18} />{label}
            </NavLink>
          ))}
        </nav>
        <div className="p-3 border-t border-slate-700">
          <div className="flex items-center gap-3 px-3 py-2 rounded-lg bg-slate-700/50 mb-2">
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
