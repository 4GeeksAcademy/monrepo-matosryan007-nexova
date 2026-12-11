"use client";

import { useRouter, useSearchParams } from 'next/navigation';
import { useEffect, useSyncExternalStore } from 'react';
import { getAccessToken, subscribeToAuth } from '@/lib/backoffice/api';
import LoginPage from './LoginPage';

/** /login: shows the form, and sends already signed-in users on to the backoffice. */
export default function LoginScreen() {
  const router = useRouter();
  const justReset = useSearchParams().get('reset') === '1';
  const token = useSyncExternalStore(subscribeToAuth, getAccessToken, () => undefined);
  useEffect(() => { if (token) router.replace('/backoffice'); }, [token, router]);
  if (token === undefined || token) return null;
  return <LoginPage notice={justReset ? 'Password updated. Sign in with your new password.' : undefined} onAuthenticated={() => router.replace('/backoffice')} />;
}
