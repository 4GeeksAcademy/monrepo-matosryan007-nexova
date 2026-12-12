"use client";

import Link from 'next/link';
import { useEffect, useState } from 'react';
import IncidentSummaryPanel from '@/components/backoffice/IncidentSummaryPanel';
import { ApiError, listIncidents, updateIncidentStatus } from '@/lib/backoffice/api';
import {
  BRANCH_LABELS, BRANCHES, CATEGORIES, CATEGORY_LABELS, NEXT_STATUSES, ORIGIN_LABELS, ORIGINS, STATUS_LABELS, STATUSES,
  type Incident, type IncidentBranch, type IncidentCategory, type IncidentFilters, type IncidentOrigin, type IncidentStatus,
} from '@/lib/backoffice/incidentTypes';

const field = 'rounded-md border border-slate-300 bg-white px-3 py-2 text-sm';
const FINAL_BADGE: Record<string, string> = {
  resolved: 'bg-teal-100 text-teal-900',
  discarded: 'bg-slate-200 text-slate-700',
};

const day = (iso: string) =>
  new Date(iso).toLocaleDateString('en', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });

function loadMessage(e: unknown): string {
  return e instanceof ApiError && e.status === 0
    ? 'We could not reach the server. Check your connection and try again.'
    : 'The incidents could not be loaded right now.';
}

function updateMessage(e: unknown, title: string): string {
  if (e instanceof ApiError && e.status === 0) return `“${title}” was not updated: we could not reach the server.`;
  // 400 on this endpoint is a lifecycle message written for people (e.g. an already final status).
  if (e instanceof ApiError && e.status === 400 && e.fieldErrors.status) return `“${title}” was not updated. ${e.fieldErrors.status}`;
  return `“${title}” was not updated. Its status is back to what it was; please try again.`;
}

