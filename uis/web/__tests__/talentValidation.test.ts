import { COMMENTS_MAX, commentsCounter, emptyTalentValues, validateTalent, type TalentValues } from '@/lib/public/talentValidation';

const valid: TalentValues = {
  fullName: 'Ana García',
  email: 'ana@example.com',
  phone: '+34 612 345 678',
  country: 'spain',
  experience: '5',
  sector: 'technology',
  english: 'advanced',
  availability: 'immediate',
  linkedin: 'https://www.linkedin.com/in/ana',
  comments: 'Hello',
  dataPolicy: true,
};

describe('validateTalent (input validator)', () => {
  it('happy path: a complete, correct form has no errors', () => {
    expect(validateTalent(valid, 'en')).toEqual({});
  });

  it('edge: LinkedIn is optional and comments exactly at the limit are accepted', () => {
    const edge = { ...valid, linkedin: '', comments: 'x'.repeat(COMMENTS_MAX), experience: '0' };
    expect(validateTalent(edge, 'en')).toEqual({});
    expect(validateTalent({ ...valid, experience: '50' }, 'en')).toEqual({});
  });

  it('failure mode: an empty form reports every required field', () => {
    const errors = validateTalent(emptyTalentValues(), 'en');
    expect(Object.keys(errors).sort()).toEqual(
      ['availability', 'country', 'dataPolicy', 'email', 'english', 'experience', 'fullName', 'phone', 'sector'],
    );
  });

  it.each([
    ['fullName', { fullName: 'Madonna' }],
    ['email', { email: 'ana@localhost' }],
    ['phone', { phone: '612345678' }],
    ['experience', { experience: '51' }],
    ['country', { country: 'mars' }],
    ['linkedin', { linkedin: 'ftp://example.com' }],
    ['comments', { comments: 'x'.repeat(COMMENTS_MAX + 1) }],
    ['dataPolicy', { dataPolicy: false }],
  ])('failure mode: rejects an invalid %s', (field, change) => {
    expect(validateTalent({ ...valid, ...change }, 'en')).toHaveProperty(field);
  });

  it('messages follow the chosen language', () => {
    const bad = { ...valid, email: 'nope' };
    expect(validateTalent(bad, 'en').email).toMatch(/valid email/);
    expect(validateTalent(bad, 'es').email).toMatch(/correo válido/);
  });
});

describe('commentsCounter (formatter)', () => {
  it('happy path: shows used and remaining characters in English', () => {
    expect(commentsCounter(120, 'en')).toBe('120 / 500 characters (380 remaining)');
  });

  it('edge: Spanish wording, and a full box shows 0 remaining', () => {
    expect(commentsCounter(500, 'es')).toBe('500 / 500 caracteres (0 restantes)');
  });

  it('failure mode: going over the limit shows a negative remainder instead of throwing', () => {
    expect(commentsCounter(510, 'en')).toBe('510 / 500 characters (-10 remaining)');
  });
});
