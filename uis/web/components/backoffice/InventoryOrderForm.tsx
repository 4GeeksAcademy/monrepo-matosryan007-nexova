"use client";

import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import { useEffect, useState, type FormEvent } from 'react';
import { StockBadge } from '@/components/backoffice/inventoryBadges';
import { listAssets, registerEntry, registerExit } from '@/lib/backoffice/inventoryApi';
import {
  CATEGORY_LABELS, EXIT_TYPE_LABELS, EXIT_TYPES, OFFICES,
  type Asset, type ExitType, type Office,
} from '@/lib/backoffice/inventoryTypes';
import { ApiError, describeError, isAbort } from '@/lib/errors';

const field = 'mt-1 w-full rounded-md border bg-white px-3 py-2 text-sm';

function FieldError({ id, message }: { id: string; message?: string }) {
  return message ? <p id={id} className="mt-1 text-sm text-red-700">{message}</p> : null;
}

/** One form for both directions: `inbound` adds stock (a delivery), `outbound` removes it (allocation or consumption). */
export default function InventoryOrderForm({ kind }: { kind: 'inbound' | 'outbound' }) {
  const inbound = kind === 'inbound';
  const preselected = Number(useSearchParams().get('asset')) || '';

  const [assets, setAssets] = useState<Asset[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [version, setVersion] = useState(0); // bump to reload the assets (also after each save, so stock is fresh)
  const [assetId, setAssetId] = useState<number | ''>(preselected);
  const [quantity, setQuantity] = useState('');
  const [office, setOffice] = useState<Office | ''>('');
  const [supplier, setSupplier] = useState('');
  const [exitType, setExitType] = useState<ExitType>('allocation');
  const [assignedTo, setAssignedTo] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [done, setDone] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    listAssets(controller.signal)
      .then((list) => { setAssets(list); setLoadError(null); })
      .catch((err) => {
        if (!isAbort(err)) setLoadError(describeError(err, 'The products could not be loaded right now.'));
      });
    return () => controller.abort();
  }, [version]);

  const asset = assets?.find((a) => a.id === assetId);
  // The receiving / issuing office defaults to the product's own office until the person picks another.
  const effectiveOffice: Office | '' = office || asset?.office || '';

  const clear = (name: string) => setFieldErrors((f) => { if (!(name in f)) return f; const n = { ...f }; delete n[name]; return n; });
  const border = (name: string) => (fieldErrors[name] ? 'border-red-500' : 'border-slate-300');
  const invalid = (name: string) => (fieldErrors[name] ? true : undefined);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (saving) return;
    setDone(null);
    // Quick checks so people get friendly text next to the field; the API validates again and is the authority.
    const missing: Record<string, string> = {};
    const units = Number(quantity);
    if (!asset) missing.asset_id = 'Select a product.';
    if (!Number.isInteger(units) || units <= 0) missing.quantity = 'Enter a whole number of units greater than zero.';
    else if (!inbound && asset && units > asset.current_stock) missing.quantity = `Only ${asset.current_stock} unit${asset.current_stock === 1 ? '' : 's'} available.`;
    if (!effectiveOffice) missing.office = 'Select an office.';
    if (inbound && !supplier.trim()) missing.supplier = 'Enter the supplier or vendor name.';
    if (!inbound && exitType === 'allocation' && !assignedTo.trim()) missing.assigned_to = 'Enter the employee this is assigned to.';
    if (Object.keys(missing).length > 0) {
      setFieldErrors(missing);
      setError('Please review the highlighted fields and try again.');
      return;
    }
    setSaving(true);
    setError(null);
    setFieldErrors({});
    try {
      const base = { asset_id: asset!.id, quantity: units, office: effectiveOffice as Office };
      if (inbound) {
        await registerEntry({ ...base, supplier: supplier.trim() });
        setDone(`Delivery registered: ${units} × ${asset!.name} (${asset!.sku}).`);
        setSupplier('');
      } else {
        await registerExit({ ...base, exit_type: exitType, assigned_to: exitType === 'allocation' ? assignedTo.trim() : null });
        setDone(`${exitType === 'allocation' ? 'Allocation' : 'Consumption'} registered: ${units} × ${asset!.name} (${asset!.sku}).`);
        setAssignedTo('');
      }
      setQuantity('');
      setVersion((v) => v + 1); // the new stock shows right away
    } catch (err) {
      const fields = err instanceof ApiError ? err.fieldErrors : {};
      setFieldErrors(fields);
      // 400 "Insufficient stock..." and 404 are written for people by the API; 5xx and network errors are already friendly.
      setError(describeError(err, 'We could not register the order right now. Please try again in a moment.'));
      if (err instanceof ApiError && err.status === 400) setVersion((v) => v + 1); // someone else may have used the stock
    } finally {
      setSaving(false);
    }
  }

  const title = inbound ? 'Register a delivery (inbound)' : 'Register an allocation or consumption (outbound)';

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-semibold text-slate-900">Inventory · {title}</h1>
      <p className="mt-1 text-sm">
        {inbound
          ? 'A purchase or supplier delivery received by Nexova. It adds units to the product’s stock.'
          : 'Equipment assigned to an employee, or supplies consumed. It removes units from the product’s stock and cannot exceed what is available.'}{' '}
        <Link href="/backoffice/inventory/products" className="underline">Back to products</Link>
      </p>

      {loadError && (
        <div role="alert" className="mt-4 rounded-md border border-red-300 bg-red-50 p-4 text-sm text-red-900">
          <p>{loadError}</p>
          <button onClick={() => { setLoadError(null); setVersion((v) => v + 1); }} className="mt-2 underline">Try again</button>
        </div>
      )}
      {done && (
        <div role="status" className="mt-4 rounded-md border border-teal-300 bg-teal-50 p-4 text-sm text-teal-900">
          <p className="font-medium">{done}</p>
          <p className="mt-1"><Link href="/backoffice/inventory/products" className="underline">View stock</Link> · <Link href="/backoffice/inventory/orders" className="underline">View orders</Link></p>
        </div>
      )}
      {error && <p role="alert" className="mt-4 rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-900">{error}</p>}

      <form onSubmit={submit} noValidate aria-busy={saving} className="mt-4 space-y-5 rounded-lg border border-slate-200 bg-white p-5">
        <label className="block text-sm font-medium text-slate-900">Product
          <select className={`${field} ${border('asset_id')}`} value={assetId} disabled={assets === null}
            onChange={(e) => { setAssetId(e.target.value ? Number(e.target.value) : ''); setOffice(''); clear('asset_id'); }}
            aria-invalid={invalid('asset_id')} aria-describedby="asset_id-error">
            <option value="">{assets === null && !loadError ? 'Loading products…' : 'Select a product'}</option>
            {(assets ?? []).map((a) => <option key={a.id} value={a.id}>{a.name} · {a.sku} · {a.office}</option>)}
          </select>
          <FieldError id="asset_id-error" message={fieldErrors.asset_id} />
        </label>

        {asset && (
          <p className="flex flex-wrap items-center gap-2 text-sm">
            <span>{CATEGORY_LABELS[asset.category]} · {asset.office} · current stock:</span>
            <StockBadge units={asset.current_stock} />
          </p>
        )}

        <label className="block text-sm font-medium text-slate-900">Quantity
          <input type="number" inputMode="numeric" min={1} step={1} className={`${field} ${border('quantity')}`} value={quantity}
            onChange={(e) => { setQuantity(e.target.value); clear('quantity'); }} aria-invalid={invalid('quantity')} aria-describedby="quantity-error" />
          <FieldError id="quantity-error" message={fieldErrors.quantity} />
        </label>

        {inbound ? (
          <label className="block text-sm font-medium text-slate-900">Supplier
            <input className={`${field} ${border('supplier')}`} value={supplier} maxLength={200} placeholder="e.g. TechDistrib Valencia S.L."
              onChange={(e) => { setSupplier(e.target.value); clear('supplier'); }} aria-invalid={invalid('supplier')} aria-describedby="supplier-error" />
            <FieldError id="supplier-error" message={fieldErrors.supplier} />
          </label>
        ) : (
          <>
            <fieldset>
              <legend className="text-sm font-medium text-slate-900">Type</legend>
              <div className="mt-1 flex flex-wrap gap-4 text-sm">
                {EXIT_TYPES.map((t) => (
                  <label key={t} className="flex items-center gap-2">
                    <input type="radio" name="exit_type" checked={exitType === t} onChange={() => { setExitType(t); clear('assigned_to'); }} />
                    {EXIT_TYPE_LABELS[t]}
                  </label>
                ))}
              </div>
            </fieldset>
            {exitType === 'allocation' && (
              <label className="block text-sm font-medium text-slate-900">Assigned to
                <input className={`${field} ${border('assigned_to')}`} value={assignedTo} maxLength={200} placeholder="Employee name or ID"
                  onChange={(e) => { setAssignedTo(e.target.value); clear('assigned_to'); }} aria-invalid={invalid('assigned_to')} aria-describedby="assigned_to-error" />
                <FieldError id="assigned_to-error" message={fieldErrors.assigned_to} />
              </label>
            )}
          </>
        )}

        <label className="block text-sm font-medium text-slate-900">{inbound ? 'Receiving office' : 'Office'}
          <select className={`${field} ${border('office')}`} value={effectiveOffice} onChange={(e) => { setOffice(e.target.value as Office); clear('office'); }}
            aria-invalid={invalid('office')} aria-describedby="office-error">
            <option value="">Select an office</option>
            {OFFICES.map((o) => <option key={o} value={o}>{o}</option>)}
          </select>
          <FieldError id="office-error" message={fieldErrors.office} />
        </label>

        <button type="submit" disabled={saving || assets === null}
          className="rounded-md bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900 disabled:opacity-60">
          {saving ? 'Saving…' : inbound ? 'Register delivery' : exitType === 'allocation' ? 'Register allocation' : 'Register consumption'}
        </button>
      </form>
    </div>
  );
}
