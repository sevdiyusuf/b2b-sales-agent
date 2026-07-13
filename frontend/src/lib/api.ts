export type ApplicationHealth = {
  status: "ok";
  service: string;
  environment: string;
};

export type DatabaseHealth = {
  status: "ok" | "error";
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
  return fetchJson<ApplicationHealth>("/api/v1/health");
}

export async function getDatabaseHealth(): Promise<DatabaseHealth> {
  return fetchJson<DatabaseHealth>("/api/v1/health/database");
}
