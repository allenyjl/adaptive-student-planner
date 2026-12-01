import { describe, expect, test } from 'vitest';
import { act, screen } from '@testing-library/react';
import { store } from '../state/store';
import { at, emptyState, renderApp } from '../test/helpers';

const bandsOfFirstDay = () => [...document.querySelectorAll('.cal-col')][0].querySelectorAll<HTMLElement>('.cal-off');

describe('Weekly Plan shading outside work hours', () => {
  test('9 AM to 8 PM shades before 9 AM and after 8 PM', () => {
    renderApp(emptyState());
    expect([...bandsOfFirstDay()].map((b) => [b.style.top, b.style.height])).toEqual([['0px', 468 + 'px'], [20 * 52 + 'px', 4 * 52 + 'px']]);
  });

  test('work hours that end at midnight leave the evening unshaded (the plain-JS prototype shaded the whole day)', () => {
    const s = emptyState();
    s.prefs.workEnd = '00:00';
    renderApp(s);
    expect([...bandsOfFirstDay()].map((b) => [b.style.top, b.style.height])).toEqual([['0px', 468 + 'px']]);
  });

  test('work hours past midnight shade only the gap between the end and the start', () => {
    const s = emptyState();
    s.prefs.workStart = '10:00';
    s.prefs.workEnd = '03:00';
    renderApp(s);
    expect([...bandsOfFirstDay()].map((b) => [b.style.top, b.style.height])).toEqual([[3 * 52 + 'px', 7 * 52 + 'px']]);
  });
});

describe('Weekly Plan follows the current time', () => {
  test('opens on the week of the current day, and moves to the next week when the clock passes Sunday midnight', () => {
    const s = emptyState(); // Wednesday, October 21, 2026
    renderApp(s);
    expect(screen.getByText('October 19–25, 2026')).toBeTruthy();
    act(() => { store.advance(at(5, '00:01')); }); // Monday, October 26
    expect(screen.getByText('October 26–November 1, 2026')).toBeTruthy();
  });

  test('a week picked with Next stays put; Today goes back to the current week', async () => {
    const { user } = renderApp(emptyState());
    await user.click(screen.getByRole('button', { name: 'Next' }));
    expect(screen.getByText('October 26–November 1, 2026')).toBeTruthy();
    act(() => { store.advance(at(1, '09:00')); });
    expect(screen.getByText('October 26–November 1, 2026')).toBeTruthy();
    await user.click(screen.getByRole('button', { name: 'Today' }));
    expect(screen.getByText('October 19–25, 2026')).toBeTruthy();
  });

  test('the red line marks the current time in today\'s column', () => {
    renderApp(emptyState()); // 8:00 AM
    const line = document.querySelector<HTMLElement>('.cal-now');
    expect(line?.style.top).toBe(8 * 52 + 'px');
    expect(line?.title).toBe('Now: 8:00 AM');
  });
});

describe('Weekly Plan hours', () => {
  test('every hour of the day is labeled, from midnight to midnight', () => {
    renderApp(emptyState());
    const labels = [...document.querySelectorAll<HTMLElement>('.cal-gutter span')];
    expect(labels.map((l) => l.textContent)).toEqual([
      '12 AM', '1 AM', '2 AM', '3 AM', '4 AM', '5 AM', '6 AM', '7 AM', '8 AM', '9 AM', '10 AM', '11 AM',
      '12 PM', '1 PM', '2 PM', '3 PM', '4 PM', '5 PM', '6 PM', '7 PM', '8 PM', '9 PM', '10 PM', '11 PM', '12 AM',
    ]);
    expect(labels[0].style.top).toBe('0px'); // not cut off at the top
    expect(labels[24].style.top).toBe(24 * 52 - 14 + 'px'); // nor at the bottom
  });
});
