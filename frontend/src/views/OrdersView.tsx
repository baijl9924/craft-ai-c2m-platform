import { useEffect, useState } from "react";
import {
  ArrowRight,
  Award,
  CheckCircle2,
  Coins,
  FileCheck2,
  PackagePlus,
  RotateCcw,
  Scale,
  ShieldAlert,
} from "lucide-react";
import { ApiError, api, formatCents } from "../api";
import { Badge, Card, SectionIntro, StatusBanner, clusterLabel } from "../components/ui";
import type { C2MOrder, OrderLedgerResponse, PlatformLedgerSummary } from "../types";

const LINEAR_STEPS = [
  { key: "ordered", label: "Ordered" },
  { key: "work_order", label: "Work Order" },
  { key: "dispatched", label: "Dispatched" },
  { key: "qc_passed", label: "QC Passed" },
  { key: "shipped", label: "Shipped" },
  { key: "settled", label: "Settled" },
];

const MODEL_META: Record<string, { label: string; split: string }> = {
  designer_presale: { label: "Designer Pre-Sale", split: "25% Designer · 60% Factory · 5% IP · 10% Platform" },
  consumer_custom: { label: "Consumer Custom", split: "15% Designer · 68% Factory · 5% IP · 12% Platform" },
  artist_factory_collab: {
    label: "Artist-Factory Collab (Numbered)",
    split: "30% Artist · 50% Factory · 10% IP · 10% Platform",
  },
};

