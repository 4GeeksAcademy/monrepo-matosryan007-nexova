import type { ReactNode } from 'react';

/** Centered card used by the signed-out password pages (same look as the login form). */
export default function AuthCard({ title, intro, children }: { title: string; intro?: string; children: ReactNode }) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-teal-950 px-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-8 shadow-xl">
        <p className="text-sm font-semibold uppercase tracking-widest text-teal-700">Nexova Solutions</p>
        <h1 className="mt-2 text-3xl font-semibold text-slate-900">{title}</h1>
        {intro && <p className="mt-2 text-sm text-slate-600">{intro}</p>}
        {children}
      </div>
    </main>
  );
}
