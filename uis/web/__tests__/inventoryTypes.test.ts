import { LOW_STOCK_MAX, parseApiDate, stockLevel } from '@/lib/backoffice/inventoryTypes';

describe('stockLevel', () => {
  it.each([[0, 'out'], [-2, 'out'], [1, 'low'], [LOW_STOCK_MAX, 'low'], [LOW_STOCK_MAX + 1, 'healthy'], [120, 'healthy']])(
    '%i units is %s', (units, level) => expect(stockLevel(units)).toBe(level),
  );
});

describe('parseApiDate', () => {
  it('reads a time without a zone marker as UTC', () => {
    expect(parseApiDate('2026-12-18T10:00:00').toISOString()).toBe('2026-12-18T10:00:00.000Z');
  });
  it('keeps an explicit zone', () => {
    expect(parseApiDate('2026-12-18T10:00:00+02:00').toISOString()).toBe('2026-12-18T08:00:00.000Z');
    expect(parseApiDate('2026-12-18T10:00:00Z').toISOString()).toBe('2026-12-18T10:00:00.000Z');
  });
});
