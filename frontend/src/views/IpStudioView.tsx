import { useEffect, useState } from "react";
import {
  ArrowRight,
  Award,
  CheckCircle2,
  Clapperboard,
  FileText,
  Play,
  ShieldCheck,
  Trophy,
} from "lucide-react";
import { ApiError, api } from "../api";
import { Badge, Card, SectionIntro, StatusBanner, VerdictBadge, clusterLabel } from "../components/ui";
import type {
  CompetitionEntry,
  CompetitionTrack,
  IpCatalogResponse,
  IpJobRunResponse,
} from "../types";

export function IpStudioView({
  onJumpToOrders,
}: {
  onJumpToOrders: () => void;
}) {
  const [catalog, setCatalog] = useState<IpCatalogResponse | null>(null);
  const [tracks, setTracks] = useState<CompetitionTrack[]>([]);
  const [entries, setEntries] = useState<CompetitionEntry[]>([]);
  const [lastJob, setLastJob] = useState<IpJobRunResponse | null>(null);
  const [busyJob, setBusyJob] = useState(false);
  const [promotingId, setPromotingId] = useState<number | null>(null);
  const [statusMsg, setStatusMsg] = useState<{ tone: "error" | "success" | "info"; text: string } | null>(null);

  const loadAll = async () => {
    try {
      const [catRes, tracksRes, entriesRes] = await Promise.all([
        api.getIpCatalog(),
        api.getCompetitionTracks(),
        api.listCompetitionEntries(),
      ]);
      setCatalog(catRes);
      setTracks(tracksRes.tracks);
      setEntries(entriesRes.items);
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Failed to load Cultural IP & Competition data.",
      });
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const handleVerifyPipeline = async () => {
    setBusyJob(true);
    setStatusMsg(null);
    try {
      const res = await api.runIpJob({
        episode_title:
          catalog?.storyboard.title ||
          "Harbor of Craft: Dawn Loom & Tide Bell",
        execute_script: false,
      });
      setLastJob(res);
      await loadAll();
      setStatusMsg({
        tone: "success",
        text: `IP Pipeline Audit Job ${res.job_code} completed (${res.pipeline_stages.length} stages verified, content review gate: ${
          res.content_review_passed ? "PASSED" : "BLOCKED"
        }).`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Pipeline verification job failed.",
      });
    } finally {
      setBusyJob(false);
    }
  };

  const handlePromoteToPresale = async (entry: CompetitionEntry) => {
    setPromotingId(entry.id);
    setStatusMsg(null);
    try {
      const res = await api.promoteCompetitionEntry(entry.id, {
        buyer_alias: "Global Collector Pre-Sale Anchor (Synthetic)",
        unit_price_cents: 88000,
        quantity: 1,
        edition_limit: 50,
      });
      setEntries((prev) => prev.map((e) => (e.id === res.entry.id ? res.entry : e)));
      setStatusMsg({
        tone: "success",
        text: `Promoted "${entry.title}" into Module A Artist-Factory Collab Pre-Sale: Order ${String(
          res.promoted_order.order_number
        )} · Collector Serial ${String(res.promoted_order.edition_serial)}!`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Promotion to Module A pre-sale failed.",
      });
    } finally {
      setPromotingId(null);
    }
  };

  // Deduplicate visual gallery to show crisp PNG renders with direct link to SVG counterpart
  const pngAssets = (catalog?.visual_assets ?? []).filter((a) => a.format === "png");
  const svgByStem = new Map(
    (catalog?.visual_assets ?? [])
      .filter((a) => a.format === "svg")
      .map((a) => [a.filename.replace(/\.svg$/i, ""), a.url])
  );

  const reviewPassed =
    catalog?.content_review.approved_for_render === true ||
    String(catalog?.content_review.verdict || "").toUpperCase() === "PASS";

  return (
    <div className="space-y-6">
      <SectionIntro
        eyebrow="Modules C & D · Cultural IP Pipeline & Global Co-Creation Competition"
        title="Cultural IP Studio & Competition"
        subtitle="Original clean-room dual maritime guardian IP (Mingwang & Qingwen), reproducible short-drama sample reel with compliance review gate, visual character asset library, licensing templates, and 1-click promotion of competition entries into Module A C2M pre-sale."
        rightSlot={
          <button
            type="button"
            disabled={busyJob}
            onClick={handleVerifyPipeline}
            className="inline-flex items-center gap-2 rounded-xl bg-maritime-900 px-4 py-2.5 text-sm font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-60"
          >
            <Play className="h-4 w-4 text-gold-400" aria-hidden="true" />
            {busyJob ? "Auditing IP Pipeline..." : "Verify Short-Drama Pipeline Job"}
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

      {catalog && (
        <>
          {/* Non-Exclusive Public Heritage Disclaimer */}
          <div className="rounded-2xl border border-gold-400/70 bg-gold-100/80 px-4 py-3.5 text-xs leading-relaxed text-maritime-950">
            <span className="font-semibold text-gold-700">
              Non-Exclusive Public Cultural Heritage Notice:{" "}
            </span>
            {catalog.content_review.non_exclusive_heritage_notice || catalog.folklore_disclaimer}
          </div>

          {/* Dual Guardian Character Cards */}
          <div className="grid gap-5 md:grid-cols-2">
            {catalog.characters.map((ch) => (
              <Card key={ch.character_id} className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <Badge tone="maritime">{ch.archetype}</Badge>
                    <h2 className="mt-2 font-serif text-xl font-semibold text-maritime-950">
                      {ch.name_en}
                    </h2>
                    <p className="text-sm text-maritime-700">{ch.name_zh}</p>
                  </div>
                  <div className="flex items-center gap-1.5" aria-label="Character signature palette">
                    {ch.signature_palette.map((hex) => (
                      <span
                        key={`${ch.character_id}-${hex}`}
                        title={hex}
                        className="h-5 w-5 rounded-full border border-maritime-900/20"
                        style={{ backgroundColor: hex }}
                      />
                    ))}
                  </div>
                </div>
                <p className="mt-3 text-sm leading-relaxed text-maritime-800">{ch.visual_traits}</p>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {ch.craft_merch_hooks.map((hook) => (
                    <Badge key={`${ch.character_id}-${hook}`} tone="gold">
                      {hook}
                    </Badge>
                  ))}
                </div>
              </Card>
            ))}
          </div>

          {/* Sample Reel Player + Content Review Compliance Gate */}
          <div className="grid gap-6 lg:grid-cols-12">
            <Card className="p-5 lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sand pb-3">
                <div className="flex items-center gap-2">
                  <Clapperboard className="h-5 w-5 text-gold-600" aria-hidden="true" />
                  <div>
                    <h2 className="font-serif text-lg font-semibold text-maritime-950">
                      {catalog.storyboard.title || "Sample Short-Drama Reel"}
                    </h2>
                    <p className="text-xs text-maritime-700">
                      {catalog.storyboard.resolution || "1280x720"} · {catalog.storyboard.fps || 24} fps ·{" "}
                      {catalog.storyboard.duration_seconds || 21}s · {catalog.storyboard_shot_count} scenes
                    </p>
                  </div>
                </div>
                <Badge tone={reviewPassed ? "jade" : "crimson"}>
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  Content Review: {catalog.content_review.verdict || (reviewPassed ? "PASS" : "BLOCKED")}
                </Badge>
              </div>

              <div className="mt-4 overflow-hidden rounded-2xl border border-sand bg-maritime-950">
                <video
                  controls
                  preload="metadata"
                  src={catalog.sample_reel.mp4_url}
                  className="aspect-video w-full"
                >
                  Your browser does not support HTML5 video playback.
                </video>
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-maritime-800">
                <span className="font-mono">
                  {catalog.sample_reel.mp4_url} ({Math.round(catalog.sample_reel.mp4_size_bytes / 1024)} KB)
                </span>
                <div className="flex items-center gap-3">
                  {catalog.sample_reel.srt_available && (
                    <a
                      href={catalog.sample_reel.srt_url}
                      target="_blank"
                      rel="noreferrer"
                      className="font-semibold text-maritime-900 underline hover:text-gold-700"
                    >
                      Download Subtitles (.srt)
                    </a>
                  )}
                  <a
                    href={catalog.sample_reel.mp4_url}
                    target="_blank"
                    rel="noreferrer"
                    className="font-semibold text-maritime-900 underline hover:text-gold-700"
                  >
                    Direct MP4 Link
                  </a>
                </div>
              </div>
            </Card>

            <Card className="p-5 lg:col-span-5">
              <h2 className="font-serif text-lg font-semibold text-maritime-950">
                Content Authenticity &amp; Compliance Gate
              </h2>
              <p className="mt-1 text-xs text-maritime-800">
                {catalog.content_review.reviewer_note}
              </p>
              {catalog.content_review.watermark_label && (
                <div className="mt-2 rounded-lg bg-maritime-950 px-3 py-1.5 font-mono text-[11px] text-gold-400">
                  Watermark: {catalog.content_review.watermark_label}
                </div>
              )}

              <ul className="mt-3 space-y-2">
                {(catalog.content_review.checks ?? []).map((chk) => (
                  <li
                    key={chk.check_id}
                    className="rounded-xl border border-sand bg-ivory p-2.5 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono font-semibold text-maritime-900">
                        {chk.check_id} · {chk.name}
                      </span>
                      <Badge tone={chk.passed ? "jade" : "crimson"}>
                        {chk.passed ? "PASS" : "FAIL"}
                      </Badge>
                    </div>
                    <p className="mt-1 text-maritime-800">{chk.details}</p>
                  </li>
                ))}
              </ul>

              {lastJob && (
                <div className="mt-4 rounded-xl border border-jade-600/40 bg-jade-100/50 p-3 text-xs">
                  <div className="font-semibold text-jade-700">
                    Latest Audit Job: {lastJob.job_code} ({lastJob.status})
                  </div>
                  <ul className="mt-1.5 space-y-1 text-maritime-900">
                    {lastJob.pipeline_stages.map((st) => (
                      <li key={st.stage} className="flex items-center gap-1.5">
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-jade-600" aria-hidden="true" />
                        <span>
                          <strong>{st.stage}:</strong> {st.detail}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </Card>
          </div>

          {/* Visual Asset Gallery loaded from /static/ip-assets/* */}
          <Card className="p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sand pb-3">
              <h2 className="font-serif text-xl font-semibold text-maritime-950">
                Original Visual Asset Library ({pngAssets.length} Master Sheets)
              </h2>
              <span className="font-mono text-xs text-maritime-700">/static/ip-assets/*</span>
            </div>
            <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {pngAssets.map((asset) => {
                const stem = asset.filename.replace(/\.png$/i, "");
                const svgUrl = svgByStem.get(stem);
                return (
                  <figure
                    key={asset.filename}
                    className="overflow-hidden rounded-2xl border border-sand bg-ivory"
                  >
                    <img
                      src={asset.url}
                      alt={stem.replace(/_/g, " ")}
                      loading="lazy"
                      className="aspect-[16/10] w-full bg-white object-contain p-2"
                    />
                    <figcaption className="flex items-center justify-between gap-2 border-t border-sand px-3 py-2 text-xs">
                      <span className="font-mono font-medium text-maritime-900">
                        {asset.filename}
                      </span>
                      <div className="flex items-center gap-2">
                        <a
                          href={asset.url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-maritime-800 underline"
                        >
                          PNG
                        </a>
                        {svgUrl && (
                          <a
                            href={svgUrl}
                            target="_blank"
                            rel="noreferrer"
                            className="text-gold-700 underline"
                          >
                            SVG
                          </a>
                        )}
                      </div>
                    </figcaption>
                  </figure>
                );
              })}
            </div>
          </Card>

          {/* Licensing & Merchandise Quality Docs */}
          <div className="grid gap-4 md:grid-cols-3">
            {catalog.licensing_and_merch_docs.map((doc) => (
              <Card key={doc.doc_id} className="p-4">
                <div className="flex items-center justify-between gap-2">
                  <FileText className="h-4 w-4 text-gold-700" aria-hidden="true" />
                  <Badge tone={doc.exists_on_disk ? "jade" : "slate"}>
                    {doc.filename}
                  </Badge>
                </div>
                <h3 className="mt-2 font-serif text-base font-semibold text-maritime-950">
                  {doc.title}
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-maritime-800">{doc.summary}</p>
              </Card>
            ))}
          </div>
        </>
      )}

      {/* Module D: Global Co-Creation Competition */}
      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-sand pb-4">
          <div className="flex items-center gap-2">
            <Trophy className="h-5 w-5 text-gold-600" aria-hidden="true" />
            <div>
              <h2 className="font-serif text-xl font-semibold text-maritime-950">
                Module D · Global Co-Creation Competition
              </h2>
              <p className="text-xs text-maritime-800">
                Winning and shortlisted entries pass manufacturability screening and promote with 1 click directly into Module A Artist-Factory Collab pre-sale.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onJumpToOrders}
            className="inline-flex items-center gap-1.5 rounded-xl border border-sand bg-ivory px-3 py-2 text-xs font-semibold text-maritime-950 hover:bg-parchment"
          >
            View Promoted Orders in C2M Ledger
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>

        <div className="mt-4 grid gap-3 md:grid-cols-3">
          {tracks.map((tr) => (
            <div key={tr.track_id} className="rounded-xl border border-sand bg-ivory p-3.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <Badge tone="gold">${tr.prize_pool_usd.toLocaleString()} Pool</Badge>
                <span className="font-mono text-[11px] text-maritime-700">{tr.track_id}</span>
              </div>
              <h3 className="mt-2 font-semibold text-sm text-maritime-950">{tr.title}</h3>
              <p className="mt-1 text-maritime-800">{tr.manufacturability_gate}</p>
              <p className="mt-1.5 text-[11px] text-jade-700">{tr.commercial_handoff}</p>
            </div>
          ))}
        </div>

        <div className="mt-5 grid gap-4 md:grid-cols-3">
          {entries.map((entry) => (
            <div
              key={entry.id}
              className="flex flex-col justify-between rounded-2xl border border-sand bg-white p-4 shadow-sm"
            >
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-maritime-700">
                    {entry.entry_code}
                  </span>
                  <Badge
                    tone={
                      entry.status === "promoted_to_presale"
                        ? "jade"
                        : entry.status === "winner"
                        ? "gold"
                        : "maritime"
                    }
                  >
                    {entry.status}
                  </Badge>
                </div>
                <h3 className="mt-1.5 font-serif text-base font-semibold text-maritime-950">
                  {entry.title}
                </h3>
                <p className="text-xs text-maritime-700">
                  {entry.designer_alias} · {entry.country} · {clusterLabel(entry.track)}
                </p>
                <p className="mt-2 text-xs leading-relaxed text-maritime-800">
                  {entry.concept_summary}
                </p>
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <VerdictBadge verdict={entry.manufacturability_verdict} />
                  {entry.judge_score !== null && (
                    <Badge tone="slate">Score {entry.judge_score}/100</Badge>
                  )}
                </div>
              </div>

              <div className="mt-4 border-t border-sand pt-3">
                {entry.promoted_order_id ? (
                  <button
                    type="button"
                    onClick={onJumpToOrders}
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-jade-100 px-3 py-2 text-xs font-semibold text-jade-700 hover:bg-jade-100/80"
                  >
                    <Award className="h-3.5 w-3.5" aria-hidden="true" />
                    Promoted (Order #{entry.promoted_order_id}) — Inspect Ledger
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={
                      promotingId === entry.id ||
                      entry.manufacturability_verdict === "not_manufacturable"
                    }
                    onClick={() => handlePromoteToPresale(entry)}
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-maritime-900 px-3 py-2 text-xs font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-50"
                  >
                    <Award className="h-3.5 w-3.5 text-gold-400" aria-hidden="true" />
                    {promotingId === entry.id
                      ? "Promoting to C2M Pre-Sale..."
                      : "Promote to Module A Pre-Sale"}
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
