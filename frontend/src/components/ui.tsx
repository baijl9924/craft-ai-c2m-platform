import type { ReactNode } from "react";
import { AlertCircle, CheckCircle2, Info, ShieldAlert } from "lucide-react";

export function Badge({
  children,
  tone = "slate",
}: {
  children: ReactNode;
  tone?: "slate" | "gold" | "jade" | "crimson" | "hardwood" | "maritime";
}) {
  const styles: Record<string, string> = {
    slate: "bg-parchment text-maritime-900 border-sand",
    gold: "bg-gold-100 text-gold-700 border-gold-400/50",
    jade: "bg-jade-100 text-jade-700 border-jade-600/30",
    crimson: "bg-red-50 text-red-800 border-red-200",
    hardwood: "bg-hardwood-100 text-hardwood-800 border-hardwood-700/25",
    maritime: "bg-maritime-100 text-maritime-900 border-maritime-700/25",
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium tracking-tight ${styles[tone]}`}
    >
      {children}
    </span>
  );
}

export function VerdictBadge({ verdict }: { verdict: string | null | undefined }) {
  if (!verdict) return <Badge tone="slate">Unassessed</Badge>;
  if (verdict === "manufacturable") {
    return (
      <Badge tone="jade">
        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
        Manufacturable
      </Badge>
    );
  }
  if (verdict === "needs_revision") {
    return (
      <Badge tone="gold">
        <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
        Needs Revision
      </Badge>
    );
  }
  if (verdict === "not_manufacturable") {
    return (
      <Badge tone="crimson">
        <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
        Not Manufacturable
      </Badge>
    );
  }
  return <Badge tone="slate">{verdict}</Badge>;
}

export function StatusBanner({
  tone,
  title,
  message,
  onDismiss,
}: {
  tone: "error" | "success" | "info";
  title?: string;
  message: string;
  onDismiss?: () => void;
}) {
  const toneStyles = {
    error: "bg-red-50 border-red-300 text-red-900",
    success: "bg-jade-100 border-jade-600/40 text-jade-700",
    info: "bg-gold-100 border-gold-400/60 text-maritime-950",
  }[tone];

  const Icon = tone === "error" ? ShieldAlert : tone === "success" ? CheckCircle2 : Info;

  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      aria-live={tone === "error" ? "assertive" : "polite"}
      className={`flex items-start justify-between gap-3 rounded-xl border px-4 py-3 text-sm ${toneStyles}`}
    >
      <div className="flex items-start gap-2.5">
        <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <div>
          {title && <p className="font-semibold">{title}</p>}
          <p className="leading-relaxed">{message}</p>
        </div>
      </div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className="rounded px-2 py-0.5 text-xs font-medium underline hover:opacity-80"
        >
          Dismiss
        </button>
      )}
    </div>
  );
}

export function Card({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-2xl border border-sand bg-white shadow-sm ${className}`}
    >
      {children}
    </section>
  );
}

export function SectionIntro({
  eyebrow,
  title,
  subtitle,
  rightSlot,
}: {
  eyebrow: string;
  title: string;
  subtitle: string;
  rightSlot?: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-3 border-b border-sand pb-5 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-gold-700">
          {eyebrow}
        </p>
        <h1 className="mt-1 font-serif text-2xl font-semibold tracking-tight text-maritime-950 sm:text-3xl">
          {title}
        </h1>
        <p className="mt-1.5 max-w-3xl text-sm leading-relaxed text-maritime-800/90">
          {subtitle}
        </p>
      </div>
      {rightSlot && <div className="shrink-0">{rightSlot}</div>}
    </div>
  );
}

export function clusterLabel(cluster: string): string {
  if (cluster === "gold_jewelry") return "Gold & Fine Jewelry";
  if (cluster === "hardwood_furniture") return "Classical Hardwood Furniture";
  if (cluster === "footwear_apparel") return "Footwear & Apparel";
  if (cluster === "cultural_ip_merch") return "Cultural IP Merchandise";
  return cluster;
}

export function svgToDataUrl(svg: string): string {
  const cleaned = svg.includes("xmlns=")
    ? svg
    : svg.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"');
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(cleaned)}`;
}
