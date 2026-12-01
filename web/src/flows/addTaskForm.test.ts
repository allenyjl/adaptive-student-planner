/* Add task refuses anything that has already ended or is already due. */
import { describe, expect, test } from 'vitest';
import * as U from '../domain/util';
import { newRule } from '../domain/repeat';
import { collect, newTaskForm, type TaskForm } from './addTaskForm';
import { NOW } from '../test/helpers'; // Wednesday, October 21, 2026, 8:00 AM

const date = (daysFromNow: number) => U.toInputDate(U.addDays(U.startOfDay(NOW), daysFromNow));
const form = (over: Partial<TaskForm>): TaskForm => ({ ...newTaskForm(NOW), title: 'Thing', ...over });
// A two-hour estimate, as the dialog passes it in from the hours and minutes fields.
const estimate = { originalEstimateMin: 120, minutes: 120, historyCount: 0 };
const check = (over: Partial<TaskForm>) => collect(form(over), [], estimate, NOW);
const errorOf = (over: Partial<TaskForm>) => {
  const c = check(over);
  return 'error' in c ? c.error : null;
};

describe('an event at a fixed time (anchored)', () => {
  const anchored = { when: 'anchored' as const };

  test('is refused once it has ended', () => {
    expect(errorOf({ ...anchored, fDate: date(-1), fStart: '09:00', fEnd: '10:00' })).toBe('That time has already passed. Choose a later date or time.');
    expect(errorOf({ ...anchored, fDate: date(0), fStart: '06:00', fEnd: '07:00' })).toBe('That time has already passed. Choose a later date or time.');
    expect(errorOf({ ...anchored, fDate: date(0), fStart: '07:00', fEnd: '08:00' })).toBe('That time has already passed. Choose a later date or time.'); // ended exactly now
  });

  test('is allowed while it is still going on, or later', () => {
    expect(errorOf({ ...anchored, fDate: date(0), fStart: '07:30', fEnd: '09:00' })).toBeNull();
    expect(errorOf({ ...anchored, fDate: date(0), fStart: '10:00', fEnd: '11:00' })).toBeNull();
    expect(errorOf({ ...anchored, fDate: date(3), fStart: '10:00', fEnd: '11:00' })).toBeNull();
  });
});

describe('a class assignment', () => {
  const assignment = { course: 'CS 220', startAfter: date(-3) };

  test('is refused once its deadline has passed', () => {
    expect(errorOf({ ...assignment, due: date(-1) })).toBe('That deadline has already passed. Choose a later date or time.');
    expect(errorOf({ ...assignment, due: date(0), dueTime: '07:59' })).toBe('That deadline has already passed. Choose a later date or time.');
  });

  test('may have started in the past, as long as the deadline is still ahead', () => {
    expect(errorOf({ ...assignment, due: date(0) })).toBeNull(); // due at the end of today
    expect(errorOf({ ...assignment, due: date(2), dueTime: '17:00' })).toBeNull();
    expect(errorOf({ ...assignment, due: '' })).toBeNull(); // no deadline
  });
});

describe('a task that is not an assignment', () => {
  const other = { type: 'other' as const, otherMin: '30' };

  test('is refused once its latest time has passed', () => {
    expect(errorOf({ ...other, winStart: date(-3), winEnd: date(-1) })).toBe('The latest time has already passed. Choose a later date or time.');
    expect(errorOf({ ...other, winStart: date(0), winEnd: date(0), winEndTime: '07:00' })).toBe('The latest time has already passed. Choose a later date or time.');
    expect(errorOf({ ...other, winStart: date(-1), winEnd: date(1) })).toBeNull();
  });

  test('that repeats is refused if it would start on a day that has passed', () => {
    const weekly = { ...newRule(), freq: 'weekly' as const, days: [3] };
    expect(errorOf({ ...other, rule: weekly, winStart: date(-1) })).toBe('That start day has already passed. Choose today or later.');
    expect(errorOf({ ...other, rule: weekly, winStart: date(0) })).toBeNull();
  });
});
