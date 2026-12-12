"use client";

import ErrorFallback from '@/components/ErrorFallback';

export default function Error({ error, retry }: { error: unknown; retry: () => void }) {
  return <ErrorFallback error={error} retry={retry} homeHref="/tracker" homeLabel="Back to the pipeline" lang="en" />;
}
