// =============================================================================
//  stocksense / frontend / src / hooks / usePortfolio.js
//  ---------------------------------------------------------------------------
//  Custom hook for all portfolio data fetching and mutations.
//  Centralises loading states, error handling, and refetch logic.
// =============================================================================

import { useState, useEffect, useCallback } from "react";
import api from "../services/api";

// ---------------------------------------------------------------------------
// usePortfolio — fetch portfolio summary + holdings
// ---------------------------------------------------------------------------
export function usePortfolio() {
  const [data,    setData]    = useState(null);
  const [loading, setLoading] = useState(true);
  const [error,   setError]   = useState(null);

  const fetch = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.get("/portfolio/");
      setData(res.data);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to load portfolio");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetch(); }, [fetch]);

  const buyStock = useCallback(async (payload) => {
    const res = await api.post("/portfolio/buy", payload);
    await fetch();   // refetch after mutation
    return res.data;
  }, [fetch]);

  const sellStock = useCallback(async (payload) => {
    const res = await api.post("/portfolio/sell", payload);
    await fetch();
    return res.data;
  }, [fetch]);

  const deleteHolding = useCallback(async (holdingId) => {
    await api.delete(`/portfolio/${holdingId}`);
    await fetch();
  }, [fetch]);

  return { data, loading, error, refetch: fetch, buyStock, sellStock, deleteHolding };
}

// ---------------------------------------------------------------------------
// useAnalytics — fetch all analytics data
// ---------------------------------------------------------------------------
export function useAnalytics(period = "1y") {
  const [sectorData,    setSectorData]    = useState([]);
  const [historyData,   setHistoryData]   = useState([]);
  const [topPerformers, setTopPerformers] = useState({ best: [], worst: [] });
  const [diversification, setDiversification] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAll = async () => {
      setLoading(true);
      try {
        const [sectorRes, historyRes, perfRes, divRes] = await Promise.all([
          api.get("/analytics/sector-allocation"),
          api.get(`/analytics/portfolio-history?period=${period}`),
          api.get("/analytics/top-performers"),
          api.get("/analytics/diversification"),
        ]);
        setSectorData(sectorRes.data.allocation || []);
        setHistoryData(historyRes.data.history || []);
        setTopPerformers(perfRes.data);
        setDiversification(divRes.data);
      } catch (err) {
        console.error("Analytics fetch error:", err);
      } finally {
        setLoading(false);
      }
    };
    fetchAll();
  }, [period]);

  return { sectorData, historyData, topPerformers, diversification, loading };
}

// ---------------------------------------------------------------------------
// useWatchlist — fetch + manage watchlist
// ---------------------------------------------------------------------------
export function useWatchlist() {
  const [watchlist, setWatchlist] = useState([]);
  const [loading,   setLoading]   = useState(true);
  const [error,     setError]     = useState(null);

  const fetch = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/watchlist/");
      setWatchlist(res.data.watchlist || []);
    } catch (err) {
      setError(err.response?.data?.error || "Failed to load watchlist");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetch(); }, [fetch]);

  const addToWatchlist = useCallback(async (payload) => {
    const res = await api.post("/watchlist/", payload);
    await fetch();
    return res.data;
  }, [fetch]);

  const removeFromWatchlist = useCallback(async (itemId) => {
    await api.delete(`/watchlist/${itemId}`);
    await fetch();
  }, [fetch]);

  return { watchlist, loading, error, refetch: fetch, addToWatchlist, removeFromWatchlist };
}

// ---------------------------------------------------------------------------
// useStockQuote — fetch live quote for a single symbol
// ---------------------------------------------------------------------------
export function useStockQuote(symbol) {
  const [quote,   setQuote]   = useState(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState(null);

  useEffect(() => {
    if (!symbol) return;
    const fetch = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await api.get(`/stocks/quote/${symbol}`);
        setQuote(res.data);
      } catch (err) {
        setError(err.response?.data?.error || "Symbol not found");
      } finally {
        setLoading(false);
      }
    };
    fetch();
  }, [symbol]);

  return { quote, loading, error };
}
