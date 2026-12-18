"use client";

import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useSyncExternalStore, type ReactNode } from 'react';
import { clearAccessToken, getAccessToken, subscribeToAuth } from '@/lib/backoffice/api';

const BASE = '/backoffice';

function NavItem({ href, end, children }: { href: string; end?: boolean; children: ReactNode }) {
  const pathname = usePathname();
  const active = end ? pathname === href : pathname.startsWith(href);
  return (
    <Link
      href={href}
      aria-current={active ? 'page' : undefined}
      className={`block rounded-md px-3 py-2 text-sm font-medium ${active ? 'bg-teal-800 text-white' : 'text-teal-100 hover:bg-teal-900'}`}
    >
      {children}
    </Link>
  );
}

/** Auth gate + sidebar (redirects to /login without a token). The token stays in localStorage as before (see MIGRATION.md). */
export default function BackofficeShell({ children }: { children: ReactNode }) {
  // undefined on the server / first render: avoids flashing the login form before we can read storage.
  const token = useSyncExternalStore(subscribeToAuth, getAccessToken, () => undefined);
  const router = useRouter();
  // Signed out (logout, missing token, or a 401 that cleared it): go to the login page.
  useEffect(() => { if (token === null) router.replace('/login'); }, [token, router]);
  if (!token) return null;
  return (
    <div className="flex min-h-screen">
      <aside className="w-60 shrink-0 bg-teal-950 p-4">
        <p className="mb-6 px-3 text-lg font-semibold text-white">Nexova Backoffice</p>
        <button onClick={clearAccessToken} className="mb-4 px-3 text-sm text-teal-200 underline">Sign out</button>
        <nav aria-label="Main" className="space-y-1">
          <NavItem href={BASE} end>Overview</NavItem>
          <p className="px-3 pt-4 pb-1 text-xs font-semibold tracking-wide text-teal-300 uppercase">Incidents</p>
          <NavItem href={`${BASE}/incidents/new`}>Report an incident</NavItem>
          <NavItem href={`${BASE}/incidents`} end>Incident list</NavItem>
          <p className="px-3 pt-4 pb-1 text-xs font-semibold tracking-wide text-teal-300 uppercase">Customer Support</p>
          <NavItem href={`${BASE}/support/incident-analysis`}>Incident analysis</NavItem>
          <p className="px-3 pt-4 pb-1 text-xs font-semibold tracking-wide text-teal-300 uppercase">Operations</p>
          <NavItem href={`${BASE}/operations/suppliers`}>Supplier directory</NavItem>
          <p className="px-3 pt-4 pb-1 text-xs font-semibold tracking-wide text-teal-300 uppercase">Inventory</p>
          <NavItem href={`${BASE}/inventory/products`}>Products</NavItem>
          <NavItem href={`${BASE}/inventory/orders/inbound`}>Register delivery</NavItem>
          <NavItem href={`${BASE}/inventory/orders/outbound`}>Allocate or consume</NavItem>
          <NavItem href={`${BASE}/inventory/orders`} end>Orders</NavItem>
          <p className="px-3 pt-4 pb-1 text-xs font-semibold tracking-wide text-teal-300 uppercase">Account</p>
          <NavItem href="/account/profile">My profile</NavItem>
          <NavItem href="/change-password">Change password</NavItem>
        </nav>
      </aside>
      <main className="min-w-0 flex-1 p-8">{children}</main>
    </div>
  );
}
