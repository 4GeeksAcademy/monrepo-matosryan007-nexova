"use client";

import Link from 'next/link';
import { useState, type FormEvent } from 'react';
import { ApiError, createIncident } from '@/lib/backoffice/api';
import {
  BRANCH_LABELS, BRANCHES, CATEGORIES, CATEGORY_HINTS, CATEGORY_LABELS, ORIGIN_HINTS, ORIGIN_LABELS, ORIGINS,
  type Incident, type IncidentBranch, type IncidentCategory, type IncidentOrigin, type NewIncident,
} from '@/lib/backoffice/incidentTypes';

const field = 'mt-1 w-full rounded-md border bg-white px-3 py-2 text-sm';

/** Never show raw server text for anything the API did not tie to a field. */
function friendlyError(e: unknown): string {
  if (e instanceof ApiError) {
    if (e.status === 0) return 'We could not reach the server. Check your connection and try again.';
    if (e.status === 400) return 'Please review the highlighted fields and try again.';
    if (e.status === 413 || e.status === 422) return 'Some of the information could not be accepted. Please review it and try again.';
  }
  return 'We could not register the incident right now. Please try again in a moment.';
}

function FieldError({ id, message }: { id: string; message?: string }) {
  return message ? <p id={id} className="mt-1 text-sm text-red-700">{message}</p> : null;
}

