import { apiFetch } from "./apiClient";
import type {
  CreateResearchResponse,
  ResearchAgentsResponse,
  ResearchEvidenceResponse,
  ResearchReportResponse,
  ResearchRunListResponse,
  ResearchRunStatusResponse,
} from "../types/api";

export function startResearchRun(payload: {
  company_code: string;
  horizon_days?: number;
}): Promise<CreateResearchResponse> {
  return apiFetch<CreateResearchResponse>("/research", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchResearchRuns(params?: {
  company_code?: string;
  limit?: number;
}): Promise<ResearchRunListResponse> {
  const query = new URLSearchParams();
  if (params?.company_code) query.set("company_code", params.company_code);
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const qs = query.toString();
  return apiFetch<ResearchRunListResponse>(`/research${qs ? `?${qs}` : ""}`);
}

export function fetchResearchStatus(runId: string): Promise<ResearchRunStatusResponse> {
  return apiFetch<ResearchRunStatusResponse>(`/research/${encodeURIComponent(runId)}`);
}

export function fetchResearchReport(runId: string): Promise<ResearchReportResponse> {
  return apiFetch<ResearchReportResponse>(`/research/${encodeURIComponent(runId)}/report`);
}

export function fetchResearchEvidence(
  runId: string,
  params?: { status?: string; limit?: number }
): Promise<ResearchEvidenceResponse> {
  const query = new URLSearchParams();
  if (params?.status) query.set("status", params.status);
  if (params?.limit !== undefined) query.set("limit", String(params.limit));
  const qs = query.toString();
  return apiFetch<ResearchEvidenceResponse>(
    `/research/${encodeURIComponent(runId)}/evidence${qs ? `?${qs}` : ""}`
  );
}

export function fetchResearchAgents(runId: string): Promise<ResearchAgentsResponse> {
  return apiFetch<ResearchAgentsResponse>(`/research/${encodeURIComponent(runId)}/agents`);
}
