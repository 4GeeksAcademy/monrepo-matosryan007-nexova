"use client";

import Link from 'next/link';
import { useEffect, useMemo, useState } from 'react';
import { OrderTypeBadge } from '@/components/backoffice/inventoryBadges';
import { listOrders } from '@/lib/backoffice/inventoryApi';
import { EXIT_TYPE_LABELS, formatApiDate, parseApiDate, type AssetEntry, type AssetExit } from '@/lib/backoffice/inventoryTypes';
import { describeError, isAbort } from '@/lib/errors';

type Row = { key: string; type: 'in' | 'out'; order: AssetEntry | AssetExit };
type Filter = 'all' | 'in' | 'out';

const field = 'rounded-md border border-slate-300 bg-white px-3 py-2 text-sm';

export default function InventoryOrdersPage() {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);
  const [filter, setFilter] = useState<Filter>('all');

  useEffect(() => {
    const controller = new AbortController();
    listOrders(controller.signal)
      .then(({ entries, exits }) => {
        const all: Row[] = [
          ...entries.map((o): Row => ({ key: `in-${o.id}`, type: 'in', order: o })),
          ...exits.map((o): Row => ({ key: `out-${o.id}`, type: 'out', order: o })),
        ];
        all.sort((a, b) => parseApiDate(b.order.created_at).getTime() - parseApiDate(a.order.created_at).getTime());
        setRows(all);
        setError(null);
      })
      .catch((err) => {
        if (isAbort(err)) return;
        setRows(null);
        setError(describeError(err, 'The orders could not be loaded right now.'));
      });
    return () => controller.abort();
  }, [version]);

  const shown = useMemo(() => (rows ?? []).filter((r) => filter === 'all' || r.type === filter), [rows, filter]);

  return (
    <div className="max-w-6xl">
      <h1 className="text-2xl font-semibold text-slate-900">Inventory · Orders</h1>
      <p className="mt-1 text-sm">
        Every delivery received and every allocation or consumption, newest first. This list is read only.{' '}
        <Link href="/backoffice/inventory/products" className="underline">Back to products</Link>
      </p>

      <label className="mt-4 block text-sm font-medium text-slate-900">Show
        <select className={`${field} mt-1 block`} value={filter} onChange={(e) => setFilter(e.target.value as Filter)}>
          <option value="all">All orders</option>
          <option value="in">Inbound only</option>
          <option value="out">Outbound only</option>
        </select>
      </label>

      {error && (
        <div role="alert" className="mt-4 rounded-md border border-red-300 bg-red-50 p-4 text-sm text-red-900">
          <p>{error}</p>
          <button onClick={() => { setError(null); setVersion((v) => v + 1); }} className="mt-2 underline">Try again</button>
        </div>
      )}
      {!error && rows === null && <p className="mt-6 text-sm" role="status">Loading orders…</p>}
      {rows !== null && shown.length === 0 && (
        <p className="mt-6 rounded-md border border-slate-200 bg-white p-4 text-sm">
          {rows.length === 0 ? 'No orders have been registered yet.' : 'No orders match this filter.'}
        </p>
      )}

      {shown.length > 0 && (
        <div className="mt-4 overflow-x-auto rounded-lg border border-slate-200 bg-white">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs tracking-wide text-slate-600 uppercase">
              <tr>
                <th scope="col" className="px-4 py-3">Date</th>
                <th scope="col" className="px-4 py-3">Product</th>
                <th scope="col" className="px-4 py-3">Type</th>
                <th scope="col" className="px-4 py-3 text-right">Quantity</th>
                <th scope="col" className="px-4 py-3">Details</th>
                <th scope="col" className="px-4 py-3">Registered by (user UUID)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {shown.map(({ key, type, order }) => {
                const inbound = type === 'in';
                const detail = inbound
                  ? `From ${(order as AssetEntry).supplier}`
                  : (order as AssetExit).exit_type === 'allocation'
                    ? `${EXIT_TYPE_LABELS.allocation}: ${(order as AssetExit).assigned_to}`
                    : EXIT_TYPE_LABELS.consumption;
                return (
                  <tr key={key} className={inbound ? 'bg-teal-50/40' : 'bg-orange-50/40'}>
                    <td className="px-4 py-3 whitespace-nowrap">{formatApiDate(order.created_at)}</td>
                    <td className="px-4 py-3">
                      <span className="font-medium text-slate-900">{order.asset.name}</span>
                      <span className="block font-mono text-xs">{order.asset.sku} · {order.office}</span>
                    </td>
                    <td className="px-4 py-3"><OrderTypeBadge type={type} exitType={inbound ? undefined : (order as AssetExit).exit_type} /></td>
                    <td className={`px-4 py-3 text-right font-semibold tabular-nums ${inbound ? 'text-teal-800' : 'text-orange-800'}`}>
                      <span className="sr-only">{inbound ? 'plus ' : 'minus '}</span>{inbound ? '+' : '−'}{order.quantity}
                    </td>
                    <td className="px-4 py-3">{detail}</td>
                    <td className="px-4 py-3 font-mono text-xs break-all">{order.user_uuid}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
