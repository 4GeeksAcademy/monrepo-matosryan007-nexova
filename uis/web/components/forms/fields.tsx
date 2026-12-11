import type { ChangeEventHandler, FocusEventHandler, InputHTMLAttributes } from 'react';

export const inputClass = 'mt-2 block min-h-12 w-full rounded-xl border border-slate-400 bg-white px-4 py-3 text-slate-950 focus:border-teal-700 focus:outline focus:outline-2 focus:outline-teal-700';

export function ErrorText({ name, message = '' }: { name: string; message?: string }) {
  return <p id={`${name}-error`} data-error-for={name} className={`mt-2 text-sm font-semibold text-red-700 ${message ? '' : 'hidden'}`}>{message}</p>;
}

const invalidClass = (error?: string) => (error ? ' ring-2 ring-red-600' : '');

interface FieldProps extends InputHTMLAttributes<HTMLInputElement> { name: string; label: string; optionalLabel?: string; error?: string; }

export function Field({ name, label, optionalLabel, error, type = 'text', ...rest }: FieldProps) {
  const required = !optionalLabel;
  return <div>
    <label className="font-bold text-slate-900" htmlFor={name}>{optionalLabel ? `${label} (${optionalLabel})` : label}{required && <> <span aria-hidden="true">*</span></>}</label>
    <input className={inputClass + invalidClass(error)} id={name} name={name} type={type} required={required} aria-invalid={Boolean(error)} aria-describedby={`${name}-error`} {...rest} />
    <ErrorText name={name} message={error} />
  </div>;
}

interface SelectFieldProps { name: string; label: string; placeholder: string; options: readonly { value: string; label: string }[]; value?: string; error?: string; onChange?: ChangeEventHandler<HTMLSelectElement>; onBlur?: FocusEventHandler<HTMLSelectElement>; }

export function SelectField({ name, label, placeholder, options, value, error, onChange, onBlur }: SelectFieldProps) {
  return <div>
    <label className="font-bold text-slate-900" htmlFor={name}>{label} <span aria-hidden="true">*</span></label>
    <select className={inputClass + invalidClass(error)} id={name} name={name} required aria-invalid={Boolean(error)} aria-describedby={`${name}-error`} value={value} onChange={onChange} onBlur={onBlur}>
      <option value="">{placeholder}</option>
      {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
    <ErrorText name={name} message={error} />
  </div>;
}
