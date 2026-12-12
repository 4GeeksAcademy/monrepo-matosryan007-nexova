import nextJest from 'next/jest.js';

// next/jest wires up the same SWC transform and TypeScript settings the app is built with.
const createJestConfig = nextJest({ dir: './' });

export default createJestConfig({
  testEnvironment: 'jsdom',
  testMatch: ['<rootDir>/__tests__/**/*.test.ts'],
  moduleNameMapper: { '^@/(.*)$': '<rootDir>/$1' },
  collectCoverageFrom: [
    'lib/errors.ts',
    'lib/public/talentValidation.ts',
    'lib/backoffice/api.ts',
  ],
});
