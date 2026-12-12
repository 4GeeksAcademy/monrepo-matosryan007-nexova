"use client";

import Link from 'next/link';
import { FormEvent, useEffect, useState } from 'react';
import { ApiError, getMe, updateMyProfile, type Me } from '@/lib/backoffice/api';
import { describeError } from '@/lib/errors';

type Status = { kind: 'idle' } | { kind: 'saving' } | { kind: 'saved' } | { kind: 'error'; message: string };

const input = 'mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-slate-900';

export default function AccountProfilePage() {
  const [me, setMe] = useState<Me | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [address, setAddress] = useState('');
  const [status, setStatus] = useState<Status>({ kind: 'idle' });
  const [attempt, setAttempt] = useState(0); // bump to load again

  useEffect(() => {
    const controller = new AbortController();
    getMe(controller.signal)
      .then((data) => {
        setMe(data);
        setName(data.profile?.name ?? '');
        setPhone(data.profile?.phone ?? '');
        setAddress(data.profile?.address ?? '');
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === 'AbortError') return;
        // A 401 has already cleared the token; the shell redirects to /login.
        if (err instanceof ApiError && err.status === 401) return;
        setLoadError(describeError(err, 'We could not load your account.'));
      });
    return () => controller.abort();
  }, [attempt]);

  const retry = () => { setLoadError(null); setAttempt((a) => a + 1); };

  async function save(event: FormEvent) {
    event.preventDefault();
    setStatus({ kind: 'saving' });
    // Empty fields are sent as null: the API only accepts a non-empty name, and null clears a value.
    const orNull = (value: string) => value.trim() || null;
    try {
      const profile = await updateMyProfile({ name: orNull(name), phone: orNull(phone), address: orNull(address) });
      setMe((current) => (current ? { ...current, profile } : current));
      setStatus({ kind: 'saved' });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) return;
      setStatus({ kind: 'error', message: describeError(err, 'We could not save your profile. Please try again.') });
    }
  }

  const edited = (value: string) => { setStatus({ kind: 'idle' }); return value; };

  return (
    <div className="max-w-xl">
      <h1 className="text-2xl font-semibold text-slate-900">My profile</h1>
      <p className="mt-1 text-sm">Your account details. You can edit your name and contact information.</p>

      {loadError ? (
        <p role="alert" className="mt-6 text-sm text-red-700">
          {loadError} <button className="underline" onClick={retry}>Try again</button>{' '}
          or <Link href="/backoffice" className="underline">go back to the overview</Link>.
        </p>
      ) : !me ? (
        <p className="mt-6 text-sm" role="status">Loading your profile…</p>
      ) : (
        <form onSubmit={save} className="mt-6 space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div>
            <p className="text-sm font-medium">Email</p>
            <p className="mt-1 text-slate-900">{me.email}</p>
            <p className="text-xs text-slate-500">Role: {me.role}</p>
          </div>
          <label className="block text-sm font-medium">Name
            <input className={input} value={name} onChange={(e) => setName(edited(e.target.value))} autoComplete="name" />
          </label>
          <label className="block text-sm font-medium">Phone
            <input className={input} type="tel" value={phone} onChange={(e) => setPhone(edited(e.target.value))} autoComplete="tel" />
          </label>
          <label className="block text-sm font-medium">Address
            <input className={input} value={address} onChange={(e) => setAddress(edited(e.target.value))} autoComplete="street-address" />
          </label>
          <div className="flex items-center gap-4">
            <button disabled={status.kind === 'saving'} className="rounded-md bg-teal-800 px-4 py-2 text-sm font-medium text-white hover:bg-teal-900 disabled:opacity-50">
              {status.kind === 'saving' ? 'Saving…' : 'Save changes'}
            </button>
            {status.kind === 'saved' && <p role="status" className="text-sm text-teal-800">Profile saved.</p>}
            {status.kind === 'error' && <p role="alert" className="text-sm text-red-700">{status.message}</p>}
          </div>
        </form>
      )}

      <section className="mt-8 flex items-center justify-between rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Password</h2>
          <p className="mt-1 text-sm">Change the password you use to sign in.</p>
        </div>
        <Link href="/change-password" className="rounded-md border border-teal-800 px-4 py-2 text-sm font-medium text-teal-800 hover:bg-teal-50">Change password</Link>
      </section>
    </div>
  );
}
