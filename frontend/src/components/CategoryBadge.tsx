import type { QualityCategory } from '../types/api';

interface Props {
  category: QualityCategory | string;
  size?: 'sm' | 'md' | 'lg';
}

export function CategoryBadge({ category, size = 'md' }: Props) {
  const styles: Record<string, string> = {
    Good: 'bg-emerald-100 text-emerald-800 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800',
    Moderate: 'bg-amber-100 text-amber-800 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800',
    Poor: 'bg-rose-100 text-rose-800 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800',
  };
  const sizing = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-xs',
    lg: 'px-3.5 py-1.5 text-sm',
  }[size];

  return (
    <span
      className={`inline-flex items-center rounded-full border font-semibold ${sizing} ${
        styles[category] || 'bg-slate-100 text-slate-700 border-slate-200'
      }`}
    >
      {category}
    </span>
  );
}
