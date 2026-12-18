export interface DashboardKPIs {
  store_status: string;
  current_occupancy: number;
  max_capacity: number;
  today_sales: number;
  sales_growth_pct: number;
  today_visitors: number;
  visitor_growth_pct: number;
  today_transactions: number;
  avg_bill_value: number;
  conversion_rate_pct: number;
  active_queues_count: number;
  avg_wait_time_sec: number;
  active_alerts_count: number;
  critical_alerts_count: number;
  edge_device_health: string;
  camera_health_pct: number;
  pos_sync_status: string;
  estimated_roi_gain: number;
}

export interface HourlyTrafficPoint {
  hour: string;
  today: number;
  yesterday: number;
  last_week: number;
  predicted: number;
}

export interface AIInsight {
  id: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  category: string;
  title: string;
  explanation: string;
  recommendation: string;
  expected_impact: string;
  action_id?: string;
}

export interface ActionItem {
  id: string;
  store_id: string;
  title: string;
  description: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  status: 'open' | 'in_progress' | 'completed' | 'dismissed';
  assigned_to: string;
  deadline: string;
  completed_at?: string;
  resolved_by?: string;
  evidence: string;
  predicted_impact: string;
  recommended_action: string;
  outcome?: {
    did_solve_problem: boolean;
    user_rating: number;
    baseline_metric: string;
    baseline_value: number;
    post_action_value: number;
    estimated_roi_impact: string;
    feedback_notes: string;
  };
}

export interface QueueStatus {
  counter_number: number;
  cashier_name: string;
  status: 'active' | 'closed' | 'congested';
  current_queue_len: number;
  avg_wait_time_sec: number;
  predicted_surge_in_mins?: number;
  recommendation?: string;
}

export interface InventoryItem {
  product_id: string;
  name: string;
  sku: string;
  category: string;
  cost_price: number;
  selling_price: number;
  current_stock: number;
  min_stock_threshold: number;
  max_stock_level: number;
  predicted_stockout_hours: number;
  stockout_risk: 'critical' | 'high' | 'optimal';
  recommended_reorder_qty: number;
  lead_time_days: number;
  batch_number: string;
  expiry_date: string;
  location_zone: string;
  reasoning: string;
}

export interface ProductMargin {
  product_name: string;
  category: string;
  units_sold: number;
  revenue: number;
  gross_margin_pct: number;
  quadrant: string;
  recommendation: string;
}

export interface StoreZone {
  id: string;
  name: string;
  zone_type: string;
  x: number;
  y: number;
  width: number;
  height: number;
  color: string;
  occupancy: number;
}

export interface SensorReading {
  id: string;
  name: string;
  sensor_type: string;
  location: string;
  current_value: number;
  unit: string;
  min_threshold: number;
  max_threshold: number;
  status: 'normal' | 'warning' | 'critical';
  trend: string;
}

export interface FinancialAssumption {
  parameter: string;
  value: string;
  rationale: string;
}

export interface FinancialImpact {
  amount: number;
  metric_label: string;
  currency: string;
  data_sources: string[];
  assumptions: FinancialAssumption[];
  formula: string;
  confidence: number;
  disclaimer: string;
}

export interface Opportunity {
  id: string;
  store_id: string;
  product_id?: string;
  type: string;
  title: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  detected_at: string;
  evidence: string;
  why_it_matters: string;
  confidence: number;
  predicted_impact: string;
  recommended_action: string;
  expected_outcome: string;
  status: 'open' | 'in_progress' | 'completed' | 'dismissed';
  financial_impact: FinancialImpact;
}

export interface RevenueIntelligenceSummary {
  store_id: string;
  total_opportunities: number;
  critical_count: number;
  high_count: number;
  medium_count: number;
  estimated_total_revenue_at_risk: number;
  measured_value_protected: number;
  total_actions_completed: number;
  currency: string;
  top_opportunity?: Opportunity;
}

export interface ValueProtectedRecord {
  outcome_id?: string;
  action_id: string;
  title: string;
  metric: string;
  baseline: number;
  post_action: number;
  roi_summary: string;
  value_protected: number;
  did_solve_problem: boolean;
  recorded_at: string;
}

export interface StoreRankingItem {
  store_id: string;
  store_name: string;
  city: string;
  active_opportunities: number;
  critical_opportunities: number;
  estimated_revenue_at_risk: number;
  measured_value_protected: number;
  actions_completed: number;
  currency: string;
}

export interface POSConnectionInfo {
  id?: string;
  connection_name: string;
  provider_type: string;
  status: string;
  base_url?: string;
  last_sync_at?: string;
  last_error?: string;
  is_active?: boolean;
}

export interface POSStatusResponse {
  status: string;
  data_mode: 'DEMO POS DATA' | 'REAL POS DATA' | string;
  is_demo: boolean;
  connection: POSConnectionInfo;
  metrics: {
    transactions_imported: number;
    sales_imported: number;
    unknown_skus: number;
    rejected_rows: number;
    duplicate_count: number;
    data_freshness: string;
    date_range: {
      start: string | null;
      end: string | null;
    };
  };
}

