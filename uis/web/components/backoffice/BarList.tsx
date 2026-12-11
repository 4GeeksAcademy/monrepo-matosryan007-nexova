export interface BarItem {
  label: string;
  count: number;
}

// Horizontal bars with the numbers printed next to them, so nothing depends on
// colour or on reading the bar length.
export default function BarList({
  title,
  items,
  total,
  showPercent = true,
}: {
  title: string;
  items: BarItem[];
  total: number;
  showPercent?: boolean;
}) {
  const max = Math.max(1, ...items.map((i) => i.count));
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      <h2 className="text-sm font-semibold text-slate-900">{title}</h2>
      <ul className="mt-4 space-y-3">
        {items.map((item) => {
          const percent = total ? (100 * item.count) / total : 0;
          return (
            <li key={item.label}>
              <div className="flex justify-between text-sm">
                <span>{item.label}</span>
                <span className="tabular-nums">
                  <strong className="text-slate-900">{item.count}</strong>
                  {showPercent && <span className="ml-2 text-slate-500">{percent.toFixed(1)}%</span>}
                </span>
              </div>
              <div className="mt-1 h-2 rounded bg-slate-100" aria-hidden="true">
                <div className="h-2 rounded bg-teal-600" style={{ width: `${(100 * item.count) / max}%` }} />
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
