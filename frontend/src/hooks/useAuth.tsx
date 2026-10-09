"use client";

/**
 * Auth context.
 *
 * The session lives in HttpOnly cookies the backend set; this context only
 * caches the current user object so the UI can render the right portal. On
 * mount it asks the server who it is — the client never decides that itself.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useRouter } from "next/navigation";

import { ApiError, api } from "@/lib/api";
import { isLanguageCode } from "@/lib/i18n";
import type { CurrentUser, LanguageCode } from "@/types/api";

interface AuthState {
  user: CurrentUser | null;
  loading: boolean;
  error: string | null;
  language: LanguageCode;
  setLanguage: (lang: LanguageCode) => void;
  signIn: (email: string, password: string) => Promise<CurrentUser>;
  signOut: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

const LANGUAGE_KEY = "carebridge.language";

export function portalPathFor(user: CurrentUser): string {
  switch (user.role) {
    case "PATIENT":
      return "/patient";
    case "HOSPITAL_AUTHORITY":
      return "/hospital";
    case "ADMIN":
      return "/admin";
    default:
      return "/";
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [language, setLanguageState] = useState<LanguageCode>("en");

  const setLanguage = useCallback((lang: LanguageCode) => {
    setLanguageState(lang);
    try {
      window.localStorage.setItem(LANGUAGE_KEY, lang);
    } catch {
      // A blocked storage API is not a reason to break the page.
    }
  }, []);

  const loadUser = useCallback(async () => {
    try {
      const current = await api.me();
      setUser(current);
      setError(null);
      return current;
    } catch (err) {
      if (err instanceof ApiError && err.isAuthError) {
        setUser(null);
        setError(null);
      } else if (err instanceof ApiError) {
        setError(err.message);
      }
      return null;
    }
  }, []);

  useEffect(() => {
    let active = true;

    try {
      const stored = window.localStorage.getItem(LANGUAGE_KEY);
      if (stored && isLanguageCode(stored)) setLanguageState(stored);
    } catch {
      // ignore
    }

    (async () => {
      const current = await loadUser();
      if (!active) return;
      if (current && isLanguageCode(current.preferred_language)) {
        try {
          const stored = window.localStorage.getItem(LANGUAGE_KEY);
          if (!stored) setLanguageState(current.preferred_language);
        } catch {
          setLanguageState(current.preferred_language);
        }
      }
      setLoading(false);
    })();

    return () => {
      active = false;
    };
  }, [loadUser]);

  const signIn = useCallback(
    async (email: string, password: string) => {
      const response = await api.login(email, password);
      setUser(response.user);
      setError(null);
      if (isLanguageCode(response.user.preferred_language)) {
        setLanguageState(response.user.preferred_language);
      }
      return response.user;
    },
    [],
  );

  const signOut = useCallback(async () => {
    try {
      await api.logout();
    } catch {
      // Even if the call fails, clear local state so the UI cannot pretend
      // the person is still signed in.
    }
    setUser(null);
    router.push("/login");
  }, [router]);

  const refreshUser = useCallback(async () => {
    await loadUser();
  }, [loadUser]);

  const value = useMemo<AuthState>(
    () => ({
      user,
      loading,
      error,
      language,
      setLanguage,
      signIn,
      signOut,
      refreshUser,
    }),
    [user, loading, error, language, setLanguage, signIn, signOut, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthState {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider.");
  }
  return context;
}
