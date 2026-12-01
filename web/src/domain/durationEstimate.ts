import { round5 } from './engine';
import type { CompletedRecord } from './types';

export const MIN_DURATION_HISTORY = 2;
const PRIOR_ASSIGNMENTS = 3;
const MIN_RATIO = 0.5;
const MAX_RATIO = 2;

export function estimateAssignmentDuration(
  originalEstimateMin: number,
  course: string,
  history: readonly CompletedRecord[],
  asOf: number,
): { minutes: number; historyCount: number } {
  const courseKey = course.trim().toLowerCase();
  const ratios = new Map<string, number>();
  for (const record of history) {
    const { originalEstimateMin: guess, confirmedActualMin: actual } = record;
    if (
      record.type !== 'assignment' || record.sample || record.course.trim().toLowerCase() !== courseKey ||
      !Number.isFinite(record.at) || record.at > asOf || ratios.has(record.taskId) ||
      guess === undefined || !Number.isSafeInteger(guess) || guess <= 0 ||
      actual === undefined || !Number.isSafeInteger(actual) || actual <= 0
    ) continue;
    ratios.set(record.taskId, actual / guess);
  }

  const historyCount = ratios.size;
  if (historyCount < MIN_DURATION_HISTORY) return { minutes: round5(originalEstimateMin), historyCount };

  const sorted = [...ratios.values()].sort((a, b) => a - b);
  const median = (sorted[Math.floor((historyCount - 1) / 2)] + sorted[Math.floor(historyCount / 2)]) / 2;
  const ratio = Math.max(MIN_RATIO, Math.min(MAX_RATIO, median));
  const weight = historyCount / (historyCount + PRIOR_ASSIGNMENTS);
  const minutes = round5(originalEstimateMin * (1 + weight * (ratio - 1)));
  return { minutes, historyCount };
}
