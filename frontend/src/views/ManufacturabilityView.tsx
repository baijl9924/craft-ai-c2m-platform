import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Award,
  CheckCircle2,
  ClipboardCheck,
  Factory,
  Play,
  ShieldAlert,
  Wrench,
} from "lucide-react";
import { ApiError, api } from "../api";
import { Badge, Card, SectionIntro, StatusBanner, VerdictBadge, clusterLabel } from "../components/ui";
import type {
  AssessHandoff,
  BenchmarkResponse,
  CraftRulesResponse,
  ManufacturabilityAssessment,
} from "../types";

const DEFAULT_JEWELRY_SPECS = {
  alloy: "18k_gold",
  wall_thickness_mm: 1.1,
  stone_carat: 0.4,
  prong_count: 4,
  undercut_angle_deg: 32.0,
  filigree_span_mm: 6.5,
  hallmark_area_mm2: 6.0,
  chasing_relief_depth_mm: 0.4,
  min_feature_mm: 0.25,
  max_dimension_mm: 38.0,
  requires_laser_welding: true,
};

const UNSAFE_JEWELRY_SPECS = {
  alloy: "24k_gold",
  wall_thickness_mm: 0.3,
  stone_carat: 0.0,
  prong_count: 0,
  undercut_angle_deg: 28.0,
  filigree_span_mm: 16.5,
  hallmark_area_mm2: 5.5,
  chasing_relief_depth_mm: 0.12,
  min_feature_mm: 0.08,
  max_dimension_mm: 68.0,
  requires_laser_welding: false,
};

const DEFAULT_HARDWOOD_SPECS = {
  tenon_depth_ratio: 0.65,
  moisture_content_pct: 10.2,
  overhang_cantilever_ratio: 0.18,
  cross_grain_carving: false,
  carving_relief_depth_mm: 9.0,
  kiln_dried: true,
  timber_oil_content: "high",
  finish_type: "natural_raw_lacquer",
  required_cnc_axes: 3,
  hand_carving_fallback: true,
  max_component_length_mm: 1680.0,
};

const UNSAFE_HARDWOOD_SPECS = {
  tenon_depth_ratio: 0.6,
  moisture_content_pct: 18.5,
  overhang_cantilever_ratio: 0.48,
  cross_grain_carving: false,
  carving_relief_depth_mm: 5.0,
  kiln_dried: true,
  timber_oil_content: "medium",
  finish_type: "tung_oil_wax",
  required_cnc_axes: 3,
  hand_carving_fallback: true,
  max_component_length_mm: 3100.0,
};

