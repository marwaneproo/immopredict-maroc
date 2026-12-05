import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, CreditCard } from 'lucide-react';
import { api } from '@/services/api';
import { extractApiError, formatDate, formatNumber } from '@/lib/format';
import { Alert, Badge, Button, Card, LoadingScreen, PageHeader } from '@/components/ui/Components';
import type { CheckoutResponse, Plan, Subscription } from '@/types/api';

export const SubscriptionPage: React.FC = () => {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const { data: sub, isLoading: subLoading } = useQuery<Subscription>({
    queryKey: ['subscription'],
    queryFn: async () => (await api.get('/billing/subscription')).data,
  });

  const { data: plans } = useQuery<Plan[]>({
    queryKey: ['plans'],
    queryFn: async () => (await api.get('/billing/plans')).data,
  });

  const checkoutMut = useMutation({
    mutationFn: async (planCode: string) =>
      (await api.post<CheckoutResponse>('/billing/checkout', { plan_code: planCode })).data,
    onSuccess: (chk) => {
      navigate(`/app/billing?sandbox_ref=${chk.merchant_reference}`);
    },
    onError: (err) => setError(extractApiError(err)),
  });

  const cancelMut = useMutation({
    mutationFn: async () => (await api.post('/billing/subscription/cancel')).data,
    onSuccess: () => {
      setMsg('Subscription cancellation scheduled for end of current billing period.');
      qc.invalidateQueries({ queryKey: ['subscription'] });
      qc.invalidateQueries({ queryKey: ['dashboard'] });
    },
    onError: (err) => setError(extractApiError(err)),
  });

  if (subLoading || !sub) return <LoadingScreen label="Loading subscription..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Subscription & Quotas"
        subtitle="Manage your active plan, monthly valuation quota, and upgrades."
      />

      {error && <Alert tone="error">{error}</Alert>}
      {msg && <Alert tone="success">{msg}</Alert>}

      <Card className="p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <div className="flex items-center gap-2">
              <CreditCard className="h-5 w-5 text-[#2563EB]" />
              <h2 className="text-lg font-bold">{sub.plan.name} Plan</h2>
              <Badge tone={sub.status === 'active' ? 'green' : 'amber'}>
                {sub.status.toUpperCase()}
              </Badge>
              {sub.cancel_at_period_end && <Badge tone="amber">Cancels at period end</Badge>}
            </div>
            <p className="mt-1 text-sm text-[#64748B]">
              Period: {formatDate(sub.current_period_start)} – {formatDate(sub.current_period_end)} ·
              Renewal mode: {sub.renewal_mode.replace('_', ' ')}
            </p>
          </div>
          {sub.plan.code !== 'FREE' && !sub.cancel_at_period_end && (
            <Button variant="outline" size="sm" onClick={() => cancelMut.mutate()} loading={cancelMut.isPending}>
              Cancel at Period End
            </Button>
          )}
        </div>

        <div className="mt-6 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-4">
          <div className="flex items-center justify-between text-sm font-medium">
            <span>Monthly Usage ({sub.period_year_month})</span>
            <span>
              {sub.estimates_used} / {sub.monthly_quota} estimates ({sub.remaining_quota} remaining)
            </span>
          </div>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-200">
            <div
              className="h-full bg-[#2563EB]"
              style={{
                width: `${Math.min(100, Math.round((sub.estimates_used / Math.max(1, sub.monthly_quota)) * 100))}%`,
              }}
            />
          </div>
        </div>
      </Card>

      <div>
        <h3 className="mb-3 text-base font-bold text-[#0F172A]">Available Plans</h3>
        <div className="grid gap-6 md:grid-cols-3">
          {(plans || []).map((plan) => {
            const isCurrent = plan.code === sub.plan.code && sub.status === 'active';
            return (
              <Card
                key={plan.id}
                className={`flex flex-col p-6 ${isCurrent ? 'border-2 border-[#2563EB]' : ''}`}
              >
                <div className="flex items-center justify-between">
                  <h4 className="text-lg font-bold">{plan.name}</h4>
                  {isCurrent && <Badge tone="blue">Current</Badge>}
                </div>
                <div className="mt-3 text-3xl font-extrabold">
                  {formatNumber(plan.price_mad)} <span className="text-sm font-normal text-[#64748B]">MAD/mo</span>
                </div>
                <p className="mt-2 text-xs text-[#64748B]">{plan.description}</p>
                <ul className="mt-5 flex-1 space-y-2 text-sm">
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-[#059669]" />
                    {plan.monthly_quota} estimates / month
                  </li>
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-[#059669]" />
                    {plan.features.analytics_level === 'advanced' ? 'Advanced market intelligence' : 'Basic analytics'}
                  </li>
                  <li className="flex items-center gap-2">
                    <Check className="h-4 w-4 text-[#059669]" />
                    {plan.features.pdf_export ? 'PDF valuation reports' : 'No PDF export'}
                  </li>
                </ul>
                {plan.price_mad > 0 && !isCurrent && (
                  <Button
                    className="mt-6 w-full"
                    onClick={() => checkoutMut.mutate(plan.code)}
                    loading={checkoutMut.isPending}
                  >
                    Subscribe to {plan.name}
                  </Button>
                )}
                {isCurrent && (
                  <Button variant="outline" disabled className="mt-6 w-full">
                    Active Plan
                  </Button>
                )}
              </Card>
            );
          })}
        </div>
      </div>
    </div>
  );
};
