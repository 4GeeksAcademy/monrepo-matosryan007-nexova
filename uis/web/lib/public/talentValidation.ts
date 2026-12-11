// Talent form validation. Rules and messages are ported 1:1 from the legacy
// uis/website/src/legacy/validation.js; only the DOM access was replaced by plain values.
import type { Locale } from './content';

export const TALENT_FIELDS = ['fullName', 'email', 'phone', 'country', 'experience', 'sector', 'english', 'availability', 'linkedin', 'comments', 'dataPolicy'] as const;
export type TalentField = (typeof TALENT_FIELDS)[number];
export type TalentValues = Partial<Record<Exclude<TalentField, 'dataPolicy'>, string>> & { dataPolicy: boolean };
export type TalentErrors = Partial<Record<TalentField, string>>;

export const COMMENTS_MAX = 500;

const OPTIONS: Partial<Record<TalentField, readonly string[]>> = {
  country: ['spain', 'united-states', 'other'],
  sector: ['technology', 'retail', 'financial-services', 'consulting', 'other'],
  english: ['basic', 'intermediate', 'advanced', 'native'],
  availability: ['immediate', '1-month', '2-3-months', 'exploring'],
};

export const emptyTalentValues = (): TalentValues => ({ dataPolicy: false });

export function commentsCounter(used: number, locale: Locale): string {
  const remaining = COMMENTS_MAX - used;
  return locale === 'es' ? `${used} / 500 caracteres (${remaining} restantes)` : `${used} / 500 characters (${remaining} remaining)`;
}

export function validateTalent(values: TalentValues, locale: Locale): TalentErrors {
  const t = (en: string, es: string) => (locale === 'es' ? es : en);
  const messages: Record<Exclude<TalentField, 'comments'>, string> = {
    fullName: t('Name must contain at least first and last name', 'El nombre debe contener al menos nombre y apellido'),
    email: t('Enter a valid email (example: name@company.com)', 'Introduce un correo válido (ejemplo: nombre@empresa.com)'),
    phone: t('Phone must include country code (example: +34 612 345 678)', 'El teléfono debe incluir el prefijo internacional (ejemplo: +34 612 345 678)'),
    country: t('Select your country of residence', 'Selecciona tu país de residencia'),
    experience: t('Years of experience must be between 0 and 50', 'Los años de experiencia deben estar entre 0 y 50'),
    sector: t('Select your sector of interest', 'Selecciona tu sector de interés'),
    english: t('Indicate your English level', 'Indica tu nivel de inglés'),
    availability: t('Select your availability', 'Selecciona tu disponibilidad'),
    linkedin: t('If you include LinkedIn, it must be a valid URL', 'Si incluyes LinkedIn, debe ser una URL válida'),
    dataPolicy: t('You must accept the data processing policy to continue', 'Debes aceptar la política de tratamiento de datos para continuar'),
  };
  const text = (name: Exclude<TalentField, 'dataPolicy'>) => (values[name] ?? '').trim();
  const errors: TalentErrors = {};

  const words = text('fullName').split(/\s+/u);
  if (!(words.length >= 2 && words.every((word) => /\p{L}/u.test(word)))) errors.fullName = messages.fullName;

  if (!/^[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+$/.test(text('email'))) errors.email = messages.email;

  const phone = text('phone');
  const digits = phone.replace(/\D/g, '').length;
  if (!(/^\+[1-9]\d{0,2}\s\d(?:[\d -]*\d)?$/.test(phone) && digits >= 7 && digits <= 15)) errors.phone = messages.phone;

  const experience = text('experience');
  if (!(experience !== '' && Number.isFinite(Number(experience)) && Number(experience) >= 0 && Number(experience) <= 50)) errors.experience = messages.experience;

  for (const name of ['country', 'sector', 'english', 'availability'] as const) {
    if (!OPTIONS[name]?.includes(text(name))) errors[name] = messages[name];
  }

  const linkedin = text('linkedin');
  if (linkedin) {
    try {
      const url = new URL(linkedin);
      if (!(/^https?:\/\//i.test(linkedin) && ['http:', 'https:'].includes(url.protocol))) errors.linkedin = messages.linkedin;
    } catch {
      errors.linkedin = messages.linkedin;
    }
  }

  const remaining = COMMENTS_MAX - (values.comments ?? '').length;
  if (remaining < 0) errors.comments = t(`Comments cannot exceed 500 characters (${remaining} remaining)`, `Los comentarios no pueden superar los 500 caracteres (${remaining} restantes)`);

  if (!values.dataPolicy) errors.dataPolicy = messages.dataPolicy;
  return errors;
}
