"use client";

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { describeError } from '@/lib/errors';
import {
  createSupplier,
  listSuppliers,
  updateSupplierRate,
  updateSupplierStatus,
  type SupplierFilters,
} from '@/lib/backoffice/api';
import {
  CATEGORIES,
  CATEGORY_LABELS,
  COUNTRIES,
  COUNTRY_LABELS,
  CURRENCY_BY_COUNTRY,
  STATUS_LABELS,
  type CountryCode,
  type NewSupplier,
  type Supplier,
  type SupplierCategory,
  type SupplierStatus,
} from '@/lib/backoffice/supplierTypes';

const RENEWAL_WINDOW_DAYS = 60;
const field = 'rounded-md border border-slate-300 bg-white px-3 py-2 text-sm';

const money = (n: number, currency: string) =>
  new Intl.NumberFormat('en', { style: 'currency', currency }).format(n);
const day = (iso: string) =>
  new Date(iso.length === 10 ? `${iso}T00:00:00` : iso).toLocaleDateString('en', {
    day: 'numeric', month: 'short', year: 'numeric',
  });

/** Days until renewal (today = 0), or null when there is no date. */
function daysUntil(iso: string | null): number | null {
  if (!iso) return null;
  const today = new Date(); today.setHours(0, 0, 0, 0);
  return Math.round((new Date(`${iso}T00:00:00`).getTime() - today.getTime()) / 86_400_000);
}

const errMsg = (e: unknown) => describeError(e, 'Something went wrong. Please try again.');

