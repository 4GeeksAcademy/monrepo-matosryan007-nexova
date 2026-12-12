"use client";

import Link from 'next/link';
import { useEffect } from 'react';

const TEXT = {
  en: {
    title: 'Something went wrong',
    body: "This page ran into a problem. Your data is safe. Try again, or go back to the start.",
    retry: 'Try again',
    reference: 'Reference',
  },
  es: {
    title: 'Algo ha salido mal',
    body: 'Esta página ha tenido un problema. Tus datos están a salvo. Inténtalo de nuevo o vuelve al inicio.',
    retry: 'Reintentar',
    reference: 'Referencia',
  },
} as const;

/** Shared fallback for every error boundary. Shows no technical text: the error goes to the console only,
 *  and the digest (a hash, not a message) is offered as a reference for support. */
export default function ErrorFallback({
  error, retry, homeHref, homeLabel, lang = 'en',
}: {
  error: unknown; retry: () => void; homeHref: string; homeLabel: string; lang?: 'en' | 'es';
}) {
  useEffect(() => { console.error(error); }, [error]);
  const t = TEXT[lang];
  const digest = error instanceof Error && 'digest' in error ? String((error as Error & { digest?: string }).digest ?? '') : '';
  return (
    <div role="alert" className="mx-auto my-16 max-w-lg rounded-xl border border-red-200 bg-red-50 p-8 text-center text-red-900">
      <h1 className="text-xl font-semibold">{t.title}</h1>
      <p className="mt-3 text-sm">{t.body}</p>
      <div className="mt-6 flex justify-center gap-4">
        <button type="button" onClick={() => retry()} className="rounded-md bg-red-800 px-4 py-2 text-sm font-medium text-white hover:bg-red-900">{t.retry}</button>
        <Link href={homeHref} className="rounded-md border border-red-800 px-4 py-2 text-sm font-medium text-red-900 hover:bg-red-100">{homeLabel}</Link>
      </div>
      {digest && <p className="mt-4 text-xs text-red-700">{t.reference}: {digest}</p>}
    </div>
  );
}
