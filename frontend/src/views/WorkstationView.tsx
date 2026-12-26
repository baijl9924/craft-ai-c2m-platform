import { useEffect, useState } from "react";
import { ArrowUpRight, Layers, Palette, Sparkles, Wand2, Wrench } from "lucide-react";
import { ApiError, api } from "../api";
import {
  Badge,
  Card,
  SectionIntro,
  StatusBanner,
  clusterLabel,
  svgToDataUrl,
} from "../components/ui";
import type { AssessHandoff, CulturalPattern, DesignConcept } from "../types";

export function WorkstationView({
  preselectedPatternId,
  onClearPreselectedPattern,
  onAssessHandoff,
  onOrderHandoff,
}: {
  preselectedPatternId: number | null;
  onClearPreselectedPattern: () => void;
  onAssessHandoff: (handoff: AssessHandoff) => void;
  onOrderHandoff: (title: string, cluster: string) => void;
}) {
  const [concepts, setConcepts] = useState<DesignConcept[]>([]);
  const [patterns, setPatterns] = useState<CulturalPattern[]>([]);
  const [statusMsg, setStatusMsg] = useState<{ tone: "error" | "success" | "info"; text: string } | null>(null);
  const [busyGen, setBusyGen] = useState(false);
  const [busyTransfer, setBusyTransfer] = useState(false);

  // Concept Generator Form
  const [genCluster, setGenCluster] = useState("gold_jewelry");
  const [genTitle, setGenTitle] = useState("Harbor Dawn Filigree Medallion");
  const [genPrompt, setGenPrompt] = useState(
    "Openwork coastal wave 18K gold medallion inspired by heritage sea-lantern geometry"
  );
  const [genForm, setGenForm] = useState("pendant");
  const [genMaterial, setGenMaterial] = useState("18k_gold");
  const [genPatternId, setGenPatternId] = useState<string>("");

  // Style Transfer Form
  const [transferPatternId, setTransferPatternId] = useState<number>(1);
  const [transferForm, setTransferForm] = useState("ring");
  const [transferIntensity, setTransferIntensity] = useState(0.85);
  const [transferTitle, setTransferTitle] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const [conceptsRes, patternsRes] = await Promise.all([
          api.listConcepts(),
          api.listPatterns(),
        ]);
        setConcepts(conceptsRes.items);
        setPatterns(patternsRes.items);
        if (patternsRes.items.length > 0 && !preselectedPatternId) {
          setTransferPatternId(patternsRes.items[0].id);
        }
      } catch (err) {
        setStatusMsg({
          tone: "error",
          text: err instanceof ApiError ? err.detail : "Failed to load workstation concepts.",
        });
      }
    })();
  }, []);

  useEffect(() => {
    if (preselectedPatternId) {
      setTransferPatternId(preselectedPatternId);
      setGenPatternId(String(preselectedPatternId));
      setStatusMsg({
        tone: "info",
        text: `Loaded verified Pattern #${preselectedPatternId} from the Pattern Resource Library for Style Transfer.`,
      });
      onClearPreselectedPattern();
    }
  }, [preselectedPatternId, onClearPreselectedPattern]);

  const handleClusterChange = (nextCluster: string) => {
    setGenCluster(nextCluster);
    if (nextCluster === "hardwood_furniture") {
      setGenForm("tea_table");
      setGenMaterial("seasoned_rosewood");
    } else if (nextCluster === "footwear_apparel") {
      setGenForm("sneaker");
      setGenMaterial("recycled_jacquard_knit");
    } else {
      setGenForm("pendant");
      setGenMaterial("18k_gold");
    }
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusyGen(true);
    setStatusMsg(null);
    try {
      const created = await api.generateConcept({
        prompt: genPrompt.trim(),
        industry_cluster: genCluster,
        title: genTitle.trim() || undefined,
        base_form: genForm,
        material: genMaterial,
        pattern_id: genPatternId ? Number(genPatternId) : undefined,
      });
      setConcepts((prev) => [created, ...prev]);
      setStatusMsg({
        tone: "success",
        text: `Generated concept ${created.concept_code}: "${created.title}" with ${created.material_variants.length} material variants and ${created.series_expansion.length} series expansions.`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Concept generation failed.",
      });
    } finally {
      setBusyGen(false);
    }
  };

  const handleStyleTransfer = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusyTransfer(true);
    setStatusMsg(null);
    try {
      const created = await api.styleTransfer({
        pattern_id: transferPatternId,
        base_form: transferForm,
        title: transferTitle.trim() || undefined,
        intensity: transferIntensity,
      });
      setConcepts((prev) => [created, ...prev]);
      setTransferTitle("");
      setStatusMsg({
        tone: "success",
        text: `Style transfer completed (${created.concept_code}): applied pattern "${
          created.applied_pattern?.name ?? `#${transferPatternId}`
        }" onto ${created.base_form}.`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Style transfer failed.",
      });
    } finally {
      setBusyTransfer(false);
    }
  };

  return (
    <div className="space-y-6">
      <SectionIntro
        eyebrow="Module A1 · Generative Concept Studio & Style Transfer"
        title="AI Creative Workstation"
        subtitle="Draft craft concepts across regional clusters, transfer verified cultural patterns onto physical silhouettes, inspect material and series expansions, and hand off directly into YAML manufacturability checks or C2M pre-sale."
      />

      {statusMsg && (
        <StatusBanner
          tone={statusMsg.tone}
          message={statusMsg.text}
          onDismiss={() => setStatusMsg(null)}
        />
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Generate Concept Form */}
        <Card className="p-5 lg:col-span-7">
          <div className="flex items-center justify-between gap-2">
            <h2 id="gen-concept-heading" className="font-serif text-lg font-semibold text-maritime-950">
              Generate Craft Concept
            </h2>
            <Badge tone="gold">Deterministic SVG Studio</Badge>
          </div>

          <form aria-labelledby="gen-concept-heading" onSubmit={handleGenerate} className="mt-4 space-y-3.5">
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="ws-cluster" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Industry Cluster
                </label>
                <select
                  id="ws-cluster"
                  value={genCluster}
                  onChange={(e) => handleClusterChange(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                >
                  <option value="gold_jewelry">Gold &amp; Fine Jewelry</option>
                  <option value="hardwood_furniture">Classical Hardwood Furniture</option>
                  <option value="footwear_apparel">Footwear &amp; Apparel</option>
                </select>
              </div>
              <div>
                <label htmlFor="ws-title" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Concept Title
                </label>
                <input
                  id="ws-title"
                  value={genTitle}
                  onChange={(e) => setGenTitle(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div>
              <label htmlFor="ws-prompt" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Design Brief / Motif Prompt
              </label>
              <textarea
                id="ws-prompt"
                required
                minLength={3}
                rows={2}
                value={genPrompt}
                onChange={(e) => setGenPrompt(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              <div>
                <label htmlFor="ws-form" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Base Silhouette
                </label>
                <select
                  id="ws-form"
                  value={genForm}
                  onChange={(e) => setGenForm(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                >
                  <option value="pendant">Pendant</option>
                  <option value="ring">Signet Ring</option>
                  <option value="bangle">Open Cuff Bangle</option>
                  <option value="tea_table">Classical Tea Table</option>
                  <option value="chair">Scholar Chair</option>
                  <option value="cabinet">Lattice Cabinet</option>
                  <option value="sneaker">Jacquard Sneaker</option>
                </select>
              </div>
              <div>
                <label htmlFor="ws-material" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Primary Material
                </label>
                <input
                  id="ws-material"
                  value={genMaterial}
                  onChange={(e) => setGenMaterial(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label htmlFor="ws-pattern" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Optional Licensed Pattern
                </label>
                <select
                  id="ws-pattern"
                  value={genPatternId}
                  onChange={(e) => setGenPatternId(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                >
                  <option value="">None (Free-form motif)</option>
                  {patterns.map((p) => (
                    <option key={p.id} value={String(p.id)}>
                      {p.code} · {p.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <button
              type="submit"
              disabled={busyGen}
              className="inline-flex items-center gap-2 rounded-xl bg-maritime-900 px-4 py-2.5 text-sm font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4 text-gold-400" aria-hidden="true" />
              {busyGen ? "Generating Concept..." : "Generate Concept & Variants"}
            </button>
          </form>
        </Card>

        {/* Pattern Style Transfer Panel */}
        <Card className="p-5 lg:col-span-5">
          <div className="flex items-center justify-between gap-2">
            <h2 id="style-transfer-heading" className="font-serif text-lg font-semibold text-maritime-950">
              Pattern Style Transfer
            </h2>
            <Badge tone="jade">Licensed Motif Hook</Badge>
          </div>
          <p className="mt-1 text-xs text-maritime-800">
            Select a compliance-verified pattern from Module A2 and project its visual palette and motif structure onto a target craft form.
          </p>

          <form aria-labelledby="style-transfer-heading" onSubmit={handleStyleTransfer} className="mt-4 space-y-3.5">
            <div>
              <label htmlFor="st-pattern" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Verified Cultural Pattern
              </label>
              <select
                id="st-pattern"
                value={transferPatternId}
                onChange={(e) => setTransferPatternId(Number(e.target.value))}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              >
                {patterns.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.code} · {p.name} ({p.authorization_source})
                  </option>
                ))}
              </select>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="st-form" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Target Form
                </label>
                <select
                  id="st-form"
                  value={transferForm}
                  onChange={(e) => setTransferForm(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                >
                  <option value="pendant">Filigree Pendant</option>
                  <option value="ring">Signet Ring</option>
                  <option value="bangle">Open Cuff Bangle</option>
                  <option value="tea_table">Tea Table</option>
                  <option value="chair">Scholar Chair</option>
                  <option value="cabinet">Display Cabinet</option>
                  <option value="sneaker">Jacquard Sneaker</option>
                </select>
              </div>
              <div>
                <label htmlFor="st-intensity" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Transfer Intensity ({Math.round(transferIntensity * 100)}%)
                </label>
                <input
                  id="st-intensity"
                  type="range"
                  min="0.1"
                  max="1.0"
                  step="0.05"
                  value={transferIntensity}
                  onChange={(e) => setTransferIntensity(Number(e.target.value))}
                  className="mt-3 w-full accent-gold-600"
                />
              </div>
            </div>

            <div>
              <label htmlFor="st-title" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Custom Output Title (Optional)
              </label>
              <input
                id="st-title"
                value={transferTitle}
                onChange={(e) => setTransferTitle(e.target.value)}
                placeholder="Auto-named from pattern + silhouette if empty"
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={busyTransfer || patterns.length === 0}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gold-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-gold-700 disabled:opacity-60"
            >
              <Wand2 className="h-4 w-4" aria-hidden="true" />
              {busyTransfer ? "Transferring Style..." : "Apply Pattern Style Transfer"}
            </button>
          </form>
        </Card>
      </div>

      {/* Rendered SVG Concept Gallery */}
      <div>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-serif text-xl font-semibold text-maritime-950">
            Concept Gallery ({concepts.length})
          </h2>
          <span className="text-xs text-maritime-700">
            1-click handoff to Manufacturability Assessment or C2M Pre-Sale
          </span>
        </div>

        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
          {concepts.map((c) => (
            <Card key={c.id} className="flex flex-col overflow-hidden">
              <div className="border-b border-sand bg-parchment/50 p-3">
                <img
                  src={svgToDataUrl(c.svg_preview)}
                  alt={`Concept preview for ${c.title}`}
                  className="aspect-[16/10] w-full rounded-xl border border-sand bg-white object-contain"
                />
              </div>
              <div className="flex flex-1 flex-col p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-maritime-700">
                    {c.concept_code}
                  </span>
                  <Badge tone={c.industry_cluster === "hardwood_furniture" ? "hardwood" : "gold"}>
                    {clusterLabel(c.industry_cluster)}
                  </Badge>
                </div>
                <h3 className="mt-1.5 font-serif text-lg font-semibold text-maritime-950">
                  {c.title}
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-maritime-800">{c.prompt}</p>

                <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
                  <span className="inline-flex items-center gap-1 rounded-lg bg-ivory px-2 py-1 text-maritime-800">
                    <Layers className="h-3.5 w-3.5 text-gold-700" aria-hidden="true" />
                    {c.base_form} · {c.material}
                  </span>
                  <div className="inline-flex items-center gap-1" aria-label="Color palette">
                    <Palette className="h-3.5 w-3.5 text-maritime-700" aria-hidden="true" />
                    {c.palette.map((hex) => (
                      <span
                        key={`${c.id}-${hex}`}
                        title={hex}
                        className="h-4 w-4 rounded-full border border-maritime-900/20"
                        style={{ backgroundColor: hex }}
                      />
                    ))}
                  </div>
                </div>

                {c.material_variants.length > 0 && (
                  <div className="mt-3 border-t border-sand/70 pt-2.5 text-[11px] text-maritime-800">
                    <span className="font-semibold text-maritime-950">Material Variants: </span>
                    {c.material_variants
                      .map((v) => `${String(v.material ?? "")} (${String(v.finish ?? "")})`)
                      .join(" · ")}
                  </div>
                )}

                {c.series_expansion.length > 0 && (
                  <div className="mt-1.5 text-[11px] text-maritime-700">
                    <span className="font-semibold text-maritime-950">Series Expansion: </span>
                    {c.series_expansion
                      .map((s) => String(s.series_title ?? s.item ?? s.base_form ?? ""))
                      .join(" · ")}
                  </div>
                )}

                <div className="mt-4 flex flex-wrap gap-2 border-t border-sand pt-3">
                  <button
                    type="button"
                    onClick={() =>
                      onAssessHandoff({
                        conceptId: c.id,
                        conceptName: c.title,
                        industryCluster: c.industry_cluster,
                      })
                    }
                    className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-maritime-900 px-3 py-2 text-xs font-semibold text-ivory hover:bg-maritime-800"
                  >
                    <Wrench className="h-3.5 w-3.5 text-gold-400" aria-hidden="true" />
                    Assess Manufacturability
                  </button>
                  <button
                    type="button"
                    onClick={() => onOrderHandoff(c.title, c.industry_cluster)}
                    className="inline-flex items-center justify-center gap-1 rounded-xl border border-sand bg-ivory px-3 py-2 text-xs font-semibold text-maritime-950 hover:bg-parchment"
                  >
                    C2M Order
                    <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
