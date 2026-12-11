import type { Metadata } from 'next';
import { Suspense } from 'react';
import LoginScreen from '@/components/backoffice/LoginScreen';

export const metadata: Metadata = { title: 'Sign in | Nexova' };

export default function LoginRoute() {
  return <Suspense><LoginScreen /></Suspense>;
}
