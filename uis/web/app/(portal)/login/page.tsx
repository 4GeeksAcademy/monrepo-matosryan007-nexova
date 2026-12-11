import type { Metadata } from 'next';
import LoginScreen from '@/components/backoffice/LoginScreen';

export const metadata: Metadata = { title: 'Sign in | Nexova' };

export default function LoginRoute() {
  return <LoginScreen />;
}