export default function IncidentFormPage() {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<IncidentCategory | ''>('');
  const [origin, setOrigin] = useState<IncidentOrigin | ''>('');
  const [branch, setBranch] = useState<IncidentBranch | ''>('');
  const [inProgress, setInProgress] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [created, setCreated] = useState<Incident | null>(null);

  const branchHighlighted = origin === 'branch';

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (saving) return;
    setCreated(null);
    // Quick checks so people get friendly text next to the field; the API validates again and is the authority.
    const missing: Record<string, string> = {};
    if (!title.trim()) missing.title = 'Enter a short title.';
    if (!description.trim()) missing.description = 'Describe what happened.';
    if (!category) missing.category = 'Select a category.';
    if (!origin) missing.origin = 'Select where the incident comes from.';
    if (!branch) missing.branch = 'Select a branch (use Central — Valencia HQ if it is not tied to an office).';
    if (Object.keys(missing).length > 0) {
      setFieldErrors(missing);
      setError('Please review the highlighted fields and try again.');
      return;
    }
    setSaving(true);
    setError(null);
    setFieldErrors({});
    const body: NewIncident = {
      title, description,
      category: category as IncidentCategory,
      origin: origin as IncidentOrigin,
      branch: branch as IncidentBranch,
      status: inProgress ? 'in_progress' : 'open',
    };
    try {
      const incident = await createIncident(body);
      setCreated(incident);
      setTitle(''); setDescription(''); setCategory(''); setOrigin(''); setBranch(''); setInProgress(false);
    } catch (err) {
      const fields = err instanceof ApiError ? err.fieldErrors : {};
      setFieldErrors(fields);
      // Field messages are written for people; anything else gets a generic text.
      setError(Object.keys(fields).length > 0 ? 'Please review the highlighted fields and try again.' : friendlyError(err));
    } finally {
      setSaving(false);
    }
  }

  const invalid = (name: string) => (fieldErrors[name] ? true : undefined);
  const errorId = (name: string) => `${name}-error`;
  const border = (name: string) => (fieldErrors[name] ? 'border-red-500' : 'border-slate-300');
  const clear = (name: string) => setFieldErrors((f) => { if (!(name in f)) return f; const n = { ...f }; delete n[name]; return n; });

  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-semibold text-slate-900">Report an incident</h1>
      <p className="mt-1 text-sm">
        Register a problem reported by a client, by one of our offices, or detected internally. It goes straight
        to the central incident list, so nothing needs to be sent by email, Slack or word of mouth.{' '}
        <Link href="/backoffice/incidents" className="underline">See all incidents</Link>
      </p>

      {created && (
        <div role="status" className="mt-4 rounded-md border border-teal-300 bg-teal-50 p-4 text-sm text-teal-900">
          <p className="font-medium">Incident #{created.id} registered.</p>
          <p className="mt-1">
            It is now in the central list as <strong>open</strong>.{' '}
            <Link href="/backoffice/incidents" className="underline">View the incident list</Link>
          </p>
        </div>
      )}

      <form onSubmit={submit} noValidate className="mt-4 space-y-5 rounded-lg border border-slate-200 bg-white p-5" aria-busy={saving}>
        <label className="block text-sm font-medium text-slate-900">Title
          <input className={`${field} ${border('title')}`} value={title} maxLength={200} onChange={(e) => { setTitle(e.target.value); clear('title'); }}
            placeholder="Short summary of the problem" aria-invalid={invalid('title')} aria-describedby={errorId('title')} />
          <FieldError id={errorId('title')} message={fieldErrors.title} />
        </label>

        <label className="block text-sm font-medium text-slate-900">Description
          <textarea className={`${field} ${border('description')}`} rows={4} value={description} onChange={(e) => { setDescription(e.target.value); clear('description'); }}
            placeholder="What happened, who is affected and what has been tried so far" aria-invalid={invalid('description')} aria-describedby={errorId('description')} />
          <FieldError id={errorId('description')} message={fieldErrors.description} />
        </label>

        <div className="grid gap-5 sm:grid-cols-2">
          <label className="block text-sm font-medium text-slate-900">Category
            <select className={`${field} ${border('category')}`} value={category} onChange={(e) => { setCategory(e.target.value as IncidentCategory | ''); clear('category'); }}
              aria-invalid={invalid('category')} aria-describedby={errorId('category')}>
              <option value="">Select a category</option>
              {CATEGORIES.map((c) => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
            </select>
            {category && <span className="mt-1 block text-xs font-normal text-slate-500">{CATEGORY_HINTS[category]}</span>}
            <FieldError id={errorId('category')} message={fieldErrors.category} />
          </label>

          <label className="block text-sm font-medium text-slate-900">Origin
            <select className={`${field} ${border('origin')}`} value={origin} onChange={(e) => { setOrigin(e.target.value as IncidentOrigin | ''); clear('origin'); }}
              aria-invalid={invalid('origin')} aria-describedby={errorId('origin')}>
              <option value="">Select where it comes from</option>
              {ORIGINS.map((o) => <option key={o} value={o}>{ORIGIN_LABELS[o]}</option>)}
            </select>
            {origin && <span className="mt-1 block text-xs font-normal text-slate-500">{ORIGIN_HINTS[origin]}</span>}
            <FieldError id={errorId('origin')} message={fieldErrors.origin} />
          </label>
        </div>

        <div className={branchHighlighted ? 'rounded-md border-2 border-amber-400 bg-amber-50 p-3' : ''}>
          <label className="block text-sm font-medium text-slate-900">Branch
            <select className={`${field} ${border('branch')}`} value={branch} onChange={(e) => { setBranch(e.target.value as IncidentBranch | ''); clear('branch'); }}
              aria-invalid={invalid('branch')} aria-describedby={errorId('branch')}>
              <option value="">Select a branch</option>
              {BRANCHES.map((b) => <option key={b} value={b}>{BRANCH_LABELS[b]}</option>)}
            </select>
            <FieldError id={errorId('branch')} message={fieldErrors.branch} />
          </label>
          <p className={`mt-1 text-xs ${branchHighlighted ? 'font-semibold text-amber-900' : 'text-slate-500'}`}>
            {branchHighlighted
              ? 'You are reporting from a specific office. Choose the one where this happened.'
              : 'Use Central — Valencia HQ when the incident is not tied to a specific office.'}
          </p>
        </div>

        <label className="flex items-start gap-2 text-sm">
          <input type="checkbox" className="mt-0.5" checked={inProgress} onChange={(e) => setInProgress(e.target.checked)} />
          <span>
            <span className="font-medium text-slate-900">Someone is already handling it</span>
            <span className="block text-xs text-slate-500">Registers it as In progress instead of Open (no owner yet).</span>
          </span>
        </label>

        {error && <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-800">{error}</p>}

        <div className="flex items-center gap-3">
          <button type="submit" disabled={saving}
            className="rounded-md bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900 disabled:opacity-60">
            {saving ? 'Registering…' : 'Register incident'}
          </button>
          {saving && (
            <span role="status" className="flex items-center gap-2 text-sm text-slate-600">
              <span aria-hidden className="h-4 w-4 animate-spin rounded-full border-2 border-slate-300 border-t-teal-700" />
              Saving the incident…
            </span>
          )}
        </div>
      </form>
    </div>
  );
}

