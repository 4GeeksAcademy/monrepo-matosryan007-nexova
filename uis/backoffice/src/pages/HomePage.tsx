import { Link } from 'react-router-dom';

export default function HomePage() {
  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-semibold text-slate-900">Overview</h1>
      <p className="mt-2">Internal tools for Nexova teams. More departments will be added here.</p>
      <Link
        to="/support/incident-analysis"
        className="mt-6 block rounded-lg border border-slate-200 bg-white p-5 hover:border-teal-600"
      >
        <p className="text-xs font-semibold tracking-wide text-teal-700 uppercase">Customer Support</p>
        <p className="mt-1 text-lg font-medium text-slate-900">Incident analysis</p>
        <p className="mt-1 text-sm">
          Upload the helpdesk export to see incident categories, status, data quality and customer
          satisfaction before the client review.
        </p>
      </Link>
    </div>
  );
}
