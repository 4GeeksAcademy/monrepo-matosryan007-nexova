"use client";

// Last resort: replaces the root layout when the layout itself fails, so it brings its own <html>/<body>.
// Plain styles only: nothing here may depend on the code that just failed.
export default function GlobalError({ error, retry }: { error: unknown; retry: () => void }) {
  console.error(error);
  return (
    <html lang="en">
      <body style={{ fontFamily: 'system-ui, sans-serif', margin: 0, display: 'grid', minHeight: '100vh', placeItems: 'center', background: '#f8fafc', color: '#0f172a' }}>
        <div role="alert" style={{ maxWidth: 440, padding: 32, textAlign: 'center' }}>
          <h1 style={{ fontSize: 22 }}>Something went wrong</h1>
          <p style={{ marginTop: 12, fontSize: 15 }}>The page could not be shown. Your data is safe. Try again, or come back in a few minutes.</p>
          <p style={{ marginTop: 24 }}>
            <button type="button" onClick={() => retry()} style={{ padding: '10px 18px', fontSize: 15, cursor: 'pointer' }}>Try again</button>
            {' '}
            {/* A plain link on purpose: a full page load is the safe way out when the router or layout is what broke. */}
            {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
            <a href="/" style={{ marginLeft: 12, fontSize: 15 }}>Go to the home page</a>
          </p>
        </div>
      </body>
    </html>
  );
}
