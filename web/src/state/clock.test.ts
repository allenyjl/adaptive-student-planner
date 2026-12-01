/* The app's clock follows the real time; the prototype controls can jump it ahead. */
import { afterEach, describe, expect, test } from 'vitest';
import * as U from '../domain/util';
import * as E from '../domain/engine';
import type { State } from '../domain/types';
import { store } from './store';
import { seed } from './seed';
import { NOW, at, emptyState, mkTask, sessionsOf } from '../test/helpers';

let real = NOW;
const realClock = store.clock;
function start(state: State) {
  real = state.now;
  store.clock = () => real;
  store.replace(state);
}
afterEach(() => { store.clock = realClock; });

describe('the clock follows the real time', () => {
  test('new sample data starts at the real time, to the minute', () => {
    const s = seed(NOW + 42 * 1000);
    expect(s.now).toBe(NOW);
    expect(s.aheadMs).toBe(0);
  });

  test('a tick moves the clock to the real time, in whole minutes', () => {
    start(emptyState());
    real = NOW + 90 * U.MIN + 30 * 1000;
    store.tick();
    expect(store.state.now).toBe(NOW + 90 * U.MIN);
  });

  test('a tick never moves the clock back', () => {
    start(emptyState());
    real = NOW - U.HOUR;
    expect(store.tick()).toEqual([]);
    expect(store.state.now).toBe(NOW);
  });

  test('sessions that really ended ask for feedback', () => {
    const s = emptyState();
    const t = mkTask(s, { title: 'Essay', needMin: 60, canSplit: false });
    E.reconcile(s, t);
    const [session] = sessionsOf(s, t.id);
    start(s);
    real = session.end + U.MIN;
    expect(store.tick()).toEqual([session.id]);
    expect(store.state.pending.map((p) => p.blockId)).toEqual([session.id]);
  });

  test('data saved before the real-time clock, and stuck in the past, catches up', () => {
    const s = emptyState();
    delete s.aheadMs;
    start(s);
    real = at(7, '12:00');
    store.tick();
    expect(store.state.now).toBe(at(7, '12:00'));
  });
});

describe('the prototype controls jump ahead', () => {
  test('after a jump, the clock keeps running from the later time', () => {
    start(emptyState());
    store.jump(NOW + U.DAY);
    expect(store.state.now).toBe(NOW + U.DAY);
    real = NOW + 10 * U.MIN;
    store.tick();
    expect(store.state.now).toBe(NOW + U.DAY + 10 * U.MIN);
  });

  test('reset returns to the real time', () => {
    start(emptyState());
    store.jump(NOW + U.DAY);
    real = NOW + 5 * U.MIN;
    store.reset();
    expect(store.state.now).toBe(NOW + 5 * U.MIN);
    expect(store.state.aheadMs).toBe(0);
  });
});