function NewSupplierForm({ onCreated, onCancel }: { onCreated: () => void; onCancel: () => void }) {
  const [name, setName] = useState('');
  const [country, setCountry] = useState<CountryCode>('Spain');
  const [categories, setCategories] = useState<SupplierCategory[]>([]);
  const [rate, setRate] = useState('');
  const [status, setStatus] = useState<SupplierStatus>('active');
  const [renewal, setRenewal] = useState('');
  const [email, setEmail] = useState('');
  const [notes, setNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (categories.length === 0) {
      setError('Select at least one service category.'); // client-side check; the API enforces it too
      return;
    }
    setSaving(true);
    setError(null);
    const body: NewSupplier = {
      name, country, categories,
      monthly_rate: Number(rate),
      currency: CURRENCY_BY_COUNTRY[country],
      status,
      contract_renewal_date: renewal || null,
      contact_email: email || null,
      notes: notes || null,
    };
    try {
      await createSupplier(body);
      onCreated();
    } catch (err) {
      setError(errMsg(err)); // server-side validation is the source of truth
      setSaving(false);
    }
  }

  return (
    <form onSubmit={submit} className="mt-4 space-y-4 rounded-lg border border-slate-200 bg-white p-5">
      <h2 className="text-lg font-medium text-slate-900">Register a new supplier</h2>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="text-sm">Name
          <input className={`${field} mt-1 w-full`} value={name} onChange={(e) => setName(e.target.value)} required />
        </label>
        <label className="text-sm">Country
          <select className={`${field} mt-1 w-full`} value={country} onChange={(e) => setCountry(e.target.value as CountryCode)}>
            {COUNTRIES.map((c) => <option key={c} value={c}>{COUNTRY_LABELS[c]}</option>)}
          </select>
        </label>
        <label className="text-sm">Monthly rate ({CURRENCY_BY_COUNTRY[country]})
          <input className={`${field} mt-1 w-full`} type="number" min="0.01" step="0.01" value={rate}
            onChange={(e) => setRate(e.target.value)} required />
        </label>
        <label className="text-sm">Status
          <select className={`${field} mt-1 w-full`} value={status} onChange={(e) => setStatus(e.target.value as SupplierStatus)}>
            {(Object.keys(STATUS_LABELS) as SupplierStatus[]).map((s) => <option key={s} value={s}>{STATUS_LABELS[s]}</option>)}
          </select>
        </label>
        <label className="text-sm">Contract renewal date (optional)
          <input className={`${field} mt-1 w-full`} type="date" value={renewal} onChange={(e) => setRenewal(e.target.value)} />
        </label>
        <label className="text-sm">Contact email (optional)
          <input className={`${field} mt-1 w-full`} type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
      </div>
      <fieldset>
        <legend className="text-sm">Services provided (at least one)</legend>
        <div className="mt-1 flex flex-wrap gap-x-5 gap-y-1">
          {CATEGORIES.map((c) => (
            <label key={c} className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={categories.includes(c)}
                onChange={(e) => setCategories(e.target.checked ? [...categories, c] : categories.filter((x) => x !== c))} />
              {CATEGORY_LABELS[c]}
            </label>
          ))}
        </div>
      </fieldset>
      <label className="block text-sm">Notes (optional)
        <textarea className={`${field} mt-1 w-full`} rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
      {error && <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      <div className="flex gap-3">
        <button type="submit" disabled={saving}
          className="rounded-md bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900 disabled:opacity-60">
          {saving ? 'Saving…' : 'Save supplier'}
        </button>
        <button type="button" onClick={onCancel} className="rounded-md border border-slate-300 px-4 py-2 text-sm">Cancel</button>
      </div>
    </form>
  );
}

function SupplierRow({ s, onChanged, onError }: { s: Supplier; onChanged: (s: Supplier) => void; onError: (m: string) => void }) {
  const [editing, setEditing] = useState(false);
  const [rate, setRate] = useState(String(s.monthly_rate));
  const [busy, setBusy] = useState(false);
  const days = daysUntil(s.contract_renewal_date);
  const renewingSoon = days !== null && days >= 0 && days <= RENEWAL_WINDOW_DAYS;

  async function run(action: () => Promise<Supplier>) {
    setBusy(true);
    try {
      onChanged(await action());
      setEditing(false);
    } catch (e) {
      onError(`${s.name}: ${errMsg(e)}`);
    } finally {
      setBusy(false);
    }
  }

  const suspended = s.status === 'suspended';
  return (
    <tr className={`border-t border-slate-200 align-top ${renewingSoon ? 'bg-amber-50' : ''} ${suspended ? 'text-slate-500' : ''}`}>
      <td className="px-3 py-3">
        <p className="font-medium text-slate-900">{s.name}</p>
        {s.notes && <p className="mt-0.5 max-w-xs text-xs text-slate-500">{s.notes}</p>}
      </td>
      <td className="px-3 py-3 text-sm">{COUNTRY_LABELS[s.country]}</td>
      <td className="px-3 py-3 text-sm">{s.categories.map((c) => CATEGORY_LABELS[c]).join(', ')}</td>
      <td className="px-3 py-3 text-sm">
        {editing ? (
          <form className="flex items-center gap-2"
            onSubmit={(e) => { e.preventDefault(); void run(() => updateSupplierRate(s.id, Number(rate))); }}>
            <input aria-label={`New monthly rate for ${s.name}`} className={`${field} w-28`} type="number"
              min="0.01" step="0.01" value={rate} onChange={(e) => setRate(e.target.value)} autoFocus />
            <button type="submit" disabled={busy} className="rounded-md bg-teal-800 px-2 py-1 text-xs text-white disabled:opacity-60">Save</button>
            <button type="button" onClick={() => { setEditing(false); setRate(String(s.monthly_rate)); }} className="text-xs underline">Cancel</button>
          </form>
        ) : (
          <>
            <p className="tabular-nums">{money(s.monthly_rate, s.currency)}<span className="text-slate-500"> / month</span></p>
            <p className="text-xs text-slate-500">Rate updated {day(s.updated_at)}</p>
          </>
        )}
      </td>
      <td className="px-3 py-3 text-sm">
        <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${
          suspended ? 'bg-slate-200 text-slate-700' : 'bg-teal-100 text-teal-900'}`}>
          {STATUS_LABELS[s.status]}
        </span>
      </td>
      <td className="px-3 py-3 text-sm">
        {s.contract_renewal_date ? (
          <>
            <p>{day(s.contract_renewal_date)}</p>
            {renewingSoon && (
              <p className="text-xs font-semibold text-amber-800">
                Renews {days === 0 ? 'today' : `in ${days} day${days === 1 ? '' : 's'}`}
              </p>
            )}
          </>
        ) : <span className="text-slate-400">—</span>}
      </td>
      <td className="px-3 py-3 text-sm whitespace-nowrap">
        {!editing && (
          <button onClick={() => setEditing(true)} disabled={busy} className="mr-3 underline disabled:opacity-60">Edit rate</button>
        )}
        <button disabled={busy} className="underline disabled:opacity-60"
          onClick={() => void run(() => updateSupplierStatus(s.id, suspended ? 'active' : 'suspended'))}>
          {suspended ? 'Activate' : 'Suspend'}
        </button>
      </td>
    </tr>
  );
}

export default function SupplierDirectoryPage() {
  const [filters, setFilters] = useState<SupplierFilters>({});
  const [rows, setRows] = useState<Supplier[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [version, setVersion] = useState(0); // bump to reload

  useEffect(() => {
    const controller = new AbortController();
    listSuppliers(filters, controller.signal)
      .then(setRows)
      .catch((e) => {
        if (e instanceof DOMException && e.name === 'AbortError') return;
        setLoadError(errMsg(e));
      });
    return () => controller.abort();
  }, [filters, version]);

  // Show the loading state immediately; the effect above performs the fetch.
  const reload = () => { setRows(null); setLoadError(null); setVersion((v) => v + 1); };

  const replace = useCallback((updated: Supplier) => {
    setActionError(null);
    setRows((cur) => {
      if (!cur) return cur;
      const keep = !filters.status || filters.status === updated.status; // status filter may now exclude it
      return cur.flatMap((r) => (r.id !== updated.id ? [r] : keep ? [updated] : []));
    });
  }, [filters.status]);

  const set = <K extends keyof SupplierFilters>(k: K, v: SupplierFilters[K] | '') => { setRows(null); setLoadError(null); setFilters((f) => ({ ...f, [k]: v || undefined })); };

  return (
    <div>
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Supplier directory</h1>
          <p className="mt-1 max-w-2xl text-sm">
            The official list of Nexova&apos;s external suppliers. Suspended suppliers stay in the directory to keep the
            commercial history. Contracts renewing within {RENEWAL_WINDOW_DAYS} days are highlighted.
          </p>
        </div>
        {!showForm && (
          <button onClick={() => setShowForm(true)}
            className="shrink-0 rounded-md bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900">
            New supplier
          </button>
        )}
      </div>

      {showForm && (
        <NewSupplierForm onCancel={() => setShowForm(false)}
          onCreated={() => { setShowForm(false); reload(); }} />
      )}

      <div className="mt-6 flex flex-wrap gap-4">
        <label className="text-sm">Country
          <select className={`${field} mt-1 block`} value={filters.country ?? ''} onChange={(e) => set('country', e.target.value as CountryCode | '')}>
            <option value="">All countries</option>
            {COUNTRIES.map((c) => <option key={c} value={c}>{COUNTRY_LABELS[c]}</option>)}
          </select>
        </label>
        <label className="text-sm">Service category
          <select className={`${field} mt-1 block`} value={filters.category ?? ''} onChange={(e) => set('category', e.target.value as SupplierCategory | '')}>
            <option value="">All categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
          </select>
        </label>
        <label className="text-sm">Status
          <select className={`${field} mt-1 block`} value={filters.status ?? ''} onChange={(e) => set('status', e.target.value as SupplierStatus | '')}>
            <option value="">Active and suspended</option>
            {(Object.keys(STATUS_LABELS) as SupplierStatus[]).map((s) => <option key={s} value={s}>{STATUS_LABELS[s]}</option>)}
          </select>
        </label>
      </div>

      {actionError && <p role="alert" className="mt-4 rounded-md bg-red-50 p-3 text-sm text-red-800">{actionError}</p>}

      <div className="mt-4 overflow-x-auto rounded-lg border border-slate-200 bg-white">
        {loadError ? (
          <p role="alert" className="p-5 text-sm text-red-800">
            {loadError}{' '}
            <button className="underline" onClick={reload}>Try again</button>
          </p>
        ) : rows === null ? (
          <p className="p-5 text-sm" role="status">Loading suppliers…</p>
        ) : rows.length === 0 ? (
          <p className="p-5 text-sm">No suppliers match these filters.</p>
        ) : (
          <table className="w-full text-left">
            <caption className="sr-only">Suppliers</caption>
            <thead className="text-xs tracking-wide text-slate-500 uppercase">
              <tr>
                {['Supplier', 'Country', 'Services', 'Current rate', 'Status', 'Contract renewal', 'Actions'].map((h) => (
                  <th key={h} scope="col" className="px-3 py-2 font-semibold">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((s) => <SupplierRow key={s.id} s={s} onChanged={replace} onError={setActionError} />)}
            </tbody>
          </table>
        )}
      </div>
      {rows && <p className="mt-2 text-xs text-slate-500" aria-live="polite">{rows.length} supplier{rows.length === 1 ? '' : 's'} shown</p>}
    </div>
  );
}
