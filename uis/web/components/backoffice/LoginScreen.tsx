"use client";

import { useRouter } from 'next/navigation';
import { useEffect, useSyncExternalStore } from 'react';
import { getAccessToken, subscribeToAuth } from '@/lib/backoffice/api';
import LoginPage from './LoginPage';

/** /login: shows the form, and sends already signed-in users on to the backoffice. */
export default function LoginScreen() {
  const router = useRouter();
  const token = useSyncExternalStore(subscribeToAuth, getAccessToken, () => undefined);
  useEffect(() => { if (token) router.replace('/backoffice'); }, [token, router]);
  if (token === undefined || token) return null;
  return <LoginPage onAuthenticated={() => router.replace('/backoffice')} />;
}
