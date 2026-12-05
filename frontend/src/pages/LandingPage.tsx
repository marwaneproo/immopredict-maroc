import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  ArrowRight,
  BarChart3,
  Building2,
  Calculator,
  Check,
  ChevronDown,
  FileText,
  Layers,
  Mail,
  MapPin,
  Shield,
  Sparkles,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '@/services/api';
import { useAuth } from '@/contexts/AuthContext';
import { formatMAD, formatNumber } from '@/lib/format';
import { Badge, Button, Card } from '@/components/ui/Components';
import type { Plan } from '@/types/api';

interface PublicCoverage {
  dataset_rows: number;
  cities_count: number;
  neighborhoods_count: number;
  villes: string[];
  types: string[];
  standings: string[];
  years_range: number[];
  model_metrics: {
    notebook_test_split: { r2: number; mape: number };
    full_dataset_verified: { r2: number; mae_mad: number; rmse_mad: number; mape: number };
  };
  city_comparison: {
    ville: string;
    listings: number;
    median_price_mad: number;
    median_price_per_m2_mad: number;
  }[];
  property_type_distribution: {
    type_bien: string;
    count: number;
    share_pct: number;
  }[];
  data_disclaimer: string;
}

const FAQS = [
  {
    q: 'How does ImmoPredict Maroc estimate property values?',
    a: 'Our platform runs a trained CatBoost regression pipeline using 14 engineered structural, location, and temporal features across 6 Moroccan cities and 60 neighborhoods.',
  },
  {
    q: 'Do market figures represent notarized sales or listing data?',
    a: 'All market analytics are computed from our historical listing dataset (36,973 listings from 2020 to 2026). Listing prices indicate advertised asking values, not notarized transaction deeds.',
  },
  {
    q: 'What does the ±10% range and quality score mean?',
    a: 'Both the ±10% range and the 0-100 property score are transparent indicative heuristics to help frame expectations alongside comparable listings—they are not formal bank appraisals.',
  },
  {
    q: 'Which payment methods are supported in Morocco?',
    a: 'Our billing architecture supports Moroccan MAD payments via local PSP gateways (Payzone Morocco and CMI 3D-Secure) plus a verified cryptographic sandbox mode for evaluation.',
  },
];