export interface POSImportItem {
  id: string;
  filename: string;
  import_type: string;
  status: string;
  dry_run: boolean;
  records_received: number;
  records_valid: number;
  records_rejected: number;
  duplicates_count: number;
  unknown_products_count: number;
  total_sales_amount: number;
  total_units_count: number;
  date_range_start: string | null;
  date_range_end: string | null;
  is_demo: boolean;
  created_at: string;
}

export interface POSQualityIssue {
  id: string;
  import_id?: string;
  row_number?: number;
  transaction_id: string;
  sku: string;
  issue_type: string;
  severity: 'critical' | 'warning' | 'info';
  description: string;
  created_at?: string;
}

export interface POSCorrelationTimelinePoint {
  time_window_start: string;
  time_window_end: string;
  label: string;
  avg_queue_wait_sec: number;
  avg_queue_wait_min: number;
  avg_queue_length: number;
  transaction_count: number;
  total_sales: number;
  average_basket_value: number;
}

export interface POSCorrelationResponse {
  analysis_type: string;
  evidence_classification: string;
  correlation_disclaimer: string;
  correlation_coefficient: number;
  correlation_rating: string;
  sample_windows_evaluated: number;
  total_windows: number;
  summary_insight: string;
  timeline_data: POSCorrelationTimelinePoint[];
}

export interface POSImportSummaryResponse {
  import_id: string;
  status: string;
  dry_run: boolean;
  records_received: number;
  records_valid: number;
  records_rejected: number;
  duplicates: number;
  unknown_products: number;
  total_sales: number;
  total_units: number;
  date_range: {
    start: string | null;
    end: string | null;
  };
  warnings: string[];
  issues: POSQualityIssue[];
}

export interface ClassifiedMetric<T = number | string> {
  value: T;
  classification: 'OBSERVED FACT' | 'CALCULATED ESTIMATE' | 'FORECAST' | 'OBSERVED CORRELATION' | 'DEMO DATA' | string;
  unit?: string;
  description?: string;
}

export interface PilotValidationResponse {
  pilot_id: string;
  store_id: string;
  is_demo: boolean;
  status: string;
  periods: {
    baseline_period: {
      start: string;
      end: string;
      duration_hours: ClassifiedMetric<number>;
    };
    intervention_period: {
      start: string;
      end: string;
      duration_hours: ClassifiedMetric<number>;
    };
    action_timestamp: string;
  };
  queue_metrics: {
    baseline_avg_wait_time_min: ClassifiedMetric<number>;
    baseline_avg_wait_time_sec: ClassifiedMetric<number>;
    baseline_avg_queue_len: ClassifiedMetric<number>;
    baseline_samples_count: ClassifiedMetric<number>;
    intervention_avg_wait_time_min: ClassifiedMetric<number>;
    intervention_avg_wait_time_sec: ClassifiedMetric<number>;
    intervention_avg_queue_len: ClassifiedMetric<number>;
    intervention_samples_count: ClassifiedMetric<number>;
    wait_time_reduction_pct: ClassifiedMetric<number>;
    wait_time_change_sec: ClassifiedMetric<number>;
  };
  transaction_metrics: {
    baseline_transactions_count: ClassifiedMetric<number>;
    baseline_sales_volume: ClassifiedMetric<number>;
    baseline_average_basket: ClassifiedMetric<number>;
    baseline_velocity_per_hr: ClassifiedMetric<number>;
    intervention_transactions_count: ClassifiedMetric<number>;
    intervention_sales_volume: ClassifiedMetric<number>;
    intervention_average_basket: ClassifiedMetric<number>;
    intervention_velocity_per_hr: ClassifiedMetric<number>;
    velocity_change_pct: ClassifiedMetric<number>;
  };
  financial_metrics: {
    estimated_revenue_at_risk: ClassifiedMetric<number>;
    estimated_value_protected: ClassifiedMetric<number>;
    operational_cost_estimate: ClassifiedMetric<number>;
    realized_roi_multiple: ClassifiedMetric<number>;
    annualized_run_rate_forecast: ClassifiedMetric<number>;
  };
  data_quality: {
    quality_score: number;
    quality_tier: string;
    min_queue_samples_threshold: number;
    min_tx_samples_threshold: number;
    baseline_queue_samples: number;
    intervention_queue_samples: number;
    baseline_tx_samples: number;
    intervention_tx_samples: number;
    warnings: string[];
  };
  attribution: {
    confidence_level: 'high' | 'moderate' | 'low' | 'uncertain' | string;
    confidence_label: string;
    causality_disclaimer: string;
    manager_actions_in_window: Array<{
      action_id: string;
      title: string;
      severity: string;
      status: string;
      assigned_to: string;
    }>;
  };
}


