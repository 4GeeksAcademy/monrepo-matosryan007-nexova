import type { Metadata, Viewport } from 'next';
import '../globals.css';

export const metadata: Metadata = { title: 'Nexova' };
export const viewport: Viewport = { themeColor: '#042f2e' };

export default function EnglishRootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="flex min-h-full flex-col bg-slate-50 font-sans text-slate-700">{children}</body>
    </html>
  );
}
