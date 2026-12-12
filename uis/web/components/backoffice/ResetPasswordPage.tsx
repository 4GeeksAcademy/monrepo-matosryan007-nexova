"use client";

import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { FormEvent, useState } from 'react';
import { ApiError, resetPassword } from '@/lib/backoffice/api';
import { describeError } from '@/lib/errors';
import AuthCard from './AuthCard';

export default function ResetPasswordPage() {
  const router = useRouter();
  const token = useSearchParams().get('token');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [linkProblem, setLinkProblem] = useState(false); // the server rejected the token itself (400)

  if (!token) {
    return (
      <AuthCard title="Reset link not valid">
        <p role="alert" className="mt-4 text-sm text-red-700">This link is missing its reset token. Request a new one.</p>
        <Link href="/forgot-password" className="mt-6 block text-center text-sm text-teal-800 underline">Request a new link</Link>
      </AuthCard>
    );
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (password !== confirm) { setError('The two passwords do not match.'); return; }
    setError(''); setLinkProblem(false); setBusy(true);
    try {
      await resetPassword(token!, password);
      router.replace('/login?reset=1');
    } catch (err) {
      setLinkProblem(err instanceof ApiError && err.status === 400);
      setError(describeError(err, 'We could not reset your password. Please try again.'));
      setBusy(false);
    }
  }

  return (
    <AuthCard title="Choose a new password" intro="Use at least 8 characters.">
      <form onSubmit={submit} className="mt-6 space-y-4">
        <label className="block text-sm font-medium">New password
          <input required minLength={8} type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1 w-full rounded border p-2" />
        </label>
        <label className="block text-sm font-medium">Confirm new password
          <input required minLength={8} type="password" autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} className="mt-1 w-full rounded border p-2" />
        </label>
        {error && (
          <p role="alert" className="text-sm text-red-700">
            {error} {linkProblem && <Link href="/forgot-password" className="underline">Request a new link</Link>}
          </p>
        )}
        <button disabled={busy} className="w-full rounded bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50">{busy ? 'Please wait…' : 'Update password'}</button>
      </form>
    </AuthCard>
  );
}
