import type {
  BenchmarkResponse,
  C2MOrder,
  CompetitionEntry,
  CompetitionTrack,
  CraftRulesResponse,
  CrmLead,
  CulturalPattern,
  DesignConcept,
  EnterpriseAgentAnswer,
  EnterpriseIndustrySummary,
  EnterpriseOverview,
  EnterpriseWorkflowRun,
  GeneratedSiteResponse,
  HealthResponse,
  IpCatalogResponse,
  IpJobRunResponse,
  LicensingPolicy,
  ManufacturabilityAssessment,
  OrderLedgerResponse,
  PlatformLedgerSummary,
} from "./types";

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  const text = await res.text();
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = text;
    }
  }

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    if (parsed && typeof parsed === "object" && "detail" in parsed) {
      const d = (parsed as { detail: unknown }).detail;
      detail = typeof d === "string" ? d : JSON.stringify(d);
    } else if (typeof parsed === "string" && parsed.trim()) {
      detail = parsed;
    }
    throw new ApiError(res.status, detail);
  }

  return parsed as T;
}

export function formatCents(cents: number, currency = "USD"): string {
  const value = cents / 100;
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency,
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value);
  } catch {
    return `$${value.toFixed(2)}`;
  }
}

export const api = {
  health: () => requestJson<HealthResponse>("/api/v1/health"),

  // Module A1: AI Creative Workstation
  listConcepts: (industryCluster?: string) => {
    const qs = industryCluster ? `?industry_cluster=${encodeURIComponent(industryCluster)}` : "";
    return requestJson<{ total: number; items: DesignConcept[] }>(`/api/v1/workstation/concepts${qs}`);
  },
  generateConcept: (payload: {
    prompt: string;
    industry_cluster: string;
    title?: string;
    base_form?: string;
    material?: string;
    pattern_id?: number | null;
  }) =>
    requestJson<DesignConcept>("/api/v1/workstation/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  styleTransfer: (payload: {
    pattern_id: number;
    base_form: string;
    industry_cluster?: string;
    material?: string;
    title?: string;
    intensity: number;
  }) =>
    requestJson<DesignConcept>("/api/v1/workstation/style-transfer", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Module A2: Pattern Resource Library
  getLicensingPolicy: () => requestJson<LicensingPolicy>("/api/v1/patterns/licensing-policy"),
  listPatterns: (params?: {
    query?: string;
    industry_cluster?: string;
    color?: string;
    motif_tags?: string;
    usage_scope?: string;
  }) => {
    const sp = new URLSearchParams();
    if (params?.query) sp.set("query", params.query);
    if (params?.industry_cluster) sp.set("industry_cluster", params.industry_cluster);
    if (params?.color) sp.set("color", params.color);
    if (params?.motif_tags) sp.set("motif_tags", params.motif_tags);
    if (params?.usage_scope) sp.set("usage_scope", params.usage_scope);
    const qs = sp.toString() ? `?${sp.toString()}` : "";
    return requestJson<{ total: number; items: CulturalPattern[] }>(`/api/v1/patterns${qs}`);
  },
  createPattern: (payload: {
    name: string;
    name_zh?: string;
    industry_cluster: string;
    motif_tags: string[];
    colors: string[];
    style_description: string;
    authorization_source?: string | null;
    usage_scope?: string | null;
    provenance_note?: string;
  }) =>
    requestJson<CulturalPattern>("/api/v1/patterns", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Module A3: Manufacturability Assistant
  getCraftRules: () => requestJson<CraftRulesResponse>("/api/v1/manufacturability/rules"),
  assessConcept: (payload: {
    concept_name: string;
    industry_cluster: string;
    studio_id?: string;
    concept_id?: number | null;
    specs: Record<string, unknown>;
  }) =>
    requestJson<ManufacturabilityAssessment>("/api/v1/manufacturability/assess", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listAssessments: () =>
    requestJson<{ total: number; items: ManufacturabilityAssessment[] }>("/api/v1/manufacturability/assessments"),
  submitArtisanReview: (
    assessmentId: number,
    payload: {
      reviewer_alias: string;
      decision: "confirm" | "override";
      artisan_verdict?: "manufacturable" | "needs_revision" | "not_manufacturable";
      notes: string;
    }
  ) =>
    requestJson<ManufacturabilityAssessment>(
      `/api/v1/manufacturability/assessments/${assessmentId}/artisan-review`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),
  runBenchmark: () =>
    requestJson<BenchmarkResponse>("/api/v1/manufacturability/benchmark", {
      method: "POST",
    }),

  // Module A4: C2M Orders & Double-Entry Ledger
  listOrders: () =>
    requestJson<{
      total: number;
      revenue_split_rules_pct: Record<string, Record<string, number>>;
      items: C2MOrder[];
    }>("/api/v1/orders"),
  createOrder: (payload: {
    co_creation_model: string;
    concept_title: string;
    industry_cluster: string;
    buyer_alias: string;
    unit_price_cents: number;
    quantity: number;
    concept_id?: number | null;
    designer_alias?: string;
    edition_limit?: number | null;
    delivery_sla_days?: number;
  }) =>
    requestJson<C2MOrder>("/api/v1/orders", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  transitionOrder: (
    orderId: number,
    payload: {
      target_status: string;
      actor?: string;
      notes?: string;
      qc_score?: number;
      qc_notes?: string;
      tracking_code?: string;
    }
  ) =>
    requestJson<C2MOrder>(`/api/v1/orders/${orderId}/transition`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  refundOrder: (
    orderId: number,
    payload: { actor?: string; reason: string; complete_immediately?: boolean }
  ) =>
    requestJson<C2MOrder>(`/api/v1/orders/${orderId}/refund`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  disputeOrder: (
    orderId: number,
    payload: { action: "open" | "resolve"; actor?: string; reason: string; resolution_notes?: string }
  ) =>
    requestJson<C2MOrder>(`/api/v1/orders/${orderId}/dispute`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getOrderLedger: (orderId: number) =>
    requestJson<OrderLedgerResponse>(`/api/v1/orders/${orderId}/ledger`),
  getLedgerSummary: () => requestJson<PlatformLedgerSummary>("/api/v1/ledger/summary"),

  // Module B1: Enterprise AI Service Layer
  listIndustries: () =>
    requestJson<{ total: number; industries: EnterpriseIndustrySummary[] }>("/api/v1/enterprise/industries"),
  getIndustryOverview: (industryId: string) =>
    requestJson<EnterpriseOverview>(`/api/v1/enterprise/${encodeURIComponent(industryId)}/overview`),
  queryIndustryAgent: (industryId: string, payload: { question: string; language: string }) =>
    requestJson<EnterpriseAgentAnswer>(
      `/api/v1/enterprise/${encodeURIComponent(industryId)}/agent/query`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),
  runIndustryWorkflow: (
    industryId: string,
    workflowId: string,
    payload: { triggered_by: string; context: Record<string, unknown> }
  ) =>
    requestJson<EnterpriseWorkflowRun>(
      `/api/v1/enterprise/${encodeURIComponent(industryId)}/workflows/${encodeURIComponent(workflowId)}/run`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  // Module B2: Global Growth Stack
  generateSite: (payload: {
    brand_alias: string;
    industry_cluster: string;
    domain_slug?: string;
    languages: string[];
  }) =>
    requestJson<GeneratedSiteResponse>("/api/v1/growth/sites/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  submitInquiry: (payload: {
    buyer_alias: string;
    company_alias: string;
    country: string;
    language: string;
    industry_cluster: string;
    inquiry_text: string;
    estimated_order_cents: number;
  }) =>
    requestJson<CrmLead>("/api/v1/growth/inquiries", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listCrmLeads: () => requestJson<{ total: number; items: CrmLead[] }>("/api/v1/growth/crm/leads"),
  logLeadFollowup: (
    leadId: number,
    payload: { action_taken: string; channel: string; notes: string; next_status: string }
  ) =>
    requestJson<CrmLead>(`/api/v1/growth/crm/leads/${leadId}/followup`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Module C: Cultural IP Studio
  getIpCatalog: () => requestJson<IpCatalogResponse>("/api/v1/ip/catalog"),
  runIpJob: (payload: { episode_title: string; execute_script: boolean }) =>
    requestJson<IpJobRunResponse>("/api/v1/ip/jobs/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Module D: Global Co-Creation Competition
  getCompetitionTracks: () =>
    requestJson<{ competition_name: string; tracks: CompetitionTrack[] }>("/api/v1/competition/tracks"),
  listCompetitionEntries: () =>
    requestJson<{ total: number; items: CompetitionEntry[] }>("/api/v1/competition/entries"),
  submitCompetitionEntry: (payload: {
    track: string;
    title: string;
    designer_alias: string;
    country: string;
    concept_summary: string;
    specs: Record<string, unknown>;
  }) =>
    requestJson<CompetitionEntry>("/api/v1/competition/entries", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  promoteCompetitionEntry: (
    entryId: number,
    payload: { buyer_alias: string; unit_price_cents: number; quantity: number; edition_limit: number }
  ) =>
    requestJson<{ entry: CompetitionEntry; promoted_order: Record<string, unknown> }>(
      `/api/v1/competition/entries/${entryId}/promote`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),
};
