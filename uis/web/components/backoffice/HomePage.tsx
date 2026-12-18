import Link from 'next/link';

export default function HomePage() {
  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-semibold text-slate-900">Overview</h1>
      <p className="mt-2">Internal tools for Nexova teams. More departments will be added here.</p>
      <Link
        href="/backoffice/incidents/new"
        className="mt-6 block rounded-lg border border-slate-200 bg-white p-5 hover:border-teal-600"
      >
        <p className="text-xs font-semibold tracking-wide text-teal-700 uppercase">Incidents</p>
        <p className="mt-1 text-lg font-medium text-slate-900">Report an incident</p>
        <p className="mt-1 text-sm">
          Register a problem from a client, an office or an internal team in the central incident manager,
          then follow it from the incident list until it is resolved.
        </p>
      </Link>
      <Link
        href="/backoffice/support/incident-analysis"
        className="mt-4 block rounded-lg border border-slate-200 bg-white p-5 hover:border-teal-600"
      >
        <p className="text-xs font-semibold tracking-wide text-teal-700 uppercase">Customer Support</p>
        <p className="mt-1 text-lg font-medium text-slate-900">Incident analysis</p>
        <p className="mt-1 text-sm">
          Upload the helpdesk export to see incident categories, status, data quality and customer
          satisfaction before the client review.
        </p>
      </Link>
      <Link
        href="/backoffice/operations/suppliers"
        className="mt-4 block rounded-lg border border-slate-200 bg-white p-5 hover:border-teal-600"
      >
        <p className="text-xs font-semibold tracking-wide text-teal-700 uppercase">Operations</p>
        <p className="mt-1 text-lg font-medium text-slate-900">Supplier directory</p>
        <p className="mt-1 text-sm">
          The single source of truth for external suppliers: country, services, current rate and
          whether each one is active or suspended.
        </p>
      </Link>
      <Link
        href="/backoffice/inventory/products"
        className="mt-4 block rounded-lg border border-slate-200 bg-white p-5 hover:border-teal-600"
      >
        <p className="text-xs font-semibold tracking-wide text-teal-700 uppercase">Operations</p>
        <p className="mt-1 text-lg font-medium text-slate-900">Equipment and supplies inventory</p>
        <p className="mt-1 text-sm">
          Current stock of laptops, peripherals, office supplies and training materials in Valencia and Miami,
          with deliveries received and allocations or consumption registered.
        </p>
      </Link>
    </div>
  );
}
