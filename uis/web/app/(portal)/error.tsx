"use client";

import ErrorFallback from '@/components/ErrorFallback';

export default function Error({ error, retry }: { error: unknown; retry: () => void }) {
  return <ErrorFallback error={error} retry={retry} homeHref="/login" homeLabel="Back to sign in" lang="en" />;
}
