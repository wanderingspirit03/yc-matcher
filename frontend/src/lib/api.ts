import { VCMatch } from "@/data/mockVCs";

export interface MatchApiFilters {
  stages?: string[] | null;
  geos?: string[] | null;
  keywords?: string[] | null;
}

export interface MatchApiResponse {
  matches: VCMatch[];
  filtersApplied: MatchApiFilters;
  emailsMarkdown?: string | null;
  workflowSummary?: string | null;
}

export interface MatchPayload {
  companyInfo: string;
  file?: File | null;
  filters?: MatchApiFilters | null;
}

export class ApiError extends Error {
  code?: string;
  status: number;
  details?: Record<string, unknown>;

  constructor(status: number, message: string, code?: string, details?: Record<string, unknown>) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "http://localhost:8001";

async function parseError(response: Response): Promise<ApiError> {
  let payload: any = null;
  try {
    payload = await response.json();
  } catch {
    // ignore
  }
  if (payload?.error) {
    return new ApiError(response.status, payload.error.message ?? "Request failed.", payload.error.code, payload.error.details ?? undefined);
  }
  return new ApiError(response.status, response.statusText || "Request failed.");
}

export async function fetchMatches({ companyInfo, file, filters }: MatchPayload): Promise<MatchApiResponse> {
  const endpoint = `${API_BASE_URL.replace(/\/$/, "")}/api/matches`;
  let response: Response;

  if (file) {
    const formData = new FormData();
    if (companyInfo) {
      formData.append("companyInfo", companyInfo);
    }
    formData.append("pitchDeck", file);
    if (filters) {
      formData.append("filters", JSON.stringify(filters));
    }
    response = await fetch(endpoint, {
      method: "POST",
      body: formData,
    });
  } else {
    const body: Record<string, unknown> = { companyInfo };
    if (filters) {
      body.filters = filters;
    }
    response = await fetch(endpoint, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(body),
    });
  }

  if (!response.ok) {
    throw await parseError(response);
  }

  const data = await response.json();
  return {
    matches: data.matches ?? [],
    filtersApplied: data.filtersApplied ?? {},
    emailsMarkdown: data.emailsMarkdown,
    workflowSummary: data.workflowSummary,
  };
}
