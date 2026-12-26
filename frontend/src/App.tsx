import { useEffect, useState } from "react";
import {
  Building2,
  Clapperboard,
  Compass,
  Globe2,
  Menu,
  PackageCheck,
  Palette,
  Sparkles,
  Wrench,
  X,
} from "lucide-react";
import { api } from "./api";
import type { AssessHandoff, HealthResponse, WorkflowTab } from "./types";
import { EnterpriseView } from "./views/EnterpriseView";
import { GrowthView } from "./views/GrowthView";
import { IpStudioView } from "./views/IpStudioView";
import { ManufacturabilityView } from "./views/ManufacturabilityView";
import { OrdersView } from "./views/OrdersView";
import { PatternsView } from "./views/PatternsView";
import { WorkstationView } from "./views/WorkstationView";

const NAV_ITEMS: { id: WorkflowTab; label: string; shortLabel: string; icon: typeof Sparkles }[] = [
  { id: "workstation", label: "AI Workstation", shortLabel: "Workstation", icon: Sparkles },
  { id: "patterns", label: "Pattern Library", shortLabel: "Patterns", icon: Palette },
  { id: "manufacturability", label: "Manufacturability", shortLabel: "Craft Rules", icon: Wrench },
  { id: "orders", label: "C2M & Ledger", shortLabel: "C2M Orders", icon: PackageCheck },
  { id: "enterprise", label: "Enterprise AI", shortLabel: "Enterprise", icon: Building2 },
  { id: "growth", label: "Global Growth", shortLabel: "Growth", icon: Globe2 },
  { id: "ip", label: "Cultural IP & Comp", shortLabel: "IP Studio", icon: Clapperboard },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<WorkflowTab>("workstation");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);

  // Cross-workflow handoff state
  const [preselectedPatternId, setPreselectedPatternId] = useState<number | null>(null);
  const [assessHandoff, setAssessHandoff] = useState<AssessHandoff | null>(null);
  const [orderPrefill, setOrderPrefill] = useState<{ title: string; cluster: string } | null>(null);

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  const navigate = (tab: WorkflowTab) => {
    setActiveTab(tab);
    setMobileMenuOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className="min-h-screen bg-ivory text-maritime-950">
      <header className="sticky top-0 z-30 border-b border-sand bg-maritime-950 text-ivory shadow-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gold-500/20 ring-1 ring-gold-400/50">
              <Compass className="h-5 w-5 text-gold-400" aria-hidden="true" />
            </div>
            <div>
              <div className="font-serif text-base font-semibold tracking-tight text-ivory">
                Craft AI &amp; C2M Studio
              </div>
              <div className="text-[11px] text-ivory/70">
                Regional Specialty Industry Empowerment · Phase 1
              </div>
            </div>
          </div>

          {/* Primary Navigation (Desktop) */}
          <nav aria-label="Primary" className="hidden lg:block">
            <ul className="flex items-center gap-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <li key={item.id}>
                    <button
                      type="button"
                      aria-current={active ? "page" : undefined}
                      onClick={() => navigate(item.id)}
                      className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-semibold transition ${
                        active
                          ? "bg-gold-500 text-maritime-950 shadow-sm"
                          : "text-ivory/85 hover:bg-white/10 hover:text-ivory"
                      }`}
                    >
                      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      {item.shortLabel}
                    </button>
                  </li>
                );
              })}
            </ul>
          </nav>

          {/* Status Pill + Mobile Menu Button */}
          <div className="flex items-center gap-2">
            <div className="hidden items-center gap-1.5 rounded-full border border-white/15 bg-white/5 px-2.5 py-1 text-[11px] sm:inline-flex">
              <span
                className={`h-2 w-2 rounded-full ${health?.status === "ok" ? "bg-emerald-400" : "bg-amber-400"}`}
                aria-hidden="true"
              />
              <span className="font-mono text-ivory/85">
                {health ? `v${health.version} · ${health.industries_loaded.length} clusters` : "Connecting..."}
              </span>
            </div>

            <button
              type="button"
              aria-expanded={mobileMenuOpen}
              aria-controls="mobile-primary-nav"
              aria-label="Toggle navigation menu"
              onClick={() => setMobileMenuOpen((v) => !v)}
              className="inline-flex items-center justify-center rounded-xl border border-white/15 p-2 text-ivory hover:bg-white/10 lg:hidden"
            >
              {mobileMenuOpen ? (
                <X className="h-5 w-5" aria-hidden="true" />
              ) : (
                <Menu className="h-5 w-5" aria-hidden="true" />
              )}
            </button>
          </div>
        </div>

        {/* Mobile / Tablet Navigation Drawer */}
        {mobileMenuOpen && (
          <nav
            id="mobile-primary-nav"
            aria-label="Mobile Primary"
            className="border-t border-white/10 bg-maritime-900 px-4 py-3 lg:hidden"
          >
            <ul className="grid gap-1.5 sm:grid-cols-2">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <li key={item.id}>
                    <button
                      type="button"
                      aria-current={active ? "page" : undefined}
                      onClick={() => navigate(item.id)}
                      className={`flex w-full items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-semibold ${
                        active
                          ? "bg-gold-500 text-maritime-950"
                          : "bg-white/5 text-ivory/90 hover:bg-white/10"
                      }`}
                    >
                      <Icon className="h-4 w-4" aria-hidden="true" />
                      {item.label}
                    </button>
                  </li>
                );
              })}
            </ul>
          </nav>
        )}
      </header>

      <main className="mx-auto max-w-7xl px-4 py-7 sm:px-6">
        {activeTab === "workstation" && (
          <WorkstationView
            preselectedPatternId={preselectedPatternId}
            onClearPreselectedPattern={() => setPreselectedPatternId(null)}
            onAssessHandoff={(handoff) => {
              setAssessHandoff(handoff);
              navigate("manufacturability");
            }}
            onOrderHandoff={(title, cluster) => {
              setOrderPrefill({ title, cluster });
              navigate("orders");
            }}
          />
        )}

        {activeTab === "patterns" && (
          <PatternsView
            onUseForStyleTransfer={(patternId) => {
              setPreselectedPatternId(patternId);
              navigate("workstation");
            }}
          />
        )}

        {activeTab === "manufacturability" && (
          <ManufacturabilityView
            handoff={assessHandoff}
            onClearHandoff={() => setAssessHandoff(null)}
          />
        )}

        {activeTab === "orders" && (
          <OrdersView
            prefillConceptTitle={orderPrefill?.title ?? null}
            prefillCluster={orderPrefill?.cluster ?? null}
            onClearPrefill={() => setOrderPrefill(null)}
          />
        )}

        {activeTab === "enterprise" && <EnterpriseView />}

        {activeTab === "growth" && <GrowthView />}

        {activeTab === "ip" && <IpStudioView onJumpToOrders={() => navigate("orders")} />}
      </main>

      <footer className="mt-12 border-t border-sand bg-parchment/60 py-6 text-xs text-maritime-800">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>
            Craft AI Co-Creation &amp; C2M Platform · MIT Licensed · 100% Synthetic Anonymized Demo Data
          </p>
          <p className="text-maritime-700">
            Non-Exclusive Public Cultural Heritage Notice: Traditional maritime folklore motifs remain shared cultural heritage.
          </p>
        </div>
      </footer>
    </div>
  );
}
