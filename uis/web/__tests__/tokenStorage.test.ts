import { clearAccessToken, getAccessToken, setAccessToken, subscribeToAuth } from '@/lib/backoffice/api';

const KEY = 'nexova_access_token';

afterEach(() => {
  jest.restoreAllMocks();
  clearAccessToken();
  window.localStorage.clear();
});

describe('token storage helpers', () => {
  it('happy path: stores, reads and clears the token', () => {
    setAccessToken('abc.def.ghi');
    expect(getAccessToken()).toBe('abc.def.ghi');
    expect(window.localStorage.getItem(KEY)).toBe('abc.def.ghi');

    clearAccessToken();
    expect(getAccessToken()).toBeNull();
    expect(window.localStorage.getItem(KEY)).toBeNull();
  });

  it('edge: signing in or out notifies subscribers, and unsubscribing stops it', () => {
    const listener = jest.fn();
    const unsubscribe = subscribeToAuth(listener);
    setAccessToken('t');
    clearAccessToken();
    expect(listener).toHaveBeenCalledTimes(2);

    unsubscribe();
    setAccessToken('t2');
    expect(listener).toHaveBeenCalledTimes(2);
  });

  it('failure mode: blocked localStorage falls back to memory instead of crashing', () => {
    jest.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new DOMException('blocked', 'SecurityError'); });
    jest.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new DOMException('blocked', 'SecurityError'); });
    jest.spyOn(Storage.prototype, 'removeItem').mockImplementation(() => { throw new DOMException('blocked', 'SecurityError'); });

    expect(() => setAccessToken('in-memory')).not.toThrow();
    expect(getAccessToken()).toBe('in-memory');
    expect(() => clearAccessToken()).not.toThrow();
    expect(getAccessToken()).toBeNull();
  });
});
