import type { Metadata } from 'next';
import { Suspense } from 'react';
import ResetPasswordPage from '@/components/backoffice/ResetPasswordPage';

export const metadata: Metadata = { title: 'Reset password | Nexova' };

export default function Route() {
  return <Suspense><ResetPasswordPage /></Suspense>;
}
