"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, clearToken, getToken, setToken } from "./api";

export type Role =
  | "SUPER_ADMIN" | "ORGANIZATION_ADMIN" | "PROCUREMENT_MANAGER" | "APPROVER" | "EMPLOYEE";

export interface Me {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  organization_id: string;
}

interface AuthCtx {
  me: Me | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const Ctx = createContext<AuthCtx>(null as unknown as AuthCtx);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      setLoading(false);
      return;
    }
    api<Me>("/api/v1/auth/me")
      .then(setMe)
      .catch(() => clearToken())
      .finally(() => setLoading(false));
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const { access_token } = await api<{ access_token: string }>("/api/v1/auth/login", {
      method: "POST",
      json: { email, password },
      auth: false,
    });
    setToken(access_token);
    const me = await api<Me>("/api/v1/auth/me");
    setMe(me);
  }, []);

  const logout = useCallback(() => {
    clearToken();
    setMe(null);
    window.location.href = "/login";
  }, []);

  return <Ctx.Provider value={{ me, loading, login, logout }}>{children}</Ctx.Provider>;
}

export function useAuth() {
  return useContext(Ctx);
}
