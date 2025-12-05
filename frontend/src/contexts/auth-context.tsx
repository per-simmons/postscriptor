"use client";

import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  ReactNode,
} from "react";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Types
export interface Tenant {
  id: string;
  slug: string;
  name: string;
  username: string;
  display_name?: string;
  logo_url?: string;
  primary_color: string;
  features: {
    carousel?: boolean;
    twitter?: boolean;
    video?: boolean;
  };
}

interface AuthContextType {
  isAuthenticated: boolean;
  isLoading: boolean;
  tenant: Tenant | null;
  token: string | null;
  login: (username: string, password: string) => Promise<boolean>;
  logout: () => void;
  error: string | null;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const TOKEN_KEY = "pivot_auth_token";
const TENANT_KEY = "pivot_tenant";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [tenant, setTenant] = useState<Tenant | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Initialize auth state from localStorage
  useEffect(() => {
    const initAuth = async () => {
      try {
        const storedToken = localStorage.getItem(TOKEN_KEY);
        const storedTenant = localStorage.getItem(TENANT_KEY);

        if (storedToken && storedTenant) {
          // Verify token is still valid
          const response = await fetch(`${API_BASE_URL}/auth/verify`, {
            headers: {
              Authorization: `Bearer ${storedToken}`,
            },
          });

          if (response.ok) {
            const data = await response.json();
            if (data.valid) {
              setToken(storedToken);
              setTenant(JSON.parse(storedTenant));
              setIsAuthenticated(true);
            } else {
              // Token invalid, clear storage
              localStorage.removeItem(TOKEN_KEY);
              localStorage.removeItem(TENANT_KEY);
            }
          } else {
            // Clear invalid token
            localStorage.removeItem(TOKEN_KEY);
            localStorage.removeItem(TENANT_KEY);
          }
        }
      } catch (err) {
        console.error("Auth initialization error:", err);
        // Clear storage on error
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(TENANT_KEY);
      } finally {
        setIsLoading(false);
      }
    };

    initAuth();
  }, []);

  const login = useCallback(async (username: string, password: string) => {
    setError(null);
    setIsLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ username, password }),
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        setError(errorData.detail || "Invalid username or password");
        setIsLoading(false);
        return false;
      }

      const data = await response.json();

      // Store in localStorage
      localStorage.setItem(TOKEN_KEY, data.token);
      localStorage.setItem(TENANT_KEY, JSON.stringify(data.tenant));

      // Update state
      setToken(data.token);
      setTenant(data.tenant);
      setIsAuthenticated(true);
      setIsLoading(false);

      return true;
    } catch (err) {
      console.error("Login error:", err);
      setError("Unable to connect to server");
      setIsLoading(false);
      return false;
    }
  }, []);

  const logout = useCallback(() => {
    // Clear localStorage
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(TENANT_KEY);

    // Clear state
    setToken(null);
    setTenant(null);
    setIsAuthenticated(false);
    setError(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        isAuthenticated,
        isLoading,
        tenant,
        token,
        login,
        logout,
        error,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}

// Export a hook for getting auth header
export function useAuthHeader() {
  const { token } = useAuth();
  return token ? { Authorization: `Bearer ${token}` } : {};
}
