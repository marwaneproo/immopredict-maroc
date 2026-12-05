export interface User {
  id: string;
  email: string;
  full_name: string;
  phone?: string | null;
  company?: string | null;
  role: 'USER' | 'ADMIN' | string;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  last_login_at?: string | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
  csrf_token: string;
  dev_verification_token?: string | null;
}

export interface Plan {
  id: string;
  code: 'FREE' | 'PRO' | 'BUSINESS' | string;
  name: string;
  description: string;
  price_mad_centimes: number;
  price_mad: number;
  monthly_quota: number;
  features: {
    analytics_level?: string;
    history_limit?: number | null;
    pdf_export?: boolean;
    property_comparison?: boolean;
    priority_support?: boolean;
    team_enabled?: boolean;
  };
  is_active: boolean;
  sort_order: number;
}

export interface Subscription {
  id: string;
  plan: Plan;
  status: 'active' | 'pending_payment' | 'past_due' | 'cancelled' | 'expired' | string;
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
  cancelled_at?: string | null;
  renewal_mode: string;
  estimates_used: number;
  monthly_quota: number;
  remaining_quota: number;
  period_year_month: string;
}

export interface ComparableStats {
  scope: string;
  comparable_count: number;
  sufficient_data: boolean;
  median_price_mad?: number;
  mean_price_mad?: number;
  median_price_per_m2_mad?: number;
  mean_price_per_m2_mad?: number;
  price_per_m2_percentile?: number;
  data_nature?: string;
  note?: string;
}

export interface Prediction {
  id: string;
  reference_code: string;
  ville: string;
  quartier: string;
  type_bien: string;
  standing: string;
  superficie: number;
  nb_chambres: number;
  nb_salles_bain: number;
  etage: number;
  parking: boolean;
  ascenseur: boolean;
  terrasse: boolean;
  annee: number;
  mois: number;
  estimated_price_mad: number;
  price_per_m2_mad: number;
  indicative_range_low_mad: number;
  indicative_range_high_mad: number;
  indicative_range_label: string;
  indicative_score: number;
  indicative_score_label: string;
  model_version: string;
  comparables: ComparableStats;
  notes?: string | null;
  is_saved: boolean;
  created_at: string;
}

export interface SavedProperty {
  id: string;
  prediction_id: string;
  label: string;
  notes?: string | null;
  created_at: string;
  prediction: Prediction;
}

export interface ReportItem {
  id: string;
  prediction_id: string;
  report_number: string;
  title: string;
  file_size_bytes: number;
  created_at: string;
}

export interface DashboardData {
  kpis: {
    total_estimates: number;
    remaining_monthly_estimates: number;
    estimates_used_this_month: number;
    monthly_quota: number;
    avg_estimated_price_mad: number;
    saved_properties_count: number;
  };
  subscription: Subscription;
  recent_estimates: Prediction[];
  estimation_activity: { month: string; count: number }[];
}

export interface MarketOverview {
  data_disclaimer: string;
  total_listings: number;
  filtered_listings: number;
  avg_price_mad: number;
  median_price_mad: number;
  avg_price_per_m2_mad: number;
  median_price_per_m2_mad: number;
  avg_surface_m2: number;
  median_surface_m2: number;
  cities_count: number;
  neighborhoods_count: number;
  city_comparison: {
    ville: string;
    listings: number;
    median_price_mad: number;
    avg_price_mad: number;
    median_price_per_m2_mad: number;
    avg_price_per_m2_mad: number;
    lat?: number;
    lon?: number;
  }[];
  neighborhood_comparison: {
    ville: string;
    quartier: string;
    listings: number;
    median_price_mad: number;
    median_price_per_m2_mad: number;
  }[];
  property_type_distribution: {
    type_bien: string;
    count: number;
    share_pct: number;
    median_price_mad: number;
    median_price_per_m2_mad: number;
  }[];
  standing_segmentation: {
    standing: string;
    count: number;
    median_price_mad: number;
    median_price_per_m2_mad: number;
  }[];
  price_distribution: { bucket: string; count: number }[];
  yearly_trends: {
    annee: number;
    listings: number;
    median_price_mad: number;
    median_price_per_m2_mad: number;
  }[];
  amenities_impact: {
    amenity: string;
    median_ppm2_with: number;
    median_ppm2_without: number;
    premium_pct: number;
  }[];
  comparable_listings: {
    ville: string;
    quartier: string;
    type_bien: string;
    standing: string;
    superficie: number;
    nb_chambres: number;
    prix_mad: number;
    prix_par_m2_mad: number;
    annee: number;
    parking: boolean;
    ascenseur: boolean;
    terrasse: boolean;
  }[];
}

export interface MLMetadata {
  model_name: string;
  model_version: string;
  artifact_sha256: string;
  features: string[];
  villes: string[];
  types: string[];
  standings: string[];
  quartiers_par_ville: Record<string, string[]>;
  dataset_rows: number;
}

export interface CheckoutResponse {
  payment_id: string;
  merchant_reference: string;
  provider: string;
  amount_centimes: number;
  amount_mad: number;
  currency: string;
  status: string;
  checkout_url?: string | null;
  gateway_form_fields?: Record<string, string> | null;
  sandbox_mode: boolean;
  message: string;
}

export interface PaymentRecord {
  id: string;
  merchant_reference: string;
  provider: string;
  provider_payment_id?: string | null;
  plan_code: string;
  plan_name: string;
  amount_centimes: number;
  amount_mad: number;
  currency: string;
  status: string;
  failure_reason?: string | null;
  refunded_amount_centimes: number;
  paid_at?: string | null;
  created_at: string;
}

export interface InvoiceRecord {
  id: string;
  invoice_number: string;
  amount_centimes: number;
  amount_mad: number;
  currency: string;
  status: string;
  billing_name: string;
  billing_email: string;
  line_items: { description: string; plan_code: string; quantity: number; total_centimes: number }[];
  issued_at: string;
}
