import type { Metadata } from 'next';
import ChangePasswordPage from '@/components/backoffice/ChangePasswordPage';

export const metadata: Metadata = { title: 'Change password | Nexova' };

export default function Route() {
  return <ChangePasswordPage />;
}
