import { useEffect, useState } from "react";
import { CheckCircle2, Code2, Globe2, MailCheck, Send, Sparkles } from "lucide-react";
import { ApiError, api, formatCents } from "../api";
import { Badge, Card, SectionIntro, StatusBanner, clusterLabel } from "../components/ui";
import type { CrmLead, GeneratedSiteResponse } from "../types";

const ALL_LANGS = [
  { code: "en", label: "English (EN)" },
  { code: "zh", label: "中文 (ZH)" },
  { code: "ja", label: "日本語 (JA)" },
  { code: "es", label: "Español (ES)" },
];

export function GrowthView() {
  const [site, setSite] = useState<GeneratedSiteResponse | null>(null);
  const [activeLang, setActiveLang] = useState("en");
  const [leads, setLeads] = useState<CrmLead[]>([]);
  const [statusMsg, setStatusMsg] = useState<{ tone: "error" | "success" | "info"; text: string } | null>(null);
  const [busySite, setBusySite] = useState(false);
  const [busyInquiry, setBusyInquiry] = useState(false);
  const [busyFollowupId, setBusyFollowupId] = useState<number | null>(null);

  // Site generator form
  const [brandAlias, setBrandAlias] = useState("Harbor Gold Filigree Atelier (Synthetic)");
  const [siteCluster, setSiteCluster] = useState("gold_jewelry");
  const [selectedLangs, setSelectedLangs] = useState<string[]>(["en", "zh", "ja", "es"]);

  // Buyer Inquiry form
  const [buyerAlias, setBuyerAlias] = useState("Claire Dubois (Synthetic)");
  const [companyAlias, setCompanyAlias] = useState("Atelier Mer Paris (Synthetic)");
  const [country, setCountry] = useState("France");
  const [inqLang, setInqLang] = useState("en");
  const [inqCluster, setInqCluster] = useState("gold_jewelry");
  const [estOrderUsd, setEstOrderUsd] = useState("12500");
  const [inquiryText, setInquiryText] = useState(
    "Requesting 18K coastal wave filigree pendant samples and MOQ 25 wholesale export quote with XRF assay certificates."
  );

  // Follow-up inline state per lead
  const [followupNotes, setFollowupNotes] = useState<Record<number, string>>({});
  const [followupNextStatus, setFollowupNextStatus] = useState<Record<number, string>>({});

  const loadLeads = async () => {
    try {
      const res = await api.listCrmLeads();
      setLeads(res.items);
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Failed to fetch CRM leads.",
      });
    }
  };

  useEffect(() => {
    void loadLeads();
  }, []);

  const toggleLang = (code: string) => {
    setSelectedLangs((prev) =>
      prev.includes(code)
        ? prev.length > 1
          ? prev.filter((l) => l !== code)
          : prev
        : [...prev, code]
    );
  };

  const handleGenerateSite = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusySite(true);
    setStatusMsg(null);
    try {
      const generated = await api.generateSite({
        brand_alias: brandAlias.trim(),
        industry_cluster: siteCluster,
        languages: selectedLangs,
      });
      setSite(generated);
      setActiveLang(generated.languages[0] ?? "en");
      setStatusMsg({
        tone: "success",
        text: `Generated multilingual storefront for "${generated.brand_alias}" (${generated.languages.join(
          ", "
        ).toUpperCase()}) with SEO JSON-LD, OpenGraph, hreflang alternates, and sitemap.xml.`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Multilingual storefront generation failed.",
      });
    } finally {
      setBusySite(false);
    }
  };

  const handleSubmitInquiry = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusyInquiry(true);
    setStatusMsg(null);
    try {
      const usdVal = Number.parseFloat(estOrderUsd) || 0;
      const created = await api.submitInquiry({
        buyer_alias: buyerAlias.trim(),
        company_alias: companyAlias.trim(),
        country: country.trim(),
        language: inqLang,
        industry_cluster: inqCluster,
        inquiry_text: inquiryText.trim(),
        estimated_order_cents: Math.round(usdVal * 100),
      });
      setLeads((prev) => [created, ...prev]);
      setStatusMsg({
        tone: "success",
        text: `Inquiry logged as ${created.lead_code} · Intent Score ${created.intent_score}/99 (${created.intent_tier.toUpperCase()}) · Assigned to ${created.assigned_agent}.`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Buyer inquiry submission failed.",
      });
    } finally {
      setBusyInquiry(false);
    }
  };

  const handleLogFollowup = async (lead: CrmLead) => {
    setBusyFollowupId(lead.id);
    setStatusMsg(null);
    try {
      const nextStatus = followupNextStatus[lead.id] || "quoted";
      const note =
        followupNotes[lead.id]?.trim() ||
        `Sent localized ${lead.language.toUpperCase()} C2M quotation, MOQ sheet, and export dossier.`;
      const updated = await api.logLeadFollowup(lead.id, {
        action_taken: `Multilingual ${lead.language.toUpperCase()} buyer follow-up dispatched`,
        channel: "email",
        notes: note,
        next_status: nextStatus,
      });
      setLeads((prev) => prev.map((l) => (l.id === updated.id ? updated : l)));
      setStatusMsg({
        tone: "success",
        text: `Logged CRM follow-up on ${updated.lead_code}: status updated to "${updated.status}".`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Follow-up logging failed.",
      });
    } finally {
      setBusyFollowupId(null);
    }
  };

  const currentPage = site?.pages[activeLang] ?? null;

  return (
    <div className="space-y-6">
      <SectionIntro
        eyebrow="Module B2 · Multilingual Storefront, SEO & Cross-Border CRM"
        title="Global Growth Stack"
        subtitle="Generate localized independent storefronts in English, Chinese, Japanese, and Spanish with complete SEO metadata (OpenGraph, hreflang, Schema.org JSON-LD, sitemap.xml) and close the cross-border Buyer Inquiry -> Intent Scoring -> CRM Follow-Up loop."
      />

      {statusMsg && (
        <StatusBanner
          tone={statusMsg.tone}
          message={statusMsg.text}
          onDismiss={() => setStatusMsg(null)}
        />
      )}

      {/* Part 1: Multilingual Storefront & SEO Generator */}
      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sand pb-3">
          <div className="flex items-center gap-2">
            <Globe2 className="h-5 w-5 text-gold-600" aria-hidden="true" />
            <h2 id="site-gen-heading" className="font-serif text-xl font-semibold text-maritime-950">
              Multilingual Independent Site &amp; SEO Generator
            </h2>
          </div>
          <Badge tone="maritime">EN · ZH · JA · ES</Badge>
        </div>

        <form
          aria-labelledby="site-gen-heading"
          onSubmit={handleGenerateSite}
          className="mt-4 grid gap-4 lg:grid-cols-12 lg:items-end"
        >
          <div className="lg:col-span-4">
            <label htmlFor="site-brand" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
              Brand / Atelier Alias
            </label>
            <input
              id="site-brand"
              required
              value={brandAlias}
              onChange={(e) => setBrandAlias(e.target.value)}
              className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
            />
          </div>
          <div className="lg:col-span-3">
            <label htmlFor="site-cluster" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
              Industry Cluster
            </label>
            <select
              id="site-cluster"
              value={siteCluster}
              onChange={(e) => setSiteCluster(e.target.value)}
              className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
            >
              <option value="gold_jewelry">Gold &amp; Fine Jewelry</option>
              <option value="hardwood_furniture">Classical Hardwood Furniture</option>
            </select>
          </div>
          <div className="lg:col-span-3">
            <span className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
              Target Languages
            </span>
            <div className="mt-1.5 flex flex-wrap gap-2">
              {ALL_LANGS.map((lang) => (
                <label
                  key={lang.code}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-sand bg-ivory px-2.5 py-1.5 text-xs font-medium text-maritime-950"
                >
                  <input
                    type="checkbox"
                    checked={selectedLangs.includes(lang.code)}
                    onChange={() => toggleLang(lang.code)}
                    className="h-3.5 w-3.5 accent-maritime-900"
                  />
                  {lang.code.toUpperCase()}
                </label>
              ))}
            </div>
          </div>
          <div className="lg:col-span-2">
            <button
              type="submit"
              disabled={busySite}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-maritime-900 px-4 py-2.5 text-sm font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-60"
            >
              <Sparkles className="h-4 w-4 text-gold-400" aria-hidden="true" />
              {busySite ? "Generating..." : "Generate Site"}
            </button>
          </div>
        </form>

        {site && currentPage && (
          <div className="mt-5 space-y-4 border-t border-sand pt-4">
            {/* Live Language Tabs */}
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Generated Storefront Languages">
                {site.languages.map((lang) => (
                  <button
                    key={lang}
                    type="button"
                    role="tab"
                    aria-selected={activeLang === lang}
                    onClick={() => setActiveLang(lang)}
                    className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold uppercase transition ${
                      activeLang === lang
                        ? "bg-maritime-900 text-ivory"
                        : "border border-sand bg-ivory text-maritime-900 hover:bg-parchment"
                    }`}
                  >
                    {lang} ({site.pages[lang]?.locale})
                  </button>
                ))}
              </div>
              <Badge tone="jade">
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                SEO Audit Score: {String(site.seo_audit.seo_score ?? 100)}/100
              </Badge>
            </div>

            <div className="grid gap-4 lg:grid-cols-12">
              {/* Localized Storefront Preview */}
              <div className="rounded-2xl border border-sand bg-ivory p-4 lg:col-span-6">
                <p className="font-mono text-[11px] text-maritime-700">{currentPage.url}</p>
                <h3 className="mt-1 font-serif text-xl font-semibold text-maritime-950">
                  {currentPage.content.hero_title}
                </h3>
                <p className="mt-1.5 text-sm text-maritime-800">
                  {currentPage.content.hero_subtitle}
                </p>
                <p className="mt-2 rounded-xl bg-white p-3 text-xs leading-relaxed text-maritime-900">
                  {currentPage.content.craft_story}
                </p>

                <div className="mt-3 space-y-2">
                  <p className="text-xs font-semibold uppercase tracking-wide text-gold-700">
                    Featured Export SKUs
                  </p>
                  {currentPage.content.products.map((prod) => (
                    <div
                      key={prod.sku}
                      className="flex items-start justify-between gap-2 rounded-xl border border-sand bg-white p-2.5 text-xs"
                    >
                      <div>
                        <span className="font-mono text-[10px] text-maritime-700">{prod.sku}</span>
                        <div className="font-semibold text-maritime-950">{prod.name}</div>
                        <div className="text-maritime-800">{prod.description}</div>
                      </div>
                      <span className="shrink-0 font-bold tabular-nums text-maritime-950">
                        {formatCents(prod.price_cents, prod.currency)}
                      </span>
                    </div>
                  ))}
                </div>

                {currentPage.content.faq.length > 0 && (
                  <div className="mt-3 rounded-xl border border-sand bg-parchment/60 p-3 text-xs">
                    <div className="font-semibold text-maritime-950">
                      FAQ: {currentPage.content.faq[0].question}
                    </div>
                    <p className="mt-1 text-maritime-800">{currentPage.content.faq[0].answer}</p>
                  </div>
                )}
              </div>

              {/* SEO Metadata + JSON-LD + Sitemap Inspector */}
              <div className="space-y-3 lg:col-span-6">
                <div className="rounded-2xl border border-sand bg-ivory p-4 text-xs">
                  <div className="flex items-center gap-1.5 font-semibold text-maritime-950">
                    <Code2 className="h-4 w-4 text-gold-700" aria-hidden="true" />
                    SEO Metadata &amp; hreflang ({activeLang.toUpperCase()})
                  </div>
                  <dl className="mt-2 space-y-1.5">
                    <div>
                      <dt className="font-semibold text-maritime-700">&lt;title&gt;</dt>
                      <dd className="text-maritime-950">{currentPage.seo.title}</dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-maritime-700">Meta Description</dt>
                      <dd className="text-maritime-900">{currentPage.seo.meta_description}</dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-maritime-700">OpenGraph Tags</dt>
                      <dd className="font-mono text-[11px] text-maritime-800">
                        {Object.entries(currentPage.seo.og_tags)
                          .map(([k, v]) => `${k}="${v}"`)
                          .join(" · ")}
                      </dd>
                    </div>
                    <div>
                      <dt className="font-semibold text-maritime-700">hreflang Alternates</dt>
                      <dd className="flex flex-wrap gap-1 pt-0.5">
                        {Object.entries(currentPage.seo.hreflang_alternates).map(([hl, url]) => (
                          <span
                            key={hl}
                            className="rounded bg-white px-2 py-0.5 font-mono text-[10px] text-maritime-900 border border-sand"
                          >
                            {hl}: {url}
                          </span>
                        ))}
                      </dd>
                    </div>
                  </dl>
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl border border-sand bg-maritime-950 p-3 text-ivory">
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-gold-400">
                      Schema.org JSON-LD Preview
                    </div>
                    <pre className="mt-1.5 max-h-40 overflow-auto font-mono text-[10px] leading-relaxed text-ivory/90">
                      {JSON.stringify(currentPage.seo.json_ld, null, 2)}
                    </pre>
                  </div>
                  <div className="rounded-xl border border-sand bg-maritime-950 p-3 text-ivory">
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-gold-400">
                      sitemap.xml Preview
                    </div>
                    <pre className="mt-1.5 max-h-40 overflow-auto font-mono text-[10px] leading-relaxed text-ivory/90">
                      {site.sitemap_xml}
                    </pre>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </Card>

      {/* Part 2: Cross-Border Buyer Inquiry -> CRM Closed Loop */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="p-5 lg:col-span-4">
          <h2 id="inquiry-form-heading" className="font-serif text-lg font-semibold text-maritime-950">
            Submit Cross-Border Inquiry
          </h2>
          <p className="mt-1 text-xs text-maritime-800">
            Automatically scores purchase intent, assigns the matching Industry Agent, and creates a localized CRM follow-up task.
          </p>

          <form aria-labelledby="inquiry-form-heading" onSubmit={handleSubmitInquiry} className="mt-4 space-y-3">
            <div>
              <label htmlFor="inq-buyer" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Buyer Alias (Synthetic)
              </label>
              <input
                id="inq-buyer"
                required
                value={buyerAlias}
                onChange={(e) => setBuyerAlias(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="inq-company" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Company Alias
              </label>
              <input
                id="inq-company"
                required
                value={companyAlias}
                onChange={(e) => setCompanyAlias(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="inq-country" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Destination Country
                </label>
                <input
                  id="inq-country"
                  required
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label htmlFor="inq-lang" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Language
                </label>
                <select
                  id="inq-lang"
                  value={inqLang}
                  onChange={(e) => setInqLang(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                >
                  <option value="en">English (en)</option>
                  <option value="zh">Chinese (zh)</option>
                  <option value="ja">Japanese (ja)</option>
                  <option value="es">Spanish (es)</option>
                </select>
              </div>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="inq-cluster" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Cluster
                </label>
                <select
                  id="inq-cluster"
                  value={inqCluster}
                  onChange={(e) => setInqCluster(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                >
                  <option value="gold_jewelry">Gold &amp; Jewelry</option>
                  <option value="hardwood_furniture">Hardwood Furniture</option>
                </select>
              </div>
              <div>
                <label htmlFor="inq-usd" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Est. Order (USD)
                </label>
                <input
                  id="inq-usd"
                  type="number"
                  min={0}
                  value={estOrderUsd}
                  onChange={(e) => setEstOrderUsd(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm tabular-nums"
                />
              </div>
            </div>
            <div>
              <label htmlFor="inq-text" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                Inquiry / RFQ Message
              </label>
              <textarea
                id="inq-text"
                required
                minLength={5}
                rows={3}
                value={inquiryText}
                onChange={(e) => setInquiryText(e.target.value)}
                className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
              />
            </div>

            <button
              type="submit"
              disabled={busyInquiry}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gold-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-gold-700 disabled:opacity-60"
            >
              <Send className="h-4 w-4" aria-hidden="true" />
              {busyInquiry ? "Scoring & Routing Inquiry..." : "Submit Inquiry -> CRM Lead"}
            </button>
          </form>
        </Card>

        <Card className="p-5 lg:col-span-8">
          <div className="flex items-center justify-between gap-2 border-b border-sand pb-3">
            <h2 className="font-serif text-lg font-semibold text-maritime-950">
              Live Cross-Border CRM Leads &amp; Follow-Up Logger ({leads.length})
            </h2>
            <Badge tone="jade">Inquiry-to-CRM Loop</Badge>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-label="CRM Leads Table"
            className="table-scroll-region mt-4"
          >
            <table className="craft-table text-left text-xs">
              <thead>
                <tr className="border-b border-sand uppercase tracking-wider text-maritime-800">
                  <th className="px-3 py-2">Lead / Buyer</th>
                  <th className="px-3 py-2">Intent &amp; Status</th>
                  <th className="px-3 py-2">Inquiry &amp; Localized Draft</th>
                  <th className="px-3 py-2">Log Follow-Up</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sand/70">
                {leads.map((lead) => (
                  <tr key={lead.id} className="align-top">
                    <td className="px-3 py-3">
                      <div className="font-mono font-semibold text-maritime-900">{lead.lead_code}</div>
                      <div className="font-semibold text-maritime-950">{lead.buyer_alias}</div>
                      <div className="text-maritime-700">{lead.company_alias}</div>
                      <div className="mt-1 text-[11px] text-maritime-700">
                        {lead.country} · {lead.language.toUpperCase()} ·{" "}
                        {clusterLabel(lead.industry_cluster)}
                      </div>
                      <div className="mt-0.5 font-semibold tabular-nums text-maritime-950">
                        Est. {formatCents(lead.estimated_order_cents)}
                      </div>
                    </td>
                    <td className="px-3 py-3 space-y-1.5">
                      <div>
                        <Badge
                          tone={
                            lead.intent_tier === "high"
                              ? "jade"
                              : lead.intent_tier === "medium"
                              ? "gold"
                              : "slate"
                          }
                        >
                          {lead.intent_score}/99 · {lead.intent_tier}
                        </Badge>
                      </div>
                      <div>
                        <Badge tone={lead.status === "converted" ? "jade" : "maritime"}>
                          {lead.status}
                        </Badge>
                      </div>
                      <div className="text-[11px] text-maritime-700">Agent: {lead.assigned_agent}</div>
                    </td>
                    <td className="px-3 py-3 max-w-xs">
                      <p className="text-maritime-950">{lead.inquiry_text}</p>
                      {typeof lead.followup_task?.localized_reply_draft === "string" && (
                        <p className="mt-1.5 rounded-lg bg-ivory p-2 text-[11px] text-maritime-800">
                          <strong>Draft ({lead.language.toUpperCase()}):</strong>{" "}
                          {lead.followup_task.localized_reply_draft}
                        </p>
                      )}
                      {lead.followup_history.length > 0 && (
                        <div className="mt-1.5 text-[11px] text-jade-700">
                          Follow-ups logged: {lead.followup_history.length} (latest:{" "}
                          {lead.followup_history[lead.followup_history.length - 1].action_taken})
                        </div>
                      )}
                    </td>
                    <td className="px-3 py-3 min-w-[210px]">
                      <div className="space-y-1.5">
                        <input
                          type="text"
                          aria-label={`Follow-up note for ${lead.lead_code}`}
                          placeholder="Add follow-up note..."
                          value={followupNotes[lead.id] ?? ""}
                          onChange={(e) =>
                            setFollowupNotes((prev) => ({ ...prev, [lead.id]: e.target.value }))
                          }
                          className="w-full rounded-lg border border-sand bg-ivory px-2 py-1 text-xs"
                        />
                        <div className="flex gap-1.5">
                          <select
                            aria-label={`Next status for ${lead.lead_code}`}
                            value={followupNextStatus[lead.id] ?? "quoted"}
                            onChange={(e) =>
                              setFollowupNextStatus((prev) => ({
                                ...prev,
                                [lead.id]: e.target.value,
                              }))
                            }
                            className="rounded-lg border border-sand bg-ivory px-2 py-1 text-xs"
                          >
                            <option value="contacted">contacted</option>
                            <option value="quoted">quoted</option>
                            <option value="converted">converted</option>
                          </select>
                          <button
                            type="button"
                            disabled={busyFollowupId === lead.id}
                            onClick={() => handleLogFollowup(lead)}
                            className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-maritime-900 px-2.5 py-1 text-xs font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-60"
                          >
                            <MailCheck className="h-3.5 w-3.5 text-gold-400" aria-hidden="true" />
                            Log
                          </button>
                        </div>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </div>
  );
}
