import { useEffect, useState } from "react";
import { CheckCircle2, Filter, PlusCircle, ShieldAlert, ShieldCheck, Wand2 } from "lucide-react";
import { ApiError, api } from "../api";
import {
  Badge,
  Card,
  SectionIntro,
  StatusBanner,
  clusterLabel,
  svgToDataUrl,
} from "../components/ui";
import type { CulturalPattern, LicensingPolicy } from "../types";

export function PatternsView({
  onUseForStyleTransfer,
}: {
  onUseForStyleTransfer: (patternId: number) => void;
}) {
  const [patterns, setPatterns] = useState<CulturalPattern[]>([]);
  const [policy, setPolicy] = useState<LicensingPolicy | null>(null);
  const [statusMsg, setStatusMsg] = useState<{ tone: "error" | "success" | "info"; text: string } | null>(null);
  const [busyIngest, setBusyIngest] = useState(false);

  // Multimodal Filter State
  const [query, setQuery] = useState("");
  const [filterCluster, setFilterCluster] = useState("");
  const [filterColor, setFilterColor] = useState("");
  const [filterScope, setFilterScope] = useState("");

  // Ingestion Form State (explicitly allows blank/prohibited selection to test HTTP 422 gate!)
  const [name, setName] = useState("Tidal Mist Gold Filigree Border");
  const [nameZh, setNameZh] = useState("潮雾金丝边饰纹");
  const [cluster, setCluster] = useState("gold_jewelry");
  const [motifTags, setMotifTags] = useState("wave, maritime, filigree");
  const [colors, setColors] = useState("#D4AF37, #1B3B4B, #F6E7C1");
  const [styleDesc, setStyleDesc] = useState(
    "Original coastal wave-mist trim calibrated for >= 0.85 mm lost-wax filigree casting."
  );
  const [authSource, setAuthSource] = useState("original_commissioned_work");
  const [usageScope, setUsageScope] = useState("commercial_c2m_jewelry");
  const [provenanceNote, setProvenanceNote] = useState(
    "Clean-room commissioned pattern with signed studio release."
  );

  const loadPatterns = async (filters?: {
    query?: string;
    industry_cluster?: string;
    color?: string;
    usage_scope?: string;
  }) => {
    try {
      const res = await api.listPatterns(filters);
      setPatterns(res.items);
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Failed to search cultural patterns.",
      });
    }
  };

  useEffect(() => {
    (async () => {
      try {
        const [patRes, polRes] = await Promise.all([api.listPatterns(), api.getLicensingPolicy()]);
        setPatterns(patRes.items);
        setPolicy(polRes);
      } catch (err) {
        setStatusMsg({
          tone: "error",
          text: err instanceof ApiError ? err.detail : "Failed to initialize Pattern Resource Library.",
        });
      }
    })();
  }, []);

  const handleFilterSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await loadPatterns({
      query: query.trim() || undefined,
      industry_cluster: filterCluster || undefined,
      color: filterColor.trim() || undefined,
      usage_scope: filterScope || undefined,
    });
  };

  const handleResetFilters = async () => {
    setQuery("");
    setFilterCluster("");
    setFilterColor("");
    setFilterScope("");
    await loadPatterns();
  };

  const submitIngest = async (overrideAuth?: string | null, overrideScope?: string | null) => {
    setBusyIngest(true);
    setStatusMsg(null);
    const resolvedAuth = overrideAuth !== undefined ? overrideAuth : authSource;
    const resolvedScope = overrideScope !== undefined ? overrideScope : usageScope;
    try {
      const created = await api.createPattern({
        name: name.trim(),
        name_zh: nameZh.trim(),
        industry_cluster: cluster,
        motif_tags: motifTags
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
        colors: colors
          .split(",")
          .map((c) => c.trim())
          .filter(Boolean),
        style_description: styleDesc.trim(),
        authorization_source: resolvedAuth ? resolvedAuth : null,
        usage_scope: resolvedScope ? resolvedScope : null,
        provenance_note: provenanceNote.trim(),
      });
      setPatterns((prev) => [...prev, created]);
      setStatusMsg({
        tone: "success",
        text: `Ingested verified pattern ${created.code} ("${created.name}") under ${created.authorization_source} / ${created.usage_scope}.`,
      });
    } catch (err) {
      if (err instanceof ApiError) {
        setStatusMsg({
          tone: "error",
          text: `HTTP ${err.status} Licensing Policy Rejection: ${err.detail}`,
        });
      } else {
        setStatusMsg({ tone: "error", text: "Pattern ingestion failed." });
      }
    } finally {
      setBusyIngest(false);
    }
  };

  const handleIngestForm = async (e: React.FormEvent) => {
    e.preventDefault();
    await submitIngest();
  };

  const allowedSources = Object.entries(policy?.allowed_authorization_sources ?? {});
  const allowedScopes = Object.entries(policy?.allowed_usage_scopes ?? {});

  return (
    <div className="space-y-6">
      <SectionIntro
        eyebrow="Module A2 · Compliance-Gated Motif Vault"
        title="Cultural Pattern Resource Library"
        subtitle="Search licensed regional craft motifs by keyword, industry cluster, hex color, and commercial usage scope. Every newly ingested pattern must pass strict YAML validation for authorization_source and usage_scope."
      />

      {policy?.folklore_disclaimer && (
        <div className="rounded-2xl border border-gold-400/60 bg-gold-100/70 px-4 py-3 text-xs leading-relaxed text-maritime-950">
          <span className="font-semibold text-gold-700">Public Cultural Heritage Policy: </span>
          {policy.folklore_disclaimer}
        </div>
      )}

      {statusMsg && (
        <StatusBanner
          tone={statusMsg.tone}
          message={statusMsg.text}
          onDismiss={() => setStatusMsg(null)}
        />
      )}

      {/* Multimodal Search Bar */}
      <Card className="p-4">
        <search>
          <form onSubmit={handleFilterSubmit} className="grid gap-3 md:grid-cols-12 md:items-end">
            <div className="md:col-span-4">
              <label htmlFor="pat-query" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Keyword / Motif / Tag Search
              </label>
              <input
                id="pat-query"
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="e.g. wave, filigree, cloud, lattice..."
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>
            <div className="md:col-span-2">
              <label htmlFor="pat-cluster" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Cluster
              </label>
              <select
                id="pat-cluster"
                value={filterCluster}
                onChange={(e) => setFilterCluster(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              >
                <option value="">All Clusters</option>
                <option value="gold_jewelry">Gold &amp; Jewelry</option>
                <option value="hardwood_furniture">Hardwood Furniture</option>
                <option value="footwear_apparel">Footwear &amp; Apparel</option>
              </select>
            </div>
            <div className="md:col-span-2">
              <label htmlFor="pat-color" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Hex Color Filter
              </label>
              <input
                id="pat-color"
                value={filterColor}
                onChange={(e) => setFilterColor(e.target.value)}
                placeholder="#D4AF37"
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 font-mono text-sm"
              />
            </div>
            <div className="md:col-span-2">
              <label htmlFor="pat-scope" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Usage Scope
              </label>
              <select
                id="pat-scope"
                value={filterScope}
                onChange={(e) => setFilterScope(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              >
                <option value="">All Scopes</option>
                {allowedScopes.map(([key, meta]) => (
                  <option key={key} value={key}>
                    {meta.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex gap-2 md:col-span-2">
              <button
                type="submit"
                className="inline-flex flex-1 items-center justify-center gap-1 rounded-xl bg-maritime-900 px-3 py-2 text-xs font-semibold text-ivory hover:bg-maritime-800"
              >
                <Filter className="h-3.5 w-3.5" aria-hidden="true" />
                Filter
              </button>
              <button
                type="button"
                onClick={handleResetFilters}
                className="rounded-xl border border-sand bg-ivory px-3 py-2 text-xs font-medium text-maritime-900 hover:bg-parchment"
              >
                Reset
              </button>
            </div>
          </form>
        </search>
      </Card>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Pattern Cards Grid */}
        <div className="space-y-4 lg:col-span-8">
          <div className="flex items-center justify-between">
            <h2 className="font-serif text-xl font-semibold text-maritime-950">
              Verified Pattern Catalog ({patterns.length})
            </h2>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            {patterns.map((p) => (
              <Card key={p.id} className="flex flex-col overflow-hidden">
                <div className="border-b border-sand bg-parchment/40 p-3">
                  <img
                    src={svgToDataUrl(p.svg_preview)}
                    alt={`Pattern swatch for ${p.name}`}
                    className="aspect-[6/5] w-full rounded-xl border border-sand bg-white object-contain"
                  />
                </div>
                <div className="flex flex-1 flex-col p-4">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-semibold text-maritime-700">{p.code}</span>
                    <Badge tone="jade">
                      <ShieldCheck className="h-3 w-3" aria-hidden="true" />
                      License Verified
                    </Badge>
                  </div>
                  <h3 className="mt-1 font-serif text-base font-semibold text-maritime-950">
                    {p.name}
                  </h3>
                  {p.name_zh && <p className="text-xs text-maritime-700">{p.name_zh}</p>}
                  <p className="mt-1.5 text-xs leading-relaxed text-maritime-800">
                    {p.style_description}
                  </p>

                  <div className="mt-2.5 flex flex-wrap gap-1">
                    {p.motif_tags.map((tag) => (
                      <span
                        key={`${p.id}-${tag}`}
                        className="rounded-md bg-parchment px-2 py-0.5 text-[11px] text-maritime-900"
                      >
                        #{tag}
                      </span>
                    ))}
                  </div>

                  <div className="mt-2.5 flex items-center gap-1.5">
                    {p.colors.map((hex) => (
                      <button
                        key={`${p.id}-${hex}`}
                        type="button"
                        title={`Filter by ${hex}`}
                        onClick={() => {
                          setFilterColor(hex);
                          void loadPatterns({ color: hex });
                        }}
                        className="h-4 w-4 rounded-full border border-maritime-900/20"
                        style={{ backgroundColor: hex }}
                      />
                    ))}
                    <span className="ml-auto text-[11px] text-maritime-700">
                      {clusterLabel(p.industry_cluster)}
                    </span>
                  </div>

                  <div className="mt-3 rounded-xl bg-ivory p-2.5 text-[11px] text-maritime-800">
                    <div>
                      <strong>Source:</strong> <code>{p.authorization_source}</code>
                    </div>
                    <div>
                      <strong>Scope:</strong> <code>{p.usage_scope}</code>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => onUseForStyleTransfer(p.id)}
                    className="mt-3 inline-flex items-center justify-center gap-1.5 rounded-xl border border-maritime-900/20 bg-maritime-100/70 px-3 py-2 text-xs font-semibold text-maritime-950 hover:bg-maritime-100"
                  >
                    <Wand2 className="h-3.5 w-3.5 text-gold-700" aria-hidden="true" />
                    Use in Style Transfer
                  </button>
                </div>
              </Card>
            ))}
          </div>
        </div>

        {/* Ingest Pattern Form with Strict Licensing Gate */}
        <Card className="h-fit p-5 lg:col-span-4">
          <div className="flex items-center justify-between gap-2">
            <h2 id="ingest-pattern-heading" className="font-serif text-lg font-semibold text-maritime-950">
              Ingest Cultural Pattern
            </h2>
            <Badge tone="gold">Mandatory Gate</Badge>
          </div>
          <p className="mt-1 text-xs text-maritime-800">
            Validated strictly against <code>config/licensing/allowed_scopes.yaml</code>. Missing or prohibited authorization fields return HTTP 422.
          </p>

          <form aria-labelledby="ingest-pattern-heading" onSubmit={handleIngestForm} className="mt-4 space-y-3">
            <div>
              <label htmlFor="ing-name" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Pattern Name (EN)
              </label>
              <input
                id="ing-name"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="ing-name-zh" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Chinese Name
                </label>
                <input
                  id="ing-name-zh"
                  value={nameZh}
                  onChange={(e) => setNameZh(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label htmlFor="ing-cluster" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Cluster
                </label>
                <select
                  id="ing-cluster"
                  value={cluster}
                  onChange={(e) => setCluster(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                >
                  <option value="gold_jewelry">Gold &amp; Jewelry</option>
                  <option value="hardwood_furniture">Hardwood Furniture</option>
                  <option value="footwear_apparel">Footwear &amp; Apparel</option>
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="ing-auth" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Authorization Source *
              </label>
              <select
                id="ing-auth"
                value={authSource}
                onChange={(e) => setAuthSource(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              >
                <option value="">-- Blank (Triggers HTTP 422) --</option>
                {allowedSources.map(([key, meta]) => (
                  <option key={key} value={key}>
                    {meta.label} ({key})
                  </option>
                ))}
                <option value="unverified_web_scrape">
                  [Prohibited Test] unverified_web_scrape
                </option>
              </select>
            </div>

            <div>
              <label htmlFor="ing-scope" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Commercial Usage Scope *
              </label>
              <select
                id="ing-scope"
                value={usageScope}
                onChange={(e) => setUsageScope(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              >
                <option value="">-- Blank (Triggers HTTP 422) --</option>
                {allowedScopes.map(([key, meta]) => (
                  <option key={key} value={key}>
                    {meta.label} ({key})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="ing-tags" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Motif Tags (comma-separated)
              </label>
              <input
                id="ing-tags"
                value={motifTags}
                onChange={(e) => setMotifTags(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label htmlFor="ing-colors" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Palette Hex Colors
              </label>
              <input
                id="ing-colors"
                value={colors}
                onChange={(e) => setColors(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 font-mono text-sm"
              />
            </div>

            <div>
              <label htmlFor="ing-desc" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Craft Style Description
              </label>
              <textarea
                id="ing-desc"
                rows={2}
                value={styleDesc}
                onChange={(e) => setStyleDesc(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label htmlFor="ing-prov" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Provenance Note
              </label>
              <input
                id="ing-prov"
                value={provenanceNote}
                onChange={(e) => setProvenanceNote(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>

            <div className="space-y-2 pt-1">
              <button
                type="submit"
                disabled={busyIngest}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-maritime-900 px-4 py-2.5 text-sm font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-60"
              >
                <PlusCircle className="h-4 w-4 text-gold-400" aria-hidden="true" />
                {busyIngest ? "Validating & Ingesting..." : "Ingest Verified Pattern"}
              </button>

              <button
                type="button"
                disabled={busyIngest}
                onClick={() => void submitIngest("", "")}
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-red-300 bg-red-50 px-3 py-2 text-xs font-semibold text-red-800 hover:bg-red-100 disabled:opacity-60"
              >
                <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                Test Missing License Gate (Expect HTTP 422)
              </button>
            </div>
          </form>

          {policy && (
            <div className="mt-4 border-t border-sand pt-3 text-[11px] text-maritime-700">
              <div className="flex items-center gap-1 font-semibold text-maritime-900">
                <CheckCircle2 className="h-3.5 w-3.5 text-jade-600" aria-hidden="true" />
                Active Policy Owner: {policy.policy_owner}
              </div>
              <p className="mt-1">
                Prohibited sources blocked automatically:{" "}
                <code>{policy.prohibited_sources.join(", ")}</code>
              </p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
