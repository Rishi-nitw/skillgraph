import { describe, expect, it } from 'vitest';
import { getToken, setToken } from '../api';

describe('SkillGraph frontend helpers', () => {
  it('stores and clears auth token cleanly', () => {
    const store: Record<string, string> = {};
    (globalThis as any).localStorage = {
      getItem: (k: string) => store[k] ?? null,
      setItem: (k: string, v: string) => { store[k] = v; },
      removeItem: (k: string) => { delete store[k]; },
    };
    setToken('abc123');
    expect(getToken()).toBe('abc123');
    setToken(null);
    expect(getToken()).toBeNull();
  });
});
