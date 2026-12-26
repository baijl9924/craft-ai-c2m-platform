export type WorkflowTab =
  | "workstation"
  | "patterns"
  | "manufacturability"
  | "orders"
  | "enterprise"
  | "growth"
  | "ip";

export interface HealthResponse {
  status: string;
  version: string;
  industries_loaded: string[];
}

export interface AppliedPatternMeta {
  id: number;
  code: string;
  name: string;
  authorization_source: string;
  usage_scope: string;
  folklore_disclaimer: string;
}

export interface DesignConcept {
  id: number;
  concept_code: string;
  title: string;
  industry_cluster: string;
  prompt: string;
  base_form: string;
  material: string;
  reference_style: string;
  pattern_id: number | null;
  palette: string[];
  material_variants: Record<string, unknown>[];
  series_expansion: Record<string, unknown>[];
  svg_preview: string;
  created_at: string | null;
  applied_pattern?: AppliedPatternMeta;
  transfer_intensity?: number;
}

export interface CulturalPattern {
  id: number;
  code: string;
  name: string;
  name_zh: string;
  industry_cluster: string;
  motif_tags: string[];
  colors: string[];
  style_description: string;
  svg_preview: string;
  authorization_source: string;
  usage_scope: string;
  provenance_note: string;
  folklore_disclaimer: string;
  license_verified: boolean;
  created_at: string | null;
}

export interface LicensingPolicyOption {
  label: string;
  description: string;
  requires_attribution?: boolean;
  requires_folklore_disclaimer?: boolean;
  derivatives_allowed?: boolean;
}

export interface LicensingPolicy {
  version: string;
  policy_owner: string;
  mandatory_fields: string[];
  folklore_disclaimer: string;
  allowed_authorization_sources: Record<string, LicensingPolicyOption>;
  allowed_usage_scopes: Record<string, LicensingPolicyOption>;
  prohibited_sources: string[];
}

export interface CraftViolation {
  rule_id: string;
  rule_name: string;
  category: string;
  severity: "critical" | "major" | string;
  where: string;
  reason: string;
  measured_value: unknown;
  threshold: unknown;
}

export interface CraftModification {
  rule_id: string;
  priority: "required" | "recommended" | string;
  where: string;
  action: string;
}

export interface EquipmentCheck {
  rule_id: string;
  rule_name: string;
  studio_id: string;
  studio_name: string;
  concept_field: string;
  measured_value: unknown;
  equipment_limit: unknown;
  passed: boolean;
}

export interface ManufacturabilityAssessment {
  id: number;
  concept_id: number | null;
  concept_name: string;
  industry_cluster: string;
  studio_id: string;
  studio_name?: string;
  specs: Record<string, unknown>;
  verdict: "manufacturable" | "needs_revision" | "not_manufacturable" | string;
  effective_verdict: string;
  review_stage: string;
  summary?: string;
  violations: CraftViolation[];
  modifications: CraftModification[];
  equipment_checks: EquipmentCheck[];
  artisan_reviewer: string | null;
  artisan_verdict: string | null;
  artisan_notes: string | null;
  created_at: string | null;
  reviewed_at: string | null;
  disclaimer: string;
}

export interface StudioEquipmentProfile {
  studio_id: string;
  display_name: string;
  industry_cluster: string;
  region_code: string;
  capabilities: Record<string, unknown>;
}

export interface CraftRulesResponse {
  craft_rules: Record<string, { version: string; industry_cluster: string; default_studio_id: string; craft_domain_notes: string; rules: unknown[]; equipment_rules: unknown[] }>;
  equipment_capabilities: {
    version: string;
    studios: Record<string, StudioEquipmentProfile>;
  };
}

export interface BenchmarkItemResult {
  concept_id: string;
  name: string;
  industry_cluster: string;
  studio_id: string;
  is_counterexample: boolean;
  expected_verdict: string;
  actual_verdict: string;
  expected_violated_rules: string[];
  actual_violated_rules: string[];
  aligned: boolean;
  violations: CraftViolation[];
  modifications: CraftModification[];
  artisan_rationale: string;
}

export interface BenchmarkResponse {
  benchmark_version: string;
  total: number;
  matched: number;
  alignment_rate: number;
  counterexamples_total: number;
  counterexamples_detected: number;
  results: BenchmarkItemResult[];
}

export interface RevenueSplitPreview {
  designer_share_cents: number;
  factory_share_cents: number;
  ip_licensor_cents: number;
  platform_fee_cents: number;
  total_cents: number;
}

export interface CollectorArchive {
  edition_serial: string | null;
  edition_limit: number | null;
  archive_hash: string | null;
  authenticity_record: string;
}

