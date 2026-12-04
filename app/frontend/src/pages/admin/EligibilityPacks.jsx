import React from "react";
import { Link } from "react-router-dom";
import useApiCollection from "../../lib/hooks/useApiCollection";
import { EmptyState, ErrorState, LoadingSkeleton } from "../../shared/ui/core";
import { IMPORT_STATUS } from "../../features/admin/eligibility-packs/packText";

export default function EligibilityPacks() {
  const { items, status, refresh } = useApiCollection("/api/admin/exam-eligibility/packs");

  return (
    <div className="space-y-6" data-testid="admin-eligibility-packs">
      <div>
        <Link to="/admin/exam-eligibility" className="text-sm text-muted-foreground hover:underline">
          ← Exam eligibility rules
        </Link>
        <h1 className="mt-1 font-heading text-3xl font-semibold tracking-tight">Eligibility rule packs</h1>
        <p className="text-muted-foreground mt-1">
          One pack per exam cycle, staged from the command line. Open a pack to check each rule
          against its page and verify it.
        </p>
      </div>

      {status === "loading" ? <LoadingSkeleton variant="cards" /> : null}
      {status === "error" ? (
        <ErrorState title="Could not load packs" onRetry={refresh} />
      ) : null}
      {status === "empty" ? (
        <EmptyState title="No packs yet" description="Stage a pack with scripts/elig_pack.ps1." />
      ) : null}
      {status === "live" ? (
        <ul className="space-y-2">
          {items.map((item) => {
            const tone = IMPORT_STATUS[item.status] || { label: item.status, tone: "pill-dusk" };
            return (
              <li key={item.import_id}>
                <Link
                  to={`/admin/eligibility/packs/${item.import_id}`}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-card p-4 hover:bg-muted/40"
                  data-testid={`pack-row-${item.import_id}`}
                >
                  <div>
                    <div className="font-semibold">{item.exam_name || item.exam_slug}</div>
                    <div className="text-sm text-muted-foreground">
                      {item.cycle_name} · {item.rule_count} rules
                    </div>
                  </div>
                  <span className={`pill ${tone.tone}`}>{tone.label}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      ) : null}
    </div>
  );
}
