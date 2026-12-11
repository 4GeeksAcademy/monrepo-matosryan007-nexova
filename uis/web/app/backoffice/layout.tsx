import type { Metadata } from 'next';
import BackofficeShell from '@/components/backoffice/BackofficeShell';
import '../globals.css';

export const metadata: Metadata = {
  title: 'Nexova Backoffice',
  robots: { index: false, follow: false },
};

export default function BackofficeRootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full bg-slate-50 font-sans text-slate-700">
        <BackofficeShell>{children}</BackofficeShell>
      </body>
    </html>
  );
}
