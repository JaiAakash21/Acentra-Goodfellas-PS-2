/**
 * CareBridge Unified API Client
 * Connects Next.js Frontend to FastAPI Backend
 */

import { auth } from './firebase';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export async function apiFetch<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };

  const isFirebaseActive = Boolean(
    process.env.NEXT_PUBLIC_FIREBASE_API_KEY &&
    process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID
  );
  const isExplicitDevMode = process.env.NEXT_PUBLIC_AUTH_MODE === 'dev';

  let authToken: string | null = null;

  if (isFirebaseActive && auth) {
    try {
      if (typeof auth.authStateReady === 'function') {
        await auth.authStateReady();
      }
      if (auth.currentUser) {
        authToken = await auth.currentUser.getIdToken();
      }
    } catch (err) {
      console.warn('[CareBridge Auth] Error resolving Firebase ID token:', err);
      authToken = null;
    }
  }

  if (authToken) {
    headers['Authorization'] = `Bearer ${authToken}`;
  } else if (!isFirebaseActive && isExplicitDevMode) {
    const role = typeof window !== 'undefined' ? localStorage.getItem('carebridge_role') || 'PATIENT' : 'PATIENT';
    const userId = typeof window !== 'undefined' ? localStorage.getItem('carebridge_uid') || 'USR-1001' : 'USR-1001';
    headers['Authorization'] = `Bearer mock:${role}:${userId}`;
    headers['X-User-Id'] = userId;
    headers['X-User-Role'] = role;
  }
  // In live Firebase mode, a missing currentUser means unauthenticated state.
  // No generated mock tokens are allowed here.

  const url = `${API_BASE}${endpoint.startsWith('/') ? '' : '/'}${endpoint}`;

  const res = await fetch(url, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let errorData: any;
    try {
      errorData = await res.json();
    } catch {
      errorData = { message: res.statusText };
    }
    throw new Error(errorData?.error?.message || errorData?.detail || `API request failed with status ${res.status}`);
  }

  return res.json();
}

