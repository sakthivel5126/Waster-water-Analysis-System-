import { useCallback, useEffect, useState } from 'react';
import { Download, Eye, Search, Trash2, X } from 'lucide-react';
import { api } from '../services/api';
import type { AnalysisRecord, HistoryResponse } from '../types/api';
import { formatDateTime, getWqiNumber } from '../utils/format';
import { CategoryBadge } from '../components/CategoryBadge';
import { LoadingSkeleton } from '../components/LoadingSkeleton';
import { ErrorBanner } from '../components/ErrorBanner';

export function HistoryPage() {
  const [data, setData] = useState<HistoryResponse | null>(null);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [detail, setDetail] = useState<AnalysisRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    api
      .getHistory({
        page,
        page_size: 12,
        search: search || undefined,
        category: category || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      })
      .then((res) => {
        setData(res);
        setSelectedIds([]);
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, [page, search, category, dateFrom, dateTo]);

  useEffect(() => {
    load();
  }, [load]);

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleDeleteOne = async (id: string) => {
    if (!window.confirm(`Delete analysis record ${id}? This action cannot be undone.`)) return;
    try {
      await api.deleteHistoryRecord(id);
      if (detail?.id === id) setDetail(null);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed.');
    }
  };

  const handleBulkDelete = async () => {
    if (selectedIds.length === 0) return;
    if (!window.confirm(`Delete ${selectedIds.length} selected record(s)? This cannot be undone.`)) return;
    try {
      await api.bulkDeleteHistory(selectedIds);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Bulk delete failed.');
    }
  };

  return (
    <div className="space-y-5">
      <div className="card-surface p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => {
                  setPage(1);
                  setSearch(e.target.value);
                }}
                placeholder="Search ID, label, batch..."
                className="rounded-lg border border-slate-300 bg-white py-2 pl-8 pr-3 text-xs dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
            <select
              value={category}
              onChange={(e) => {
                setPage(1);
                setCategory(e.target.value);
              }}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
            >
              <option value="">All Categories</option>
              <option value="Good">Good</option>
              <option value="Moderate">Moderate</option>
              <option value="Poor">Poor</option>
            </select>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => {
                setPage(1);
                setDateFrom(e.target.value);
              }}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              aria-label="Date from"
            />
            <input
              type="date"
              value={dateTo}
              onChange={(e) => {
                setPage(1);
                setDateTo(e.target.value);
              }}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs dark:border-slate-700 dark:bg-slate-950"
              aria-label="Date to"
            />
          </div>

          <div className="flex items-center gap-2">
            {selectedIds.length > 0 && (
              <button onClick={handleBulkDelete} className="btn-secondary text-xs text-rose-600 border-rose-200 hover:bg-rose-50">
                <Trash2 className="h-3.5 w-3.5" /> Delete ({selectedIds.length})
              </button>
            )}
            <a
              href={api.exportHistoryUrl({ category: category || undefined, search: search || undefined })}
              className="btn-primary text-xs"
            >
              <Download className="h-3.5 w-3.5" /> Export CSV
            </a>
          </div>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={load} />}
      {loading && <LoadingSkeleton rows={2} />}

      {!loading && data && (
        <div className="card-surface overflow-hidden">
          {data.items.length === 0 ? (
            <div className="p-10 text-center text-sm text-slate-500">
              No analysis records match your filters.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
                  <tr>
                    <th className="px-4 py-3 w-8">
                      <input
                        type="checkbox"
                        checked={data.items.length > 0 && selectedIds.length === data.items.length}
                        onChange={(e) =>
                          setSelectedIds(e.target.checked ? data.items.map((x) => x.id) : [])
                        }
                        aria-label="Select all"
                      />
                    </th>
                    <th className="px-4 py-3">ID</th>
                    <th className="px-4 py-3">Sample</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">WQI</th>
                    <th className="px-4 py-3">Predicted</th>
                    <th className="px-4 py-3">Date</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {data.items.map((rec) => (
                    <tr key={rec.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                      <td className="px-4 py-2.5">
                        <input
                          type="checkbox"
                          checked={selectedIds.includes(rec.id)}
                          onChange={() => toggleSelect(rec.id)}
                          aria-label={`Select ${rec.id}`}
                        />
                      </td>
                      <td className="px-4 py-2.5 font-mono">{rec.id}</td>
                      <td className="px-4 py-2.5">{rec.sample_label || '—'}</td>
                      <td className="px-4 py-2.5 capitalize">{rec.analysis_type}</td>
                      <td className="px-4 py-2.5 font-semibold tabular-nums">{getWqiNumber(rec.wqi).toFixed(2)}</td>
                      <td className="px-4 py-2.5"><CategoryBadge category={rec.predicted_category} size="sm" /></td>
                      <td className="px-4 py-2.5 text-slate-500">{formatDateTime(rec.created_at)}</td>
                      <td className="px-4 py-2.5">
                        <div className="flex justify-end gap-1.5">
                          <button
                            onClick={() => setDetail(rec)}
                            className="rounded p-1 text-slate-500 hover:bg-slate-100 hover:text-brand-600 dark:hover:bg-slate-800"
                            title="View details"
                          >
                            <Eye className="h-4 w-4" />
                          </button>
                          <a
                            href={api.reportPdfUrl(rec.id)}
                            target="_blank"
                            rel="noreferrer"
                            className="rounded p-1 text-slate-500 hover:bg-slate-100 hover:text-brand-600 dark:hover:bg-slate-800"
                            title="Download PDF"
                          >
                            <Download className="h-4 w-4" />
                          </a>
                          <button
                            onClick={() => handleDeleteOne(rec.id)}
                            className="rounded p-1 text-slate-500 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40"
                            title="Delete record"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          {data.total_pages > 1 && (
            <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs dark:border-slate-800">
              <span>
                Page {data.page} of {data.total_pages} ({data.total} total)
              </span>
              <div className="flex gap-2">
                <button
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                  className="btn-secondary py-1 px-2.5 text-xs"
                >
                  Previous
                </button>
                <button
                  disabled={page >= data.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                  className="btn-secondary py-1 px-2.5 text-xs"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Detail Modal */}
      {detail && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[85vh] w-full max-w-2xl overflow-y-auto rounded-xl bg-white p-6 shadow-xl dark:bg-slate-900">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-base font-bold">Analysis Detail — {detail.id}</h3>
                <p className="text-xs text-slate-500">{formatDateTime(detail.created_at)}</p>
              </div>
              <button onClick={() => setDetail(null)} className="rounded p-1 hover:bg-slate-100 dark:hover:bg-slate-800">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="mt-4 flex flex-wrap items-center gap-3 text-xs">
              <CategoryBadge category={detail.predicted_category} />
              <span>WQI: <strong>{getWqiNumber(detail.wqi).toFixed(2)}</strong> ({detail.wqi_category})</span>
              <span>Model: {detail.model_name}</span>
            </div>
            <h4 className="mt-4 text-xs font-semibold uppercase text-slate-500">Input Parameters</h4>
            <div className="mt-2 grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
              {Object.entries(detail.input_parameters).map(([k, v]) => (
                <div key={k} className="rounded-lg bg-slate-50 p-2 dark:bg-slate-800">
                  <div className="text-[11px] text-slate-500">{k}</div>
                  <div className="font-semibold tabular-nums">{v}</div>
                </div>
              ))}
            </div>
            <h4 className="mt-4 text-xs font-semibold uppercase text-slate-500">Recommended Treatment</h4>
            <p className="mt-1 text-xs font-medium text-brand-700 dark:text-brand-400">{detail.treatment?.sector_title}</p>
            <ol className="mt-2 space-y-1 text-xs list-decimal pl-5">
              {detail.treatment?.steps?.map((s) => (
                <li key={s.step_number}><strong>{s.name}:</strong> {s.purpose}</li>
              ))}
            </ol>
            <div className="mt-5 flex justify-end gap-2">
              <a href={api.reportPdfUrl(detail.id)} target="_blank" rel="noreferrer" className="btn-primary text-xs">
                <Download className="h-4 w-4" /> Download PDF
              </a>
              <button onClick={() => setDetail(null)} className="btn-secondary text-xs">Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
