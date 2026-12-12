"use client";

import { useEffect, useState } from 'react';
import BarList from '@/components/backoffice/BarList';
import { ApiError, getIncidentSummary } from '@/lib/backoffice/api';
import {
  BRANCH_LABELS, BRANCHES, CATEGORIES, CATEGORY_LABELS, ORIGIN_LABELS, ORIGINS, STATUS_LABELS, STATUSES,
  type IncidentSummary,
} from '@/lib/backoffice/incidentTypes';

const toItems = <K extends string>(counts: Record<K, number>, order: K[], labels: Record<K, string>) =>
  order.map((k) => ({ label: labels[k], count: counts[k] ?? 0 }));

/** Aggregated metrics. Loads and fails on its own, so the incident list below keeps working. */
export default function IncidentSummaryPanel({ refreshKey }: { refreshKey: number }) {
  const [summary, setSummary] = useState<IncidentSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getIncidentSummary(controller.signal)
      .then((s) => { setSummary(s); setError(null); })
      .catch((e) => {
        if (e instanceof DOMException && e.name === 'AbortError') return;
        setError(e instanceof ApiError && e.status === 0
          ? 'We could not reach the server to load the summary.'
          : 'The summary could not be loaded right now.');
      });
    return () => controller.abort();
  }, [refreshKey, attempt]);

  const retry = () => { setError(null); setSummary(null); setAttempt((a) => a + 1); };

  return (
    <section aria-labelledby="summary-heading" className="mt-6">
      <h2 id="summary-heading" className="text-lg font-medium text-slate-900">Summary</h2>
      {error ? (
        <p role="alert" className="mt-2 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          {error} <button className="underline" onClick={retry}>Try again</button>
        </p>
      ) : summary === null ? (
        <p role="status" className="mt-2 rounded-lg border border-slate-200 bg-white p-4 text-sm">Loading summary…</p>
      ) : (
        <>
          <p className="mt-1 text-sm" aria-live="polite">
            {summary.total === 0 ? 'No incidents registered yet.' : `${summary.total} incident${summary.total === 1 ? '' : 's'} in total.`}
          </p>
          <div className="mt-3 grid gap-4 md:grid-cols-2">
            <BarList title="By status" total={summary.total} items={toItems(summary.by_status, STATUSES, STATUS_LABELS)} />
            <BarList title="By origin" total={summary.total} items={toItems(summary.by_origin, ORIGINS, ORIGIN_LABELS)} />
            <BarList title="By category" total={summary.total} items={toItems(summary.by_category, CATEGORIES, CATEGORY_LABELS)} />
            <BarList title="By branch" total={summary.total} items={toItems(summary.by_branch, BRANCHES, BRANCH_LABELS)} />
          </div>
        </>
      )}
    </section>
  );
}
