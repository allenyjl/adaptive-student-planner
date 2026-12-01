import { describe, expect, test } from 'vitest';
import { estimateAssignmentDuration } from './durationEstimate';
import type { CompletedRecord } from './types';

const now = 1000;
const course = 'CS 220';

function completed(taskId: string, actual: number, overrides: Partial<CompletedRecord> = {}): CompletedRecord {
  return {
    taskId, title: taskId, course, type: 'assignment', predictedMin: 90,
    originalEstimateMin: 80, actualMin: actual, confirmedActualMin: actual,
    at: now, sample: false, ...overrides,
  };
}

describe('personal assignment duration', () => {
  test('uses the rounded student estimate with fewer than two qualifying records', () => {
    expect(estimateAssignmentDuration(83, course, [], now)).toEqual({ minutes: 85, historyCount: 0 });
    expect(estimateAssignmentDuration(80, course, [completed('a', 240)], now)).toEqual({ minutes: 80, historyCount: 1 });
  });

  test('blends the median toward the student estimate without changing the history', () => {
    const history = Object.freeze([completed('c', 240), completed('a', 80), completed('b', 120)]);
    expect(estimateAssignmentDuration(80, ' cs 220 ', history, now)).toEqual({ minutes: 100, historyCount: 3 });
    expect(estimateAssignmentDuration(80, course, history, now)).toEqual({ minutes: 100, historyCount: 3 });
    expect(history.map((record) => record.taskId)).toEqual(['c', 'a', 'b']);
  });

  test('averages the two middle ratios and uses confirmed totals instead of logged minutes', () => {
    const history = [completed('a', 80, { actualMin: 999 }), completed('b', 120, { actualMin: 1 })];
    expect(estimateAssignmentDuration(80, course, history, now)).toEqual({ minutes: 90, historyCount: 2 });
  });

  test('clamps both extremes before blending', () => {
    expect(estimateAssignmentDuration(100, course, [completed('a', 1), completed('b', 2)], now).minutes).toBe(80);
    expect(estimateAssignmentDuration(100, course, [completed('a', 800), completed('b', 900)], now).minutes).toBe(140);
  });

  test('excludes unavailable, unconfirmed, unrelated, invalid, demo, and duplicate outcomes', () => {
    const history = [
      completed('a', 80), completed('a', 1000), completed('b', 120),
      completed('future', 400, { at: now + 1 }), completed('invalid time', 400, { at: NaN }),
      completed('demo', 400, { sample: true }), completed('other course', 400, { course: 'CIS 4000' }),
      completed('errand', 400, { type: 'other' }), completed('legacy', 400, { originalEstimateMin: undefined }),
      completed('unconfirmed', 400, { confirmedActualMin: undefined }),
      completed('zero guess', 400, { originalEstimateMin: 0 }),
      completed('bad guess', 400, { originalEstimateMin: Infinity }),
      completed('zero', 0), completed('bad actual', NaN), completed('fractional', 1.5),
    ];
    expect(estimateAssignmentDuration(80, course, history, now)).toEqual({ minutes: 90, historyCount: 2 });
  });
});
