import { apiFetch } from "./apiClient";
import type { ForecastListResponse, PortfolioResponse } from "../types/api";

export function fetchForecasts(params?: {
  company_code?: string;
  limit?: number;
}): Promise<ForecastListResponse> {
  const query = new URLSearchParams();
  if (params?.company_code) query.set("company_code", params.company_code);
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const qs = query.toString();
  return apiFetch<ForecastListResponse>(`/forecasts${qs ? `?${qs}` : ""}`);
}

export function fetchLatestPortfolio(): Promise<PortfolioResponse> {
  return apiFetch<PortfolioResponse>("/portfolio");
}

export function constructPortfolio(): Promise<PortfolioResponse> {
  return apiFetch<PortfolioResponse>("/portfolio/construct", { method: "POST" });
}
