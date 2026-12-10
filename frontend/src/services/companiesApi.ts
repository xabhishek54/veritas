import { apiFetch } from "./apiClient";
import type {
  CompanyDetail,
  CompanyListResponse,
  DatasetStatus,
  PriceSeriesResponse,
} from "../types/api";

export function fetchDatasetStatus(): Promise<DatasetStatus> {
  return apiFetch<DatasetStatus>("/dataset/status");
}

export function fetchCompanies(params?: {
  search?: string;
  limit?: number;
  offset?: number;
}): Promise<CompanyListResponse> {
  const query = new URLSearchParams();
  if (params?.search) query.set("search", params.search);
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  if (params?.offset !== undefined) query.set("offset", String(params.offset));
  const qs = query.toString();
  return apiFetch<CompanyListResponse>(`/companies${qs ? `?${qs}` : ""}`);
}

export function fetchCompanyDetail(companyCode: string): Promise<CompanyDetail> {
  return apiFetch<CompanyDetail>(`/companies/${encodeURIComponent(companyCode)}`);
}

export function fetchCompanyPrices(companyCode: string): Promise<PriceSeriesResponse> {
  return apiFetch<PriceSeriesResponse>(`/companies/${encodeURIComponent(companyCode)}/prices`);
}
