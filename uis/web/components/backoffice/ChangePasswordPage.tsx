"use client";

import Link from 'next/link';
import { FormEvent, useState } from 'react';
import { ApiError, changePassword } from '@/lib/backoffice/api';
import { describeError } from '@/lib/errors';

const input = 'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-900';

export default function ChangePasswordPage() {
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState('');

  async function submit(event: FormEvent) {
    event.preventDefault();
    setDone(false);
    if (next !== confirm) { setError('The two new passwords do not match.'); return; }
    setError(''); setBusy(true);
    try {
      await changePassword(current, next);
      setCurrent(''); setNext(''); setConfirm('');
      setDone(true);
    } catch (err) {
      // A 401 has already cleared the token; the shell redirects to /login.
      if (err instanceof ApiError && err.status === 401) return;
      setError(describeError(err, 'We could not change your password. Please try again.'));
    } finally { setBusy(false); }
  }

  return (
    <div className="max-w-xl">
      <h1 className="text-2xl font-semibold text-slate-900">Change password</h1>
      <p className="mt-1 text-sm">Enter your current password, then choose a new one (at least 8 characters).</p>
      <form onSubmit={submit} className="mt-6 space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <label className="block text-sm font-medium">Current password
          <input required type="password" autoComplete="current-password" className={input} value={current} onChange={(e) => setCurrent(e.target.value)} />
        </label>
        <label className="block text-sm font-medium">New password
          <input required minLength={8} type="password" autoComplete="new-password" className={input} value={next} onChange={(e) => setNext(e.target.value)} />
        </label>
        <label className="block text-sm font-medium">Confirm new password
          <input required minLength={8} type="password" autoComplete="new-password" className={input} value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        </label>
        <div className="flex items-center gap-4">
          <button disabled={busy} className="rounded-md bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900 disabled:opacity-50">{busy ? 'Saving…' : 'Change password'}</button>
          {done && <p role="status" className="text-sm text-teal-800">Password changed.</p>}
          {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        </div>
        <p className="text-sm"><Link href="/forgot-password" className="text-teal-800 underline">Forgot your current password?</Link></p>
      </form>
    </div>
  );
}
