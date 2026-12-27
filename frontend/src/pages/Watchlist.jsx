// =============================================================================
//  stocksense / frontend / src / pages / Watchlist.jsx
// =============================================================================

import { useState } from "react";
import { useWatchlist } from "../hooks/usePortfolio";
import { Plus, Trash2, Target, TrendingUp, TrendingDown } from "lucide-react";
import api from "../services/api";

const fmt    = (n) => n == null ? "—" : `$${Number(n).toFixed(2)}`;
const fmtPct = (n) => n == null ? "—" : `${n >= 0 ? "+" : ""}${Number(n).toFixed(2)}%`;

function AddWatchlistModal({ onClose, onSubmit }) {
  const [form,    setForm]    = useState({ symbol: "", target_price: "", notes: "" });
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState("");

  const handleSubmit = async () => {
    if (!form.symbol) { setError("Symbol required"); return; }
    setLoading(true);
    try {
      await onSubmit({
        symbol:       form.symbol.toUpperCase(),
        target_price: form.target_price ? parseFloat(form.target_price) : null,
        notes:        form.notes,
      });
      onClose();
    } catch (err) {
      setError(err.response?.data?.error || "Failed to add");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-slate-800 rounded-2xl w-full max-w-md p-6 border border-slate-700">
        <h2 className="text-white font-bold text-lg mb-5">Add to Watchlist</h2>
        {error && <div className="bg-red-900/40 border border-red-700 text-red-300 rounded-lg px-4 py-2 text-sm mb-4">{error}</div>}
        <div className="space-y-4">
          <div>
            <label className="text-slate-400 text-sm block mb-1">Symbol</label>
            <input className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm border border-slate-600 focus:border-blue-500 outline-none uppercase"
              value={form.symbol} onChange={(e) => setForm({ ...form, symbol: e.target.value.toUpperCase() })} placeholder="TSLA" />
          </div>
          <div>
            <label className="text-slate-400 text-sm block mb-1">Target Buy Price (optional)</label>
            <input type="number" className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm border border-slate-600 focus:border-blue-500 outline-none"
              value={form.target_price} onChange={(e) => setForm({ ...form, target_price: e.target.value })} placeholder="200.00" />
          </div>
          <div>
            <label className="text-slate-400 text-sm block mb-1">Notes</label>
            <input className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm border border-slate-600 focus:border-blue-500 outline-none"
              value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="Why you're watching this" />
          </div>
        </div>
        <div className="flex gap-3 mt-6">
          <button onClick={onClose} className="flex-1 bg-slate-700 text-slate-300 rounded-lg py-2.5 text-sm hover:bg-slate-600 transition-colors">Cancel</button>
          <button onClick={handleSubmit} disabled={loading}
            className="flex-1 bg-blue-600 text-white rounded-lg py-2.5 text-sm font-semibold hover:bg-blue-500 transition-colors disabled:opacity-50">
            {loading ? "Adding…" : "Add to Watchlist"}
          </button>
        </div>
      </div>
    </div>
  );
}

export function Watchlist() {
  const { watchlist, loading, addToWatchlist, removeFromWatchlist } = useWatchlist();
  const [showModal, setShowModal] = useState(false);

  if (loading) return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500" /></div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Watchlist</h1>
          <p className="text-slate-400 text-sm mt-1">Stocks you're monitoring</p>
        </div>
        <button onClick={() => setShowModal(true)}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors">
          <Plus size={16} /> Add Symbol
        </button>
      </div>

      {watchlist.length === 0 ? (
        <div className="bg-slate-800 rounded-xl p-12 text-center border border-slate-700 border-dashed">
          <p className="text-slate-400 mb-4">No stocks on watchlist</p>
          <button onClick={() => setShowModal(true)} className="bg-blue-600 text-white px-6 py-2 rounded-lg text-sm font-medium hover:bg-blue-500 transition-colors">
            Add your first stock
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {watchlist.map((item) => {
            const gapPct = item.target_price && item.current_price ? ((item.current_price - item.target_price) / item.target_price * 100) : null;
            return (
            <div key={item.id} className={`bg-slate-900/90 rounded-2xl p-5 border shadow-lg shadow-black/20 hover:border-slate-700 transition-colors ${
              item.target_reached ? "border-emerald-500/50" : "border-slate-800/90"
            }`}>
              <div className="flex items-center justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-white font-bold">{item.symbol}</span>
                    {item.target_reached && (
                      <span className="bg-emerald-900/50 text-emerald-400 text-xs px-2 py-0.5 rounded-full border border-emerald-500/30">
                        Target reached!
                      </span>
                    )}
                  </div>
                  <div className="text-slate-400 text-sm">{item.company_name}</div>
                </div>
                <div className="text-right">
                  <div className="text-white font-bold text-lg tabular-nums">{fmt(item.current_price)}</div>
                  <div className={`text-xs font-semibold tabular-nums ${item.change_pct >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                    {fmtPct(item.change_pct)}
                  </div>
                </div>
                <button onClick={() => removeFromWatchlist(item.id)} className="ml-4 text-slate-500 hover:text-red-400 transition-colors">
                  <Trash2 size={16} />
                </button>
              </div>
              {item.target_price && (
                <div className="mt-3 pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
                  <span className="flex items-center gap-1.5 text-slate-400 tabular-nums">
                    <Target size={12} className="text-blue-400" />
                    Target: {fmt(item.target_price)}
                  </span>
                  {gapPct !== null && (
                    <span className={`font-medium tabular-nums ${gapPct <= 0 ? "text-emerald-400" : "text-amber-300"}`}>
                      {gapPct <= 0 ? "At or below target" : `${gapPct.toFixed(1)}% above target`}
                    </span>
                  )}
                </div>
              )}
              {item.notes && <p className="mt-2 text-slate-500 text-xs leading-relaxed">{item.notes}</p>}
            </div>
          );})}
        </div>
      )}
      {showModal && <AddWatchlistModal onClose={() => setShowModal(false)} onSubmit={addToWatchlist} />}
    </div>
  );
}
