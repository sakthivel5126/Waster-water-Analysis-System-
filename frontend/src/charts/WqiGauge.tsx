import type { QualityCategory } from '../types/api';
import { CATEGORY_COLORS } from '../utils/format';

interface WqiGaugeProps {
  value: number;
  category: QualityCategory;
}

/**
 * Clean SVG semicircle Water Quality Index gauge (0–100)
 * showing Poor (0–55), Moderate (55–75), and Good (75–100) bands.
 */
export function WqiGauge({ value, category }: WqiGaugeProps) {
  const clamped = Math.max(0, Math.min(100, value));
  const angleDeg = -180 + (clamped / 100) * 180;
  const cx = 120;
  const cy = 115;
  const r = 86;

  const arcPath = (startPct: number, endPct: number) => {
    const a1 = Math.PI - (startPct / 100) * Math.PI;
    const a2 = Math.PI - (endPct / 100) * Math.PI;
    const x1 = cx + r * Math.cos(a1);
    const y1 = cy - r * Math.sin(a1);
    const x2 = cx + r * Math.cos(a2);
    const y2 = cy - r * Math.sin(a2);
    return `M ${x1} ${y1} A ${r} ${r} 0 0 1 ${x2} ${y2}`;
  };

  const rad = (angleDeg * Math.PI) / 180;
  const nx = cx + (r - 12) * Math.cos(rad);
  const ny = cy + (r - 12) * Math.sin(rad);
  const accent = CATEGORY_COLORS[category] || '#2563eb';

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 240 138" className="w-full max-w-[260px]" aria-label={`WQI Gauge ${clamped}`}>
        <path d={arcPath(0, 55)} fill="none" stroke="#fecaca" strokeWidth="18" strokeLinecap="butt" />
        <path d={arcPath(55, 75)} fill="none" stroke="#fde68a" strokeWidth="18" strokeLinecap="butt" />
        <path d={arcPath(75, 100)} fill="none" stroke="#bbf7d0" strokeWidth="18" strokeLinecap="butt" />
        <line x1={cx} y1={cy} x2={nx} y2={ny} stroke={accent} strokeWidth="4" strokeLinecap="round" />
        <circle cx={cx} cy={cy} r="7" fill={accent} />
        <text x={cx} y={cy - 26} textAnchor="middle" className="fill-slate-900 dark:fill-slate-100 text-3xl font-bold" fontSize="28">
          {clamped.toFixed(1)}
        </text>
        <text x={cx} y={cy - 8} textAnchor="middle" className="fill-slate-500 dark:fill-slate-400" fontSize="11">
          WQI (0–100)
        </text>
        <text x="26" y="132" className="fill-slate-500" fontSize="10">0</text>
        <text x="128" y="22" className="fill-slate-500" fontSize="9">55</text>
        <text x="182" y="42" className="fill-slate-500" fontSize="9">75</text>
        <text x="202" y="132" className="fill-slate-500" fontSize="10">100</text>
      </svg>
      <div className="mt-1 flex items-center gap-4 text-xs text-slate-600 dark:text-slate-400">
        <span className="flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-full bg-rose-400" /> Poor &lt;55</span>
        <span className="flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-full bg-amber-400" /> Moderate 55–74</span>
        <span className="flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-full bg-emerald-400" /> Good ≥75</span>
      </div>
    </div>
  );
}
