import { useEffect, useState } from "react";
import {
  BookOpen,
  Bot,
  CheckCircle2,
  FileCode2,
  Layers,
  Play,
  Send,
  TrendingUp,
} from "lucide-react";
import { ApiError, api } from "../api";
import { Badge, Card, SectionIntro, StatusBanner } from "../components/ui";
import type {
  EnterpriseAgentAnswer,
  EnterpriseIndustrySummary,
  EnterpriseOverview,
  EnterpriseWorkflowRun,
} from "../types";

const SAMPLE_QUESTIONS: Record<string, string[]> = {
  gold_jewelry: [
    "What is the minimum casting wall thickness and MOQ for 18K gold filigree orders?",
    "What hallmarking and export assay certificates are required for EU/Japan?",
  ],
  hardwood_furniture: [
    "What tenon depth ratio and kiln moisture EMC prevent cracking in overseas shipments?",
    "How do you handle high-oil rosewood finishes and ISPM-15 export crating?",
  ],
  footwear_apparel: [
    "What are the jacquard knit tolerances and flex-line sample lead times?",
    "How does micro-batch production handle regional textile patterns?",
  ],
};

export function EnterpriseView() {
  const [industries, setIndustries] = useState<EnterpriseIndustrySummary[]>([]);
  const [selectedIndustryId, setSelectedIndustryId] = useState<string>("");
  const [overview, setOverview] = useState<EnterpriseOverview | null>(null);
  const [question, setQuestion] = useState("");
  const [language, setLanguage] = useState("en");
  const [agentAnswer, setAgentAnswer] = useState<EnterpriseAgentAnswer | null>(null);
  const [lastWorkflowRun, setLastWorkflowRun] = useState<EnterpriseWorkflowRun | null>(null);
  const [busyQuery, setBusyQuery] = useState(false);
  const [busyWorkflow, setBusyWorkflow] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<{ tone: "error" | "success" | "info"; text: string } | null>(null);

  const loadOverview = async (industryId: string) => {
    setSelectedIndustryId(industryId);
    setAgentAnswer(null);
    setLastWorkflowRun(null);
    try {
      const ov = await api.getIndustryOverview(industryId);
      setOverview(ov);
      const suggested = SAMPLE_QUESTIONS[industryId]?.[0] ?? `Summarize craft quality and C2M workflow standards for ${ov.display_name}.`;
      setQuestion(suggested);
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : `Failed to load industry config "${industryId}".`,
      });
    }
  };

  useEffect(() => {
    (async () => {
      try {
        const res = await api.listIndustries();
        setIndustries(res.industries);
        if (res.industries.length > 0) {
          await loadOverview(res.industries[0].industry_id);
        }
      } catch (err) {
        setStatusMsg({
          tone: "error",
          text: err instanceof ApiError ? err.detail : "Failed to list industry YAML configs.",
        });
      }
    })();
  }, []);

  const handleQueryAgent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedIndustryId || !question.trim()) return;
    setBusyQuery(true);
    setStatusMsg(null);
    try {
      const res = await api.queryIndustryAgent(selectedIndustryId, {
        question: question.trim(),
        language,
      });
      setAgentAnswer(res);
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Industry agent query failed.",
      });
    } finally {
      setBusyQuery(false);
    }
  };

  const handleRunWorkflow = async (workflowId: string) => {
    if (!selectedIndustryId) return;
    setBusyWorkflow(workflowId);
    setStatusMsg(null);
    try {
      const res = await api.runIndustryWorkflow(selectedIndustryId, workflowId, {
        triggered_by: "enterprise_console",
        context: {
          concept_name: `${overview?.display_name ?? selectedIndustryId} Pilot Batch`,
          order_ref: "ORD-2026-0001",
          moq: 10,
        },
      });
      setLastWorkflowRun(res);
      const updated = await api.getIndustryOverview(selectedIndustryId);
      setOverview(updated);
      setStatusMsg({
        tone: "success",
        text: `Executed automated workflow "${res.workflow_name}" (${res.steps_executed.length} steps completed).`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Workflow execution failed.",
      });
    } finally {
      setBusyWorkflow(null);
    }
  };

  return (
    <div className="space-y-6">
      <SectionIntro
        eyebrow="Module B1 · Zero-Code Config-Driven Industry Switching"
        title="Enterprise AI Service Layer"
        subtitle="Switch dynamically across regional specialty industry profiles loaded straight from config/industries/*.yaml. Every industry loads its own Knowledge Base, Agent Persona, Automated Workflows, Scenario Showcases, KPIs, and CRM accounts with zero code duplication."
      />

      {statusMsg && (
        <StatusBanner
          tone={statusMsg.tone}
          message={statusMsg.text}
          onDismiss={() => setStatusMsg(null)}
        />
      )}

      {/* Live Config-Driven Industry Switcher */}
      <div className="grid gap-3 md:grid-cols-3" role="group" aria-label="Industry Profile Switcher">
        {industries.map((ind) => {
          const active = ind.industry_id === selectedIndustryId;
          return (
            <button
              key={ind.industry_id}
              type="button"
              aria-pressed={active}
              onClick={() => loadOverview(ind.industry_id)}
              className={`rounded-2xl border p-4 text-left transition ${
                active
                  ? "border-maritime-900 bg-maritime-900 text-ivory shadow-md"
                  : "border-sand bg-white text-maritime-950 hover:border-maritime-700/50 hover:bg-parchment/40"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide">
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: ind.accent_color }}
                    aria-hidden="true"
                  />
                  {ind.industry_id}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 font-mono text-[10px] ${
                    active ? "bg-white/15 text-gold-400" : "bg-parchment text-maritime-700"
                  }`}
                >
                  {ind.kb_count} KB · {ind.workflow_count} WF
                </span>
              </div>
              <div className="mt-2 font-serif text-lg font-semibold">{ind.display_name}</div>
              {ind.display_name_zh && (
                <div className={`text-xs ${active ? "text-ivory/80" : "text-maritime-700"}`}>
                  {ind.display_name_zh}
                </div>
              )}
              <p className={`mt-1.5 text-xs leading-relaxed ${active ? "text-ivory/85" : "text-maritime-800"}`}>
                {ind.tagline}
              </p>
              <div
                className={`mt-2 flex items-center gap-1 font-mono text-[10px] ${
                  active ? "text-gold-400" : "text-maritime-700"
                }`}
              >
                <FileCode2 className="h-3 w-3" aria-hidden="true" />
                {ind.config_file}
              </div>
            </button>
          );
        })}
      </div>

      {overview && (
        <>
          {/* KPI Strip */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {overview.kpi_metrics.map((kpi) => (
              <Card key={kpi.key} className="p-4">
                <p className="text-xs font-medium text-maritime-700">{kpi.label}</p>
                <div className="mt-1 flex items-baseline gap-1.5">
                  <span className="text-2xl font-bold tabular-nums text-maritime-950">
                    {kpi.value}
                  </span>
                  <span className="text-xs font-medium text-maritime-700">{kpi.unit}</span>
                </div>
                <p className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-jade-700 tabular-nums">
                  <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                  {kpi.delta_pct > 0 ? `+${kpi.delta_pct}%` : `${kpi.delta_pct}%`} vs baseline
                </p>
              </Card>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            {/* Interactive Industry Agent Q&A */}
            <Card className="p-5 lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sand pb-3">
                <div className="flex items-center gap-2">
                  <Bot className="h-5 w-5 text-gold-600" aria-hidden="true" />
                  <div>
                    <h2 id="agent-qa-heading" className="font-serif text-lg font-semibold text-maritime-950">
                      {overview.agent_profile.name}
                    </h2>
                    <p className="text-xs text-maritime-700">{overview.agent_profile.role}</p>
                  </div>
                </div>
                <Badge tone="maritime">{overview.config_file}</Badge>
              </div>

              <div className="mt-3 flex flex-wrap gap-1.5">
                {(SAMPLE_QUESTIONS[overview.industry_id] ?? []).map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => setQuestion(q)}
                    className="rounded-lg border border-sand bg-ivory px-2.5 py-1 text-left text-xs text-maritime-900 hover:bg-parchment"
                  >
                    {q}
                  </button>
                ))}
              </div>

              <form aria-labelledby="agent-qa-heading" onSubmit={handleQueryAgent} className="mt-3 space-y-3">
                <div className="flex flex-col gap-2 sm:flex-row">
                  <div className="flex-1">
                    <label htmlFor="enterprise-question" className="sr-only">
                      Ask Industry Agent
                    </label>
                    <input
                      id="enterprise-question"
                      required
                      value={question}
                      onChange={(e) => setQuestion(e.target.value)}
                      placeholder="Ask about craft tolerances, MOQ, finishes, or export compliance..."
                      className="w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                    />
                  </div>
                  <select
                    aria-label="Response language"
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    className="rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                  >
                    <option value="en">EN</option>
                    <option value="zh">ZH</option>
                    <option value="ja">JA</option>
                    <option value="es">ES</option>
                  </select>
                  <button
                    type="submit"
                    disabled={busyQuery}
                    className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-maritime-900 px-4 py-2 text-sm font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-60"
                  >
                    <Send className="h-4 w-4 text-gold-400" aria-hidden="true" />
                    {busyQuery ? "Querying..." : "Ask Agent"}
                  </button>
                </div>
              </form>

              {agentAnswer && (
                <div className="mt-4 space-y-3 rounded-2xl border border-sand bg-ivory p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase tracking-wide text-gold-700">
                      Grounded Response · {agentAnswer.agent_name}
                    </span>
                    <Badge tone="jade">
                      Confidence {Math.round(agentAnswer.confidence * 100)}%
                    </Badge>
                  </div>
                  <p className="text-sm leading-relaxed text-maritime-950">{agentAnswer.answer}</p>
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-maritime-800">
                      Retrieved Knowledge Base Citations ({agentAnswer.citations.length})
                    </p>
                    <ul className="mt-2 space-y-2">
                      {agentAnswer.citations.map((c) => (
                        <li key={c.kb_id} className="rounded-xl border border-sand bg-white p-3 text-xs">
                          <div className="flex flex-wrap items-center justify-between gap-1">
                            <span className="font-mono font-semibold text-maritime-900">
                              [{c.kb_id}] {c.title}
                            </span>
                            <span className="text-[11px] text-maritime-700">
                              {c.citation_source}
                            </span>
                          </div>
                          <p className="mt-1 leading-relaxed text-maritime-800">{c.snippet}</p>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}

              {/* Scenario Showcases */}
              <div className="mt-5 border-t border-sand pt-4">
                <h3 className="flex items-center gap-1.5 text-sm font-semibold text-maritime-950">
                  <Layers className="h-4 w-4 text-gold-600" aria-hidden="true" />
                  Industry AI Scenario Showcases
                </h3>
                <div className="mt-3 grid gap-3 sm:grid-cols-3">
                  {overview.scenario_showcases.map((sc) => (
                    <div key={sc.id} className="rounded-xl border border-sand bg-ivory p-3 text-xs">
                      <div className="font-mono text-[10px] text-gold-700">{sc.id}</div>
                      <div className="mt-0.5 font-semibold text-maritime-950">{sc.title}</div>
                      <p className="mt-1 text-maritime-800">{sc.ai_solution}</p>
                      <p className="mt-2 font-medium text-jade-700">{sc.impact_metric}</p>
                    </div>
                  ))}
                </div>
              </div>
            </Card>

            {/* Automated Workflows + KB */}
            <div className="space-y-6 lg:col-span-5">
              <Card className="p-5">
                <h2 className="font-serif text-lg font-semibold text-maritime-950">
                  1-Click Automated Workflows
                </h2>
                <div className="mt-3 space-y-3">
                  {overview.workflows.map((wf) => (
                    <div key={wf.id} className="rounded-xl border border-sand bg-ivory p-3.5">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="font-semibold text-sm text-maritime-950">{wf.name}</div>
                          <p className="mt-0.5 text-xs text-maritime-800">{wf.description}</p>
                          <p className="mt-1 font-mono text-[11px] text-maritime-700">
                            Trigger: {wf.trigger} · SLA {wf.sla_minutes}m
                          </p>
                        </div>
                        <button
                          type="button"
                          disabled={busyWorkflow === wf.id}
                          onClick={() => handleRunWorkflow(wf.id)}
                          className="inline-flex shrink-0 items-center gap-1 rounded-xl bg-gold-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-gold-700 disabled:opacity-60"
                        >
                          <Play className="h-3.5 w-3.5" aria-hidden="true" />
                          {busyWorkflow === wf.id ? "Running..." : "Run"}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>

                {lastWorkflowRun && (
                  <div className="mt-4 rounded-xl border border-jade-600/35 bg-jade-100/50 p-3.5 text-xs">
                    <div className="flex items-center justify-between gap-2 font-semibold text-jade-700">
                      <span className="inline-flex items-center gap-1">
                        <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                        Executed: {lastWorkflowRun.workflow_name}
                      </span>
                      <span className="font-mono">Run #{lastWorkflowRun.execution_id ?? lastWorkflowRun.id}</span>
                    </div>
                    <ol className="mt-2 space-y-1.5 text-maritime-900">
                      {lastWorkflowRun.steps_executed.map((st) => (
                        <li key={st.step_no}>
                          <strong>Step {st.step_no}</strong> ({st.owner}): {st.output}
                        </li>
                      ))}
                    </ol>
                  </div>
                )}
              </Card>

              <Card className="p-5">
                <h2 className="flex items-center gap-1.5 font-serif text-lg font-semibold text-maritime-950">
                  <BookOpen className="h-4 w-4 text-gold-600" aria-hidden="true" />
                  Industry Knowledge Base ({overview.knowledge_base.length})
                </h2>
                <div className="mt-3 space-y-2 max-h-72 overflow-y-auto pr-1">
                  {overview.knowledge_base.map((kb) => (
                    <div key={kb.id} className="rounded-xl border border-sand bg-ivory p-3 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono font-semibold text-maritime-900">{kb.id}</span>
                        <Badge tone="slate">{kb.category}</Badge>
                      </div>
                      <div className="mt-1 font-semibold text-maritime-950">{kb.title}</div>
                      <p className="mt-1 leading-relaxed text-maritime-800">{kb.content}</p>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