export function OrdersView({
  prefillConceptTitle,
  prefillCluster,
  onClearPrefill,
}: {
  prefillConceptTitle?: string | null;
  prefillCluster?: string | null;
  onClearPrefill?: () => void;
}) {
  const [orders, setOrders] = useState<C2MOrder[]>([]);
  const [selectedOrder, setSelectedOrder] = useState<C2MOrder | null>(null);
  const [ledger, setLedger] = useState<OrderLedgerResponse | null>(null);
  const [summary, setSummary] = useState<PlatformLedgerSummary | null>(null);
  const [statusMsg, setStatusMsg] = useState<{ tone: "error" | "success" | "info"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  // Create order form
  const [model, setModel] = useState<"designer_presale" | "consumer_custom" | "artist_factory_collab">(
    "artist_factory_collab"
  );
  const [conceptTitle, setConceptTitle] = useState("East-Sea Wave Limited Collector Pendant");
  const [cluster, setCluster] = useState("gold_jewelry");
  const [buyerAlias, setBuyerAlias] = useState("Harbor Collector Vault #12 (Synthetic)");
  const [designerAlias, setDesignerAlias] = useState("Studio Co-Creator Lin (Synthetic)");
  const [unitPriceUsd, setUnitPriceUsd] = useState("680.00");
  const [quantity, setQuantity] = useState(1);
  const [editionLimit, setEditionLimit] = useState(50);

  const loadOrderLedger = async (orderId: number) => {
    try {
      const l = await api.getOrderLedger(orderId);
      setLedger(l);
    } catch {
      setLedger(null);
    }
  };

  const loadAll = async (focusId?: number) => {
    try {
      const [ordersRes, summaryRes] = await Promise.all([api.listOrders(), api.getLedgerSummary()]);
      setOrders(ordersRes.items);
      setSummary(summaryRes);
      const target =
        (focusId ? ordersRes.items.find((o) => o.id === focusId) : null) ||
        (selectedOrder ? ordersRes.items.find((o) => o.id === selectedOrder.id) : null) ||
        ordersRes.items[0] ||
        null;
      setSelectedOrder(target);
      if (target) {
        await loadOrderLedger(target.id);
      }
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Failed to load C2M orders.",
      });
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  useEffect(() => {
    if (prefillConceptTitle) {
      setConceptTitle(prefillConceptTitle);
      if (prefillCluster) setCluster(prefillCluster);
      setStatusMsg({
        tone: "info",
        text: `Prefilled C2M order form for "${prefillConceptTitle}". Choose a co-creation model and create order.`,
      });
      onClearPrefill?.();
    }
  }, [prefillConceptTitle, prefillCluster, onClearPrefill]);

  const handleSelectOrder = async (order: C2MOrder) => {
    setSelectedOrder(order);
    await loadOrderLedger(order.id);
  };

  const handleCreateOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    const parsedUsd = Number.parseFloat(unitPriceUsd);
    if (!Number.isFinite(parsedUsd) || parsedUsd <= 0) {
      setStatusMsg({ tone: "error", text: "Unit price must be a positive USD value." });
      return;
    }
    setBusy(true);
    setStatusMsg(null);
    try {
      const created = await api.createOrder({
        co_creation_model: model,
        concept_title: conceptTitle.trim(),
        industry_cluster: cluster,
        buyer_alias: buyerAlias.trim(),
        designer_alias: designerAlias.trim(),
        unit_price_cents: Math.round(parsedUsd * 100),
        quantity,
        edition_limit: model === "artist_factory_collab" ? editionLimit : undefined,
      });
      await loadAll(created.id);
      setStatusMsg({
        tone: "success",
        text: `Created C2M order ${created.order_number} (${MODEL_META[created.co_creation_model]?.label ?? created.co_creation_model})${
          created.edition_serial ? ` · Collector Serial ${created.edition_serial}` : ""
        }.`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Order creation failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleAdvance = async (targetStatus: string) => {
    if (!selectedOrder) return;
    setBusy(true);
    setStatusMsg(null);
    try {
      const updated = await api.transitionOrder(selectedOrder.id, {
        target_status: targetStatus,
        actor: "c2m_dispatch_console",
        notes: `UI dispatch advance to ${targetStatus}`,
        qc_score: targetStatus === "qc_passed" ? 97 : undefined,
        qc_notes: targetStatus === "qc_passed" ? "Passed XRF / joinery & finish inspection." : undefined,
        tracking_code: targetStatus === "shipped" ? `TRK-${selectedOrder.order_number}` : undefined,
      });
      await loadAll(updated.id);
      setStatusMsg({
        tone: "success",
        text: `Order ${updated.order_number} advanced to "${updated.status}".${
          updated.status === "settled" ? " Double-entry revenue split posted automatically." : ""
        }`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "State transition failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleRefund = async (completeImmediately: boolean) => {
    if (!selectedOrder) return;
    setBusy(true);
    setStatusMsg(null);
    try {
      const updated = await api.refundOrder(selectedOrder.id, {
        actor: "buyer_support_desk",
        reason: "Buyer initiated refund request via C2M console",
        complete_immediately: completeImmediately,
      });
      await loadAll(updated.id);
      setStatusMsg({
        tone: "info",
        text: `Refund workflow executed for ${updated.order_number}: current status is "${updated.status}".`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Refund operation failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  const handleDispute = async (action: "open" | "resolve") => {
    if (!selectedOrder) return;
    setBusy(true);
    setStatusMsg(null);
    try {
      const updated = await api.disputeOrder(selectedOrder.id, {
        action,
        actor: "c2m_mediation_desk",
        reason: "Craft tolerance verification requested by buyer",
        resolution_notes:
          action === "resolve"
            ? "Verified studio QC dossier and resolved with buyer confirmation."
            : undefined,
      });
      await loadAll(updated.id);
      setStatusMsg({
        tone: "info",
        text: `Dispute ${action}ed for ${updated.order_number}: status is now "${updated.status}".`,
      });
    } catch (err) {
      setStatusMsg({
        tone: "error",
        text: err instanceof ApiError ? err.detail : "Dispute action failed.",
      });
    } finally {
      setBusy(false);
    }
  };

  const nextLinearStep = (() => {
    if (!selectedOrder) return null;
    const idx = LINEAR_STEPS.findIndex((s) => s.key === selectedOrder.status);
    if (idx >= 0 && idx < LINEAR_STEPS.length - 1) {
      const next = LINEAR_STEPS[idx + 1];
      if (selectedOrder.allowed_next_statuses.includes(next.key)) return next;
    }
    if (selectedOrder.status === "resolved" && selectedOrder.allowed_next_statuses.includes("settled")) {
      return { key: "settled", label: "Settle Resolved Order" };
    }
    return null;
  })();

  const activeStepIndex = selectedOrder
    ? LINEAR_STEPS.findIndex((s) => s.key === selectedOrder.status)
    : -1;

  return (
    <div className="space-y-6">
      <SectionIntro
        eyebrow="Module A4 · C2M State Machine & Double-Entry Accounting"
        title="Pre-Sale, Factory Dispatch & Revenue-Sharing Ledger"
        subtitle="Manage designer pre-sales, consumer customizations, and numbered artist-factory collaborations across the strict C2M dispatch lifecycle with automatic cent-accurate double-entry settlement and refund reversals."
      />

      {statusMsg && (
        <StatusBanner
          tone={statusMsg.tone}
          message={statusMsg.text}
          onDismiss={() => setStatusMsg(null)}
        />
      )}

      {/* Platform Ledger Audit KPI Strip */}
      {summary && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Card className="p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-maritime-700">Total C2M Orders</p>
            <p className="mt-1 text-2xl font-bold tabular-nums text-maritime-950">{summary.total_orders}</p>
            <p className="mt-1 text-xs text-maritime-700 tabular-nums">
              GMV {formatCents(summary.gross_order_volume_cents)}
            </p>
          </Card>
          <Card className="p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-maritime-700">Double-Entry Proof</p>
            <p className="mt-1 flex items-center gap-1.5 text-lg font-bold text-jade-700">
              <Scale className="h-4 w-4" aria-hidden="true" />
              {summary.double_entry_balanced ? "BALANCED" : "IMBALANCED"}
            </p>
            <p className="mt-1 font-mono text-[11px] tabular-nums text-maritime-700">
              DR {formatCents(summary.total_debits_cents)} = CR {formatCents(summary.total_credits_cents)}
            </p>
          </Card>
          <Card className="p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-maritime-700">Designer Net Share</p>
            <p className="mt-1 text-xl font-bold tabular-nums text-maritime-950">
              {formatCents(summary.net_balances_by_role_cents.designer_share_cents)}
            </p>
            <p className="mt-1 text-xs text-maritime-700">Posted net settlements</p>
          </Card>
          <Card className="p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-maritime-700">Factory Net Payout</p>
            <p className="mt-1 text-xl font-bold tabular-nums text-maritime-950">
              {formatCents(summary.net_balances_by_role_cents.factory_share_cents)}
            </p>
            <p className="mt-1 text-xs text-maritime-700">Workshop C2M payout</p>
          </Card>
          <Card className="p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-maritime-700">IP Royalty &amp; Platform</p>
            <p className="mt-1 text-sm font-bold tabular-nums text-maritime-950">
              IP: {formatCents(summary.net_balances_by_role_cents.ip_licensor_cents)}
            </p>
            <p className="mt-0.5 text-sm font-semibold tabular-nums text-gold-700">
              Fee: {formatCents(summary.net_balances_by_role_cents.platform_fee_cents)}
            </p>
          </Card>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Create Order + Order List */}
        <div className="space-y-6 lg:col-span-5">
          <Card className="p-5">
            <h2 id="create-order-heading" className="font-serif text-lg font-semibold text-maritime-950">
              Create Co-Creation Order
            </h2>
            <form
              aria-labelledby="create-order-heading"
              onSubmit={handleCreateOrder}
              className="mt-3 space-y-3"
            >
              <div>
                <label htmlFor="ord-model" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Co-Creation Model
                </label>
                <select
                  id="ord-model"
                  value={model}
                  onChange={(e) =>
                    setModel(
                      e.target.value as "designer_presale" | "consumer_custom" | "artist_factory_collab"
                    )
                  }
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                >
                  <option value="designer_presale">Designer Pre-Sale (25/60/5/10)</option>
                  <option value="consumer_custom">Consumer Custom (15/68/5/12)</option>
                  <option value="artist_factory_collab">Artist-Factory Collab — Limited Serial (30/50/10/10)</option>
                </select>
                <p className="mt-1 text-[11px] text-gold-700">{MODEL_META[model].split}</p>
              </div>

              <div>
                <label htmlFor="ord-title" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                  Concept / Product Title
                </label>
                <input
                  id="ord-title"
                  required
                  value={conceptTitle}
                  onChange={(e) => setConceptTitle(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="ord-cluster" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                    Industry Cluster
                  </label>
                  <select
                    id="ord-cluster"
                    value={cluster}
                    onChange={(e) => setCluster(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                  >
                    <option value="gold_jewelry">Gold &amp; Fine Jewelry</option>
                    <option value="hardwood_furniture">Classical Hardwood Furniture</option>
                    <option value="footwear_apparel">Footwear &amp; Apparel</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="ord-price" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                    Unit Price (USD)
                  </label>
                  <input
                    id="ord-price"
                    type="number"
                    step="0.01"
                    min="1"
                    required
                    value={unitPriceUsd}
                    onChange={(e) => setUnitPriceUsd(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm tabular-nums"
                  />
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="ord-buyer" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                    Buyer Alias (Synthetic)
                  </label>
                  <input
                    id="ord-buyer"
                    required
                    value={buyerAlias}
                    onChange={(e) => setBuyerAlias(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label htmlFor="ord-designer" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                    Designer / Artist Alias
                  </label>
                  <input
                    id="ord-designer"
                    value={designerAlias}
                    onChange={(e) => setDesignerAlias(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="ord-qty" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                    Quantity
                  </label>
                  <input
                    id="ord-qty"
                    type="number"
                    min={1}
                    value={quantity}
                    onChange={(e) => setQuantity(Math.max(1, Number(e.target.value)))}
                    className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm tabular-nums"
                  />
                </div>
                {model === "artist_factory_collab" && (
                  <div>
                    <label htmlFor="ord-edition" className="block text-xs font-semibold uppercase tracking-wide text-maritime-800">
                      Edition Limit
                    </label>
                    <input
                      id="ord-edition"
                      type="number"
                      min={1}
                      value={editionLimit}
                      onChange={(e) => setEditionLimit(Math.max(1, Number(e.target.value)))}
                      className="mt-1 w-full rounded-xl border border-sand bg-ivory px-3 py-2 text-sm tabular-nums"
                    />
                  </div>
                )}
              </div>

              <button
                type="submit"
                disabled={busy}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-maritime-900 px-4 py-2.5 text-sm font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-60"
              >
                <PackagePlus className="h-4 w-4 text-gold-400" aria-hidden="true" />
                {busy ? "Creating Order..." : "Create C2M Order"}
              </button>
            </form>
          </Card>

          <Card className="p-5">
            <h2 className="font-serif text-lg font-semibold text-maritime-950">
              Active C2M Orders ({orders.length})
            </h2>
            <div className="mt-3 space-y-2 max-h-[420px] overflow-y-auto pr-1">
              {orders.map((ord) => (
                <button
                  key={ord.id}
                  type="button"
                  onClick={() => handleSelectOrder(ord)}
                  className={`w-full rounded-xl border p-3 text-left transition ${
                    selectedOrder?.id === ord.id
                      ? "border-maritime-900 bg-maritime-100/70"
                      : "border-sand bg-ivory hover:bg-parchment/70"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-semibold text-maritime-900">
                      {ord.order_number}
                    </span>
                    <Badge
                      tone={
                        ord.status === "settled"
                          ? "jade"
                          : ord.status === "refunded" || ord.status === "disputed"
                          ? "crimson"
                          : "gold"
                      }
                    >
                      {ord.status}
                    </Badge>
                  </div>
                  <div className="mt-1 text-sm font-semibold text-maritime-950">
                    {ord.concept_title}
                  </div>
                  <div className="mt-1 flex flex-wrap items-center justify-between gap-2 text-xs text-maritime-700">
                    <span>{MODEL_META[ord.co_creation_model]?.label ?? ord.co_creation_model}</span>
                    <span className="font-semibold tabular-nums text-maritime-950">
                      {formatCents(ord.total_cents, ord.currency)}
                    </span>
                  </div>
                  {ord.edition_serial && (
                    <div className="mt-1 font-mono text-[11px] text-gold-700">
                      Serial {ord.edition_serial} / {ord.edition_limit}
                    </div>
                  )}
                </button>
              ))}
            </div>
          </Card>
        </div>

        {/* Right: Visual C2M Lifecycle Stepper + Double-Entry Ledger */}
        <div className="space-y-6 lg:col-span-7">
          {selectedOrder ? (
            <>
              <Card className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-sand pb-4">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-sm font-bold text-maritime-900">
                        {selectedOrder.order_number}
                      </span>
                      <Badge tone="maritime">
                        {MODEL_META[selectedOrder.co_creation_model]?.label ?? selectedOrder.co_creation_model}
                      </Badge>
                      <Badge tone="slate">{clusterLabel(selectedOrder.industry_cluster)}</Badge>
                    </div>
                    <h2 className="mt-1 font-serif text-xl font-semibold text-maritime-950">
                      {selectedOrder.concept_title}
                    </h2>
                    <p className="mt-0.5 text-xs text-maritime-800">
                      Buyer: <strong>{selectedOrder.buyer_alias}</strong> · Designer:{" "}
                      <strong>{selectedOrder.designer_alias}</strong> · Factory:{" "}
                      <strong>{selectedOrder.factory_name}</strong>
                    </p>
                  </div>
                  <div className="text-right">
                    <div className="text-2xl font-bold tabular-nums text-maritime-950">
                      {formatCents(selectedOrder.total_cents, selectedOrder.currency)}
                    </div>
                    <div className="text-xs text-maritime-700 tabular-nums">
                      {selectedOrder.quantity} × {formatCents(selectedOrder.unit_price_cents, selectedOrder.currency)}
                    </div>
                  </div>
                </div>

                {/* Limited Edition Collector Archive Card */}
                {selectedOrder.collector_archive && (
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-gold-400/60 bg-gold-100/70 px-4 py-3 text-xs">
                    <div className="flex items-center gap-2">
                      <Award className="h-4 w-4 text-gold-700" aria-hidden="true" />
                      <div>
                        <p className="font-semibold text-maritime-950">
                          Collector Archive Provenance · {selectedOrder.collector_archive.edition_serial} (Limit{" "}
                          {selectedOrder.collector_archive.edition_limit})
                        </p>
                        <p className="font-mono text-[11px] text-maritime-800">
                          SHA-256 Archive Hash: {selectedOrder.collector_archive.archive_hash}
                        </p>
                      </div>
                    </div>
                    <Badge tone="gold">Limited Edition</Badge>
                  </div>
                )}

                {/* Visual C2M Lifecycle Stepper */}
                <div className="mt-5">
                  <p className="text-xs font-semibold uppercase tracking-wide text-maritime-800">
                    C2M Factory Dispatch Pipeline
                  </p>
                  <ol className="mt-2.5 grid grid-cols-2 gap-2 sm:grid-cols-6">
                    {LINEAR_STEPS.map((step, idx) => {
                      const reached = activeStepIndex >= idx;
                      const isCurrent = selectedOrder.status === step.key;
                      return (
                        <li
                          key={step.key}
                          aria-current={isCurrent ? "step" : undefined}
                          className={`rounded-xl border px-2.5 py-2 text-center text-xs transition ${
                            isCurrent
                              ? "border-maritime-900 bg-maritime-900 font-semibold text-ivory"
                              : reached
                              ? "border-jade-600/40 bg-jade-100 text-jade-700 font-medium"
                              : "border-sand bg-ivory text-maritime-700"
                          }`}
                        >
                          <div className="font-mono text-[10px] opacity-80">0{idx + 1}</div>
                          <div className="mt-0.5">{step.label}</div>
                        </li>
                      );
                    })}
                  </ol>
                  {["refund_requested", "refunded", "disputed", "resolved"].includes(selectedOrder.status) && (
                    <div className="mt-2.5 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-900">
                      Exception State: <strong className="uppercase">{selectedOrder.status}</strong>
                      {selectedOrder.refund_reason && ` — Refund: ${selectedOrder.refund_reason}`}
                      {selectedOrder.dispute_reason && ` — Dispute: ${selectedOrder.dispute_reason}`}
                      {selectedOrder.dispute_resolution && ` — Resolution: ${selectedOrder.dispute_resolution}`}
                    </div>
                  )}
                </div>

                {/* Live Transition / Refund / Dispute Controls */}
                <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-sand pt-4">
                  {nextLinearStep && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleAdvance(nextLinearStep.key)}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-jade-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-jade-600 disabled:opacity-60"
                    >
                      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                      Advance to {nextLinearStep.label}
                    </button>
                  )}

                  {selectedOrder.allowed_next_statuses.includes("refund_requested") && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleRefund(true)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-red-300 bg-red-50 px-3 py-2 text-xs font-semibold text-red-800 hover:bg-red-100 disabled:opacity-60"
                    >
                      <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                      Refund &amp; Post Reversal
                    </button>
                  )}

                  {selectedOrder.status === "refund_requested" && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleRefund(true)}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-red-700 px-3 py-2 text-xs font-semibold text-white hover:bg-red-800 disabled:opacity-60"
                    >
                      <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                      Complete Refund Reversal
                    </button>
                  )}

                  {selectedOrder.allowed_next_statuses.includes("disputed") && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleDispute("open")}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-gold-400 bg-gold-100 px-3 py-2 text-xs font-semibold text-gold-700 hover:bg-gold-400/30 disabled:opacity-60"
                    >
                      <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                      Open Dispute
                    </button>
                  )}

                  {selectedOrder.status === "disputed" && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => handleDispute("resolve")}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-maritime-900 px-3 py-2 text-xs font-semibold text-ivory hover:bg-maritime-800 disabled:opacity-60"
                    >
                      <FileCheck2 className="h-3.5 w-3.5" aria-hidden="true" />
                      Resolve Dispute
                    </button>
                  )}
                </div>

                {/* Metadata & State History */}
                <div className="mt-4 grid gap-3 border-t border-sand pt-4 text-xs sm:grid-cols-3">
                  <div className="rounded-xl bg-ivory p-2.5">
                    <span className="text-maritime-700">QC Score</span>
                    <div className="mt-0.5 font-semibold tabular-nums text-maritime-950">
                      {selectedOrder.qc_score !== null ? `${selectedOrder.qc_score}/100` : "Pending QC"}
                    </div>
                  </div>
                  <div className="rounded-xl bg-ivory p-2.5">
                    <span className="text-maritime-700">Tracking Code</span>
                    <div className="mt-0.5 font-mono font-semibold text-maritime-950">
                      {selectedOrder.tracking_code || "Not shipped yet"}
                    </div>
                  </div>
                  <div className="rounded-xl bg-ivory p-2.5">
                    <span className="text-maritime-700">Delivery SLA Due</span>
                    <div className="mt-0.5 font-mono text-maritime-950">
                      {selectedOrder.delivery_sla_due?.slice(0, 10) || "—"}
                    </div>
                  </div>
                </div>
              </Card>

              {/* Double-Entry Revenue-Sharing Ledger Table */}
              <Card className="p-5">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-sand pb-3">
                  <div className="flex items-center gap-2">
                    <Coins className="h-5 w-5 text-gold-600" aria-hidden="true" />
                    <h3 className="font-serif text-lg font-semibold text-maritime-950">
                      Double-Entry Revenue-Sharing Ledger
                    </h3>
                  </div>
                  {ledger && (
                    <Badge tone={ledger.double_entry_balanced ? "jade" : "crimson"}>
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      {ledger.double_entry_balanced
                        ? `Balanced: DR ${formatCents(ledger.total_debits_cents)} = CR ${formatCents(
                            ledger.total_credits_cents
                          )}`
                        : "Imbalanced"}
                    </Badge>
                  )}
                </div>

                {ledger && (
                  <>
                    <div className="mt-3 grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                      <div className="rounded-xl border border-sand bg-ivory p-2.5">
                        <div className="text-maritime-700">Designer Share</div>
                        <div className="mt-0.5 font-bold tabular-nums text-maritime-950">
                          {formatCents(ledger.projected_split.designer_share_cents, ledger.currency)}
                        </div>
                      </div>
                      <div className="rounded-xl border border-sand bg-ivory p-2.5">
                        <div className="text-maritime-700">Factory Payout</div>
                        <div className="mt-0.5 font-bold tabular-nums text-maritime-950">
                          {formatCents(ledger.projected_split.factory_share_cents, ledger.currency)}
                        </div>
                      </div>
                      <div className="rounded-xl border border-sand bg-ivory p-2.5">
                        <div className="text-maritime-700">IP Licensor Royalty</div>
                        <div className="mt-0.5 font-bold tabular-nums text-maritime-950">
                          {formatCents(ledger.projected_split.ip_licensor_cents, ledger.currency)}
                        </div>
                      </div>
                      <div className="rounded-xl border border-sand bg-ivory p-2.5">
                        <div className="text-maritime-700">Platform Fee</div>
                        <div className="mt-0.5 font-bold tabular-nums text-maritime-950">
                          {formatCents(ledger.projected_split.platform_fee_cents, ledger.currency)}
                        </div>
                      </div>
                    </div>

                    {ledger.entries.length === 0 ? (
                      <p className="mt-4 rounded-xl border border-sand bg-ivory px-4 py-3 text-xs text-maritime-800">
                        Projected split calculated in integer cents. Advance order to{" "}
                        <strong>Settled</strong> (or execute a <strong>Refund</strong>) to post double-entry journal lines.
                      </p>
                    ) : (
                      <div
                        tabIndex={0}
                        role="region"
                        aria-label="Order Double-Entry Ledger Table"
                        className="table-scroll-region mt-4"
                      >
                        <table className="craft-table text-left text-xs">
                          <thead>
                            <tr className="border-b border-sand uppercase tracking-wider text-maritime-800">
                              <th className="px-2.5 py-2">Tx Group</th>
                              <th className="px-2.5 py-2">Type</th>
                              <th className="px-2.5 py-2">Account Role &amp; Alias</th>
                              <th className="px-2.5 py-2 text-right">Debit</th>
                              <th className="px-2.5 py-2 text-right">Credit</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-sand/70">
                            {ledger.entries.map((e) => (
                              <tr key={e.id}>
                                <td className="px-2.5 py-2 font-mono text-[11px] text-maritime-700">
                                  {e.transaction_group_id}
                                </td>
                                <td className="px-2.5 py-2">
                                  <Badge tone={e.entry_type === "refund_reversal" ? "crimson" : "jade"}>
                                    {e.entry_type}
                                  </Badge>
                                </td>
                                <td className="px-2.5 py-2">
                                  <div className="font-semibold text-maritime-950">{e.account_role}</div>
                                  <div className="text-[11px] text-maritime-700">{e.account_alias}</div>
                                  <div className="text-[11px] text-maritime-800/80">{e.memo}</div>
                                </td>
                                <td className="px-2.5 py-2 text-right font-mono font-semibold tabular-nums text-red-800">
                                  {e.debit_cents > 0 ? formatCents(e.debit_cents, e.currency) : "—"}
                                </td>
                                <td className="px-2.5 py-2 text-right font-mono font-semibold tabular-nums text-jade-700">
                                  {e.credit_cents > 0 ? formatCents(e.credit_cents, e.currency) : "—"}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </>
                )}
              </Card>
            </>
          ) : (
            <Card className="p-6 text-center text-sm text-maritime-700">
              Select or create a C2M order to manage dispatch and double-entry ledger entries.
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