export interface OrderHistoryEvent {
  from_status: string | null;
  to_status: string;
  timestamp: string;
  actor: string;
  notes: string;
}

export interface C2MOrder {
  id: number;
  order_number: string;
  co_creation_model: "designer_presale" | "consumer_custom" | "artist_factory_collab" | string;
  concept_id: number | null;
  concept_title: string;
  industry_cluster: string;
  buyer_alias: string;
  designer_alias: string;
  factory_id: string;
  factory_name: string;
  ip_licensor_alias: string;
  quantity: number;
  unit_price_cents: number;
  total_cents: number;
  currency: string;
  status: string;
  allowed_next_statuses: string[];
  edition_serial: string | null;
  edition_limit: number | null;
  collector_archive: CollectorArchive | null;
  delivery_sla_due: string | null;
  qc_score: number | null;
  qc_notes: string | null;
  tracking_code: string | null;
  refund_reason: string | null;
  dispute_reason: string | null;
  dispute_resolution: string | null;
  revenue_split_preview: RevenueSplitPreview;
  state_history: OrderHistoryEvent[];
  created_at: string | null;
  updated_at: string | null;
}

export interface LedgerEntry {
  id: number;
  transaction_group_id: string;
  entry_type: string;
  account_role: string;
  account_alias: string;
  debit_cents: number;
  credit_cents: number;
  currency: string;
  memo: string;
  created_at: string | null;
}

export interface OrderLedgerResponse {
  order_id: number;
  order_number: string;
  co_creation_model: string;
  order_status: string;
  currency: string;
  total_cents: number;
  designer_share_cents: number;
  factory_share_cents: number;
  ip_licensor_cents: number;
  platform_fee_cents: number;
  projected_split: RevenueSplitPreview;
  net_posted_by_role: Record<string, number>;
  is_settled: boolean;
  is_refunded: boolean;
  total_debits_cents: number;
  total_credits_cents: number;
  double_entry_balanced: boolean;
  entries: LedgerEntry[];
}

export interface PlatformLedgerSummary {
  total_orders: number;
  orders_by_status: Record<string, number>;
  gross_order_volume_cents: number;
  total_ledger_entries: number;
  total_debits_cents: number;
  total_credits_cents: number;
  double_entry_balanced: boolean;
  net_balances_by_role_cents: {
    designer_share_cents: number;
    factory_share_cents: number;
    ip_licensor_cents: number;
    platform_fee_cents: number;
  };
  refund_reversal_count: number;
}

export interface EnterpriseIndustrySummary {
  industry_id: string;
  display_name: string;
  display_name_zh: string;
  region_cluster: string;
  tagline: string;
  accent_color: string;
  agent_name: string;
  kb_count: number;
  workflow_count: number;
  showcase_count: number;
  config_file: string;
}

export interface EnterpriseKbEntry {
  id: string;
  title: string;
  category: string;
  tags: string[];
  citation_source: string;
  content: string;
}

export interface EnterpriseWorkflowDef {
  id: string;
  name: string;
  trigger: string;
  description: string;
  sla_minutes: number;
  steps: {
    step_no: number;
    action: string;
    owner: string;
    output_template: string;
  }[];
}

export interface EnterpriseWorkflowRun {
  id?: number;
  execution_id?: number;
  workflow_id: string;
  workflow_name: string;
  triggered_by: string;
  status: string;
  steps_executed: {
    step_no: number;
    action: string;
    owner: string;
    status: string;
    output: string;
  }[];
  created_at: string | null;
}

export interface EnterpriseOverview {
  industry_id: string;
  display_name: string;
  display_name_zh: string;
  region_cluster: string;
  tagline: string;
  accent_color: string;
  config_file: string;
  agent_profile: {
    name: string;
    role: string;
    tone: string;
    supported_languages: string[];
    escalation_policy: string;
  };
  knowledge_base: EnterpriseKbEntry[];
  workflows: EnterpriseWorkflowDef[];
  scenario_showcases: {
    id: string;
    title: string;
    pain_point: string;
    ai_solution: string;
    impact_metric: string;
  }[];
  kpi_metrics: {
    key: string;
    label: string;
    value: number;
    unit: string;
    delta_pct: number;
  }[];
  crm_summary: {
    configured_accounts: {
      account_id: string;
      company_alias: string;
      region: string;
      tier: string;
      annual_volume_usd: number;
      status: string;
    }[];
    live_inquiry_leads_count: number;
    high_intent_leads_count: number;
  };
  recent_workflow_runs: EnterpriseWorkflowRun[];
}

