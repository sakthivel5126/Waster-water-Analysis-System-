import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Database,
  Droplets,
  FlaskConical,
  Gauge,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import type { DashboardData, QualityCategory } from '../types/api';
import { CATEGORY_COLORS, formatDateTime, formatPct, getWqiNumber } from '../utils/format';
import { CategoryBadge } from '../components/CategoryBadge';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { ErrorBanner } from '../components/ErrorBanner';

export function OverviewPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    api
      .getDashboard()
      .then(setData)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingSkeleton />;
  if (error || !data) return <ErrorBanner message={error || 'No dashboard data available.'} onRetry={load} />;

  const hasHistory = data.total_analyses > 0;

  return (
    <div className="space-y-6">
      {/* KPI cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wide">Total Analyses</span>
            <FlaskConical className="h-4 w-4 text-brand-600" />
          </div>
          <div className="mt-2 text-2xl font-bold tabular-nums">{data.total_analyses}</div>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Saved in local SQLite history</p>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wide">Average WQI</span>
            <Gauge className="h-4 w-4 text-brand-600" />
          </div>
          <div className="mt-2 text-2xl font-bold tabular-nums">
            {data.average_wqi !== null ? `${data.average_wqi.toFixed(2)}` : '—'}
          </div>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            {hasHistory ? 'Across analysed samples (0–100)' : 'No samples analysed yet'}
          </p>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wide">Active ML Model</span>
            <Activity className="h-4 w-4 text-brand-600" />
          </div>
          <div className="mt-2 text-2xl font-bold tabular-nums">
            {formatPct(data.model_summary.accuracy)}
          </div>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 truncate">
            {data.model_summary.model_name} (v{data.model_summary.model_version})
          </p>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400">
            <span className="text-xs font-medium uppercase tracking-wide">Training Dataset</span>
            <Database className="h-4 w-4 text-brand-600" />
          </div>
          <div className="mt-2 text-2xl font-bold tabular-nums">{data.dataset_summary.rows.toLocaleString()}</div>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            {data.dataset_summary.raw_columns} raw cols • {data.dataset_summary.model_features} features
          </p>
        </div>
      </div>

      {/* Latest analysis highlight OR empty state */}
      {!hasHistory ? (
        <div className="card-surface p-8 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-brand-50 text-brand-600 dark:bg-brand-950/60">
            <Droplets className="h-6 w-6" />
          </div>
          <h2 className="mt-4 text-lg font-semibold">No analyses recorded yet</h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-500 dark:text-slate-400">
            Run a single-sample prediction or upload a batch CSV file to populate live quality trends, WQI averages, and recent analysis records.
          </p>
          <div className="mt-5 flex flex-wrap justify-center gap-3">
            <Link to="/analyze" className="btn-primary">
              Analyse Water Sample <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/batch" className="btn-secondary">
              Upload Batch CSV
            </Link>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* WQI trend */}
          <div className="card-surface p-5 lg:col-span-2">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-sm font-semibold">Recent WQI Trend</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">Deterministic Water Quality Index (0–100) of latest analyses</p>
              </div>
              {data.latest_analysis && (
                <CategoryBadge category={data.latest_analysis.predicted_category} />
              )}
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.wqi_trend}>
                  <defs>
                    <linearGradient id="wqiBlue" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#2563eb" stopOpacity={0.28} />
                      <stop offset="95%" stopColor="#2563eb" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                  <XAxis dataKey="id" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="wqi" name="WQI" stroke="#2563eb" strokeWidth={2} fill="url(#wqiBlue)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* User analysis category distribution */}
          <div className="card-surface p-5">
            <h2 className="text-sm font-semibold">Analysed Quality Distribution</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">Predictions stored in history</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.category_distribution.filter((d) => d.count > 0)}
                    dataKey="count"
                    nameKey="category"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={80}
                    paddingAngle={3}
                  >
                    {data.category_distribution
                      .filter((d) => d.count > 0)
                      .map((entry) => (
                        <Cell key={entry.category} fill={CATEGORY_COLORS[entry.category as QualityCategory]} />
                      ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex justify-center gap-4 text-xs">
              {data.category_distribution.map((d) => (
                <span key={d.category} className="flex items-center gap-1.5">
                  <i className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: CATEGORY_COLORS[d.category] }} />
                  {d.category}: <strong>{d.count}</strong>
                </span>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Dataset & Verified Model summary row */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold">Reference Dataset Class Balance</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Reference wastewater dataset ({data.dataset_summary.date_range.start} to {data.dataset_summary.date_range.end})
              </p>
            </div>
            <Link to="/dataset" className="text-xs font-medium text-brand-600 hover:underline">
              Explore EDA →
            </Link>
          </div>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.dataset_summary.class_distribution}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                <XAxis dataKey="category" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Samples" radius={[6, 6, 0, 0]}>
                  {data.dataset_summary.class_distribution.map((entry) => (
                    <Cell key={entry.category} fill={CATEGORY_COLORS[entry.category]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold">Verified Held-Out Model Summary</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">{data.model_summary.model_name}</p>
            </div>
            <Link to="/model" className="text-xs font-medium text-brand-600 hover:underline">
              View Metrics →
            </Link>
          </div>
          <dl className="grid grid-cols-2 gap-3 text-sm">
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <dt className="text-xs text-slate-500 dark:text-slate-400">Test Accuracy</dt>
              <dd className="mt-1 font-bold tabular-nums">{formatPct(data.model_summary.accuracy)}</dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <dt className="text-xs text-slate-500 dark:text-slate-400">Balanced Accuracy</dt>
              <dd className="mt-1 font-bold tabular-nums">{formatPct(data.model_summary.balanced_accuracy)}</dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <dt className="text-xs text-slate-500 dark:text-slate-400">Test F1-Macro</dt>
              <dd className="mt-1 font-bold tabular-nums">{formatPct(data.model_summary.f1_macro)}</dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
              <dt className="text-xs text-slate-500 dark:text-slate-400">CV F1-Macro (5-fold)</dt>
              <dd className="mt-1 font-bold tabular-nums">
                {formatPct(data.model_summary.cv_f1_macro_mean)} ± {formatPct(data.model_summary.cv_f1_macro_std)}
              </dd>
            </div>
          </dl>
          <p className="mt-3 text-[11px] text-slate-500 dark:text-slate-400">
            Last trained: {formatDateTime(data.model_summary.trained_at)}. Water_Quality labels are deterministically derived from the notebook WQI formula.
          </p>
        </div>
      </div>

      {/* Recent analyses table */}
      {hasHistory && (
        <div className="card-surface overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5 dark:border-slate-800">
            <h2 className="text-sm font-semibold">Recent Analysis Records</h2>
            <Link to="/history" className="text-xs font-medium text-brand-600 hover:underline">
              View All →
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800/50 dark:text-slate-400">
                <tr>
                  <th className="px-5 py-2.5">ID</th>
                  <th className="px-5 py-2.5">Type</th>
                  <th className="px-5 py-2.5">WQI</th>
                  <th className="px-5 py-2.5">Predicted Quality</th>
                  <th className="px-5 py-2.5">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {data.recent_analyses.map((rec) => (
                  <tr key={rec.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-5 py-2.5 font-mono text-xs">{rec.id}</td>
                    <td className="px-5 py-2.5 capitalize text-xs">{rec.analysis_type}</td>
                    <td className="px-5 py-2.5 font-semibold tabular-nums">{getWqiNumber(rec.wqi).toFixed(2)}</td>
                    <td className="px-5 py-2.5">
                      <CategoryBadge category={rec.predicted_category} size="sm" />
                    </td>
                    <td className="px-5 py-2.5 text-xs text-slate-500 dark:text-slate-400">{formatDateTime(rec.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
