export interface Indicator {
  word: string;
  inclination: 'spam' | 'ham';
  score: number;
  tfidf_weight: number;
}

export interface PredictResponse {
  label: 'spam' | 'ham';
  confidence: number;
  probabilities: {
    spam: number;
    ham: number;
  };
  top_indicators: Indicator[];
  is_empty: boolean;
}

export interface ConfusionMatrixBreakdown {
  true_negative: number;
  false_positive: number;
  false_negative: number;
  true_positive: number;
}

export interface ClassMetric {
  precision: number;
  recall: number;
  f1: number;
  support: number;
}

export interface EvaluateResponse {
  total_samples: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  breakdown: ConfusionMatrixBreakdown;
  confusion_matrix: number[][];
  per_class: {
    spam: ClassMetric;
    ham: ClassMetric;
  };
  classification_report: Record<string, any>;
}

export interface DatasetSummary {
  source: string;
  total: number;
  spam_count: number;
  ham_count: number;
  spam_ratio: number;
  ham_ratio: number;
  avg_words_spam: number;
  avg_words_ham: number;
}

export interface EmailRecord {
  id: number;
  label: string;
  text: string;
}

export interface RecordsResponse {
  total: number;
  page: number;
  page_size: number;
  records: EmailRecord[];
}

export interface ModelStatus {
  status: string;
  engine: string;
  model_fitted: boolean;
  corpus_source: string;
  total_records: number;
  test_split_ratio: number;
  alpha: number;
  ngram_range: number[];
}

export interface RetrainConfig {
  test_size: number;
  alpha: number;
  ngram_max: number;
  max_features: number;
}
