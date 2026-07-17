const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api";

type RequestOptions = {
  method?: string;
  body?: unknown;
  token?: string | null;
};

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method ?? "GET",
    headers: {
      "Content-Type": "application/json",
      ...(options.token ? { Authorization: `Bearer ${options.token}` } : {})
    },
    body: options.body ? JSON.stringify(options.body) : undefined
  });

  if (!response.ok) {
    const detail = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(detail.detail ?? "Request failed");
  }

  if (response.status === 204) {
    return {} as T;
  }

  return response.json() as Promise<T>;
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string; session_id: string; expires_at: string }>("/auth/login", {
      method: "POST",
      body: { email, password }
    }),
  me: (token: string) => request("/auth/me", { token }),
  get: <T,>(path: string, token: string | null) => request<T>(path, { token }),
  post: <T,>(path: string, body: unknown, token: string | null) =>
    request<T>(path, { method: "POST", token, body })
};
