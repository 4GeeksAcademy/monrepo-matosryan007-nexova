import type { Metadata } from 'next';
import AccountProfilePage from '@/components/backoffice/AccountProfilePage';

export const metadata: Metadata = { title: 'My profile | Nexova' };

export default function AccountProfileRoute() {
  return <AccountProfilePage />;
}
