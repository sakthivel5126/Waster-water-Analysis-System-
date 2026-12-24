import { useEffect, useState } from 'react';
import { ArrowRight, Info, ShieldAlert } from 'lucide-react';
import { api } from '../services/api';
import { neutralDatasetLabel } from '../utils/format';
import type { QualityCategory, TreatmentRecommendation } from '../types/api';
import { CategoryBadge } from '../components/CategoryBadge';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { ErrorBanner } from '../components/ErrorBanner';

const SCENARIOS: Record<QualityCategory, { BOD: number; COD: number; Ammonia: number; Nitrate_TN: number; DO_mg_L: number }> = {
  Good: { BOD: 285, COD: 590, Ammonia: 18, Nitrate_TN: 48, DO_mg_L: 9.2 },
  Moderate: { BOD: 390, COD: 820, Ammonia: 32, Nitrate_TN: 62, DO_mg_L: 8.6 },
  Poor: { BOD: 540, COD: 1120, Ammonia: 48, Nitrate_TN: 74, DO_mg_L: 7.4 },
};

export function TreatmentPage() {
  const [category, setCategory] = useState<QualityCategory>('Moderate');
  const [params, setParams] = useState(SCENARIOS.Moderate);
  const [rec, setRec] = useState<TreatmentRecommendation | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchRec = (cat: QualityCategory, p: typeof params) => {
    setLoading(true);
    setError(null);
    api
      .getRecommendations({ quality_category: cat, ...p })
      .then(setRec)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchRec(category, params);
  }, [category]); // eslint-disable-line react-hooks/exhaustive-deps

  const selectCategory = (cat: QualityCategory) => {
    setCategory(cat);
    setParams(SCENARIOS[cat]);
  };

  return (
    <div className="space-y-6">
      <div className="card-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-semibold">Interactive Treatment Process Explorer</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Simulate wastewater quality classes and pollutant thresholds based on `WTP_Preprocessing_FINAL.ipynb` (Cell 37).
            </p>
          </div>
          <div className="flex gap-2">
            {(['Good', 'Moderate', 'Poor'] as QualityCategory[]).map((cat) => (
              <button
                key={cat}
                onClick={() => selectCategory(cat)}
                className={`rounded-lg border px-3.5 py-1.5 text-xs font-semibold transition ${
                  category === cat
                    ? 'border-brand-600 bg-brand-600 text-white'
                    : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
          {(['BOD', 'COD', 'Ammonia', 'Nitrate_TN', 'DO_mg_L'] as const).map((key) => (
            <div key={key}>
              <label className="block text-[11px] font-medium text-slate-500">{key} (mg/L)</label>
              <input
                type="number"
                step="any"
                value={params[key]}
                onChange={(e) => setParams((prev) => ({ ...prev, [key]: Number(e.target.value) }))}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm tabular-nums dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
          ))}
        </div>
        <button onClick={() => fetchRec(category, params)} className="btn-primary mt-4 text-xs">
          Update Treatment Train
        </button>
      </div>

      {loading && <LoadingSkeleton rows={2} />}
      {error && <ErrorBanner message={error} onRetry={() => fetchRec(category, params)} />}

      {rec && !loading && (
        <>
          {/* Interactive Treatment Workflow Diagram */}
          <div className="card-surface p-5">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold">Treatment Workflow Sequence</h3>
                <p className="text-xs text-slate-500">{rec.steps.length} recommended stages</p>
              </div>
              <CategoryBadge category={rec.quality_category} />
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {rec.steps.map((s, idx) => (
                <div key={s.step_number} className="flex items-center gap-2">
                  <div
                    className={`rounded-lg border px-3 py-2 text-xs shadow-sm ${
                      s.is_elevated_risk
                        ? 'border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-800 dark:bg-amber-950/50 dark:text-amber-200'
                        : 'border-brand-200 bg-brand-50 text-brand-900 dark:border-brand-800 dark:bg-brand-950/50 dark:text-brand-200'
                    }`}
                  >
                    <div className="font-bold">
                      {s.step_number}. {s.name}
                    </div>
                    <div className="text-[10px] opacity-80">{s.stage_type}</div>
                  </div>
                  {idx < rec.steps.length - 1 && (
                    <ArrowRight className="h-4 w-4 text-slate-400 shrink-0" />
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Detailed stages */}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {rec.steps.map((s) => (
              <div key={s.step_number} className="card-surface p-4 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-sm">
                    {s.step_number}. {s.name}
                  </span>
                  <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                    {s.stage_type}
                  </span>
                </div>
                <p className="mt-1.5 text-slate-700 dark:text-slate-300">{s.purpose}</p>
                <p className="mt-1 text-slate-500"><strong>Trigger:</strong> {s.trigger_condition}</p>
                <p className="mt-1 text-[11px] text-slate-400">Ref: {neutralDatasetLabel(s.reference)}</p>
              </div>
            ))}
          </div>

          {/* Reuse guidance */}
          <div className="card-surface p-5">
            <h3 className="text-sm font-semibold">{rec.sector_title}</h3>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{rec.sector_summary}</p>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {rec.reuse_options.map((opt) => (
                <div key={opt.application} className="rounded-lg border border-slate-200 p-3 text-xs dark:border-slate-800">
                  <div className="font-semibold">{opt.application}</div>
                  <div className="mt-1 inline-block rounded-full bg-brand-50 px-2 py-0.5 text-[10px] font-semibold text-brand-700 dark:bg-brand-950/60 dark:text-brand-300">
                    {opt.suitability}
                  </div>
                  <p className="mt-1.5 text-slate-500 dark:text-slate-400">{opt.note}</p>
                </div>
              ))}
            </div>
            <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50/70 p-3 text-[11px] text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-200 flex gap-2">
              <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">Important Safety & Regulatory Limitations</p>
                <p className="mt-0.5">{neutralDatasetLabel(rec.disclaimer)}</p>
              </div>
            </div>
            <ul className="mt-3 space-y-1 text-[11px] text-slate-500 dark:text-slate-400 list-disc pl-5">
              {rec.limitations.map((lim, i) => (
                <li key={i}>{neutralDatasetLabel(lim)}</li>
              ))}
            </ul>
            <p className="mt-2 flex items-center gap-1.5 text-[11px] text-slate-400">
              <Info className="h-3.5 w-3.5" /> Decision rules adapted directly from the original research notebook.
            </p>
          </div>
        </>
      )}
    </div>
  );
}
