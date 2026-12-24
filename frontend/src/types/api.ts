export type QualityCategory = 'Good' | 'Moderate' | 'Poor';

export interface FeatureSpec {
  name: string;
  label: string;
  description: string;
  dtype: string;
  unit: string;
  source_column: string;
  is_derived: boolean;
  required?: boolean;
  formula: string | null;
  reason_for_inclusion: string;
  min_value?: number;
  max_value?: number;
  default_value?: number;
  missing_value_strategy?: string;
  reference_note?: string;
}

export interface FeatureSchemaResponse {
  input_features: FeatureSpec[];
  derived_features: FeatureSpec[];
  required_csv_columns: string[];
  class_labels: QualityCategory[];
}

export interface WqiContribution {
  parameter: string;
  label: string;
  value: number;
  unit: string;
  sub_score: number;
  weight: number;
  weighted_contribution: number;
  reference_note: string;
}

export interface WqiResult {
  wqi: number;
  category: QualityCategory;
  color: string;
  scale_boundaries: Array<{ category: string; min: number; max: number; color: string }>;
  contributions: WqiContribution[];
  methodology_note: string;
}

export interface LocalContribution {
  feature: string;
  value: number;
  baseline_median: number;
  probability_impact: number;
  direction: 'increases_likelihood' | 'decreases_likelihood' | 'neutral';
}

export interface TreatmentStep {
  step_number: number;
  name: string;
  purpose: string;
  trigger_condition: string;
  stage_type: string;
  is_elevated_risk: boolean;
  reference: string;
  limitations: string;
}

export interface ReuseOption {
  application: string;
  suitability: string;
  note: string;
}

export interface TreatmentRecommendation {
  quality_category: QualityCategory;
  sector_title: string;
  sector_summary: string;
  steps: TreatmentStep[];
  reuse_options: ReuseOption[];
  limitations: string[];
  disclaimer: string;
}

export interface AnalysisRecord {
  id: string;
  created_at: string;
  analysis_type: string;
  batch_id: string | null;
  sample_label: string | null;
  input_parameters: Record<string, number>;
  engineered_features: Record<string, number>;
  model_version: string;
  model_name: string;
  wqi: number | WqiResult;
  wqi_category?: QualityCategory;
  wqi_details?: WqiResult;
  predicted_category: QualityCategory;
  class_probabilities: Record<QualityCategory, number>;
  disagreement: boolean;
  disagreement_note: string | null;
  influential_features: LocalContribution[];
  treatment: TreatmentRecommendation;
  validation_warnings: string[];
  probability_disclaimer?: string;
}

export interface BatchResultRow {
  row_number: number;
  id: string;
  sample_label: string;
  input_parameters: Record<string, number>;
  wqi: number;
  wqi_category: QualityCategory;
  predicted_category: QualityCategory;
  class_probabilities: Record<QualityCategory, number>;
  disagreement: boolean;
  validation_warnings: string[];
  sector_title: string;
}

export interface BatchInvalidRow {
  row_number: number;
  sample_label: string;
  error: string;
  raw_data: Record<string, string | null | undefined>;
}

export interface BatchResponse {
  batch_id: string;
  filename: string;
  total_submitted: number;
  successful_count: number;
  invalid_count: number;
  average_wqi: number | null;
  min_wqi: number | null;
  max_wqi: number | null;
  category_distribution: Array<{ category: QualityCategory; count: number }>;
  results: BatchResultRow[];
  invalid_rows: BatchInvalidRow[];
}

export interface DashboardData {
  total_analyses: number;
  average_wqi: number | null;
  latest_analysis: AnalysisRecord | null;
  category_distribution: Array<{ category: QualityCategory; count: number }>;
  recent_analyses: AnalysisRecord[];
  wqi_trend: Array<{ id: string; date: string; wqi: number; category: QualityCategory }>;
  dataset_summary: {
    name: string;
    rows: number;
    raw_columns: number;
    model_features: number;
    date_range: { start: string; end: string };
    class_distribution: Array<{ category: QualityCategory; count: number; percentage: number }>;
  };
  model_summary: {
    model_name: string;
    model_version: string;
    trained_at: string;
    accuracy: number;
    balanced_accuracy: number;
    f1_macro: number;
    f1_weighted: number;
    cv_f1_macro_mean: number;
    cv_f1_macro_std: number;
  };
}