export function ManufacturabilityView({
  handoff,
  onClearHandoff,
}: {
  handoff: AssessHandoff | null;
  onClearHandoff: () => void;
}) {
  const [rulesMeta, setRulesMeta] = useState<CraftRulesResponse | null>(null);
  const [assessments, setAssessments] = useState<ManufacturabilityAssessment[]>([]);
  const [activeAssessment, setActiveAssessment] = useState<ManufacturabilityAssessment | null>(null);
  const [benchmark, setBenchmark] = useState<BenchmarkResponse | null>(null);
  const [statusMsg, setStatusMsg] = useState<{ tone: "error" | "success" | "info"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [benchmarkBusy, setBenchmarkBusy] = useState(false);

  // Interactive Assessment Form State
  const [conceptName, setConceptName] = useState("Sea-Wave Filigree 18K Gold Pendant");
  const [conceptId, setConceptId] = useState<number | null>(null);
  const [cluster, setCluster] = useState<"gold_jewelry" | "hardwood_furniture">("gold_jewelry");
  const [studioId, setStudioId] = useState("studio_gold_alpha");
  const [jwlSpecs, setJwlSpecs] = useState(DEFAULT_JEWELRY_SPECS);
  const [hwdSpecs, setHwdSpecs] = useState(DEFAULT_HARDWOOD_SPECS);

  // Tier-2 Artisan Review Form State
  const [reviewerAlias, setReviewerAlias] = useState("Master Lin (Anonymized Goldsmith)");
  const [reviewDecision, setReviewDecision] = useState<"confirm" | "override">("confirm");
  const [artisanVerdict, setArtisanVerdict] = useState<"manufacturable" | "needs_revision" | "not_manufacturable">(
    "manufacturable"
  );
  const [artisanNotes, setArtisanNotes] = useState(
    "Verified physical tolerance margins against studio wax treeing and polishing floor."
  );

  const loadData = async () => {
    try {
      const [rulesRes, listRes] = await Promise.all([api.getCraftRules(), api.listAssessments()]);
      setRulesMeta(rulesRes);
      setAssessments(listRes.items);
      if (!activeAssessment && listRes.items.length > 0) {
        setActiveAssessment(listRes.items[0]);
      }
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Failed to load craft rules and assessments.",
      });
    }
  };

  useEffect(() => {
    void loadData();
  }, []);

  useEffect(() => {
    if (handoff) {
      setConceptName(handoff.conceptName);
      setConceptId(handoff.conceptId ?? null);
      if (handoff.industryCluster === "hardwood_furniture") {
        setCluster("hardwood_furniture");
        setStudioId("workshop_hardwood_beta");
      } else {
        setCluster("gold_jewelry");
        setStudioId("studio_gold_alpha");
      }
      setStatusMsg({
        tone: "info",
        text: `Loaded concept "${handoff.conceptName}" from AI Creative Workstation. Adjust craft parameters and run YAML manufacturability assessment.`,
      });
      onClearHandoff();
    }
  }, [handoff, onClearHandoff]);

  const studiosForCluster = Object.values(rulesMeta?.equipment_capabilities.studios ?? {}).filter(
    (s) => s.industry_cluster === cluster
  );

  const handleClusterSwitch = (next: "gold_jewelry" | "hardwood_furniture") => {
    setCluster(next);
    setStudioId(next === "gold_jewelry" ? "studio_gold_alpha" : "workshop_hardwood_beta");
  };

  const handleAssess = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setStatusMsg(null);
    try {
      const res = await api.assessConcept({
        concept_name: conceptName.trim(),
        industry_cluster: cluster,
        studio_id: studioId,
        concept_id: conceptId,
        specs: cluster === "gold_jewelry" ? jwlSpecs : hwdSpecs,
      });
      setActiveAssessment(res);
      setAssessments((prev) => [res, ...prev.filter((a) => a.id !== res.id)]);
      setStatusMsg({
        tone: res.verdict === "not_manufacturable" ? "error" : "success",
        text: `AI Preliminary Verdict for "${res.concept_name}": ${res.verdict.toUpperCase()} (${res.violations.length} rule flag(s)).`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Assessment request failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleRunBenchmark = async () => {
    setBenchmarkBusy(true);
    setStatusMsg(null);
    try {
      const res = await api.runBenchmark();
      setBenchmark(res);
      setStatusMsg({
        tone: "success",
        text: `10-Concept Craft Benchmark completed: ${res.matched}/${res.total} exact alignment (${Math.round(
          res.alignment_rate * 100
        )}%), ${res.counterexamples_detected}/${res.counterexamples_total} clearly non-manufacturable counterexamples caught.`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Benchmark execution failed.",
      });
    } finally {
      setBenchmarkBusy(false);
    }
  };

  const handleArtisanReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeAssessment) return;
    setBusy(true);
    setStatusMsg(null);
    try {
      const updated = await api.submitArtisanReview(activeAssessment.id, {
        reviewer_alias: reviewerAlias.trim(),
        decision: reviewDecision,
        artisan_verdict: reviewDecision === "override" ? artisanVerdict : undefined,
        notes: artisanNotes.trim(),
      });
      setActiveAssessment(updated);
      setAssessments((prev) => prev.map((a) => (a.id === updated.id ? updated : a)));
      setStatusMsg({
        tone: "success",
        text: `Tier-2 Artisan Review recorded (${updated.review_stage}) by ${updated.artisan_reviewer}.`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Artisan review submission failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <SectionIntro
        eyebrow="Module A3 · YAML Craft Rules & Equipment Capability Engine"
        title="Manufacturability Assessment Assistant"
        subtitle="Evaluate physical craft tolerances for gold jewelry and classical hardwood furniture against human-editable YAML rules, check studio equipment envelopes, run the 10-concept benchmark, and sign off via Two-Tier Master Artisan Review."
        rightSlot={
          <button
            type="button"
            onClick={handleRunBenchmark}
            disabled={benchmarkBusy}
            className="inline-flex items-center gap-2 rounded-xl bg-maritime-900 px-4 py-2.5 text-sm font-semibold text-ivory shadow-sm transition hover:bg-maritime-800 disabled:opacity-60"
          >
            <Play className="h-4 w-4 text-gold-400" aria-hidden="true" />
            {benchmarkBusy ? "Running Benchmark..." : "Run 10-Concept Benchmark (10/10)"}
          </button>
        }
      />

      {statusMsg && (
        <StatusBanner
          tone={statusMsg.tone}
          message={statusMsg.text}
          onDismiss={() => setStatusMsg(null)}
        />
      )}

      {/* 10-Concept Benchmark Results Panel */}
      {benchmark && (
        <Card className="p-5">
          <div className="flex flex-col gap-3 border-b border-sand pb-4 md:flex-row md:items-center md:justify-between">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <Award className="h-5 w-5 text-gold-600" aria-hidden="true" />
                <h2 className="font-serif text-xl font-semibold text-maritime-950">
                  10-Concept Manufacturability Benchmark Results
                </h2>
                <Badge tone="jade">
                  {benchmark.matched}/{benchmark.total} Aligned ({Math.round(benchmark.alignment_rate * 100)}%)
                </Badge>
                <Badge tone="crimson">
                  {benchmark.counterexamples_detected}/{benchmark.counterexamples_total} Counterexamples Blocked
                </Badge>
              </div>
              <p className="mt-1 text-xs text-maritime-800">
                Live evaluation of <code>config/craft_rules/benchmark_10_concepts.json</code> against{" "}
                <code>jewelry_rules.yaml</code>, <code>hardwood_rules.yaml</code>, and{" "}
                <code>equipment_capabilities.yaml</code>.
              </p>
            </div>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-label="10-Concept Benchmark Table"
            className="table-scroll-region mt-4"
          >
            <table className="craft-table text-left text-sm">
              <thead>
                <tr className="border-b border-sand text-xs uppercase tracking-wider text-maritime-800">
                  <th className="px-3 py-2.5">Concept</th>
                  <th className="px-3 py-2.5">Cluster / Studio</th>
                  <th className="px-3 py-2.5">Verdict</th>
                  <th className="px-3 py-2.5">Violated Rules &amp; Specific Reasons</th>
                  <th className="px-3 py-2.5">Recommended Modifications</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand/70">
                {benchmark.results.map((item) => (
                  <tr
                    key={item.concept_id}
                    className={item.is_counterexample ? "bg-red-50/40" : "bg-white"}
                  >
                    <td className="px-3 py-3 align-top">
                      <div className="font-mono text-xs font-semibold text-maritime-700">
                        {item.concept_id}
                      </div>
                      <div className="font-semibold text-maritime-950">{item.name}</div>
                      {item.is_counterexample && (
                        <span className="mt-1 inline-block rounded bg-red-100 px-1.5 py-0.5 text-[11px] font-semibold text-red-800">
                          Non-Manufacturable Counterexample
                        </span>
                      )}
                      <p className="mt-1 text-xs text-maritime-800/80">{item.artisan_rationale}</p>
                    </td>
                    <td className="px-3 py-3 align-top text-xs">
                      <div className="font-medium text-maritime-900">
                        {clusterLabel(item.industry_cluster)}
                      </div>
                      <div className="mt-0.5 font-mono text-maritime-700">{item.studio_id}</div>
                      <div className="mt-1">
                        {item.aligned ? (
                          <Badge tone="jade">Exact Match</Badge>
                        ) : (
                          <Badge tone="crimson">Mismatch</Badge>
                        )}
                      </div>
                    </td>
                    <td className="px-3 py-3 align-top">
                      <VerdictBadge verdict={item.actual_verdict} />
                      <div className="mt-1 font-mono text-[11px] text-maritime-700">
                        Expected: {item.expected_verdict}
                      </div>
                    </td>
                    <td className="px-3 py-3 align-top text-xs">
                      {item.violations.length === 0 ? (
                        <span className="text-jade-700">Zero craft or equipment violations.</span>
                      ) : (
                        <ul className="space-y-1.5">
                          {item.violations.map((v) => (
                            <li key={`${item.concept_id}-${v.rule_id}`} className="leading-snug">
                              <span className="font-mono font-semibold text-red-800">{v.rule_id}</span>{" "}
                              <span className="text-maritime-700">({v.where}):</span> {v.reason}
                            </li>
                          ))}
                        </ul>
                      )}
                    </td>
                    <td className="px-3 py-3 align-top text-xs">
                      {item.modifications.length === 0 ? (
                        <span className="text-maritime-700">Ready for Tier-2 artisan sign-off.</span>
                      ) : (
                        <ul className="space-y-1.5">
                          {item.modifications.map((m) => (
                            <li key={`${item.concept_id}-mod-${m.rule_id}`} className="leading-snug">
                              <span className="font-mono font-semibold text-maritime-900">
                                [{m.priority}]
                              </span>{" "}
                              {m.action}
                            </li>
                          ))}
                        </ul>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Interactive Assessment Form */}
        <Card className="p-5 lg:col-span-6">
          <div className="flex items-center justify-between gap-2">
            <h2 id="assess-form-heading" className="font-serif text-lg font-semibold text-maritime-950">
              Interactive Craft Tolerance Assessment
            </h2>
            <Badge tone="maritime">Tier 1: AI YAML Rule Engine</Badge>
          </div>

          <div className="mt-3 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => {
                handleClusterSwitch("gold_jewelry");
                setConceptName("Sea-Wave Filigree 18K Gold Pendant");
                setJwlSpecs(DEFAULT_JEWELRY_SPECS);
              }}
              className="rounded-lg border border-sand bg-ivory px-2.5 py-1 text-xs font-medium text-maritime-900 hover:bg-parchment"
            >
              Preset: Safe Gold Filigree
            </button>
            <button
              type="button"
              onClick={() => {
                handleClusterSwitch("gold_jewelry");
                setConceptName("Ultra-Thin Gossamer Coral Cuff (Counterexample)");
                setJwlSpecs(UNSAFE_JEWELRY_SPECS);
              }}
              className="rounded-lg border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-medium text-red-800 hover:bg-red-100"
            >
              Preset: Unsafe 0.30mm Cuff
            </button>
            <button
              type="button"
              onClick={() => {
                handleClusterSwitch("hardwood_furniture");
                setConceptName("Ming-Style Coastal Cloud Tea Table");
                setHwdSpecs(DEFAULT_HARDWOOD_SPECS);
              }}
              className="rounded-lg border border-sand bg-ivory px-2.5 py-1 text-xs font-medium text-maritime-900 hover:bg-parchment"
            >
              Preset: Safe Ming Tea Table
            </button>
            <button
              type="button"
              onClick={() => {
                handleClusterSwitch("hardwood_furniture");
                setConceptName("Extreme Cantilever Green-Wood Console (Counterexample)");
                setHwdSpecs(UNSAFE_HARDWOOD_SPECS);
              }}
              className="rounded-lg border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-medium text-red-800 hover:bg-red-100"
            >
              Preset: Unsafe Wet-Wood Console
            </button>
          </div>

          <form aria-labelledby="assess-form-heading" onSubmit={handleAssess} className="mt-4 space-y-4">
            <div>
              <label htmlFor="assess-concept-name" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Concept Name
              </label>
              <input
                id="assess-concept-name"
                name="concept_name"
                required
                value={conceptName}
                onChange={(e) => setConceptName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm text-maritime-950"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="assess-cluster" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Craft Industry Cluster
                </label>
                <select
                  id="assess-cluster"
                  name="industry_cluster"
                  value={cluster}
                  onChange={(e) =>
                    handleClusterSwitch(e.target.value as "gold_jewelry" | "hardwood_furniture")
                  }
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm text-maritime-950"
                >
                  <option value="gold_jewelry">Gold &amp; Fine Jewelry (jewelry_rules.yaml)</option>
                  <option value="hardwood_furniture">Classical Hardwood Furniture (hardwood_rules.yaml)</option>
                </select>
              </div>
              <div>
                <label htmlFor="assess-studio" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Target Equipment Profile
                </label>
                <select
                  id="assess-studio"
                  name="studio_id"
                  value={studioId}
                  onChange={(e) => setStudioId(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm text-maritime-950"
                >
                  {studiosForCluster.map((st) => (
                    <option key={st.studio_id} value={st.studio_id}>
                      {st.display_name} ({st.studio_id})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {cluster === "gold_jewelry" ? (
              <fieldset className="rounded-xl border border-sand bg-ivory/60 p-3.5">
                <legend className="px-1.5 text-xs font-semibold uppercase tracking-wide text-gold-700">
                  Jewelry Physical Parameters
                </legend>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label htmlFor="jwl-wall" className="block text-xs font-medium text-maritime-800">
                      Wall Thickness (mm)
                    </label>
                    <input
                      id="jwl-wall"
                      type="number"
                      step="0.05"
                      value={jwlSpecs.wall_thickness_mm}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, wall_thickness_mm: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="jwl-filigree" className="block text-xs font-medium text-maritime-800">
                      Filigree Wire Span (mm)
                    </label>
                    <input
                      id="jwl-filigree"
                      type="number"
                      step="0.5"
                      value={jwlSpecs.filigree_span_mm}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, filigree_span_mm: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="jwl-stone" className="block text-xs font-medium text-maritime-800">
                      Center Stone (ct)
                    </label>
                    <input
                      id="jwl-stone"
                      type="number"
                      step="0.1"
                      value={jwlSpecs.stone_carat}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, stone_carat: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="jwl-prongs" className="block text-xs font-medium text-maritime-800">
                      Prong Count
                    </label>
                    <input
                      id="jwl-prongs"
                      type="number"
                      step="1"
                      value={jwlSpecs.prong_count}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, prong_count: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="jwl-undercut" className="block text-xs font-medium text-maritime-800">
                      Undercut Angle (deg)
                    </label>
                    <input
                      id="jwl-undercut"
                      type="number"
                      step="1"
                      value={jwlSpecs.undercut_angle_deg}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, undercut_angle_deg: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="jwl-hallmark" className="block text-xs font-medium text-maritime-800">
                      Hallmark Pad Area (mm²)
                    </label>
                    <input
                      id="jwl-hallmark"
                      type="number"
                      step="0.2"
                      value={jwlSpecs.hallmark_area_mm2}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, hallmark_area_mm2: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="jwl-chasing" className="block text-xs font-medium text-maritime-800">
                      Chasing Relief Depth (mm)
                    </label>
                    <input
                      id="jwl-chasing"
                      type="number"
                      step="0.05"
                      value={jwlSpecs.chasing_relief_depth_mm}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, chasing_relief_depth_mm: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="jwl-minfeat" className="block text-xs font-medium text-maritime-800">
                      Min Micro-Feature (mm)
                    </label>
                    <input
                      id="jwl-minfeat"
                      type="number"
                      step="0.02"
                      value={jwlSpecs.min_feature_mm}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, min_feature_mm: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="jwl-maxdim" className="block text-xs font-medium text-maritime-800">
                      Max Outer Dimension (mm)
                    </label>
                    <input
                      id="jwl-maxdim"
                      type="number"
                      step="1"
                      value={jwlSpecs.max_dimension_mm}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, max_dimension_mm: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div className="flex items-center gap-2 pt-5">
                    <input
                      id="jwl-laser"
                      type="checkbox"
                      checked={jwlSpecs.requires_laser_welding}
                      onChange={(e) =>
                        setJwlSpecs((s) => ({ ...s, requires_laser_welding: e.target.checked }))
                      }
                      className="h-4 w-4 accent-maritime-900"
                    />
                    <label htmlFor="jwl-laser" className="text-xs font-medium text-maritime-900">
                      Requires Laser Welding
                    </label>
                  </div>
                </div>
              </fieldset>
            ) : (
              <fieldset className="rounded-xl border border-sand bg-ivory/60 p-3.5">
                <legend className="px-1.5 text-xs font-semibold uppercase tracking-wide text-hardwood-700">
                  Classical Hardwood Parameters
                </legend>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label htmlFor="hwd-tenon" className="block text-xs font-medium text-maritime-800">
                      Tenon Depth Ratio (0.50-0.75 ideal)
                    </label>
                    <input
                      id="hwd-tenon"
                      type="number"
                      step="0.02"
                      value={hwdSpecs.tenon_depth_ratio}
                      onChange={(e) =>
                        setHwdSpecs((s) => ({ ...s, tenon_depth_ratio: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="hwd-emc" className="block text-xs font-medium text-maritime-800">
                      Timber Moisture EMC (%)
                    </label>
                    <input
                      id="hwd-emc"
                      type="number"
                      step="0.2"
                      value={hwdSpecs.moisture_content_pct}
                      onChange={(e) =>
                        setHwdSpecs((s) => ({ ...s, moisture_content_pct: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="hwd-cantilever" className="block text-xs font-medium text-maritime-800">
                      Cantilever Overhang Ratio
                    </label>
                    <input
                      id="hwd-cantilever"
                      type="number"
                      step="0.02"
                      value={hwdSpecs.overhang_cantilever_ratio}
                      onChange={(e) =>
                        setHwdSpecs((s) => ({ ...s, overhang_cantilever_ratio: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="hwd-relief" className="block text-xs font-medium text-maritime-800">
                      Carving Relief Depth (mm)
                    </label>
                    <input
                      id="hwd-relief"
                      type="number"
                      step="0.5"
                      value={hwdSpecs.carving_relief_depth_mm}
                      onChange={(e) =>
                        setHwdSpecs((s) => ({ ...s, carving_relief_depth_mm: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="hwd-len" className="block text-xs font-medium text-maritime-800">
                      Max Single-Board Length (mm)
                    </label>
                    <input
                      id="hwd-len"
                      type="number"
                      step="50"
                      value={hwdSpecs.max_component_length_mm}
                      onChange={(e) =>
                        setHwdSpecs((s) => ({ ...s, max_component_length_mm: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="hwd-cnc" className="block text-xs font-medium text-maritime-800">
                      Required CNC Axes
                    </label>
                    <input
                      id="hwd-cnc"
                      type="number"
                      step="1"
                      value={hwdSpecs.required_cnc_axes}
                      onChange={(e) =>
                        setHwdSpecs((s) => ({ ...s, required_cnc_axes: Number(e.target.value) }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm tabular-nums"
                    />
                  </div>
                  <div>
                    <label htmlFor="hwd-finish" className="block text-xs font-medium text-maritime-800">
                      Surface Finish Type
                    </label>
                    <select
                      id="hwd-finish"
                      value={hwdSpecs.finish_type}
                      onChange={(e) => setHwdSpecs((s) => ({ ...s, finish_type: e.target.value }))}
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm"
                    >
                      <option value="natural_raw_lacquer">Natural Raw Lacquer</option>
                      <option value="tung_oil_wax">Tung Oil &amp; Beeswax</option>
                      <option value="shellac_barrier">Shellac Barrier Coat</option>
                      <option value="water_based_poly">Water-Based Polyurethane</option>
                      <option value="pu_matte_seal">PU Matte Seal</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="hwd-oil" className="block text-xs font-medium text-maritime-800">
                      Timber Oil Content
                    </label>
                    <select
                      id="hwd-oil"
                      value={hwdSpecs.timber_oil_content}
                      onChange={(e) =>
                        setHwdSpecs((s) => ({ ...s, timber_oil_content: e.target.value }))
                      }
                      className="mt-1 w-full rounded-lg border border-sand bg-white px-2.5 py-1.5 text-sm"
                    >
                      <option value="high">High (Rosewood / Padauk)</option>
                      <option value="medium">Medium (Walnut / Teak)</option>
                      <option value="low">Low (Ash / Oak)</option>
                    </select>
                  </div>
                  <div className="flex items-center gap-2 pt-2">
                    <input
                      id="hwd-crossgrain"
                      type="checkbox"
                      checked={hwdSpecs.cross_grain_carving}
                      onChange={(e) =>
                        setHwdSpecs((s) => ({ ...s, cross_grain_carving: e.target.checked }))
                      }
                      className="h-4 w-4 accent-maritime-900"
                    />
                    <label htmlFor="hwd-crossgrain" className="text-xs font-medium text-maritime-900">
                      Cross-Grain Relief Carving
                    </label>
                  </div>
                  <div className="flex items-center gap-2 pt-2">
                    <input
                      id="hwd-kiln"
                      type="checkbox"
                      checked={hwdSpecs.kiln_dried}
                      onChange={(e) => setHwdSpecs((s) => ({ ...s, kiln_dried: e.target.checked }))}
                      className="h-4 w-4 accent-maritime-900"
                    />
                    <label htmlFor="hwd-kiln" className="text-xs font-medium text-maritime-900">
                      Kiln-Dried Timber Lot
                    </label>
                  </div>
                </div>
              </fieldset>
            )}

            <button
              type="submit"
              disabled={busy}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gold-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-gold-700 disabled:opacity-60"
            >
              <Wrench className="h-4 w-4" aria-hidden="true" />
              {busy ? "Evaluating Craft Rules..." : "Run YAML Manufacturability Assessment"}
            </button>
          </form>
        </Card>

        {/* Right: Active Verdict + Tier-2 Artisan Review */}
        <div className="space-y-6 lg:col-span-6">
          {activeAssessment ? (
            <Card className="p-5">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-sand pb-3">
                <div>
                  <p className="font-mono text-xs text-maritime-700">
                    Assessment #{activeAssessment.id} · Studio {activeAssessment.studio_id}
                  </p>
                  <h2 className="mt-0.5 font-serif text-lg font-semibold text-maritime-950">
                    {activeAssessment.concept_name}
                  </h2>
                </div>
                <div className="flex flex-col items-end gap-1">
                  <VerdictBadge verdict={activeAssessment.effective_verdict} />
                  <span className="text-[11px] font-medium uppercase tracking-wide text-maritime-700">
                    Stage: {activeAssessment.review_stage.replace("_", " ")}
                  </span>
                </div>
              </div>

              {activeAssessment.summary && (
                <p className="mt-3 text-sm text-maritime-900">{activeAssessment.summary}</p>
              )}

              <div className="mt-3 rounded-xl border border-gold-400/50 bg-gold-100/70 px-3.5 py-2.5 text-xs text-maritime-900">
                {activeAssessment.disclaimer}
              </div>

              {/* Violations & Modifications */}
              <div className="mt-4 space-y-3">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Rule Violations ({activeAssessment.violations.length})
                </h3>
                {activeAssessment.violations.length === 0 ? (
                  <div className="flex items-center gap-2 rounded-xl border border-jade-600/30 bg-jade-100/60 px-3 py-2 text-xs text-jade-700">
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    All YAML craft rules and studio equipment capabilities passed.
                  </div>
                ) : (
                  <ul className="space-y-2">
                    {activeAssessment.violations.map((v) => (
                      <li
                        key={v.rule_id}
                        className={`rounded-xl border p-3 text-xs ${
                          v.severity === "critical"
                            ? "border-red-200 bg-red-50/70 text-red-950"
                            : "border-gold-400/50 bg-gold-100/50 text-maritime-950"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono font-semibold">
                            {v.rule_id} · {v.rule_name}
                          </span>
                          <Badge tone={v.severity === "critical" ? "crimson" : "gold"}>
                            {v.severity}
                          </Badge>
                        </div>
                        <p className="mt-1 font-medium text-maritime-800">Where: {v.where}</p>
                        <p className="mt-0.5 leading-relaxed">{v.reason}</p>
                      </li>
                    ))}
                  </ul>
                )}

                {activeAssessment.modifications.length > 0 && (
                  <>
                    <h3 className="pt-1 text-xs font-semibold uppercase tracking-wide text-maritime-800">
                      Suggested Engineering Modifications
                    </h3>
                    <ul className="space-y-1.5">
                      {activeAssessment.modifications.map((m) => (
                        <li
                          key={`mod-${m.rule_id}`}
                          className="rounded-xl border border-sand bg-ivory px-3 py-2 text-xs text-maritime-900"
                        >
                          <span className="font-mono font-semibold text-gold-700">
                            [{m.priority}] {m.rule_id}
                          </span>{" "}
                          — {m.action}
                        </li>
                      ))}
                    </ul>
                  </>
                )}

                {activeAssessment.equipment_checks.length > 0 && (
                  <>
                    <h3 className="pt-1 text-xs font-semibold uppercase tracking-wide text-maritime-800">
                      Studio Equipment Capability Checks
                    </h3>
                    <div className="grid gap-2 sm:grid-cols-2">
                      {activeAssessment.equipment_checks.map((ec) => (
                        <div
                          key={ec.rule_id}
                          className="flex items-center justify-between rounded-xl border border-sand bg-ivory px-3 py-2 text-xs"
                        >
                          <div>
                            <div className="font-medium text-maritime-950">{ec.rule_name}</div>
                            <div className="font-mono text-[11px] text-maritime-700">
                              Measured: {String(ec.measured_value)} / Limit: {String(ec.equipment_limit)}
                            </div>
                          </div>
                          {ec.passed ? (
                            <CheckCircle2 className="h-4 w-4 text-jade-600" aria-label="Passed" />
                          ) : (
                            <ShieldAlert className="h-4 w-4 text-red-700" aria-label="Failed" />
                          )}
                        </div>
                      ))}
                    </div>
                  </>
                )}
              </div>

              {/* Tier-2 Artisan Review Form */}
              <div className="mt-5 border-t border-sand pt-4">
                <div className="flex items-center gap-2">
                  <ClipboardCheck className="h-4 w-4 text-maritime-900" aria-hidden="true" />
                  <h3 id="artisan-review-heading" className="text-sm font-semibold text-maritime-950">
                    Tier-2 Master Artisan Review Sign-Off
                  </h3>
                </div>
                {activeAssessment.artisan_reviewer && (
                  <p className="mt-1.5 text-xs text-jade-700">
                    Last reviewed by <strong>{activeAssessment.artisan_reviewer}</strong> ({activeAssessment.review_stage}):{" "}
                    {activeAssessment.artisan_notes}
                  </p>
                )}

                <form
                  aria-labelledby="artisan-review-heading"
                  onSubmit={handleArtisanReview}
                  className="mt-3 space-y-3"
                >
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div>
                      <label htmlFor="artisan-reviewer" className="block text-xs font-medium text-maritime-800">
                        Artisan Reviewer Alias
                      </label>
                      <input
                        id="artisan-reviewer"
                        required
                        value={reviewerAlias}
                        onChange={(e) => setReviewerAlias(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-sand bg-ivory px-2.5 py-1.5 text-xs"
                      />
                    </div>
                    <div>
                      <label htmlFor="artisan-decision" className="block text-xs font-medium text-maritime-800">
                        Review Action
                      </label>
                      <select
                        id="artisan-decision"
                        value={reviewDecision}
                        onChange={(e) => setReviewDecision(e.target.value as "confirm" | "override")}
                        className="mt-1 w-full rounded-lg border border-sand bg-ivory px-2.5 py-1.5 text-xs"
                      >
                        <option value="confirm">Confirm AI Preliminary Verdict</option>
                        <option value="override">Override with Artisan Verdict</option>
                      </select>
                    </div>
                  </div>
                  {reviewDecision === "override" && (
                    <div>
                      <label htmlFor="artisan-verdict" className="block text-xs font-medium text-maritime-800">
                        Override Verdict
                      </label>
                      <select
                        id="artisan-verdict"
                        value={artisanVerdict}
                        onChange={(e) =>
                          setArtisanVerdict(
                            e.target.value as "manufacturable" | "needs_revision" | "not_manufacturable"
                          )
                        }
                        className="mt-1 w-full rounded-lg border border-sand bg-ivory px-2.5 py-1.5 text-xs"
                      >
                        <option value="manufacturable">Manufacturable</option>
                        <option value="needs_revision">Needs Revision</option>
                        <option value="not_manufacturable">Not Manufacturable</option>
                      </select>
                    </div>
                  )}
                  <div>
                    <label htmlFor="artisan-notes" className="block text-xs font-medium text-maritime-800">
                      Master Artisan Rationale
                    </label>
                    <textarea
                      id="artisan-notes"
                      rows={2}
                      value={artisanNotes}
                      onChange={(e) => setArtisanNotes(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-sand bg-ivory px-2.5 py-1.5 text-xs"
                    />
                  </div>
                  <button
                    type="submit"
                    disabled={busy}
                    className="inline-flex items-center gap-2 rounded-xl bg-maritime-900 px-3.5 py-2 text-xs font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-60"
                  >
                    <Factory className="h-3.5 w-3.5" aria-hidden="true" />
                    Record Tier-2 Artisan Decision
                  </button>
                </form>
              </div>
            </Card>
          ) : (
            <Card className="p-6 text-center text-sm text-maritime-700">
              Run an assessment on the left to inspect YAML rule checks.
            </Card>
          )}

          {/* Recent Assessments Selector */}
          <Card className="p-5">
            <h3 className="text-sm font-semibold text-maritime-950">
              Recent Manufacturability Assessments ({assessments.length})
            </h3>
            <div className="mt-3 space-y-2 max-h-60 overflow-y-auto pr-1">
              {assessments.map((a) => (
                <button
                  key={a.id}
                  type="button"
                  onClick={() => setActiveAssessment(a)}
                  className={`flex w-full items-center justify-between gap-2 rounded-xl border px-3 py-2 text-left text-xs transition ${
                    activeAssessment?.id === a.id
                      ? "border-maritime-900 bg-maritime-100/60"
                      : "border-sand bg-ivory hover:bg-parchment/70"
                  }`}
                >
                  <div>
                    <div className="font-semibold text-maritime-950">{a.concept_name}</div>
                    <div className="text-[11px] text-maritime-700">
                      #{a.id} · {a.studio_id} · {a.review_stage}
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5">
                    {a.violations.length > 0 && (
                      <span className="inline-flex items-center gap-0.5 text-[11px] text-red-700">
                        <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                        {a.violations.length}
                      </span>
                    )}
                    <VerdictBadge verdict={a.effective_verdict} />
                  </div>
                </button>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
