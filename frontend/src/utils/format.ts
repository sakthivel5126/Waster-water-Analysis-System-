import type { QualityCategory } from '../types/api';

export const CATEGORY_COLORS: Record<QualityCategory, string> = {
  Good: '#16a34a',
  Moderate: '#d97706',
  Poor: '#dc2626',
};

export function formatPct(val: number | undefined | null, digits = 1): string {
  if (val === undefined || val === null || Number.isNaN(val)) return '—';
  return `${(val * 100).toFixed(digits)}%`;
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

// Presentation labels only; source attribution remains in research documentation.
export function neutralDatasetLabel(value: string): string {
  return value
    .replace(/Data-Melbourne_F\.csv/gi, 'reference wastewater dataset')
    .replace(/Melbourne WTP/gi, 'reference wastewater treatment plant')
    .replace(/Melbourne wastewater dataset/gi, 'reference wastewater dataset')
    .replace(/Melbourne dataset/gi, 'reference dataset')
    .replace(/Melbourne/gi, 'reference');
}

export function getWqiNumber(wqi: number | { wqi: number }): number {
  return typeof wqi === 'number' ? wqi : wqi.wqi;
}
