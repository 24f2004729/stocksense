// =============================================================================
//  stocksense / frontend / src / pages / Login.jsx
// =============================================================================

import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { TrendingUp } from "lucide-react";

export function Login() {
  const { login }    = useAuth();
  const navigate     = useNavigate();
  const [form,    setForm]    = useState({ identifier: "", password: "" });
  const [error,   setError]   = useState("");
  const [loading, setLoading] = useState(false);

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

  return (
    <div className="min-h-screen bg-slate-900 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-2 mb-3">
            <div className="bg-blue-600 p-2 rounded-xl"><TrendingUp size={24} className="text-white" /></div>
            <span className="text-white text-2xl font-black">StockSense</span>
          </div>
          <p className="text-slate-400">Sign in to your portfolio</p>
        </div>

        <div className="bg-slate-800 rounded-2xl p-8 border border-slate-700">
          {error && (
            <div className="bg-red-900/40 border border-red-700 text-red-300 rounded-lg px-4 py-2 text-sm mb-5">{error}</div>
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
            disabled={loading}
            className="w-full bg-blue-600 hover:bg-blue-500 text-white rounded-lg py-3 font-semibold mt-6 transition-colors disabled:opacity-50"
          >
            {loading ? "Signing in…" : "Sign In"}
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

// =============================================================================
//  Register.jsx
// =============================================================================

export function Register() {
  const { register } = useAuth();
  const navigate     = useNavigate();
  const [form,    setForm]    = useState({ username: "", email: "", password: "", confirm: "" });
  const [error,   setError]   = useState("");
  const [loading, setLoading] = useState(false);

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

  return (
    <div className="min-h-screen bg-slate-900 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-2 mb-3">
            <div className="bg-blue-600 p-2 rounded-xl"><TrendingUp size={24} className="text-white" /></div>
            <span className="text-white text-2xl font-black">StockSense</span>
          </div>
          <p className="text-slate-400">Create your account</p>
        </div>

        <div className="bg-slate-800 rounded-2xl p-8 border border-slate-700">
          {error && (
            <div className="bg-red-900/40 border border-red-700 text-red-300 rounded-lg px-4 py-2 text-sm mb-5">{error}</div>
          )}
          <div className="space-y-4">
            {[
              { key: "username", label: "Username", type: "text",     placeholder: "john_doe" },
              { key: "email",    label: "Email",    type: "email",    placeholder: "john@example.com" },
              { key: "password", label: "Password", type: "password", placeholder: "••••••••" },
              { key: "confirm",  label: "Confirm Password", type: "password", placeholder: "••••••••" },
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
          <button onClick={handleSubmit} disabled={loading}
            className="w-full bg-blue-600 hover:bg-blue-500 text-white rounded-lg py-3 font-semibold mt-6 transition-colors disabled:opacity-50">
            {loading ? "Creating account…" : "Create Account"}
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
