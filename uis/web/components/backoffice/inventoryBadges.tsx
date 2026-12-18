import { STOCK_LEVEL_LABELS, stockLevel, type ExitType } from '@/lib/backoffice/inventoryTypes';

// Colour is never the only signal: every badge also has an icon and a text label.
const LEVEL_STYLE = {
  healthy: { box: 'bg-teal-100 text-teal-900', icon: '✔' },
  low: { box: 'bg-amber-100 text-amber-900', icon: '⚠' },
  out: { box: 'bg-red-100 text-red-900', icon: '✖' },
} as const;

/** Units on hand plus a level badge (thresholds are documented on `stockLevel`). */
export function StockBadge({ units }: { units: number }) {
  const level = stockLevel(units);
  const { box, icon } = LEVEL_STYLE[level];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-sm font-medium ${box}`}>
      <span aria-hidden="true">{icon}</span>
      <span className="tabular-nums">{units}</span>
      <span className="text-xs font-normal">{STOCK_LEVEL_LABELS[level]}</span>
    </span>
  );
}

/** Inbound (stock goes up) or outbound (stock goes down), with the exit type for outbound orders. */
export function OrderTypeBadge({ type, exitType }: { type: 'in' | 'out'; exitType?: ExitType }) {
  const inbound = type === 'in';
  const label = inbound ? 'Inbound' : exitType === 'consumption' ? 'Outbound · consumption' : 'Outbound · allocation';
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${inbound ? 'bg-teal-100 text-teal-900' : 'bg-orange-100 text-orange-900'}`}>
      <span aria-hidden="true">{inbound ? '▲' : '▼'}</span>
      {label}
    </span>
  );
}
