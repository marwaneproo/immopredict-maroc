import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  ArrowUpRight,
  Bookmark,
  Calculator,
  CreditCard,
  TrendingUp,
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
import { api } from '@/services/api';
import { formatDate, formatMAD, formatNumber } from '@/lib/format';
import { Badge, Button, Card, LoadingScreen, PageHeader } from '@/components/ui/Components';
import type { DashboardData, MarketOverview } from '@/types/api';

const PIE_COLORS = ['#2563EB', '#059669', '#0F172A', '#F59E0B'];

export const OverviewPage: React.FC = () => {
  const { data: dash, isLoading } = useQuery<DashboardData>({
    queryKey: ['dashboard'],
    queryFn: async () => (await api.get('/predictions/dashboard')).data,
  });

  const { data: market } = useQuery<MarketOverview>({
    queryKey: ['market-overview-default'],
    queryFn: async () => (await api.get('/market/analytics')).data,
  });

  if (isLoading || !dash) return <LoadingScreen label="Loading dashboard..." />;

  const { kpis, subscription, recent_estimates, estimation_activity } = dash;
  const usagePct = Math.min(100, Math.round((kpis.estimates_used_this_month / Math.max(1, kpis.monthly_quota)) * 100));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard Overview"
        subtitle="Your valuation activity, monthly quota, and Moroccan market trends."
        actions={
          <Link to="/app/estimator">
            <Button>
              <Calculator className="h-4 w-4" />
              New AI Estimate
            </Button>
          </Link>
        }
      />

      {/* KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-5">
          <div className="flex items-center justify-between text-xs font-medium text-[#64748B]">
            <span>TOTAL ESTIMATES</span>
            <Calculator className="h-4 w-4 text-[#2563EB]" />
          </div>
          <div className="mt-2 text-2xl font-bold text-[#0F172A]">{kpis.total_estimates}</div>
          <div className="mt-1 text-xs text-[#64748B]">Saved to your workspace</div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between text-xs font-medium text-[#64748B]">
            <span>REMAINING QUOTA</span>
            <Activity className="h-4 w-4 text-[#059669]" />
          </div>
          <div className="mt-2 text-2xl font-bold text-[#0F172A]">
            {kpis.remaining_monthly_estimates}{' '}
            <span className="text-sm font-normal text-[#64748B]">/ {kpis.monthly_quota}</span>
          </div>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className={`h-full ${usagePct >= 90 ? 'bg-amber-500' : 'bg-[#2563EB]'}`}
              style={{ width: `${usagePct}%` }}
            />
          </div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between text-xs font-medium text-[#64748B]">
            <span>AVG ESTIMATED VALUE</span>
            <TrendingUp className="h-4 w-4 text-[#2563EB]" />
          </div>
          <div className="mt-2 text-2xl font-bold text-[#0F172A]">
            {kpis.avg_estimated_price_mad > 0 ? formatMAD(kpis.avg_estimated_price_mad) : '—'}
          </div>
          <div className="mt-1 text-xs text-[#64748B]">Across your estimates</div>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between text-xs font-medium text-[#64748B]">
            <span>SAVED PROPERTIES</span>
            <Bookmark className="h-4 w-4 text-[#F59E0B]" />
          </div>
          <div className="mt-2 text-2xl font-bold text-[#0F172A]">{kpis.saved_properties_count}</div>
          <div className="mt-1 text-xs text-[#64748B]">Bookmarked valuations</div>
        </Card>
      </div>

      {/* Subscription Status Banner */}
      <Card className="flex flex-col justify-between gap-4 border-l-4 border-l-[#2563EB] p-5 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <CreditCard className="h-4 w-4 text-[#2563EB]" />
            <span className="text-sm font-semibold">Current Plan: {subscription.plan.name}</span>
            <Badge tone={subscription.status === 'active' ? 'green' : 'amber'}>
              {subscription.status.toUpperCase()}
            </Badge>
          </div>
          <p className="mt-1 text-xs text-[#64748B]">
            {subscription.estimates_used} of {subscription.monthly_quota} monthly estimates used · Renewal date:{' '}
            {formatDate(subscription.current_period_end)}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Link to="/app/subscription">
            <Button variant={subscription.plan.code === 'FREE' ? 'primary' : 'outline'} size="sm">
              {subscription.plan.code === 'FREE' ? 'Upgrade Plan' : 'Manage Plan'}
              <ArrowUpRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        </div>
      </Card>

      {/* Market + Activity Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-5">
          <h2 className="text-sm font-semibold text-[#0F172A]">
            Market Price / m² Evolution (Historical Listings)
          </h2>
          <p className="mb-4 text-xs text-[#64748B]">Median advertised price per m² (2020–2026)</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={market?.yearly_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="annee" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: number) => [`${formatNumber(v)} MAD/m²`, 'Median / m²']} />
                <Area
                  type="monotone"
                  dataKey="median_price_per_m2_mad"
                  stroke="#2563EB"
                  fill="#DBEAFE"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="text-sm font-semibold text-[#0F172A]">City Price Comparison</h2>
          <p className="mb-4 text-xs text-[#64748B]">Median listing price per m² across Morocco</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={market?.city_comparison || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="ville" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v: number) => [`${formatNumber(v)} MAD/m²`, 'Median / m²']} />
                <Bar dataKey="median_price_per_m2_mad" fill="#0F172A" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="text-sm font-semibold text-[#0F172A]">Property Type Distribution</h2>
          <p className="mb-4 text-xs text-[#64748B]">Share of analyzed historical listings</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={market?.property_type_distribution || []}
                  dataKey="count"
                  nameKey="type_bien"
                  innerRadius={52}
                  outerRadius={88}
                  paddingAngle={3}
                >
                  {(market?.property_type_distribution || []).map((_, idx) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v: number) => [formatNumber(v), 'Listings']} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="text-sm font-semibold text-[#0F172A]">Your Estimation Activity</h2>
          <p className="mb-4 text-xs text-[#64748B]">Monthly AI valuations executed</p>
          <div className="h-64">
            {estimation_activity.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={estimation_activity}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#059669" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full flex-col items-center justify-center text-sm text-[#64748B]">
                <p>No estimations recorded yet.</p>
                <Link to="/app/estimator" className="mt-2 font-medium text-[#2563EB] hover:underline">
                  Run your first AI valuation
                </Link>
              </div>
            )}
          </div>
        </Card>
      </div>

      {/* Recent Activity */}
      <Card className="overflow-hidden">
        <div className="flex items-center justify-between border-b border-[#E2E8F0] px-5 py-4">
          <h2 className="text-sm font-semibold text-[#0F172A]">Recent Estimation History</h2>
          <Link to="/app/estimates" className="text-xs font-medium text-[#2563EB] hover:underline">
            View all
          </Link>
        </div>
        {recent_estimates.length === 0 ? (
          <div className="p-8 text-center text-sm text-[#64748B]">
            No estimates yet. Start with the AI Estimator to generate your first valuation.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#F8FAFC] text-xs uppercase text-[#64748B]">
                <tr>
                  <th className="px-5 py-3">Reference</th>
                  <th className="px-5 py-3">Location</th>
                  <th className="px-5 py-3">Type</th>
                  <th className="px-5 py-3">Surface</th>
                  <th className="px-5 py-3">Estimated Price</th>
                  <th className="px-5 py-3">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {recent_estimates.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3 font-mono text-xs font-medium">{p.reference_code}</td>
                    <td className="px-5 py-3">{p.ville} · {p.quartier}</td>
                    <td className="px-5 py-3">{p.type_bien} ({p.standing})</td>
                    <td className="px-5 py-3">{p.superficie} m²</td>
                    <td className="px-5 py-3 font-semibold text-[#0F172A]">{formatMAD(p.estimated_price_mad)}</td>
                    <td className="px-5 py-3 text-xs text-[#64748B]">{formatDate(p.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
