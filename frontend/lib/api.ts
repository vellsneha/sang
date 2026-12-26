let csrf = "";

export type Me = { name: string; role: "owner" | "staff"; csrf_token: string };

export async function api<T = any>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = {};
  let body: BodyInit | undefined;
  if (options.body instanceof FormData) body = options.body;
  else if (options.body !== undefined) {
    body = JSON.stringify(options.body);
    headers["content-type"] = "application/json";
  }
  if (csrf) headers["x-csrf-token"] = csrf;
  const response = await fetch(`/api${path}`, { method: options.method ?? (body ? "POST" : "GET"), headers, body });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && location.pathname !== "/login") location.href = "/login";
    const detail = data?.detail;
    throw new Error(
      typeof detail === "string" ? detail
        : Array.isArray(detail) ? detail.map((d: any) => `${d.loc.at(-1)}: ${d.msg}`).join("; ")
        : "Something went wrong. Is the backend running?",
    );
  }
  if (data?.csrf_token) csrf = data.csrf_token;
  return data as T;
}
