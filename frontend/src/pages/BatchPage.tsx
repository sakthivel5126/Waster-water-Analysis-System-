import { ChangeEvent, DragEvent, useEffect, useState } from 'react';
import { AlertTriangle, Download, FileSpreadsheet, UploadCloud } from 'lucide-react';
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
import type { AnalysisRecord, BatchResponse } from '../types/api';
import { CATEGORY_COLORS, neutralDatasetLabel } from '../utils/format';
import { CategoryBadge } from '../components/CategoryBadge';
import { ErrorBanner } from '../components/ErrorBanner';

export function BatchPage() {
  const [file, setFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [previewRows, setPreviewRows] = useState<string[][]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [batchResult, setBatchResult] = useState<BatchResponse | null>(null);
  const [selectedId, setSelectedId] = useState('');
  const [selectedRecord, setSelectedRecord] = useState<AnalysisRecord | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  useEffect(() => {
    let active = true;
    setSelectedRecord(null);
    setDetailError(null);
    setDetailLoading(Boolean(selectedId));
    if (selectedId) {
      api.getHistoryRecord(selectedId)
        .then((record) => { if (active) setSelectedRecord(record); })
        .catch((err) => { if (active) setDetailError(err instanceof Error ? err.message : 'Unable to load this recommendation.'); })
        .finally(() => { if (active) setDetailLoading(false); });
    }
    return () => { active = false; };
  }, [selectedId]);

  const handleFileSelected = async (selected: File) => {
    setError(null);
    setBatchResult(null);
    setSelectedId('');
    setSelectedRecord(null);
    setDetailError(null);
    if (!selected.name.toLowerCase().endsWith('.csv')) {
      setError('Please upload a .csv file.');
      return;
    }
    setFile(selected);
    const text = await selected.text();
    const lines = text
      .split(/\r?\n/)
      .filter((l) => l.trim().length > 0)
      .slice(0, 6)
      .map((l) => l.split(',').map((c) => c.trim()));
    setPreviewRows(lines);
  };

  const onDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragActive(false);
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) void handleFileSelected(dropped);
  };

  const onChange = (e: ChangeEvent<HTMLInputElement>) => {
    const picked = e.target.files?.[0];
    if (picked) void handleFileSelected(picked);
  };

  const runBatch = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    setSelectedId('');
    setSelectedRecord(null);
    try {
      const res = await api.predictBatch(file);
      setBatchResult(res);
      setSelectedId(res.results[0]?.id ?? '');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Batch analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const downloadResultsCsv = () => {
    if (!batchResult) return;
    const header = [
      'Row',
      'ID',
      'Sample_Label',
      'WQI',
      'WQI_Category',
      'Predicted_Category',
      'Prob_Good',
      'Prob_Moderate',
      'Prob_Poor',
      'Disagreement',
      'Sector_Title',
    ];
    const lines = [
      header.join(','),
      ...batchResult.results.map((r) =>
        [
          r.row_number,
          r.id,
          `"${r.sample_label}"`,
          r.wqi,
          r.wqi_category,
          r.predicted_category,
          r.class_probabilities.Good ?? 0,
          r.class_probabilities.Moderate ?? 0,
          r.class_probabilities.Poor ?? 0,
          r.disagreement,
          `"${r.sector_title}"`,
        ].join(',')
      ),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${batchResult.batch_id}_results.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="card-surface p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold">Batch CSV Analysis</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Upload up to 500 samples (max 5 MB). Invalid rows are reported explicitly rather than silently discarded.
            </p>
          </div>
          <a href={api.templateCsvUrl()} className="btn-secondary text-xs">
            <Download className="h-4 w-4" /> Sample CSV Template
          </a>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={onDrop}
          className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition ${
            dragActive
              ? 'border-brand-500 bg-brand-50/70 dark:bg-brand-950/30'
              : 'border-slate-300 bg-slate-50/50 dark:border-slate-700 dark:bg-slate-800/30'
          }`}
        >
          <UploadCloud className="h-10 w-10 text-brand-600" />
          <p className="mt-2 text-sm font-medium">Drag and drop your CSV file here</p>
          <p className="mt-1 text-xs text-slate-500">
            Required columns: Temperature, BOD, COD, Nitrate_TN, Ammonia, Inflow, Outflow
          </p>
          <label className="btn-secondary mt-4 cursor-pointer text-xs">
            <FileSpreadsheet className="h-4 w-4" /> Choose CSV File
            <input type="file" accept=".csv" className="sr-only" onChange={onChange} />
          </label>
          {file && (
            <p className="mt-3 text-xs font-medium text-brand-700 dark:text-brand-400">
              Selected: {file.name} ({(file.size / 1024).toFixed(1)} KB)
            </p>
          )}
        </div>

        {error && <div className="mt-4"><ErrorBanner message={error} /></div>}

        {previewRows.length > 0 && (
          <div className="mt-5">
            <h3 className="mb-2 text-xs font-semibold uppercase text-slate-500">File Preview (first 5 rows)</h3>
            <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-800/60">
                  <tr>
                    {previewRows[0].map((col, idx) => (
                      <th key={idx} className="px-3 py-2 font-medium">{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {previewRows.slice(1).map((row, rIdx) => (
                    <tr key={rIdx}>
                      {row.map((cell, cIdx) => (
                        <td key={cIdx} className="px-3 py-1.5 tabular-nums">{cell}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="mt-4">
              <button onClick={runBatch} disabled={loading} className="btn-primary">
                {loading ? 'Processing Batch...' : 'Run Batch Prediction'}
              </button>
            </div>
          </div>
        )}
      </div>

      {batchResult && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <div className="card-surface p-4">
              <div className="text-xs text-slate-500">Submitted</div>
              <div className="mt-1 text-2xl font-bold">{batchResult.total_submitted}</div>
            </div>
            <div className="card-surface p-4">
              <div className="text-xs text-slate-500">Successful</div>
              <div className="mt-1 text-2xl font-bold text-emerald-600">{batchResult.successful_count}</div>
            </div>
            <div className="card-surface p-4">
              <div className="text-xs text-slate-500">Invalid Rows</div>
              <div className="mt-1 text-2xl font-bold text-rose-600">{batchResult.invalid_count}</div>
            </div>
            <div className="card-surface p-4">
              <div className="text-xs text-slate-500">Average WQI</div>
              <div className="mt-1 text-2xl font-bold">{batchResult.average_wqi ?? '—'}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="card-surface p-5">
              <h3 className="text-sm font-semibold mb-3">Batch Quality Distribution</h3>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={batchResult.category_distribution}>
                    <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.25} />
                    <XAxis dataKey="category" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" name="Samples" radius={[6, 6, 0, 0]}>
                      {batchResult.category_distribution.map((entry) => (
                        <Cell key={entry.category} fill={CATEGORY_COLORS[entry.category]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card-surface p-5 flex flex-col justify-between">
              <div>
                <h3 className="text-sm font-semibold">Batch Summary</h3>
                <p className="mt-1 text-xs text-slate-500">Batch ID: <code className="font-mono">{batchResult.batch_id}</code></p>
                <dl className="mt-4 grid grid-cols-2 gap-3 text-xs">
                  <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
                    <dt className="text-slate-500">Min WQI</dt>
                    <dd className="mt-1 font-bold text-base">{batchResult.min_wqi ?? '—'}</dd>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/60">
                    <dt className="text-slate-500">Max WQI</dt>
                    <dd className="mt-1 font-bold text-base">{batchResult.max_wqi ?? '—'}</dd>
                  </div>
                </dl>
              </div>
              <button onClick={downloadResultsCsv} className="btn-primary mt-4 w-full sm:w-auto">
                <Download className="h-4 w-4" /> Download Batch Results CSV
              </button>
            </div>
          </div>

          {batchResult.invalid_rows.length > 0 && (
            <div className="card-surface border-rose-200 p-5 dark:border-rose-900">
              <div className="flex items-center gap-2 text-sm font-semibold text-rose-700 dark:text-rose-300">
                <AlertTriangle className="h-4 w-4" /> Invalid Rows ({batchResult.invalid_rows.length})
              </div>
              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-rose-50 dark:bg-rose-950/50">
                    <tr>
                      <th className="px-3 py-2">CSV Row</th>
                      <th className="px-3 py-2">Sample</th>
                      <th className="px-3 py-2">Validation Error</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-rose-100 dark:divide-rose-900/40">
                    {batchResult.invalid_rows.map((inv) => (
                      <tr key={inv.row_number}>
                        <td className="px-3 py-2 font-mono">{inv.row_number}</td>
                        <td className="px-3 py-2">{inv.sample_label}</td>
                        <td className="px-3 py-2 text-rose-700 dark:text-rose-300">{inv.error}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {batchResult.results.length > 0 && (
            <div className="card-surface overflow-hidden">
              <div className="border-b border-slate-200 px-5 py-3 dark:border-slate-800">
                <h3 className="text-sm font-semibold">Sample Results</h3>
                <p className="mt-1 text-xs text-slate-500">Select any sample to view its full treatment and reuse recommendations below.</p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
                    <tr>
                      <th className="px-4 py-2.5">ID</th>
                      <th className="px-4 py-2.5">Sample</th>
                      <th className="px-4 py-2.5">WQI</th>
                      <th className="px-4 py-2.5">WQI Class</th>
                      <th className="px-4 py-2.5">ML Prediction</th>
                      <th className="px-4 py-2.5">Primary Reuse Sector</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {batchResult.results.map((r) => (
                      <tr key={r.id}>
                        <td className="px-4 py-2 font-mono">{r.id}</td>
                        <td className="px-4 py-2">{r.sample_label}</td>
                        <td className="px-4 py-2 font-semibold tabular-nums">{r.wqi.toFixed(2)}</td>
                        <td className="px-4 py-2"><CategoryBadge category={r.wqi_category} size="sm" /></td>
                        <td className="px-4 py-2"><CategoryBadge category={r.predicted_category} size="sm" /></td>
                        <td className="px-4 py-2 text-slate-600 dark:text-slate-300">
                          <button
                            type="button"
                            aria-label={`View recommendations for ${r.sample_label}`}
                            aria-pressed={selectedId === r.id}
                            onClick={() => setSelectedId(r.id)}
                            className={`text-left font-medium hover:underline ${selectedId === r.id ? 'text-brand-700 dark:text-brand-400' : ''}`}
                          >
                            {r.sector_title}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {batchResult.results.length > 0 && (
            <section className="card-surface p-5 space-y-4" aria-labelledby="batch-recommendation-title">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 id="batch-recommendation-title" className="text-base font-semibold">Treatment &amp; Reuse Recommendations</h3>
                  <p className="mt-1 text-xs text-slate-500">Recommendations for the selected sample come from the same saved batch analysis.</p>
                </div>
                <label className="flex items-center gap-2 text-xs font-medium">
                  Sample
                  <select
                    aria-label="Select sample for recommendations"
                    value={selectedId}
                    onChange={(e) => setSelectedId(e.target.value)}
                    className="max-w-full rounded-lg border border-slate-200 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-900"
                  >
                    {batchResult.results.map((r) => (
                      <option key={r.id} value={r.id}>Row {r.row_number}: {r.sample_label}</option>
                    ))}
                  </select>
                </label>
              </div>
              {detailLoading && <p role="status" className="text-sm text-slate-500">Loading recommendations...</p>}
              {detailError && <ErrorBanner message={detailError} />}
              {selectedRecord && selectedRecord.id === selectedId && selectedRecord.treatment && (
                <>
                  <div className="flex flex-wrap items-center gap-3 rounded-lg bg-slate-50 p-3 text-sm dark:bg-slate-800/60">
                    <span className="font-medium">{selectedRecord.sample_label}</span>
                    <span>WQI: {typeof selectedRecord.wqi === 'number' ? selectedRecord.wqi.toFixed(2) : selectedRecord.wqi.wqi.toFixed(2)}</span>
                    <span>Prediction: <CategoryBadge category={selectedRecord.predicted_category} size="sm" /></span>
                    <span>Rule-based category: <CategoryBadge category={selectedRecord.wqi_category ?? selectedRecord.treatment.quality_category} size="sm" /></span>
                    <a href={api.reportPdfUrl(selectedRecord.id)} className="ml-auto btn-secondary text-xs"><Download className="h-4 w-4" /> Sample PDF Report</a>
                  </div>
                  {selectedRecord.disagreement && selectedRecord.disagreement_note && <p className="rounded-lg bg-amber-50 p-3 text-xs text-amber-900 dark:bg-amber-950/40 dark:text-amber-200">{selectedRecord.disagreement_note}</p>}
                  <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                    <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                      <h4 className="text-sm font-semibold">Recommended Treatment Sequence</h4>
                      <p className="mt-1 text-xs text-brand-700 dark:text-brand-400">{selectedRecord.treatment.sector_title}</p>
                      <ol className="mt-3 space-y-2">
                        {selectedRecord.treatment.steps.map((step) => (
                          <li key={step.step_number} className={`rounded-lg border p-3 text-xs ${step.is_elevated_risk ? 'border-amber-200 bg-amber-50 dark:border-amber-900 dark:bg-amber-950/30' : 'border-slate-200 bg-slate-50 dark:border-slate-800 dark:bg-slate-800/40'}`}>
                            <div className="font-semibold">{step.step_number}. {step.name}</div>
                            <p className="mt-1">{step.purpose}</p>
                            <p className="mt-1 text-slate-500 dark:text-slate-400">Trigger: {step.trigger_condition}</p>
                          </li>
                        ))}
                      </ol>
                    </div>
                    <div className="rounded-xl border border-slate-200 p-4 dark:border-slate-800">
                      <h4 className="text-sm font-semibold">Potential Water Reuse Applications</h4>
                      <p className="mt-1 text-xs text-slate-500">{selectedRecord.treatment.sector_summary}</p>
                      <div className="mt-3 space-y-2">
                        {selectedRecord.treatment.reuse_options.map((option) => (
                          <div key={option.application} className="rounded-lg border border-slate-200 p-3 text-xs dark:border-slate-800">
                            <div className="flex flex-wrap justify-between gap-2 font-semibold"><span>{option.application}</span><span>{option.suitability}</span></div>
                            <p className="mt-1 text-slate-500 dark:text-slate-400">{option.note}</p>
                          </div>
                        ))}
                      </div>
                      <ul className="mt-3 list-disc space-y-1 pl-4 text-xs text-slate-500 dark:text-slate-400">
                        {selectedRecord.treatment.limitations.map((limitation) => <li key={limitation}>{neutralDatasetLabel(limitation)}</li>)}
                      </ul>
                    </div>
                  </div>
                  <p className="rounded-lg bg-slate-50 p-3 text-xs text-slate-600 dark:bg-slate-800/60 dark:text-slate-300">{neutralDatasetLabel(selectedRecord.treatment.disclaimer)}</p>
                </>
              )}
            </section>
          )}
        </div>
      )}
    </div>
  );
}
