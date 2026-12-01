/* App state: one plain-JSON object persisted to localStorage, plus a subscribe/commit
   pattern. Mutations happen in place inside commit(); a version counter tells React
   to re-render. The app's clock lives in state.now: it follows the real time (tick), and the
   prototype controls can jump it ahead (jump). */
import { useSyncExternalStore } from 'react';
import * as E from '../domain/engine';
import * as U from '../domain/util';
import type { State } from '../domain/types';
import { VERSION, seed } from './seed';

const KEY = 'inflow-web';
let state: State | null = null;
let version = 0;
const subs = new Set<() => void>();

function load(): State | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) { const s = JSON.parse(raw) as State; if (s && s.v === VERSION) return s; }
  } catch { /* storage unavailable: fall back to fresh sample data */ }
  return null;
}
function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* ignore */ } }
function emit() { version++; subs.forEach((f) => f()); }

export const store = {
  init(): State { state = load() || seed(store.clock()); save(); return state; },
  get state(): State { return state || store.init(); },
  // Run a mutation, persist, re-render. Returns whatever the mutation returns.
  commit<T>(fn: (s: State) => T): T { const r = fn(store.state); save(); emit(); return r; },
  // Run something against a throwaway copy.
  preview<T>(fn: (s: State) => T): T { return fn(structuredClone(store.state)); },
  subscribe(fn: () => void) { subs.add(fn); return () => { subs.delete(fn); }; },
  reset() { state = seed(store.clock()); save(); emit(); },
  // Replace the whole state (tests, and loading saved data).
  replace(next: State) { state = next; save(); emit(); },
  // Move the clock forward. Sessions that end in between queue a feedback prompt.
  advance(to: number) {
    return store.commit((s) => {
      const old = s.now;
      s.now = Math.max(to, old);
      return E.queuePrompts(s, old, s.now);
    });
  },
  // The real time. Tests replace this to pin the date.
  clock: (): number => Date.now(),
  // Bring the app's clock up to the real time, plus however far the prototype controls
  // jumped ahead. Never moves it back. Returns the sessions that ended in between.
  tick(): string[] {
    const s = store.state;
    const real = store.clock();
    // Saved before the clock followed real time: a clock already ahead stays ahead.
    if (s.aheadMs == null) s.aheadMs = Math.max(0, s.now - real);
    const target = Math.floor((real + s.aheadMs) / U.MIN) * U.MIN; // whole minutes
    return target > s.now ? store.advance(target) : [];
  },
  // Jump ahead to a later time (the prototype controls). The clock keeps running from there.
  jump(to: number): string[] {
    store.state.aheadMs = Math.max(0, to - store.clock());
    return store.advance(to);
  },
};

// The current state; the calling component re-renders after every commit.
export function useAppState(): State {
  useSyncExternalStore(store.subscribe, () => version);
  return store.state;
}
