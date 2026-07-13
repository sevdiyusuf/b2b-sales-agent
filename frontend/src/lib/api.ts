export type ApiMeta = {
  request_id: string;
};

export type ApiResponse<T> = {
  data: T;
  meta: ApiMeta;
};

export type ApplicationHealth = {
  status: "ok";
  service: string;
  version: string;
  environment: string;
};

export type DatabaseHealth = {
  status: "ready" | "not_ready";
  database: "reachable" | "unreachable";
  message: string;
};

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    cache: "no-store",
  });

  if (!response.ok) {
    throw new Error(
      `API request failed: ${response.status} ${response.statusText}`,
    );
  }

  return response.json() as Promise<T>;
}

export async function getApplicationHealth(): Promise<ApplicationHealth> {
  const response = await fetchJson<ApiResponse<ApplicationHealth>>(
    "/api/v1/health/live",
  );

  return response.data;
}

export async function getDatabaseHealth(): Promise<DatabaseHealth> {
  const response = await fetchJson<ApiResponse<DatabaseHealth>>(
    "/api/v1/health/ready",
  );

  return response.data;
}
