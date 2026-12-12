"use client";

import Link from 'next/link';
import { FormEvent, useState } from 'react';
import { ApiError, login, register } from '@/lib/backoffice/api';
import { describeError } from '@/lib/errors';

interface Props { onAuthenticated: () => void; notice?: string }

export default function LoginPage({ onAuthenticated, notice }: Props) {
  const [mode, setMode] = useState<'login' | 'register'>(notice ? 'login' : 'register');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<'user' | 'manager' | 'admin'>('user');
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');
  const [error, setError] = useState('');
  const [taken, setTaken] = useState(false); // the address already has an account: offer to sign in instead
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(''); setTaken(false); setBusy(true);
    try {
      let registered = false;
      if (mode === 'register') {
        try {
          await register({ email, password, role, ...(name && { name }), ...(phone && { phone }), ...(address && { address }) });
          registered = true;
        } catch (err) {
          setTaken(err instanceof ApiError && err.status === 409);
          setError(describeError(err, 'We could not create your account. Please try again.'));
          return;
        }
      }
      try {
        await login(email, password);
        onAuthenticated();
      } catch (err) {
        if (registered) {
          // The account exists now: retrying "Create account" would only say the address is taken.
          setMode('login');
          setError('Your account was created, but we could not sign you in. Please sign in with the details you just entered.');
        } else {
          setError(describeError(err, 'We could not sign you in. Please try again.'));
        }
      }
    } finally { setBusy(false); }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-teal-950 px-4">
      <form onSubmit={submit} className="w-full max-w-md rounded-2xl bg-white p-8 shadow-xl">
        <p className="text-sm font-semibold uppercase tracking-widest text-teal-700">Nexova Solutions</p>
        <h1 className="mt-2 text-3xl font-semibold text-slate-900">{mode === 'login' ? 'Sign in with your existing profile' : 'Create your profile'}</h1>
        <p className="mt-2 text-sm text-slate-600">User credentials are required. Profile details are optional.</p>
        <div className="mt-6 space-y-4">
          <label className="block text-sm font-medium">Email<input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1 w-full rounded border p-2" /></label>
          <label className="block text-sm font-medium">Password<input required minLength={8} type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1 w-full rounded border p-2" /></label>
          {mode === 'register' && <>
            <label className="block text-sm font-medium">Role<select value={role} onChange={(e) => setRole(e.target.value as 'user' | 'manager' | 'admin')} className="mt-1 w-full rounded border bg-white p-2"><option value="user">User</option><option value="manager">Manager</option><option value="admin">Admin</option></select></label>
            <label className="block text-sm font-medium">Name (optional)<input value={name} onChange={(e) => setName(e.target.value)} className="mt-1 w-full rounded border p-2" /></label>
            <label className="block text-sm font-medium">Phone (optional)<input value={phone} onChange={(e) => setPhone(e.target.value)} className="mt-1 w-full rounded border p-2" /></label>
            <label className="block text-sm font-medium">Address (optional)<input value={address} onChange={(e) => setAddress(e.target.value)} className="mt-1 w-full rounded border p-2" /></label>
          </>}
        </div>
        {notice && <p role="status" className="mt-4 text-sm text-teal-800">{notice}</p>}
        {error && (
          <p role="alert" className="mt-4 text-sm text-red-700">
            {error}{' '}
            {taken && <button type="button" onClick={() => { setMode('login'); setError(''); setTaken(false); }} className="underline">Sign in instead</button>}
          </p>
        )}
        <button disabled={busy} className="mt-6 w-full rounded bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50">{busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Create account'}</button>
        {mode === 'login' && <Link href="/forgot-password" className="mt-4 block text-center text-sm text-teal-800 underline">Forgot your password?</Link>}
        <button type="button" onClick={() => setMode(mode === 'login' ? 'register' : 'login')} className="mt-4 w-full text-sm text-teal-800 underline">{mode === 'login' ? 'Create a new profile' : 'Already have a profile? Sign in'}</button>
      </form>
    </main>
  );
}
