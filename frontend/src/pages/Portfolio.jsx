// =============================================================================
//  stocksense / frontend / src / pages / Portfolio.jsx
//  ---------------------------------------------------------------------------
//  Holdings table with buy/sell modals and transaction history.
// =============================================================================

import { useState, useEffect, useCallback } from "react";
import { usePortfolio } from "../hooks/usePortfolio";
import api from "../services/api";
import { Plus, TrendingUp, TrendingDown, Trash2, ArrowUpCircle, ArrowDownCircle } from "lucide-react";

const fmt     = (n) => n == null ? "—" : `$${Number(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const fmtPct  = (n) => n == null ? "—" : `${n >= 0 ? "+" : ""}${Number(n).toFixed(2)}%`;

// ---------------------------------------------------------------------------
// Trade Modal — shared for buy and sell
// ---------------------------------------------------------------------------
function TradeModal({ mode, symbol, onClose, onSubmit }) {
  const [form, setForm] = useState({ symbol: symbol || "", quantity: "", price_per_share: "", notes: "" });
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState("");

  const handleSubmit = async () => {
    if (!form.symbol || !form.quantity || !form.price_per_share) {
      setError("Symbol, quantity, and price are required");
      return;
    }
    setLoading(true);
    setError("");
    try {
      await onSubmit({
        symbol:          form.symbol.toUpperCase(),
        quantity:        parseFloat(form.quantity),
        price_per_share: parseFloat(form.price_per_share),
        notes:           form.notes,
      });
      onClose();
    } catch (err) {
      setError(err.response?.data?.error || "Transaction failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-slate-800 rounded-2xl w-full max-w-md p-6 border border-slate-700">
        <h2 className="text-white font-bold text-lg mb-5">
          {mode === "buy" ? "🟢 Buy Stock" : "🔴 Sell Stock"}
        </h2>

        {error && (
          <div className="bg-red-900/40 border border-red-700 text-red-300 rounded-lg px-4 py-2 text-sm mb-4">
            {error}
          </div>
        )}

        <div className="space-y-4">
          <div>
            <label className="text-slate-400 text-sm block mb-1">Symbol</label>
            <input
              className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm border border-slate-600 focus:border-blue-500 outline-none uppercase"
              value={form.symbol}
              onChange={(e) => setForm({ ...form, symbol: e.target.value.toUpperCase() })}
              placeholder="e.g. AAPL"
              disabled={!!symbol}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-slate-400 text-sm block mb-1">Quantity</label>
              <input
                type="number" min="0" step="0.001"
                className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm border border-slate-600 focus:border-blue-500 outline-none"
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                placeholder="10"
              />
            </div>
            <div>
              <label className="text-slate-400 text-sm block mb-1">Price per share ($)</label>
              <input
                type="number" min="0" step="0.01"
                className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm border border-slate-600 focus:border-blue-500 outline-none"
                value={form.price_per_share}
                onChange={(e) => setForm({ ...form, price_per_share: e.target.value })}
                placeholder="150.00"
              />
            </div>
          </div>
          <div>
            <label className="text-slate-400 text-sm block mb-1">Notes (optional)</label>
            <input
              className="w-full bg-slate-700 text-white rounded-lg px-4 py-2.5 text-sm border border-slate-600 focus:border-blue-500 outline-none"
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              placeholder="e.g. Earnings play"
            />
          </div>

          {form.quantity && form.price_per_share && (
            <div className="bg-slate-700/50 rounded-lg px-4 py-2 text-sm">
              <span className="text-slate-400">Total: </span>
              <span className="text-white font-semibold">
                {fmt(parseFloat(form.quantity) * parseFloat(form.price_per_share))}
              </span>
            </div>
          )}
        </div>

        <div className="flex gap-3 mt-6">
          <button
            onClick={onClose}
            className="flex-1 bg-slate-700 text-slate-300 rounded-lg py-2.5 text-sm font-medium hover:bg-slate-600 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            disabled={loading}
            className={`flex-1 rounded-lg py-2.5 text-sm font-semibold transition-colors ${
              mode === "buy"
                ? "bg-emerald-600 hover:bg-emerald-500 text-white"
                : "bg-red-600 hover:bg-red-500 text-white"
            } disabled:opacity-50`}
          >
            {loading ? "Processing…" : mode === "buy" ? "Buy" : "Sell"}
          </button>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Portfolio page
// ---------------------------------------------------------------------------
export default function Portfolio() {
  const { data, loading, error, buyStock, sellStock, deleteHolding } = usePortfolio();
  const [modal,         setModal]         = useState(null);   // null | { mode, symbol }
  const [deleteConfirm, setDeleteConfirm] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [txLoading, setTxLoading] = useState(true);

  const loadTransactions = useCallback(async () => {
    setTxLoading(true);
    try {
      const res = await api.get("/portfolio/transactions");
      setTransactions(res.data?.transactions || []);
    } catch {
      setTransactions([]);
    } finally {
      setTxLoading(false);
    }
  }, []);

  useEffect(() => {
    loadTransactions();
  }, [loadTransactions, data?.holdings_count, data?.total_invested]);

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500" />
    </div>
  );

  if (error) return (
    <div className="text-red-400 bg-red-900/20 rounded-xl p-6">{error}</div>
  );

  const holdings = data?.holdings_detail || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Portfolio</h1>
          <p className="text-slate-400 text-sm mt-1">{holdings.length} holdings</p>
        </div>
        <button
          onClick={() => setModal({ mode: "buy", symbol: "" })}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-500 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
        >
          <Plus size={16} /> Add Holding
        </button>
      </div>

      {holdings.length === 0 ? (
        <div className="bg-slate-800 rounded-xl p-12 text-center border border-slate-700 border-dashed">
          <p className="text-slate-400 mb-4">No holdings yet</p>
          <button
            onClick={() => setModal({ mode: "buy", symbol: "" })}
            className="bg-blue-600 text-white px-6 py-2 rounded-lg text-sm font-medium hover:bg-blue-500 transition-colors"
          >
            Buy your first stock
          </button>
        </div>
      ) : (
        <div className="bg-slate-900/90 rounded-2xl border border-slate-800/90 shadow-lg shadow-black/20 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-800/80">
                  {["Symbol", "Qty", "Avg Buy", "Current", "Value", "P&L", "P&L %", "Day", "Actions"].map((h) => (
                    <th key={h} className="text-left text-slate-400 text-xs font-medium uppercase px-4 py-3">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {holdings.map((h) => (
                  <tr key={h.id} className="border-b border-slate-800/80/50 hover:bg-slate-800/40 transition-colors">
                    <td className="px-4 py-3">
                      <div className="font-semibold text-white text-sm">{h.symbol}</div>
                      <div className="text-slate-500 text-xs">{h.company_name}</div>
                    </td>
                    <td className="px-4 py-3 text-slate-300 text-sm tabular-nums">{h.quantity}</td>
                    <td className="px-4 py-3 text-slate-300 text-sm tabular-nums">{fmt(h.avg_buy_price)}</td>
                    <td className="px-4 py-3 text-slate-200 text-sm tabular-nums">{fmt(h.current_price)}</td>
                    <td className="px-4 py-3 text-white font-semibold text-sm tabular-nums">{fmt(h.market_value)}</td>
                    <td className={`px-4 py-3 text-sm font-medium ${h.pnl >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                      {fmt(h.pnl)}
                    </td>
                    <td className={`px-4 py-3 text-sm font-medium ${h.pnl_pct >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                      <div className="flex items-center gap-1">
                        {h.pnl_pct >= 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
                        {fmtPct(h.pnl_pct)}
                      </div>
                    </td>
                    <td className={`px-4 py-3 text-sm ${h.day_change >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                      {fmtPct(h.change_pct)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <button onClick={() => setModal({ mode: "buy",  symbol: h.symbol })}
                          className="text-emerald-400 hover:text-emerald-300 transition-colors" title="Buy more">
                          <ArrowUpCircle size={16} />
                        </button>
                        <button onClick={() => setModal({ mode: "sell", symbol: h.symbol })}
                          className="text-red-400 hover:text-red-300 transition-colors" title="Sell">
                          <ArrowDownCircle size={16} />
                        </button>
                        <button onClick={() => setDeleteConfirm(h)}
                          className="text-slate-500 hover:text-red-400 transition-colors" title="Remove">
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Transaction History */}
      <div className="bg-slate-900/90 rounded-2xl border border-slate-800/90 shadow-lg shadow-black/20 overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800/80 flex items-center justify-between">
          <div>
            <h2 className="text-white font-semibold text-base">Transaction History</h2>
            <p className="text-slate-400 text-xs mt-0.5">Full audit trail of buys and sells</p>
          </div>
          <span className="text-xs font-medium text-slate-300 bg-slate-700 px-2.5 py-1 rounded-full">
            {transactions.length} entries
          </span>
        </div>
        {txLoading ? (
          <div className="p-6 text-slate-500 text-sm">Loading transactions...</div>
        ) : transactions.length === 0 ? (
          <div className="p-6 text-slate-500 text-sm">No transactions recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-800/80">
                  {["Date", "Type", "Symbol", "Qty", "Price", "Total", "Notes"].map((h) => (
                    <th key={h} className="text-left text-slate-400 text-xs font-medium uppercase px-4 py-3">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {transactions.map((t) => (
                  <tr key={t.id} className="border-b border-slate-800/80/50 hover:bg-slate-800/40 transition-colors">
                    <td className="px-4 py-2.5 text-slate-400 text-xs whitespace-nowrap">
                      {t.transaction_date ? new Date(t.transaction_date).toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" }) : "-"}
                    </td>
                    <td className="px-4 py-2.5">
                      <span className={`text-[11px] font-bold px-2 py-0.5 rounded-full ${
                        t.transaction_type === "BUY"
                          ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                          : "bg-red-500/15 text-red-300 border border-red-500/30"
                      }`}>
                        {t.transaction_type}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-white font-semibold text-sm">{t.symbol}</td>
                    <td className="px-4 py-2.5 text-slate-300 text-sm tabular-nums">{t.quantity}</td>
                    <td className="px-4 py-2.5 text-slate-300 text-sm tabular-nums">{fmt(t.price_per_share)}</td>
                    <td className="px-4 py-2.5 text-white font-semibold text-sm tabular-nums">{fmt(t.total_value)}</td>
                    <td className="px-4 py-2.5 text-slate-400 text-xs">{t.notes || "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Trade modal */}
      {modal && (
        <TradeModal
          mode={modal.mode}
          symbol={modal.symbol}
          onClose={() => setModal(null)}
          onSubmit={modal.mode === "buy" ? buyStock : sellStock}
        />
      )}

      {/* Delete confirmation */}
      {deleteConfirm && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-800 rounded-2xl p-6 border border-slate-700 max-w-sm w-full">
            <h3 className="text-white font-bold mb-2">Remove {deleteConfirm.symbol}?</h3>
            <p className="text-slate-400 text-sm mb-5">This removes the holding and all its transactions permanently.</p>
            <div className="flex gap-3">
              <button onClick={() => setDeleteConfirm(null)}
                className="flex-1 bg-slate-700 text-slate-300 rounded-lg py-2 text-sm hover:bg-slate-600 transition-colors">
                Cancel
              </button>
              <button
                onClick={async () => { await deleteHolding(deleteConfirm.id); setDeleteConfirm(null); }}
                className="flex-1 bg-red-600 text-white rounded-lg py-2 text-sm font-semibold hover:bg-red-500 transition-colors">
                Remove
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
