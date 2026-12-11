import type { Metadata } from 'next';
import ForgotPasswordPage from '@/components/backoffice/ForgotPasswordPage';

export const metadata: Metadata = { title: 'Forgot password | Nexova' };

export default function Route() {
  return <ForgotPasswordPage />;
}
