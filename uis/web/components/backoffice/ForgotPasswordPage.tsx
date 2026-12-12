"use client";

import Link from 'next/link';
import { FormEvent, useState } from 'react';
import { forgotPassword } from '@/lib/backoffice/api';
import { describeError } from '@/lib/errors';
import AuthCard from './AuthCard';

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(''); setBusy(true);
    try {
      // The server answers the same for every valid address, so nothing here reveals who has an account.
      setMessage(await forgotPassword(email));
    } catch (err) {
      setError(describeError(err, 'We could not send the link. Please try again.'));
    } finally { setBusy(false); }
  }

  return (
    <AuthCard title="Forgot your password?" intro="Enter your email and we'll send you a link to choose a new one.">
      {message ? (
        <p role="status" className="mt-6 rounded-md bg-teal-50 p-3 text-sm text-teal-900">{message}</p>
      ) : (
        <form onSubmit={submit} className="mt-6 space-y-4">
          <label className="block text-sm font-medium">Email
            <input required type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1 w-full rounded border p-2" />
          </label>
          {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
          <button disabled={busy} className="w-full rounded bg-teal-800 px-4 py-2 font-semibold text-white disabled:opacity-50">{busy ? 'Please wait…' : 'Send reset link'}</button>
        </form>
      )}
      <Link href="/login" className="mt-6 block text-center text-sm text-teal-800 underline">Back to sign in</Link>
    </AuthCard>
  );
}
