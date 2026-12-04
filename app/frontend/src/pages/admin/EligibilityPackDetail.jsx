import React, { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ErrorState, LoadingSkeleton } from "../../shared/ui/core";
import PackRuleCard from "../../features/admin/eligibility-packs/PackRuleCard";
import usePackImport from "../../features/admin/eligibility-packs/usePackImport";
import {
  IMPORT_STATUS,
  REVIEW_MODE_LABEL,
  SINGLE_OPERATOR_BANNER,
  minReasonLength,
} from "../../features/admin/eligibility-packs/packText";

function EvidenceFailures({ failures }) {
  if (!failures?.length) return null;
  return (
    <div role="alert" className="rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm"
      data-testid="pack-evidence-failures">
      <div className="font-semibold text-destructive">
        Evidence quotes not found in the server&apos;s extraction of the PDF
      </div>
      <ul className="mt-2 list-disc pl-5">
        {failures.map((f) => (
          <li key={f.key}>
            {f.key} — page{f.page_end !== f.page_start ? `s ${f.page_start}–${f.page_end}` : ` ${f.page_start}`}
            {f.reason === "page_not_extracted" ? " (page not extracted)" : ""}
          </li>
        ))}
      </ul>
    </div>
  );
}

function ReviewOutcome({ review }) {
  if (!review || review.ok) return null;
  const failed = review.steps.find((s) => !s.ok);
  return (
    <div role="alert" className="rounded-xl border border-destructive/30 bg-destructive/10 p-4 text-sm"
      data-testid="pack-review-stopped">
      <div className="font-semibold text-destructive">Verification stopped</div>
      <p className="mt-1">
        {failed ? `${failed.step}: ${failed.error}` : "A step was refused."} Earlier steps stay verified.
      </p>
    </div>
  );
}

export default function EligibilityPackDetail() {
  const { id } = useParams();
  const { data, status, busy, refresh, verify, rejectRule } = usePackImport(id);
  const [reason, setReason] = useState("");

  if (status === "loading") {
    return <div data-testid="admin-eligibility-pack"><LoadingSkeleton variant="cards" /></div>;
  }
  if (status === "error" || !data) {
    return (
      <div data-testid="admin-eligibility-pack">
        <ErrorState title="Could not load this pack" onRetry={refresh} />
      </div>
    );
  }

  const tone = IMPORT_STATUS[data.status] || { label: data.status, tone: "pill-dusk" };
  const mode = data.single_operator_enabled ? "single_operator" : "two_person";
  const reviews = data.report?.reviews || [];
  const lastReview = reviews[reviews.length - 1];
  const committed = data.status === "committed";
  const pending = data.rules.filter((r) => r.reviewer_status === "draft").length;
  const trimmed = reason.trim();
  const minReason = minReasonLength(mode);

  function submitVerify(e) {
    e.preventDefault();
    if (trimmed.length < minReason) return;
    verify({ reason: trimmed, mode }).then((res) => {
      if (res?.ok && res.data?.review?.ok) setReason("");
    });
  }

  return (
    <div className="space-y-6" data-testid="admin-eligibility-pack">
      <div>
        <Link to="/admin/eligibility/packs" className="text-sm text-muted-foreground hover:underline">
          ← Rule packs
        </Link>
        <div className="mt-1 flex flex-wrap items-center gap-3">
          <h1 className="font-heading text-3xl font-semibold tracking-tight">
            {data.exam?.name || "Exam"} — {data.cycle?.cycle_name}
          </h1>
          <span className={`pill ${tone.tone}`} data-testid="pack-status">{tone.label}</span>
        </div>
        <p className="text-muted-foreground mt-1">
          {data.source?.title} · {data.rules.length} rules · authored by {data.authoring?.authored_by}
        </p>
      </div>

      {mode === "single_operator" ? (
        <div role="note" className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900"
          data-testid="pack-single-operator-banner">
          {SINGLE_OPERATOR_BANNER}
        </div>
      ) : null}

      {data.status === "awaiting_extraction" ? (
        <p className="text-sm text-muted-foreground" data-testid="pack-awaiting">
          The PDF is still being read. Evidence quotes are checked once every page is extracted.
        </p>
      ) : null}
      {data.status === "ready" ? (
        <p className="text-sm text-muted-foreground" data-testid="pack-ready">
          Every evidence quote was found on its cited page. Commit the pack with
          <code className="mx-1">scripts/elig_pack.ps1 commit</code> to create the draft rules.
        </p>
      ) : null}
      <EvidenceFailures failures={data.report?.evidence?.failures} />
      <ReviewOutcome review={lastReview} />

      {committed ? (
        <form onSubmit={submitVerify} className="rounded-xl border border-border bg-card p-4 space-y-3"
          data-testid="pack-verify-form">
          <div className="text-sm">
            {pending > 0
              ? `${pending} rule${pending === 1 ? "" : "s"} waiting to be verified.`
              : "Every rule in this pack has been reviewed."}
          </div>
          <label className="block text-xs text-muted-foreground" htmlFor="pack-verify-reason">
            What did you check? (at least {minReason} characters)
          </label>
          <textarea id="pack-verify-reason" className="input w-full" rows={2} value={reason}
            onChange={(e) => setReason(e.target.value)} />
          <button type="submit" className="btn btn-primary" disabled={busy || pending === 0 || trimmed.length < minReason}
            data-testid="pack-verify">
            Verify pack ({REVIEW_MODE_LABEL[mode]} review)
          </button>
        </form>
      ) : null}

      <section>
        <h2 className="font-heading text-xl font-semibold">Rules</h2>
        <ul className="mt-3 space-y-3">
          {data.rules.map((rule) => (
            <PackRuleCard key={rule.key} rule={rule} pages={data.pages || {}} busy={busy} onReject={rejectRule} />
          ))}
        </ul>
      </section>

      <section data-testid="pack-not-modelled">
        <h2 className="font-heading text-xl font-semibold">Not modelled</h2>
        {data.not_modelled.length === 0 ? (
          <p className="mt-2 text-sm text-muted-foreground">The pack leaves no clause out.</p>
        ) : (
          <ul className="mt-3 space-y-2">
            {data.not_modelled.map((clause) => (
              <li key={`${clause.clause_ref}-${clause.page}`} className="rounded-xl border border-border bg-card p-4 text-sm">
                <div className="font-semibold">Clause {clause.clause_ref}, p. {clause.page}</div>
                <p className="mt-1">{clause.summary}</p>
                <p className="mt-1 text-muted-foreground">Why it is left out: {clause.reason}</p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