export interface ModelMetrics {
  accuracy: number;
  balanced_accuracy: number;
  precision_macro: number;
  recall_macro: number;
  f1_macro: number;
  precision_weighted: number;
  recall_weighted: number;
  f1_weighted: number;
  train_accuracy: number;
  overfitting_gap: number;
  cv_accuracy_mean: number;
  cv_accuracy_std: number;
  cv_f1_macro_mean: number;
  cv_f1_macro_std: number;
  confusion_matrix: number[][];
  class_labels: QualityCategory[];
  per_class: Array<{
    category: QualityCategory;
    precision: number;
    recall: number;
    f1_score: number;
    support: number;
  }>;
  roc_auc_macro?: number;
  roc_auc_weighted?: number;
  log_loss?: number;
  brier_score?: number;
  roc_curves?: Record<string, { auc: number; points: Array<{ x: number; y: number }> }>;
  pr_curves?: Record<string, { ap: number; points: Array<{ x: number; y: number }> }>;
  misclassified_count: number;
  total_samples: number;
  chronological_validation: {
    train_size: number;
    test_size: number;
    accuracy: number;
    balanced_accuracy: number;
    f1_macro: number;
    note: string;
  };
  misclassified_examples: Array<Record<string, string | number>>;
}

export interface ModelComparisonRow {
  model: string;
  cv_accuracy_mean: number;
  cv_accuracy_std: number;
  cv_f1_macro_mean: number;
  cv_f1_macro_std: number;
  test_accuracy: number;
  test_balanced_accuracy: number;
  test_f1_macro: number;
  test_f1_weighted: number;
  is_primary: boolean;
}

export interface FeatureImportanceResponse {
  features: Array<{
    rank: number;
    feature: string;
    gini_importance: number;
    permutation_importance_mean: number;
    permutation_importance_std: number;
  }>;
  scoring_metric: string;
  interpretation_note: string;
}

export interface ModelInfo {
  model_name: string;
  model_version: string;
  algorithm: string;
  selected_params: Record<string, string | number>;
  train_size: number;
  test_size: number;
  cv_folds: number;
  random_seed: number;
  dataset_file: string;
  dataset_sha256: string;
  trained_at: string;
  feature_ablation: {
    base_feature_count: number;
    base_cv_f1_macro_mean: number;
    base_cv_f1_macro_std: number;
    engineered_feature_count: number;
    engineered_cv_f1_macro_mean: number;
    engineered_cv_f1_macro_std: number;
    decision: string;
  };
  limitations: string[];
}

export interface DatasetInsights {
  dataset_name: string;
  sha256: string;
  dimensions: { rows: number; raw_columns: number; model_features: number };
  date_range: { start: string; end: string };
  missing_values_total: number;
  missing_by_column: Record<string, number>;
  zero_values_in_inputs: Record<string, number>;
  duplicate_rows: number;
  invalid_observations: { cod_lower_than_bod: number };
  raw_columns: Array<{ name: string; dtype: string; missing: number; zero_count: number; used_in_model: boolean }>;
  numeric_stats: Record<string, { count: number; mean: number; median: number; std: number; min: number; max: number; q25: number; q75: number }>;
  outliers: Record<string, { q1: number; median: number; q3: number; iqr: number; lower_fence: number; upper_fence: number; min: number; max: number; outlier_count: number; outlier_pct: number }>;
  histograms: Record<string, Array<{ range: string; low: number; high: number; count: number }>>;
  correlation: { columns: string[]; matrix: number[][] };
  class_distribution: Array<{ category: QualityCategory; count: number; percentage: number }>;
  class_imbalance_ratio: number;
  grouped_means: Record<QualityCategory, Record<string, number>>;
  reference_limits: Record<string, number>;
  scatter_sample: Array<Record<string, number | string>>;
  generated_charts: string[];
}

export interface HistoryResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  items: AnalysisRecord[];
}
