import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';
import type {
  FeatureImportanceResponse,
  ModelComparisonRow,
  ModelInfo,
  ModelMetrics,
} from '../types/api';
import { CATEGORY_COLORS, formatDateTime, formatPct, neutralDatasetLabel } from '../utils/format';
import { MatrixHeatmap } from '../charts/MatrixHeatmap';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { ErrorBanner } from '../components/ErrorBanner';

export function ModelPerformancePage() {
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null);
  const [comparison, setComparison] = useState<ModelComparisonRow[]>([]);
  const [importance, setImportance] = useState<FeatureImportanceResponse | null>(null);
  const [info, setInfo] = useState<ModelInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    Promise.all([
      api.getModelMetrics(),
      api.getModelComparison(),
      api.getModelImportance(),
      api.getModelInfo(),
    ])
      .then(([m, c, imp, i]) => {
        setMetrics(m);
        setComparison(c);
        setImportance(imp);
        setInfo(i);
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingSkeleton />;
  if (error || !metrics || !info || !importance) {
    return <ErrorBanner message={error || 'Model artifacts not available.'} onRetry={load} />;
  }

  return (
    <div className="space-y-6">
      {/* KPI summary */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        <div className="card-surface p-4">
          <div className="text-xs text-slate-500">Test Accuracy</div>
          <div className="mt-1 text-2xl font-bold tabular-nums">{formatPct(metrics.accuracy)}</div>
          <div className="text-[11px] text-slate-500">Train: {formatPct(metrics.train_accuracy)}</div>
        </div>
        <div className="card-surface p-4">
          <div className="text-xs text-slate-500">Balanced Accuracy</div>
          <div className="mt-1 text-2xl font-bold tabular-nums">{formatPct(metrics.balanced_accuracy)}</div>
          <div className="text-[11px] text-slate-500">Class-aware mean recall</div>
        </div>
        <div className="card-surface p-4">
          <div className="text-xs text-slate-500">F1-Score (Macro)</div>
          <div className="mt-1 text-2xl font-bold tabular-nums">{formatPct(metrics.f1_macro)}</div>
          <div className="text-[11px] text-slate-500">Weighted: {formatPct(metrics.f1_weighted)}</div>
        </div>
        <div className="card-surface p-4">
          <div className="text-xs text-slate-500">5-Fold CV F1-Macro</div>
          <div className="mt-1 text-xl font-bold tabular-nums">{formatPct(metrics.cv_f1_macro_mean)}</div>
          <div className="text-[11px] text-slate-500">± {formatPct(metrics.cv_f1_macro_std)}</div>
        </div>
        <div className="card-surface p-4">
          <div className="text-xs text-slate-500">Chrono Holdout Acc</div>
          <div className="mt-1 text-2xl font-bold tabular-nums">{formatPct(metrics.chronological_validation.accuracy)}</div>
          <div className="text-[11px] text-slate-500">F1-M: {formatPct(metrics.chronological_validation.f1_macro)}</div>
        </div>
      </div>

      {/* Model comparison chart & table */}
      <div className="card-surface p-5">
        <h2 className="text-sm font-semibold">Baseline Model Comparison (Held-Out Test Set)</h2>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          All models evaluated using the exact same leakage-free training/test split and 5-fold stratified cross-validation.
        </p>
        <div className="mt-4 h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={comparison.map((r) => ({ ...r, test_acc_pct: +(r.test_accuracy * 100).toFixed(2), f1_macro_pct: +(r.test_f1_macro * 100).toFixed(2) }))}>
              <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
              <XAxis dataKey="model" tick={{ fontSize: 10 }} interval={0} angle={-12} textAnchor="end" height={60} />
              <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="test_acc_pct" name="Test Accuracy (%)" fill="#2563eb" radius={[4, 4, 0, 0]} />
              <Bar dataKey="f1_macro_pct" name="Test F1-Macro (%)" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
              <tr>
                <th className="px-3 py-2">Model</th>
                <th className="px-3 py-2">CV Accuracy</th>
                <th className="px-3 py-2">CV F1-Macro</th>
                <th className="px-3 py-2">Test Accuracy</th>
                <th className="px-3 py-2">Balanced Acc</th>
                <th className="px-3 py-2">Test F1-Macro</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {comparison.map((row) => (
                <tr key={row.model} className={row.is_primary ? 'bg-brand-50/70 font-semibold dark:bg-brand-950/30' : ''}>
                  <td className="px-3 py-2">
                    {row.model} {row.is_primary && <span className="ml-1 rounded bg-brand-600 px-1.5 py-0.5 text-[10px] text-white">Active</span>}
                  </td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(row.cv_accuracy_mean)} ± {formatPct(row.cv_accuracy_std)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(row.cv_f1_macro_mean)} ± {formatPct(row.cv_f1_macro_std)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(row.test_accuracy)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(row.test_balanced_accuracy)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(row.test_f1_macro)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Confusion Matrix & Per-class Metrics */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold mb-1">Confusion Matrix (Held-Out Test Set, n={metrics.total_samples})</h2>
          <p className="text-xs text-slate-500 mb-3">Misclassified samples: {metrics.misclassified_count}</p>
          <MatrixHeatmap labels={metrics.class_labels} matrix={metrics.confusion_matrix} mode="confusion" />
        </div>

        <div className="card-surface p-5">
          <h2 className="text-sm font-semibold mb-1">Per-Class Classification Report</h2>
          <p className="text-xs text-slate-500 mb-3">
            ROC-AUC (macro): {metrics.roc_auc_macro?.toFixed(4) ?? '—'} • Log-Loss: {metrics.log_loss?.toFixed(4) ?? '—'} • Brier: {metrics.brier_score?.toFixed(4) ?? '—'}
          </p>
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
              <tr>
                <th className="px-3 py-2">Category</th>
                <th className="px-3 py-2">Precision</th>
                <th className="px-3 py-2">Recall</th>
                <th className="px-3 py-2">F1-Score</th>
                <th className="px-3 py-2">Support</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {metrics.per_class.map((pc) => (
                <tr key={pc.category}>
                  <td className="px-3 py-2 font-semibold">{pc.category}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(pc.precision)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(pc.recall)}</td>
                  <td className="px-3 py-2 tabular-nums">{formatPct(pc.f1_score)}</td>
                  <td className="px-3 py-2 tabular-nums">{pc.support}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="mt-4 rounded-lg bg-slate-50 p-3 text-[11px] text-slate-600 dark:bg-slate-800/60 dark:text-slate-400">
            <strong>Feature Ablation (CV F1-Macro):</strong> {info.feature_ablation.base_feature_count} base features ={' '}
            {formatPct(info.feature_ablation.base_cv_f1_macro_mean)} vs {info.feature_ablation.engineered_feature_count}{' '}
            engineered features = {formatPct(info.feature_ablation.engineered_cv_f1_macro_mean)}.
          </div>
        </div>
      </div>

      {/* Feature Importance */}
      <div className="card-surface p-5">
        <h2 className="text-sm font-semibold">Feature Importance (Impurity & Permutation)</h2>
        <p className="text-xs text-slate-500 dark:text-slate-400">{importance.interpretation_note}</p>
        <div className="mt-4 h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={importance.features} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
              <XAxis type="number" tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="feature" width={115} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="gini_importance" name="Gini Importance" fill="#2563eb" radius={[0, 4, 4, 0]} />
              <Bar dataKey="permutation_importance_mean" name="Permutation Δ F1-Macro" fill="#16a34a" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* ROC Curves */}
      {metrics.roc_curves && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="card-surface p-5">
            <h2 className="text-sm font-semibold mb-3">One-vs-Rest ROC Curves</h2>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                  <XAxis type="number" dataKey="x" domain={[0, 1]} name="FPR" tick={{ fontSize: 11 }} />
                  <YAxis type="number" domain={[0, 1]} name="TPR" tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  {(['Good', 'Moderate', 'Poor'] as const).map((cls) => (
                    metrics.roc_curves?.[cls] && (
                      <Line
                        key={cls}
                        data={metrics.roc_curves[cls].points}
                        type="monotone"
                        dataKey="y"
                        name={`${cls} (AUC ${metrics.roc_curves[cls].auc.toFixed(3)})`}
                        stroke={CATEGORY_COLORS[cls]}
                        dot={false}
                        strokeWidth={2}
                      />
                    )
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card-surface p-5">
            <h2 className="text-sm font-semibold mb-2">Model Configuration & Limitations</h2>
            <dl className="grid grid-cols-2 gap-2 text-xs">
              <div><dt className="text-slate-500">Algorithm</dt><dd className="font-medium">{info.algorithm}</dd></div>
              <div><dt className="text-slate-500">Version</dt><dd className="font-medium">v{info.model_version}</dd></div>
              <div><dt className="text-slate-500">Train / Test Split</dt><dd className="font-medium">{info.train_size} / {info.test_size}</dd></div>
              <div><dt className="text-slate-500">Trained At</dt><dd className="font-medium">{formatDateTime(info.trained_at)}</dd></div>
            </dl>
            <div className="mt-3 text-xs">
              <span className="text-slate-500">Selected Hyperparameters:</span>
              <pre className="mt-1 overflow-x-auto rounded-lg bg-slate-50 p-2.5 text-[11px] dark:bg-slate-800/70">
                {JSON.stringify(info.selected_params, null, 2)}
              </pre>
            </div>
            <ul className="mt-3 list-disc space-y-1 pl-4 text-[11px] text-slate-500 dark:text-slate-400">
              {info.limitations.map((l, idx) => (
                <li key={idx}>{neutralDatasetLabel(l)}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
