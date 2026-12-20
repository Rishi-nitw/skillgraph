const API_BASE = (import.meta as any).env?.VITE_API_URL || '';

export function getToken(): string | null {
  return localStorage.getItem('sg_token');
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem('sg_token', token);
  else localStorage.removeItem('sg_token');
}

export async function apiFetch<T = any>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || err.error || detail;
    } catch {
      // ignore parse error
    }
    throw new Error(detail);
  }
  return res.json();
}

export const fetchAnalysisRoi = (analysisId: string) =>
  apiFetch<any>(`/api/analysis/${analysisId}/roi`);

export const fetchRoleMatcher = () => apiFetch<any>('/api/matcher/rank');

export const createCredential = () =>
  apiFetch<any>('/api/credential/create', { method: 'POST' });

export const fetchPublicCredential = (credentialId: string) =>
  apiFetch<any>(`/api/credential/public/${credentialId}`);