export interface EnterpriseAgentAnswer {
  industry_id: string;
  industry_display_name: string;
  agent_name: string;
  agent_role: string;
  question: string;
  language: string;
  answer: string;
  confidence: number;
  citations: {
    kb_id: string;
    title: string;
    category: string;
    citation_source: string;
    snippet: string;
    relevance_score: number;
  }[];
  config_source: string;
}

export interface GeneratedSitePage {
  language: string;
  locale: string;
  url: string;
  content: {
    brand_alias: string;
    hero_title: string;
    hero_subtitle: string;
    craft_story: string;
    cta_primary: string;
    faq: { question: string; answer: string }[];
    products: {
      sku: string;
      name: string;
      price_cents: number;
      currency: string;
      description: string;
    }[];
  };
  seo: {
    title: string;
    meta_description: string;
    canonical_url: string;
    og_tags: Record<string, string>;
    hreflang_alternates: Record<string, string>;
    json_ld: {
      organization: Record<string, unknown>;
      products: Record<string, unknown>[];
    };
    head_html_snippet: string;
  };
}

export interface GeneratedSiteResponse {
  id: number;
  brand_alias: string;
  industry_cluster: string;
  domain_slug: string;
  languages: string[];
  pages: Record<string, GeneratedSitePage>;
  sitemap_xml: string;
  seo_audit: Record<string, unknown>;
  created_at: string | null;
}

export interface CrmLead {
  id: number;
  lead_code: string;
  buyer_alias: string;
  company_alias: string;
  country: string;
  language: string;
  industry_cluster: string;
  inquiry_text: string;
  estimated_order_cents: number;
  intent_score: number;
  intent_tier: "high" | "medium" | "low" | string;
  status: string;
  assigned_agent: string;
  followup_task: Record<string, unknown>;
  followup_history: {
    timestamp: string;
    channel: string;
    action_taken: string;
    notes?: string;
    status_after?: string;
    status?: string;
  }[];
  created_at: string | null;
  updated_at: string | null;
}

export interface IpCharacter {
  character_id: string;
  name_en: string;
  name_zh: string;
  archetype: string;
  signature_palette: string[];
  visual_traits: string;
  craft_merch_hooks: string[];
}

export interface IpVisualAsset {
  filename: string;
  format: string;
  size_bytes: number;
  url: string;
}

export interface IpCatalogResponse {
  ip_collection_title: string;
  folklore_disclaimer: string;
  characters: IpCharacter[];
  visual_assets: IpVisualAsset[];
  asset_manifest: Record<string, unknown> | null;
  storyboard: {
    episode_id?: string;
    title?: string;
    duration_seconds?: number;
    resolution?: string;
    fps?: number;
    scenes?: Record<string, unknown>[];
    shots?: Record<string, unknown>[];
  };
  storyboard_shot_count: number;
  content_review: {
    verdict?: string;
    approved_for_render?: boolean;
    review_gate?: string;
    watermark_label?: string;
    reviewer_note?: string;
    non_exclusive_heritage_notice?: string;
    checks?: {
      check_id: string;
      name: string;
      passed: boolean;
      details: string;
    }[];
  };
  sample_reel: {
    available: boolean;
    mp4_url: string;
    mp4_size_bytes: number;
    srt_available: boolean;
    srt_url: string;
  };
  licensing_and_merch_docs: {
    doc_id: string;
    filename: string;
    title: string;
    summary: string;
    exists_on_disk: boolean;
    excerpt: string;
  }[];
  pipeline_script_available: boolean;
  recent_pipeline_runs: {
    id: number;
    job_code: string;
    episode_title: string;
    trigger_mode: string;
    content_review_passed: boolean;
    status: string;
    created_at: string | null;
  }[];
}

export interface IpJobRunResponse {
  id: number;
  job_code: string;
  episode_title: string;
  trigger_mode: string;
  content_review_passed: boolean;
  status: string;
  pipeline_stages: {
    stage: string;
    status: string;
    detail: string;
  }[];
  output_artifacts: Record<string, unknown>;
  created_at: string | null;
}

export interface CompetitionTrack {
  track_id: string;
  title: string;
  prize_pool_usd: number;
  manufacturability_gate: string;
  commercial_handoff: string;
}

export interface CompetitionEntry {
  id: number;
  entry_code: string;
  track: string;
  title: string;
  designer_alias: string;
  country: string;
  concept_summary: string;
  specs: Record<string, unknown>;
  assessment_id: number | null;
  manufacturability_verdict: string | null;
  judge_score: number | null;
  judge_notes: string | null;
  status: string;
  promoted_order_id: number | null;
  created_at: string | null;
}

export interface AssessHandoff {
  conceptId?: number;
  conceptName: string;
  industryCluster: string;
}
