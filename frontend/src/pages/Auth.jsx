// =============================================================================
//  stocksense / frontend / src / pages / Auth.jsx
// =============================================================================

import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { TrendingUp, PlayCircle, ArrowRight } from "lucide-react";

function DemoCard({ onLaunch, loading }) {
  return (
    <div className="bg-gradient-to-br from-slate-900 to-slate-900/80 border border-emerald-500/40 rounded-2xl p-5 mb-5 shadow-xl">
      <div className="flex items-start gap-3">
        <div className="bg-emerald-500/15 border border-emerald-500/30 p-2 rounded-xl shrink-0">
          <PlayCircle size={20} className="text-emerald-400" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-white text-sm font-semibold">Instant Portfolio Preview</h2>
            <span className="text-[10px] font-semibold uppercase tracking-wide text-emerald-300 bg-emerald-500/15 border border-emerald-500/30 px-2 py-0.5 rounded-full">
              No Signup
            </span>
          </div>
          <p className="text-slate-300 text-xs mt-1 leading-relaxed">
            Explore a sandboxed Neon Postgres portfolio with 8 USD holdings, 5 sectors, 13 trade logs, and 4 watchlist targets.
          </p>
          <button
            type="button"
            onClick={onLaunch}
            disabled={loading}
            className="w-full mt-3.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg py-2.5 text-sm font-semibold flex items-center justify-center gap-2 transition-colors disabled:opacity-50"
          >
            {loading ? "Preparing demo portfolio..." : (
              <>
                Try Live Demo Portfolio
                <ArrowRight size={15} />
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

export function Login() {
  const { login, demoLogin } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ identifier: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const handleSubmit = async () => {
    if (!form.identifier || !form.password) { setError("All fields required"); return; }
    setLoading(true);
    setError("");
    try {
      await login(form.identifier, form.password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.error || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDemo = async () => {
    setDemoLoading(true);
    setError("");
    try {
      await demoLogin(false);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.error || "Could not launch demo workspace");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-6">
          <div className="flex items-center justify-center gap-2 mb-3">
            <div className="bg-blue-600 p-2 rounded-xl"><TrendingUp size={24} className="text-white" /></div>
            <span className="text-white text-2xl font-black">StockSense</span>
          </div>
          <p className="text-slate-400 text-sm">Full-stack portfolio tracking, P&amp;L analytics, and watchlists</p>
        </div>

        <DemoCard onLaunch={handleDemo} loading={demoLoading} />

        <div className="bg-slate-900/90 rounded-2xl p-7 border border-slate-800/90 shadow-xl shadow-black/30">
          <h2 className="text-slate-200 text-sm font-semibold mb-4 pb-3 border-b border-slate-700">
            Sign in with your account
          </h2>
          {error && (
            <div className="bg-red-900/40 border border-red-700 text-red-300 rounded-lg px-4 py-2 text-sm mb-4">{error}</div>
          )}
          <div className="space-y-4">
            <div>
              <label className="text-slate-400 text-sm block mb-1">Username or Email</label>
              <input
                className="w-full bg-slate-700 text-white rounded-lg px-4 py-3 text-sm border border-slate-600 focus:border-blue-500 outline-none"
                value={form.identifier}
                onChange={(e) => setForm({ ...form, identifier: e.target.value })}
                placeholder="username or email"
                onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
              />
            </div>
            <div>
              <label className="text-slate-400 text-sm block mb-1">Password</label>
              <input
                type="password"
                className="w-full bg-slate-700 text-white rounded-lg px-4 py-3 text-sm border border-slate-600 focus:border-blue-500 outline-none"
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder="••••••••"
                onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
              />
            </div>
          </div>
          <button
            onClick={handleSubmit}
            disabled={loading || demoLoading}
            className="w-full bg-blue-600 hover:bg-blue-500 text-white rounded-lg py-3 font-semibold mt-5 transition-colors disabled:opacity-50"
          >
            {loading ? "Signing in..." : "Sign In"}
          </button>
          <p className="text-center text-slate-500 text-sm mt-4">
            Don't have an account?{" "}
            <Link to="/register" className="text-blue-400 hover:text-blue-300 transition-colors">Register</Link>
          </p>
        </div>
      </div>
    </div>
  );
}

export function Register() {
  const { register, demoLogin } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: "", email: "", password: "", confirm: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const handleSubmit = async () => {
    if (!form.username || !form.email || !form.password) { setError("All fields required"); return; }
    if (form.password !== form.confirm) { setError("Passwords don't match"); return; }
    if (form.password.length < 6) { setError("Password must be at least 6 characters"); return; }
    setLoading(true);
    setError("");
    try {
      await register(form.username, form.email, form.password);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.error || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  const handleDemo = async () => {
    setDemoLoading(true);
    setError("");
    try {
      await demoLogin(false);
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.error || "Could not launch demo workspace");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-6">
          <div className="flex items-center justify-center gap-2 mb-3">
            <div className="bg-blue-600 p-2 rounded-xl"><TrendingUp size={24} className="text-white" /></div>
            <span className="text-white text-2xl font-black">StockSense</span>
          </div>
          <p className="text-slate-400 text-sm">Create your account or preview the demo portfolio</p>
        </div>

        <DemoCard onLaunch={handleDemo} loading={demoLoading} />

        <div className="bg-slate-900/90 rounded-2xl p-7 border border-slate-800/90 shadow-xl shadow-black/30">
          {error && (
            <div className="bg-red-900/40 border border-red-700 text-red-300 rounded-lg px-4 py-2 text-sm mb-4">{error}</div>
          )}
          <div className="space-y-4">
            {[
              { key: "username", label: "Username", type: "text", placeholder: "john_doe" },
              { key: "email", label: "Email", type: "email", placeholder: "john@example.com" },
              { key: "password", label: "Password", type: "password", placeholder: "••••••••" },
              { key: "confirm", label: "Confirm Password", type: "password", placeholder: "••••••••" },
            ].map(({ key, label, type, placeholder }) => (
              <div key={key}>
                <label className="text-slate-400 text-sm block mb-1">{label}</label>
                <input
                  type={type}
                  className="w-full bg-slate-700 text-white rounded-lg px-4 py-3 text-sm border border-slate-600 focus:border-blue-500 outline-none"
                  value={form[key]}
                  onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                  placeholder={placeholder}
                />
              </div>
            ))}
          </div>
          <button onClick={handleSubmit} disabled={loading || demoLoading}
            className="w-full bg-blue-600 hover:bg-blue-500 text-white rounded-lg py-3 font-semibold mt-5 transition-colors disabled:opacity-50">
            {loading ? "Creating account..." : "Create Account"}
          </button>
          <p className="text-center text-slate-500 text-sm mt-4">
            Already have an account?{" "}
            <Link to="/login" className="text-blue-400 hover:text-blue-300 transition-colors">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  );
}