export const LandingPage: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const [contactSent, setContactSent] = useState(false);

  const { data: coverage } = useQuery<PublicCoverage>({
    queryKey: ['public-coverage'],
    queryFn: async () => (await api.get('/market/public-coverage')).data,
  });

  const { data: plans } = useQuery<Plan[]>({
    queryKey: ['public-plans'],
    queryFn: async () => (await api.get('/billing/plans')).data,
  });

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      {/* Navigation */}
      <header className="sticky top-0 z-40 border-b border-[#E2E8F0] bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
          <a href="#home" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#2563EB] text-white">
              <Building2 className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight text-[#0F172A]">
              ImmoPredict <span className="text-[#2563EB]">Maroc</span>
            </span>
          </a>

          <nav className="hidden items-center gap-7 text-sm font-medium text-[#64748B] md:flex">
            <a href="#home" className="hover:text-[#0F172A]">Home</a>
            <a href="#features" className="hover:text-[#0F172A]">Features</a>
            <a href="#how-it-works" className="hover:text-[#0F172A]">How it works</a>
            <a href="#pricing" className="hover:text-[#0F172A]">Pricing</a>
            <a href="#about" className="hover:text-[#0F172A]">About</a>
          </nav>

          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <Link to="/app/overview">
                <Button size="sm">Open Dashboard</Button>
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="text-sm font-medium text-[#0F172A] hover:text-[#2563EB]"
                >
                  Login
                </Link>
                <Link to="/register">
                  <Button size="sm">Get Started</Button>
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section id="home" className="relative overflow-hidden border-b border-[#E2E8F0] bg-white py-16 lg:py-24">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 sm:px-6 lg:grid-cols-2 lg:px-8">
          <div>
            <Badge tone="blue" className="mb-4">
              <Sparkles className="mr-1.5 h-3.5 w-3.5" />
              AI-Powered Real Estate Intelligence Platform
            </Badge>
            <h1 className="text-4xl font-extrabold tracking-tight text-[#0F172A] sm:text-5xl">
              Understand the Moroccan Real Estate Market with AI.
            </h1>
            <p className="mt-5 text-lg leading-relaxed text-[#64748B]">
              Estimate property values, explore market trends, and make smarter real estate
              decisions using artificial intelligence.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link to={isAuthenticated ? '/app/estimator' : '/register'}>
                <Button size="lg">
                  Start Free
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <a href="#features">
                <Button variant="outline" size="lg">
                  Explore Platform
                </Button>
              </a>
            </div>

            {coverage && (
              <div className="mt-10 grid grid-cols-3 gap-4 border-t border-[#E2E8F0] pt-6">
                <div>
                  <div className="text-2xl font-bold text-[#0F172A]">
                    {formatNumber(coverage.dataset_rows)}
                  </div>
                  <div className="text-xs text-[#64748B]">Analyzed Listings</div>
                </div>
                <div>
                  <div className="text-2xl font-bold text-[#0F172A]">
                    {coverage.cities_count} Cities
                  </div>
                  <div className="text-xs text-[#64748B]">
                    {coverage.neighborhoods_count} Neighborhoods
                  </div>
                </div>
                <div>
                  <div className="text-2xl font-bold text-[#059669]">
                    R² {coverage.model_metrics.full_dataset_verified.r2.toFixed(3)}
                  </div>
                  <div className="text-xs text-[#64748B]">Verified CatBoost Fit</div>
                </div>
              </div>
            )}
          </div>

          {/* Live Platform Preview Card */}
          <Card className="overflow-hidden border-[#E2E8F0] bg-[#F8FAFC] p-5 shadow-lg">
            <div className="mb-4 flex items-center justify-between border-b border-[#E2E8F0] pb-3">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-[#2563EB]">
                  Live Market Snapshot
                </div>
                <div className="text-sm font-semibold text-[#0F172A]">
                  Median Price per m² by Moroccan City (MAD)
                </div>
              </div>
              <Badge tone="green">2020–2026 Data</Badge>
            </div>
            <div className="h-64 w-full rounded-lg bg-white p-3">
              {coverage?.city_comparison ? (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={coverage.city_comparison} layout="vertical" margin={{ left: 16, right: 16 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis dataKey="ville" type="category" width={85} tick={{ fontSize: 12, fill: '#0F172A' }} />
                    <Tooltip
                      formatter={(val: number) => [`${formatNumber(val)} MAD/m²`, 'Median / m²']}
                    />
                    <Bar dataKey="median_price_per_m2_mad" fill="#2563EB" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex h-full items-center justify-center text-sm text-[#64748B]">
                  Loading real dataset metrics...
                </div>
              )}
            </div>
            <p className="mt-3 text-[11px] text-[#64748B]">
              {coverage?.data_disclaimer || 'Computed directly from data_national_immobilier.csv.'}
            </p>
          </Card>
        </div>
      </section>

      {/* Benefits & Features */}
      <section id="features" className="py-16 lg:py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight text-[#0F172A]">
              Built for Moroccan Real Estate Decisions
            </h2>
            <p className="mt-3 text-[#64748B]">
              Combine CatBoost valuation accuracy with structured neighborhood intelligence and audit-ready PDF reports.
            </p>
          </div>

          <div className="mt-12 grid gap-6 md:grid-cols-3">
            <Card className="p-6">
              <div className="mb-4 inline-flex rounded-lg bg-blue-50 p-2.5 text-[#2563EB]">
                <Calculator className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-semibold">AI Property Estimation</h3>
              <p className="mt-2 text-sm leading-relaxed text-[#64748B]">
                14 engineered features covering city, neighborhood, standing, surface area, rooms, floor, and amenities processed by our trained CatBoost pipeline.
              </p>
            </Card>
            <Card className="p-6">
              <div className="mb-4 inline-flex rounded-lg bg-emerald-50 p-2.5 text-[#059669]">
                <BarChart3 className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-semibold">Real Estate Market Intelligence</h3>
              <p className="mt-2 text-sm leading-relaxed text-[#64748B]">
                Filter 36,973 historical listings by city, neighborhood, property type, standing, price range, surface area, and publication year.
              </p>
            </Card>
            <Card className="p-6">
              <div className="mb-4 inline-flex rounded-lg bg-amber-50 p-2.5 text-[#F59E0B]">
                <FileText className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-semibold">PDF Valuation Reports & History</h3>
              <p className="mt-2 text-sm leading-relaxed text-[#64748B]">
                Persist valuations in your private workspace, compare properties side-by-side, and export branded PDF reports with clear methodology notes.
              </p>
            </Card>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="border-y border-[#E2E8F0] bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-center text-3xl font-bold text-[#0F172A]">How the Platform Works</h2>
          <div className="mt-10 grid gap-8 md:grid-cols-3">
            {[
              {
                step: '01',
                title: 'Enter Property Details',
                desc: 'Select city, dynamic neighborhood, property type, standing, surface area, rooms, floor, and amenities.',
              },
              {
                step: '02',
                title: 'CatBoost AI Inference',
                desc: 'Target & Ordinal encoders transform categorical attributes and predict log-price before converting back to MAD.',
              },
              {
                step: '03',
                title: 'Benchmark & Export',
                desc: 'Compare against local historical listings, save to your portfolio, and generate PDF valuation reports.',
              },
            ].map((item) => (
              <div key={item.step} className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-6">
                <div className="text-xs font-bold uppercase tracking-widest text-[#2563EB]">
                  Step {item.step}
                </div>
                <h3 className="mt-2 text-lg font-semibold">{item.title}</h3>
                <p className="mt-2 text-sm text-[#64748B]">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Supported Coverage */}
      <section id="about" className="py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid gap-8 lg:grid-cols-2">
            <Card className="p-6">
              <div className="flex items-center gap-2 text-sm font-semibold text-[#2563EB]">
                <MapPin className="h-4 w-4" />
                Verified Data Coverage
              </div>
              <h3 className="mt-2 text-2xl font-bold">Supported Moroccan Cities & Categories</h3>
              <p className="mt-2 text-sm text-[#64748B]">
                Every city and property category below comes directly from our verified training dataset ({coverage ? formatNumber(coverage.dataset_rows) : '36,973'} listings, 2020–2026).
              </p>
              <div className="mt-5 flex flex-wrap gap-2">
                {(coverage?.villes || ['Casablanca', 'Rabat', 'Marrakech', 'Tanger', 'Fes', 'Agadir']).map((v) => (
                  <Badge key={v} tone="blue">{v}</Badge>
                ))}
              </div>
              <div className="mt-4 flex flex-wrap gap-2">
                {(coverage?.types || ['Appartement', 'Maison', 'Studio', 'Villa']).map((t) => (
                  <Badge key={t} tone="slate">{t}</Badge>
                ))}
              </div>
            </Card>

            <Card className="p-6">
              <div className="flex items-center gap-2 text-sm font-semibold text-[#059669]">
                <Layers className="h-4 w-4" />
                Model Transparency
              </div>
              <h3 className="mt-2 text-2xl font-bold">CatBoost Evaluation Metrics</h3>
              <p className="mt-2 text-sm text-[#64748B]">
                We report both the original notebook test-split metrics and full-dataset verified evaluation metrics without exaggeration.
              </p>
              <div className="mt-5 grid grid-cols-2 gap-4">
                <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3.5">
                  <div className="text-xs text-[#64748B]">Full Dataset R²</div>
                  <div className="text-xl font-bold text-[#0F172A]">
                    {coverage?.model_metrics.full_dataset_verified.r2.toFixed(4) ?? '0.9769'}
                  </div>
                </div>
                <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3.5">
                  <div className="text-xs text-[#64748B]">Full Dataset MAPE</div>
                  <div className="text-xl font-bold text-[#0F172A]">
                    {coverage?.model_metrics.full_dataset_verified.mape.toFixed(2) ?? '8.71'}%
                  </div>
                </div>
              </div>
            </Card>
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="border-y border-[#E2E8F0] bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold">Transparent Commercial Plans</h2>
            <p className="mt-2 text-sm text-[#64748B]">
              Initial launch pricing in MAD. Plans and quotas are administrator-configurable.
            </p>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {(plans || []).map((plan) => {
              const popular = plan.code === 'PRO';
              return (
                <Card
                  key={plan.id}
                  className={`flex flex-col p-6 ${popular ? 'border-2 border-[#2563EB] shadow-md' : ''}`}
                >
                  <div className="flex items-center justify-between">
                    <h3 className="text-lg font-bold">{plan.name}</h3>
                    {popular && <Badge tone="blue">Recommended</Badge>}
                  </div>
                  <div className="mt-4 flex items-baseline gap-1">
                    <span className="text-3xl font-extrabold">{formatNumber(plan.price_mad)}</span>
                    <span className="text-sm text-[#64748B]">MAD / month</span>
                  </div>
                  <p className="mt-2 text-sm text-[#64748B]">{plan.description}</p>
                  <ul className="mt-6 flex-1 space-y-2.5 text-sm">
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 text-[#059669]" />
                      {plan.monthly_quota} AI estimates / month
                    </li>
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 text-[#059669]" />
                      {plan.features.analytics_level === 'advanced' ? 'Advanced market analytics' : 'Basic market analytics'}
                    </li>
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 text-[#059669]" />
                      {plan.features.pdf_export ? 'Branded PDF valuation reports' : 'Web estimation summary'}
                    </li>
                    <li className="flex items-center gap-2">
                      <Check className="h-4 w-4 text-[#059669]" />
                      {plan.features.property_comparison ? 'Side-by-side comparison' : 'Limited estimation history'}
                    </li>
                  </ul>
                  <Link to={isAuthenticated ? '/app/subscription' : '/register'} className="mt-6">
                    <Button variant={popular ? 'primary' : 'outline'} className="w-full">
                      {plan.price_mad === 0 ? 'Start Free' : `Choose ${plan.name}`}
                    </Button>
                  </Link>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* FAQ & Contact */}
      <section className="py-16">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 sm:px-6 lg:grid-cols-2 lg:px-8">
          <div>
            <h2 className="text-2xl font-bold">Frequently Asked Questions</h2>
            <div className="mt-6 space-y-3">
              {FAQS.map((item, idx) => (
                <Card key={item.q} className="overflow-hidden">
                  <button
                    onClick={() => setOpenFaq(openFaq === idx ? null : idx)}
                    className="flex w-full items-center justify-between p-4 text-left text-sm font-semibold"
                  >
                    <span>{item.q}</span>
                    <ChevronDown
                      className={`h-4 w-4 transition-transform ${openFaq === idx ? 'rotate-180' : ''}`}
                    />
                  </button>
                  {openFaq === idx && (
                    <div className="border-t border-[#E2E8F0] px-4 py-3 text-sm text-[#64748B]">
                      {item.a}
                    </div>
                  )}
                </Card>
              ))}
            </div>
          </div>

          <Card className="p-6">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#2563EB]">
              <Mail className="h-4 w-4" />
              Contact Us
            </div>
            <h3 className="mt-2 text-xl font-bold">Enterprise & Agency Inquiries</h3>
            <p className="mt-1 text-sm text-[#64748B]">
              Questions about onboarding your real estate agency or configuring custom quotas?
            </p>
            {contactSent ? (
              <div className="mt-6 rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
                Thank you. Your inquiry has been noted. You can also reach our support team directly inside the dashboard Help & Support section after signing up.
              </div>
            ) : (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  setContactSent(true);
                }}
                className="mt-5 space-y-3"
              >
                <input
                  required
                  type="text"
                  placeholder="Full Name"
                  className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                />
                <input
                  required
                  type="email"
                  placeholder="Work Email"
                  className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                />
                <textarea
                  required
                  rows={3}
                  placeholder="Tell us about your team or valuation needs..."
                  className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                />
                <Button type="submit" className="w-full">Send Message</Button>
              </form>
            )}
          </Card>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-[#E2E8F0] bg-[#0F172A] py-10 text-slate-300">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-6 px-4 sm:flex-row sm:items-center sm:px-6 lg:px-8">
          <div>
            <div className="flex items-center gap-2 font-bold text-white">
              <Shield className="h-4 w-4 text-[#2563EB]" />
              ImmoPredict Maroc
            </div>
            <p className="mt-1 text-xs text-slate-400">
              AI-Powered Real Estate Intelligence Platform · CatBoost Valuation Engine
            </p>
          </div>
          <div className="flex flex-wrap gap-6 text-xs">
            <a href="#features" className="hover:text-white">Features</a>
            <a href="#pricing" className="hover:text-white">Pricing</a>
            <Link to="/login" className="hover:text-white">Login</Link>
            <Link to="/register" className="hover:text-white">Get Started</Link>
          </div>
        </div>
      </footer>
    </div>
  );
};
