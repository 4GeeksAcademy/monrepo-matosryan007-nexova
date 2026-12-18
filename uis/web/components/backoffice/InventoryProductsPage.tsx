"use client";

import Link from 'next/link';
import { useEffect, useMemo, useState } from 'react';
import { StockBadge } from '@/components/backoffice/inventoryBadges';
import { listAssets } from '@/lib/backoffice/inventoryApi';
import {
  CATEGORIES, CATEGORY_LABELS, OFFICES, stockLevel, LOW_STOCK_MAX,
  type Asset, type AssetCategory, type Office,
} from '@/lib/backoffice/inventoryTypes';
import { describeError, isAbort } from '@/lib/errors';

const field = 'rounded-md border border-slate-300 bg-white px-3 py-2 text-sm';
const action = 'rounded-md border px-3 py-1 text-sm font-medium';

export default function InventoryProductsPage() {
  const [assets, setAssets] = useState<Asset[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0); // bump to reload
  const [office, setOffice] = useState<Office | ''>('');
  const [category, setCategory] = useState<AssetCategory | ''>('');

  useEffect(() => {
    const controller = new AbortController();
    listAssets(controller.signal)
      .then((list) => { setAssets(list); setError(null); })
      .catch((err) => {
        if (isAbort(err)) return;
        setAssets(null);
        setError(describeError(err, 'The products could not be loaded right now.'));
      });
    return () => controller.abort();
  }, [version]);

  const rows = useMemo(
    () => (assets ?? []).filter((a) => (!office || a.office === office) && (!category || a.category === category)),
    [assets, office, category],
  );
  const lowCount = rows.filter((a) => stockLevel(a.current_stock) !== 'healthy').length;

  return (
    <div className="max-w-6xl">
      <h1 className="text-2xl font-semibold text-slate-900">Inventory · Products</h1>
      <p className="mt-1 text-sm">
        Equipment and supplies for both offices. Stock is never edited by hand: it is the deliveries received
        minus the allocations and consumption registered.{' '}
        <Link href="/backoffice/inventory/orders" className="underline">See the order history</Link>
      </p>

      <div className="mt-4 flex flex-wrap items-end gap-3">
        <label className="text-sm font-medium text-slate-900">Office
          <select className={`${field} mt-1 block`} value={office} onChange={(e) => setOffice(e.target.value as Office | '')}>
            <option value="">All offices</option>
            {OFFICES.map((o) => <option key={o} value={o}>{o}</option>)}
          </select>
        </label>
        <label className="text-sm font-medium text-slate-900">Category
          <select className={`${field} mt-1 block`} value={category} onChange={(e) => setCategory(e.target.value as AssetCategory | '')}>
            <option value="">All categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{CATEGORY_LABELS[c]}</option>)}
          </select>
        </label>
        <p className="text-xs text-slate-600">Low stock means {LOW_STOCK_MAX} units or fewer.</p>
      </div>

      {error && (
        <div role="alert" className="mt-4 rounded-md border border-red-300 bg-red-50 p-4 text-sm text-red-900">
          <p>{error}</p>
          <button onClick={() => { setError(null); setVersion((v) => v + 1); }} className="mt-2 underline">Try again</button>
        </div>
      )}

      {!error && assets === null && <p className="mt-6 text-sm" role="status">Loading products…</p>}

      {assets !== null && rows.length === 0 && (
        <p className="mt-6 rounded-md border border-slate-200 bg-white p-4 text-sm">
          {assets.length === 0 ? 'No products have been registered yet.' : 'No products match these filters.'}
        </p>
      )}

      {assets !== null && rows.length > 0 && (
        <>
          <p className="mt-4 text-sm" aria-live="polite">
            {rows.length} product{rows.length === 1 ? '' : 's'}{lowCount > 0 && <> · <strong>{lowCount}</strong> low or out of stock</>}
          </p>
          <div className="mt-2 overflow-x-auto rounded-lg border border-slate-200 bg-white">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs tracking-wide text-slate-600 uppercase">
                <tr>
                  <th scope="col" className="px-4 py-3">Product</th>
                  <th scope="col" className="px-4 py-3">SKU</th>
                  <th scope="col" className="px-4 py-3">Category</th>
                  <th scope="col" className="px-4 py-3">Office</th>
                  <th scope="col" className="px-4 py-3">Current stock</th>
                  <th scope="col" className="px-4 py-3"><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.map((a) => (
                  <tr key={a.id}>
                    <td className="px-4 py-3 font-medium text-slate-900">{a.name}</td>
                    <td className="px-4 py-3 font-mono text-xs">{a.sku}</td>
                    <td className="px-4 py-3">{CATEGORY_LABELS[a.category]}</td>
                    <td className="px-4 py-3">{a.office}</td>
                    <td className="px-4 py-3"><StockBadge units={a.current_stock} /></td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        <Link href={`/backoffice/inventory/orders/inbound?asset=${a.id}`} aria-label={`Register a delivery of ${a.name} (${a.sku})`}
                          className={`${action} border-teal-600 text-teal-800 hover:bg-teal-50`}>▲ Inbound</Link>
                        <Link href={`/backoffice/inventory/orders/outbound?asset=${a.id}`} aria-label={`Register an allocation or consumption of ${a.name} (${a.sku})`}
                          className={`${action} border-orange-500 text-orange-800 hover:bg-orange-50`}>▼ Outbound</Link>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
