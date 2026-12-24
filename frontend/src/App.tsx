import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { DashboardLayout } from './layouts/DashboardLayout';
import { LoadingSkeleton } from './components/LoadingSkeleton';

const OverviewPage = lazy(() =>
  import('./pages/OverviewPage').then((m) => ({ default: m.OverviewPage }))
);
const AnalyzePage = lazy(() =>
  import('./pages/AnalyzePage').then((m) => ({ default: m.AnalyzePage }))
);
const BatchPage = lazy(() =>
  import('./pages/BatchPage').then((m) => ({ default: m.BatchPage }))
);
const TreatmentPage = lazy(() =>
  import('./pages/TreatmentPage').then((m) => ({ default: m.TreatmentPage }))
);
const ModelPerformancePage = lazy(() =>
  import('./pages/ModelPerformancePage').then((m) => ({ default: m.ModelPerformancePage }))
);
const DatasetInsightsPage = lazy(() =>
  import('./pages/DatasetInsightsPage').then((m) => ({ default: m.DatasetInsightsPage }))
);
const HistoryPage = lazy(() =>
  import('./pages/HistoryPage').then((m) => ({ default: m.HistoryPage }))
);

export default function App() {
  return (
    <Routes>
      <Route element={<DashboardLayout />}>
        <Route
          path="/"
          element={
            <Suspense fallback={<LoadingSkeleton rows={2} />}>
              <OverviewPage />
            </Suspense>
          }
        />
        <Route
          path="/analyze"
          element={
            <Suspense fallback={<LoadingSkeleton rows={2} />}>
              <AnalyzePage />
            </Suspense>
          }
        />
        <Route
          path="/batch"
          element={
            <Suspense fallback={<LoadingSkeleton rows={2} />}>
              <BatchPage />
            </Suspense>
          }
        />
        <Route
          path="/treatment"
          element={
            <Suspense fallback={<LoadingSkeleton rows={2} />}>
              <TreatmentPage />
            </Suspense>
          }
        />
        <Route
          path="/model"
          element={
            <Suspense fallback={<LoadingSkeleton rows={2} />}>
              <ModelPerformancePage />
            </Suspense>
          }
        />
        <Route
          path="/dataset"
          element={
            <Suspense fallback={<LoadingSkeleton rows={2} />}>
              <DatasetInsightsPage />
            </Suspense>
          }
        />
        <Route
          path="/history"
          element={
            <Suspense fallback={<LoadingSkeleton rows={2} />}>
              <HistoryPage />
            </Suspense>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
