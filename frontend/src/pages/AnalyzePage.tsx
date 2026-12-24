import { FormEvent, useEffect, useState } from 'react';
import {
  AlertTriangle,
  Download,
  FlaskConical,
  Info,
  RotateCcw,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import type { AnalysisRecord, FeatureSpec, QualityCategory, WqiResult } from '../types/api';
import { CATEGORY_COLORS, neutralDatasetLabel } from '../utils/format';
import { WqiGauge } from '../charts/WqiGauge';
import { CategoryBadge } from '../components/CategoryBadge';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { ErrorBanner } from '../components/ErrorBanner';

export function AnalyzePage() {
  const [schema, setSchema] = useState<FeatureSpec[]>([]);
  const [values, setValues] = useState<Record<string, string>>({});
  const [sampleLabel, setSampleLabel] = useState('');
  const [loadingSchema, setLoadingSchema] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisRecord | null>(null);

  useEffect(() => {
    api
      .getFeatures()
      .then((res) => {
        setSchema(res.input_features);
        const defaults: Record<string, string> = {};
        res.input_features.forEach((f) => {
          defaults[f.name] = f.default_value !== undefined ? String(f.default_value) : '';
        });
        setValues(defaults);
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoadingSchema(false));
  }, []);

  const handleReset = () => {
    const defaults: Record<string, string> = {};
    schema.forEach((f) => {
      defaults[f.name] = f.default_value !== undefined ? String(f.default_value) : '';
    });
    setValues(defaults);
    setSampleLabel('');
    setResult(null);
    setError(null);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const payload: Record<string, number | string | undefined> = {};
      for (const f of schema) {
        const raw = values[f.name];
        if (raw === undefined || raw.trim() === '') {
          throw new Error(`Please provide a value for ${f.label}.`);
        }
        const num = Number(raw);
        if (Number.isNaN(num)) {
          throw new Error(`${f.label} must be a valid number.`);
        }
        if (f.min_value !== undefined && num < f.min_value) {
          throw new Error(`${f.label} must be ≥ ${f.min_value} ${f.unit}.`);
        }
        if (f.max_value !== undefined && num > f.max_value) {
          throw new Error(`${f.label} must be ≤ ${f.max_value} ${f.unit}.`);
        }
        payload[f.name] = num;
      }
      if (sampleLabel.trim()) {
        payload.sample_label = sampleLabel.trim();
      }
      const res = await api.predict(payload);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Prediction failed.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loadingSchema) return <LoadingSkeleton rows={2} />;

  const wqiObj: WqiResult | null = result
    ? typeof result.wqi === 'object'
      ? result.wqi
      : result.wqi_details || null
    : null;

  const probData = result
    ? (['Good', 'Moderate', 'Poor'] as QualityCategory[]).map((cls) => ({
        category: cls,
        probability: Number(((result.class_probabilities[cls] ?? 0) * 100).toFixed(2)),
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="card-surface p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold">Single-Sample Wastewater Analysis</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Form based on the reference dataset feature schema.
            </p>
          </div>
          <div className="flex gap-2">
            <button type="button" onClick={handleReset} className="btn-secondary">
              <RotateCcw className="h-4 w-4" /> Reset
            </button>
          </div>
        </div>

        {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="sm:col-span-2 lg:col-span-4">
              <label htmlFor="sample-label" className="block text-xs font-medium text-slate-700 dark:text-slate-300">
                Sample Label (optional)
              </label>
              <input
                id="sample-label"
                type="text"
                value={sampleLabel}
                onChange={(e) => setSampleLabel(e.target.value)}
                placeholder="e.g., Inlet-Basin-A"
                maxLength={120}
                className="mt-1 w-full max-w-sm rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20 dark:border-slate-700 dark:bg-slate-950"
              />
            </div>

            {schema.map((field) => (
              <div key={field.name}>
                <label
                  htmlFor={`param-${field.name}`}
                  className="flex items-center justify-between text-xs font-medium text-slate-700 dark:text-slate-300"
                >
                  <span>
                    {field.label} {field.required && <span className="text-rose-500">*</span>}
                  </span>
                  <span className="text-[11px] text-slate-500">{field.unit}</span>
                </label>
                <input
                  id={`param-${field.name}`}
                  type="number"
                  step="any"
                  required={field.required}
                  value={values[field.name] ?? ''}
                  onChange={(e) => setValues((prev) => ({ ...prev, [field.name]: e.target.value }))}
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm tabular-nums focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20 dark:border-slate-700 dark:bg-slate-950"
                />
                <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400" title={neutralDatasetLabel(field.description)}>
                  Range: {field.min_value}–{field.max_value}
                </p>
              </div>
            ))}
          </div>

          <div className="flex items-center gap-3">
            <button type="submit" disabled={submitting} className="btn-primary">
              <FlaskConical className="h-4 w-4" />
              {submitting ? 'Analysing...' : 'Analyse Sample'}
            </button>
          </div>
        </form>
      </div>

      {/* Results section */}
      {result && wqiObj && (
        <div className="space-y-6">
          {/* Warnings banner */}
          {result.validation_warnings.length > 0 && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
              <div className="flex items-center gap-2 font-semibold">
                <AlertTriangle className="h-4 w-4" />
                Validation & Distribution Notices
              </div>
              <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs">
                {result.validation_warnings.map((w, i) => (
                  <li key={i}>{w}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            {/* WQI Gauge Card */}
            <div className="card-surface p-5 flex flex-col items-center justify-between">
              <div className="w-full flex items-center justify-between mb-2">
                <h3 className="text-sm font-semibold">Deterministic WQI</h3>
                <CategoryBadge category={wqiObj.category} />
              </div>
              <WqiGauge value={wqiObj.wqi} category={wqiObj.category} />
              <div className="mt-3 w-full border-t border-slate-100 pt-3 flex items-center justify-between text-xs dark:border-slate-800">
                <span>ML Prediction:</span>
                <CategoryBadge category={result.predicted_category} size="sm" />
              </div>
            </div>

            {/* Class probabilities */}
            <div className="card-surface p-5">
              <h3 className="text-sm font-semibold">Model-Estimated Class Probabilities</h3>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                Not guaranteed confidence or water safety certification.
              </p>
              <div className="mt-3 h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={probData} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />
                    <YAxis type="category" dataKey="category" width={72} tick={{ fontSize: 12 }} />
                    <Tooltip formatter={(v: number) => `${v}%`} />
                    <Bar dataKey="probability" name="Probability" radius={[0, 6, 6, 0]}>
                      {probData.map((d) => (
                        <Cell key={d.category} fill={CATEGORY_COLORS[d.category]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-[11px] text-slate-500">ID: <code className="font-mono">{result.id}</code></span>
                <a
                  href={api.reportPdfUrl(result.id)}
                  target="_blank"
                  rel="noreferrer"
                  className="btn-secondary text-xs py-1.5 px-3"
                >
                  <Download className="h-3.5 w-3.5" /> PDF Report
                </a>
              </div>
            </div>

            {/* Local influential features */}
            <div className="card-surface p-5">
              <h3 className="text-sm font-semibold">Influential Features (Local)</h3>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                Probability shift vs training median (correlation ≠ causation).
              </p>
              <div className="mt-3 space-y-2">
                {result.influential_features.slice(0, 6).map((item) => {
                  const pct = Math.min(100, Math.abs(item.probability_impact) * 200);
                  const positive = item.probability_impact >= 0;
                  return (
                    <div key={item.feature} className="text-xs">
                      <div className="flex justify-between">
                        <span className="font-medium">{item.feature} ({item.value})</span>
                        <span className={positive ? 'text-emerald-600 font-semibold' : 'text-rose-600 font-semibold'}>
                          {positive ? '+' : ''}{(item.probability_impact * 100).toFixed(1)}%
                        </span>
                      </div>
                      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          className={`h-full rounded-full ${positive ? 'bg-emerald-500' : 'bg-rose-500'}`}
                          style={{ width: `${Math.max(4, pct)}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* WQI Sub-score breakdown */}
          <div className="card-surface p-5">
            <h3 className="text-sm font-semibold mb-1">WQI Parameter Contributions</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mb-3">{neutralDatasetLabel(wqiObj.methodology_note)}</p>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
                  <tr>
                    <th className="px-3 py-2">Parameter</th>
                    <th className="px-3 py-2">Value</th>
                    <th className="px-3 py-2">Sub-Score (0–100)</th>
                    <th className="px-3 py-2">Weight</th>
                    <th className="px-3 py-2">Weighted Points</th>
                    <th className="px-3 py-2">Reference Note</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {wqiObj.contributions.map((c) => (
                    <tr key={c.parameter}>
                      <td className="px-3 py-2 font-medium">{c.label}</td>
                      <td className="px-3 py-2 tabular-nums">{c.value} {c.unit}</td>
                      <td className="px-3 py-2 tabular-nums">{c.sub_score.toFixed(1)}</td>
                      <td className="px-3 py-2 tabular-nums">{(c.weight * 100).toFixed(0)}%</td>
                      <td className="px-3 py-2 font-semibold tabular-nums">{c.weighted_contribution.toFixed(2)}</td>
                      <td className="px-3 py-2 text-slate-500 dark:text-slate-400">{neutralDatasetLabel(c.reference_note)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Treatment & Reuse summary */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="card-surface p-5">
              <h3 className="text-sm font-semibold">Recommended Treatment Sequence</h3>
              <p className="mt-1 text-xs font-medium text-brand-700 dark:text-brand-400">{result.treatment.sector_title}</p>
              <ol className="mt-3 space-y-2.5">
                {result.treatment.steps.map((s) => (
                  <li
                    key={s.step_number}
                    className={`rounded-lg border p-3 text-xs ${
                      s.is_elevated_risk
                        ? 'border-amber-200 bg-amber-50/60 dark:border-amber-900 dark:bg-amber-950/30'
                        : 'border-slate-200 bg-slate-50/60 dark:border-slate-800 dark:bg-slate-800/40'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">
                        {s.step_number}. {s.name}
                      </span>
                      <span className="rounded bg-white px-1.5 py-0.5 text-[10px] text-slate-600 dark:bg-slate-900 dark:text-slate-400">
                        {s.stage_type}
                      </span>
                    </div>
                    <p className="mt-1 text-slate-600 dark:text-slate-300">{s.purpose}</p>
                    <p className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400">Trigger: {s.trigger_condition}</p>
                  </li>
                ))}
              </ol>
            </div>

            <div className="card-surface p-5 flex flex-col justify-between">
              <div>
                <h3 className="text-sm font-semibold">Potential Water Reuse Applications</h3>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{result.treatment.sector_summary}</p>
                <div className="mt-3 space-y-2.5">
                  {result.treatment.reuse_options.map((opt) => (
                    <div key={opt.application} className="rounded-lg border border-slate-200 p-3 text-xs dark:border-slate-800">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold">{opt.application}</span>
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                          {opt.suitability}
                        </span>
                      </div>
                      <p className="mt-1 text-slate-500 dark:text-slate-400">{opt.note}</p>
                    </div>
                  ))}
                </div>
              </div>
              <div className="mt-4 flex items-start gap-2 rounded-lg bg-slate-50 p-3 text-[11px] text-slate-600 dark:bg-slate-800/60 dark:text-slate-400">
                <Info className="h-4 w-4 shrink-0 text-brand-600 mt-0.5" />
                <span>{neutralDatasetLabel(result.treatment.disclaimer)}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
