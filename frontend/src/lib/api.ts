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
  let response: Response;

  try {
    response = await fetch(`${API_URL}${path}`, {
      cache: "no-store",
    });
  } catch (error) {
    const reason = error instanceof Error ? error.message : String(error);

    throw new Error(`API request to ${path} failed: ${reason}`, {
      cause: error,
    });
  }

  if (!response.ok) {
    const body = await response.text().catch(() => "");
    const detail = body.trim() ? ` - ${body.trim().slice(0, 500)}` : "";

    throw new Error(
      `API request to ${path} failed: ${response.status} ${response.statusText}${detail}`,
    );
  }

  try {
    return (await response.json()) as T;
  } catch (error) {
    const reason = error instanceof Error ? error.message : String(error);

    throw new Error(
      `API response from ${path} was not valid JSON: ${reason}`,
      { cause: error },
    );
  }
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
