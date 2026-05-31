// =============================================================================
//  stocksense / frontend / src / context / AuthContext.jsx
//  ---------------------------------------------------------------------------
//  Global authentication state using React Context + useReducer.
//  Stores JWT tokens in localStorage and provides login/logout/refresh helpers
//  accessible from any component via the useAuth() hook.
// =============================================================================

import { createContext, useContext, useReducer, useEffect, useCallback } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

// ---------------------------------------------------------------------------
// Reducer
// ---------------------------------------------------------------------------
const initialState = {
  user:          null,
  accessToken:   localStorage.getItem("access_token") || null,
  refreshToken:  localStorage.getItem("refresh_token") || null,
  isLoading:     true,
  isAuthenticated: false,
};

function authReducer(state, action) {
  switch (action.type) {
    case "LOGIN_SUCCESS":
      return {
        ...state,
        user:            action.payload.user,
        accessToken:     action.payload.access_token,
        refreshToken:    action.payload.refresh_token,
        isAuthenticated: true,
        isLoading:       false,
      };
    case "LOGOUT":
      return {
        ...initialState,
        accessToken:   null,
        refreshToken:  null,
        isLoading:     false,
        isAuthenticated: false,
      };
    case "SET_USER":
      return { ...state, user: action.payload, isAuthenticated: true, isLoading: false };
    case "SET_LOADING":
      return { ...state, isLoading: action.payload };
    default:
      return state;
  }
}

// ---------------------------------------------------------------------------
// Provider
// ---------------------------------------------------------------------------
export function AuthProvider({ children }) {
  const [state, dispatch] = useReducer(authReducer, initialState);

  // On mount — verify stored token is still valid by fetching /me
  useEffect(() => {
    const verify = async () => {
      const token = localStorage.getItem("access_token");
      if (!token) {
        dispatch({ type: "SET_LOADING", payload: false });
        return;
      }
      try {
        const res = await api.get("/auth/me");
        dispatch({ type: "SET_USER", payload: res.data.user });
      } catch {
        // Token expired or invalid — clear storage
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        dispatch({ type: "LOGOUT" });
      }
    };
    verify();
  }, []);

  const login = useCallback(async (identifier, password) => {
    const res = await api.post("/auth/login", { username: identifier, password });
    const { user, access_token, refresh_token } = res.data;
    localStorage.setItem("access_token",  access_token);
    localStorage.setItem("refresh_token", refresh_token);
    dispatch({ type: "LOGIN_SUCCESS", payload: { user, access_token, refresh_token } });
    return user;
  }, []);

  const register = useCallback(async (username, email, password) => {
    const res = await api.post("/auth/register", { username, email, password });
    const { user, access_token, refresh_token } = res.data;
    localStorage.setItem("access_token",  access_token);
    localStorage.setItem("refresh_token", refresh_token);
    dispatch({ type: "LOGIN_SUCCESS", payload: { user, access_token, refresh_token } });
    return user;
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    dispatch({ type: "LOGOUT" });
  }, []);

  return (
    <AuthContext.Provider value={{ ...state, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
