import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import type { DatasetInsights, QualityCategory } from '../types/api';
import { CATEGORY_COLORS } from '../utils/format';
import { MatrixHeatmap } from '../charts/MatrixHeatmap';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { ErrorBanner } from '../components/ErrorBanner';

export function DatasetInsightsPage() {
  const [data, setData] = useState<DatasetInsights | null>(null);
  const [selectedParam, setSelectedParam] = useState('BOD');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    api
      .getDatasetInsights()
      .then(setData)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingSkeleton />;
  if (error || !data) return <ErrorBanner message={error || 'EDA insights unavailable.'} onRetry={load} />;

  const histData = data.histograms[selectedParam] || [];
  const paramList = Object.keys(data.numeric_stats);

  return (
    <div className="space-y-6">
      {/* KPI row */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="card-surface p-4">
          <div className="text-xs text-slate-500">Rows × Raw Columns</div>
          <div className="mt-1 text-2xl font-bold">{data.dimensions.rows} × {data.dimensions.raw_columns}</div>
          <div className="text-[11px] text-slate-500">{data.date_range.start} to {data.date_range.end}</div>
        </div>
        <div className="card-surface p-4">
          <div className="text-xs text-slate-500">Missing Values (Raw)</div>
          <div className="mt-1 text-2xl font-bold">{data.missing_values_total}</div>
          <div className="text-[11px] text-slate-500">Zeros in Temp: {data.zero_values_in_inputs.Temperature ?? 0}</div>
        </div>
        <div className="card-surface p-4">
          <div className="text-xs text-slate-500">Duplicate Rows</div>
          <div className="mt-1 text-2xl font-bold">{data.duplicate_rows}</div>
          <div className="text-[11px] text-slate-500">COD &lt; BOD anomalies: {data.invalid_observations.cod_lower_than_bod}</div>
        </div>
        <div className="card-surface p-4">
          <div className="text-xs text-slate-500">Class Imbalance Ratio</div>
          <div className="mt-1 text-2xl font-bold">{data.class_imbalance_ratio}:1</div>
          <div className="text-[11px] text-slate-500">Majority vs minority class</div>
        </div>
      </div>

      {/* Histogram selector + Class distribution */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="card-surface p-5 lg:col-span-2">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold">Parameter Histogram</h2>
              <p className="text-xs text-slate-500">Interactive distribution across {data.dimensions.rows} cleaned records</p>
            </div>
            <select
              value={selectedParam}
              onChange={(e) => setSelectedParam(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
            >
              {paramList.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={histData}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                <XAxis dataKey="range" tick={{ fontSize: 9 }} interval={1} angle={-20} textAnchor="end" height={50} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Frequency" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold">Class Distribution</h2>
          <p className="text-xs text-slate-500 mb-3">WQI-derived labels</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.class_distribution}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                <XAxis dataKey="category" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Records" radius={[6, 6, 0, 0]}>
                  {data.class_distribution.map((c) => (
                    <Cell key={c.category} fill={CATEGORY_COLORS[c.category]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Correlation Heatmap */}
      <div className="card-surface p-5">
        <h2 className="text-sm font-semibold mb-1">Correlation Matrix (Features & WQI)</h2>
        <p className="text-xs text-slate-500 mb-3">Pearson correlation coefficients (−1.0 to +1.0). Correlation does not prove causation.</p>
        <MatrixHeatmap labels={data.correlation.columns} matrix={data.correlation.matrix} mode="correlation" />
      </div>

      {/* Scatter plot BOD vs COD */}
      <div className="card-surface p-5">
        <h2 className="text-sm font-semibold mb-1">BOD vs COD Relationship (Sampled Observations)</h2>
        <p className="text-xs text-slate-500 mb-3">Coloured by WQI quality category</p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart>
              <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
              <XAxis type="number" dataKey="BOD" name="BOD" unit=" mg/L" tick={{ fontSize: 11 }} />
              <YAxis type="number" dataKey="COD" name="COD" unit=" mg/L" tick={{ fontSize: 11 }} />
              <Tooltip cursor={{ strokeDasharray: '3 3' }} />
              <Legend />
              {(['Good', 'Moderate', 'Poor'] as QualityCategory[]).map((cls) => (
                <Scatter
                  key={cls}
                  name={cls}
                  data={data.scatter_sample.filter((d) => d.Water_Quality === cls)}
                  fill={CATEGORY_COLORS[cls]}
                  fillOpacity={0.7}
                />
              ))}
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Summary statistics & Outlier summary */}
      <div className="card-surface overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3 dark:border-slate-800">
          <h2 className="text-sm font-semibold">Summary Statistics & IQR Outlier Summary</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
              <tr>
                <th className="px-3 py-2">Feature</th>
                <th className="px-3 py-2">Mean</th>
                <th className="px-3 py-2">Median</th>
                <th className="px-3 py-2">Std Dev</th>
                <th className="px-3 py-2">Min</th>
                <th className="px-3 py-2">Max</th>
                <th className="px-3 py-2">IQR Outliers</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {paramList.map((col) => {
                const st = data.numeric_stats[col];
                const out = data.outliers[col];
                return (
                  <tr key={col}>
                    <td className="px-3 py-2 font-semibold">{col}</td>
                    <td className="px-3 py-2 tabular-nums">{st.mean.toFixed(2)}</td>
                    <td className="px-3 py-2 tabular-nums">{st.median.toFixed(2)}</td>
                    <td className="px-3 py-2 tabular-nums">{st.std.toFixed(2)}</td>
                    <td className="px-3 py-2 tabular-nums">{st.min.toFixed(2)}</td>
                    <td className="px-3 py-2 tabular-nums">{st.max.toFixed(2)}</td>
                    <td className="px-3 py-2 tabular-nums">{out.outlier_count} ({out.outlier_pct}%)</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Generated Matplotlib/Seaborn Charts */}
      <div className="card-surface p-5">
        <h2 className="text-sm font-semibold mb-3">Generated EDA Visualizations (Python / Seaborn)</h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {data.generated_charts.map((filename) => (
            <figure key={filename} className="overflow-hidden rounded-lg border border-slate-200 bg-white dark:border-slate-800">
              <img
                src={api.chartImageUrl(filename)}
                alt={filename}
                className="w-full h-auto object-contain"
                loading="lazy"
              />
              <figcaption className="border-t border-slate-100 px-3 py-1.5 text-[11px] text-slate-500 dark:border-slate-800">
                {filename}
              </figcaption>
            </figure>
          ))}
        </div>
      </div>
    </div>
  );
}
