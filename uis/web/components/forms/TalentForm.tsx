"use client";

import { FormEvent, useMemo, useState } from 'react';
import { content, type Locale } from '@/lib/public/content';
import { commentsCounter, emptyTalentValues, TALENT_FIELDS, validateTalent, type TalentField, type TalentValues } from '@/lib/public/talentValidation';
import { ErrorText, Field, SelectField, inputClass } from './fields';

const buttonClass = 'inline-flex min-h-12 items-center justify-center rounded-xl bg-teal-700 px-6 py-3 font-bold text-white hover:bg-teal-800';

export default function TalentForm({ locale }: { locale: Locale }) {
  const { success, form: f } = content[locale].talent;
  const [values, setValues] = useState<TalentValues>(emptyTalentValues);
  const [touched, setTouched] = useState<ReadonlySet<TalentField>>(new Set());
  const [sent, setSent] = useState(false);

  const errors = useMemo(() => validateTalent(values, locale), [locale, values]);
  const summary = TALENT_FIELDS.filter((name) => touched.has(name) && errors[name]);
  const visible = (name: TalentField) => (touched.has(name) ? errors[name] : undefined);
  const comments = values.comments ?? '';
  const text = (name: Exclude<TalentField, 'dataPolicy'>) => values[name] ?? '';

  function touch(name: TalentField) { setTouched((current) => new Set(current).add(name)); }
  function update(name: TalentField, value: string | boolean) {
    setValues((current) => ({ ...current, [name]: value }));
    touch(name);
    setSent(false);
  }
  function focusField(name: TalentField) {
    (document.getElementById(name === 'availability' ? 'availability' : name) as HTMLElement | null)?.focus();
  }
  function submit(event: FormEvent) {
    event.preventDefault();
    setSent(false);
    setTouched(new Set(TALENT_FIELDS));
    const first = TALENT_FIELDS.find((name) => errors[name]);
    if (first) { focusField(first); return; }
    // Deliberately no request, storage, logging, or backend submission (as in M1).
    setValues(emptyTalentValues());
    setTouched(new Set());
    setSent(true);
  }
  function reset(event: FormEvent) {
    event.preventDefault();
    setValues(emptyTalentValues());
    setTouched(new Set());
    setSent(false);
    focusField('fullName');
  }

  return <div>
    {sent && <section tabIndex={-1} role="status" ref={(node) => node?.focus()} className="mb-6 rounded-2xl border border-teal-600 bg-teal-50 p-7 text-teal-950"><h2 className="text-2xl font-bold">{success.heading}</h2><p className="mt-4 leading-7">{success.received}</p><p className="mt-4 leading-7">{success.linkedin}</p><a className="mt-4 inline-block font-bold underline" href="https://linkedin.com/company/nexova">LinkedIn</a><p className="mt-4 text-sm">{success.simulated}</p></section>}
    {summary.length > 0 && <div role="alert" className="mb-8 rounded-xl border border-red-300 bg-red-50 p-5 text-red-900"><h2 className="font-bold">{f.errorsHeading}</h2><ul className="mt-3 list-disc space-y-2 pl-5">{summary.map((name) => <li key={name}><a className="font-semibold underline" href={`#${name}`} onClick={(event) => { event.preventDefault(); focusField(name); }}>{errors[name]}</a></li>)}</ul></div>}
    <form onSubmit={submit} onReset={reset} noValidate className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-9">
      <p className="mb-8 text-sm">{f.required}</p>
      <fieldset><legend className="mb-6 text-xl font-black text-slate-950">01 / {f.contactLegend}</legend><div className="grid gap-6 sm:grid-cols-2">
        <Field name="fullName" label={f.fullName} value={text('fullName')} error={visible('fullName')} onBlur={() => touch('fullName')} onChange={(e) => update('fullName', e.target.value)} />
        <Field name="email" label={f.email} type="email" value={text('email')} error={visible('email')} onBlur={() => touch('email')} onChange={(e) => update('email', e.target.value)} />
        <Field name="phone" label={f.phone} type="tel" placeholder="+34 612 345 678" value={text('phone')} error={visible('phone')} onBlur={() => touch('phone')} onChange={(e) => update('phone', e.target.value)} />
        <SelectField name="country" label={f.country} placeholder={f.selectPlaceholder} options={f.countries} value={text('country')} error={visible('country')} onBlur={() => touch('country')} onChange={(e) => update('country', e.target.value)} />
      </div></fieldset>
      <fieldset className="mt-10"><legend className="mb-6 text-xl font-black text-slate-950">02 / {f.profileLegend}</legend><div className="grid gap-6 sm:grid-cols-2">
        <Field name="experience" label={f.experience} type="number" min={0} max={50} step="any" value={text('experience')} error={visible('experience')} onBlur={() => touch('experience')} onChange={(e) => update('experience', e.target.value)} />
        <SelectField name="sector" label={f.sector} placeholder={f.selectPlaceholder} options={f.sectors} value={text('sector')} error={visible('sector')} onBlur={() => touch('sector')} onChange={(e) => update('sector', e.target.value)} />
        <SelectField name="english" label={f.english} placeholder={f.selectPlaceholder} options={f.englishLevels} value={text('english')} error={visible('english')} onBlur={() => touch('english')} onChange={(e) => update('english', e.target.value)} />
        <Field name="linkedin" label={f.linkedin} optionalLabel={f.optional} type="url" value={text('linkedin')} error={visible('linkedin')} onBlur={() => touch('linkedin')} onChange={(e) => update('linkedin', e.target.value)} />
      </div></fieldset>
      <fieldset className="mt-8"><legend className="font-bold text-slate-900">{f.availability} *</legend><div className="mt-3 grid gap-3 sm:grid-cols-2">{f.availabilities.map((o, i) => <label key={o.value} className="flex min-h-12 cursor-pointer items-center gap-3 rounded-xl border border-slate-300 p-4"><input id={i === 0 ? 'availability' : `availability-${i}`} name="availability" value={o.value} type="radio" checked={text('availability') === o.value} onChange={(e) => update('availability', e.target.value)} className="size-5 accent-teal-700" />{o.label}</label>)}</div><ErrorText name="availability" message={visible('availability')} /></fieldset>
      <div className="mt-8"><label htmlFor="comments" className="font-bold text-slate-900">{f.comments}</label><textarea id="comments" name="comments" rows={4} maxLength={500} value={comments} onChange={(e) => update('comments', e.target.value)} className={inputClass} /><p className="mt-2 text-sm" aria-live="polite">{commentsCounter(comments.length, locale)}</p><ErrorText name="comments" message={visible('comments')} /></div>
      <details className="mt-6 rounded-xl bg-slate-50 p-4"><summary className="cursor-pointer font-bold text-teal-900">{f.policyTitle}</summary><p className="mt-3 text-sm leading-6">{f.policyText}</p></details>
      <div className="mt-6"><label className="flex items-start gap-3 font-semibold text-slate-900"><input className="mt-1 size-5 shrink-0 accent-teal-700" type="checkbox" id="dataPolicy" checked={values.dataPolicy} onChange={(e) => update('dataPolicy', e.target.checked)} /><span>{f.accept} *</span></label><ErrorText name="dataPolicy" message={visible('dataPolicy')} /></div>
      <div className="mt-8 flex flex-wrap gap-4"><button type="submit" className={buttonClass}>{f.submit}</button><button type="reset" className="min-h-12 rounded-xl border border-slate-400 px-6 py-3 font-bold text-slate-800">{f.clear}</button></div>
    </form>
  </div>;
}
