/**
 * CareBridge Unified API Client
 * Connects Next.js Frontend to FastAPI Backend
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export async function apiFetch<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = typeof window !== 'undefined' ? localStorage.getItem('carebridge_token') : null;
  const role = typeof window !== 'undefined' ? localStorage.getItem('carebridge_role') || 'PATIENT' : 'PATIENT';
  const userId = typeof window !== 'undefined' ? localStorage.getItem('carebridge_uid') || 'USR-1001' : 'USR-1001';

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  } else {
    // Development / demo mode authentication
    headers['Authorization'] = `Bearer mock:${role}:${userId}`;
    headers['X-User-Id'] = userId;
    headers['X-User-Role'] = role;
  }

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
