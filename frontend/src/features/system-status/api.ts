import { api } from "@/shared/api/client";

export async function fetchHealth() {
  const { data, response } = await api.GET("/api/v1/health");
  if (!data) throw new Error(`Health check failed with status ${String(response.status)}`);
  return data;
}