function StatusCell({ incident, busy, onChange }: { incident: Incident; busy: boolean; onChange: (next: IncidentStatus) => void }) {
  const next = NEXT_STATUSES[incident.status];
  if (next.length === 0) {
    return (
      <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${FINAL_BADGE[incident.status]}`}>
        {STATUS_LABELS[incident.status]}
      </span>
    );
  }
  return (
    <select aria-label={`Status of ${incident.title}`} className={`${field} py-1`} value={incident.status} disabled={busy}
      onChange={(e) => onChange(e.target.value as IncidentStatus)}>
      <option value={incident.status}>{STATUS_LABELS[incident.status]}</option>
      {next.map((s) => <option key={s} value={s}>{STATUS_LABELS[s]}</option>)}
    </select>
  );
}

export default function IncidentListPage() {
  const [filters, setFilters] = useState<IncidentFilters>({});
  const [rows, setRows] = useState<Incident[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState<Set<number>>(new Set());
  const [version, setVersion] = useState(0); // bump to reload the list
  const [summaryKey, setSummaryKey] = useState(0); // bump to reload the summary

  useEffect(() => {
    const controller = new AbortController();
    listIncidents(filters, controller.signal)
      .then(setRows)
      .catch((e) => {
        if (e instanceof DOMException && e.name === 'AbortError') return;
        setLoadError(loadMessage(e));
      });
    return () => controller.abort();
  }, [filters, version]);

  const reload = () => { setRows(null); setLoadError(null); setVersion((v) => v + 1); };
  const setFilter = <K extends keyof IncidentFilters>(k: K, v: IncidentFilters[K] | '') => {
    setRows(null); setLoadError(null); setActionError(null);
    setFilters((f) => ({ ...f, [k]: v || undefined }));
  };

  async function changeStatus(incident: Incident, next: IncidentStatus) {
    const previous = incident.status;
    setActionError(null);
    setBusy((b) => new Set(b).add(incident.id));
    setRows((cur) => cur && cur.map((r) => (r.id === incident.id ? { ...r, status: next } : r))); // optimistic
    try {
      const updated = await updateIncidentStatus(incident.id, next);
      setRows((cur) => cur && cur.flatMap((r) => {
        if (r.id !== updated.id) return [r];
        return !filters.status || filters.status === updated.status ? [updated] : []; // the status filter may now exclude it
      }));
      setSummaryKey((k) => k + 1);
    } catch (e) {
      setRows((cur) => cur && cur.map((r) => (r.id === incident.id ? { ...r, status: previous } : r))); // revert
      setActionError(updateMessage(e, incident.title));
    } finally {
      setBusy((b) => { const n = new Set(b); n.delete(incident.id); return n; });
    }
  }

  const filtered = Object.values(filters).some(Boolean);

  return (
    <div>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Incidents</h1>
          <p className="mt-1 max-w-2xl text-sm">
            Every incident reported by clients, offices or internal teams, in one place. Move an incident forward
            from the Status column; Resolved and Discarded are final.
          </p>
        </div>
        <Link href="/backoffice/incidents/new"
          className="shrink-0 rounded-md bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900">
          Report an incident
        </Link>
      </div>

      <IncidentSummaryPanel refreshKey={summaryKey} />

      <h2 className="mt-8 text-lg font-medium text-slate-900">All incidents</h2>
      <div className="mt-3 flex flex-wrap gap-4">
        <label className="text-sm">Status
          <select className={`${field} mt-1 block`} value={filters.status ?? ''} onChange={(e) => setFilter('status', e.target.value as IncidentStatus | '')}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{STATUS_LABELS[s]}</option>)}
          </select>
        </label>
        <label className="text-sm">Origin
          <select className={`${field} mt-1 block`} value={filters.origin ?? ''} onChange={(e) => setFilter('origin', e.target.value as IncidentOrigin | '')}>
            <option value="">All origins</option>
            {ORIGINS.map((o) => <option key={o} value={o}>{ORIGIN_LABELS[o]}</option>)}
          </select>
        </label>
        <label className="text-sm">Branch
          <select className={`${field} mt-1 block`} value={filters.branch ?? ''} onChange={(e) => setFilter('branch', e.target.value as IncidentBranch | '')}>
            <option value="">All branches</option>
            {BRANCHES.map((b) => <option key={b} value={b}>{BRANCH_LABELS[b]}</option>)}
          </select>
        </label>
        <label className="text-sm">Category
          <select className={`${field} mt-1 block`} value={filters.category ?? ''} onChange={(e) => setFilter('category', e.target.value as IncidentCategory | '')}>
            <option value="">All categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
          </select>
        </label>
        {filtered && (
          <button className="self-end pb-2 text-sm underline" onClick={() => { setRows(null); setLoadError(null); setFilters({}); }}>
            Clear filters
          </button>
        )}
      </div>

      {actionError && <p role="alert" className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-800">{actionError}</p>}

      <div className="mt-4 overflow-x-auto rounded-lg border border-slate-200 bg-white">
        {loadError ? (
          <p role="alert" className="p-5 text-sm text-red-800">
            {loadError} <button className="underline" onClick={reload}>Try again</button>
          </p>
        ) : rows === null ? (
          <p className="p-5 text-sm" role="status">Loading incidents…</p>
        ) : rows.length === 0 ? (
          <p className="p-5 text-sm">
            {filtered
              ? 'No incidents match these filters. Try removing a filter.'
              : <>No incidents have been registered yet. <Link href="/backoffice/incidents/new" className="underline">Report the first one</Link>.</>}
          </p>
        ) : (
          <table className="w-full text-left">
            <caption className="sr-only">Incidents</caption>
            <thead className="text-xs tracking-wide text-slate-500 uppercase">
              <tr>
                {['Incident', 'Category', 'Origin', 'Branch', 'Reported', 'Status'].map((h) => (
                  <th key={h} scope="col" className="px-3 py-2 font-semibold">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((i) => (
                <tr key={i.id} className="border-t border-slate-200 align-top">
                  <td className="px-3 py-3">
                    <p className="font-medium text-slate-900">{i.title}</p>
                    <p className="mt-0.5 line-clamp-2 max-w-md text-xs text-slate-500">{i.description}</p>
                  </td>
                  <td className="px-3 py-3 text-sm">
                    {i.category === 'sla_breach'
                      ? <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-900">{CATEGORY_LABELS[i.category]}</span>
                      : CATEGORY_LABELS[i.category]}
                  </td>
                  <td className="px-3 py-3 text-sm">{ORIGIN_LABELS[i.origin]}</td>
                  <td className="px-3 py-3 text-sm">{BRANCH_LABELS[i.branch]}</td>
                  <td className="px-3 py-3 text-sm whitespace-nowrap">{day(i.created_at)}</td>
                  <td className="px-3 py-3 text-sm">
                    <StatusCell incident={i} busy={busy.has(i.id)} onChange={(next) => void changeStatus(i, next)} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {rows && <p className="mt-2 text-xs text-slate-500" aria-live="polite">{rows.length} incident{rows.length === 1 ? '' : 's'} shown</p>}
    </div>
  );
}
