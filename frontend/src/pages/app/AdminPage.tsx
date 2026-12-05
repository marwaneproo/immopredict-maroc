import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Activity, DollarSign, Search, ShieldCheck, Users } from 'lucide-react';
import { api } from '@/services/api';
import { extractApiError, formatDateTime, formatNumber } from '@/lib/format';
import { Alert, Badge, Button, Card, LoadingScreen, PageHeader } from '@/components/ui/Components';
import type { PaymentRecord, Plan } from '@/types/api';

interface AdminOverview {
  kpis: {
    total_users: number;
    active_subscriptions: number;
    free_users: number;
    paid_users: number;
    total_estimations: number;
    monthly_revenue_mad: number;
    failed_payments: number;
  };
  ml_health: {
    loaded: boolean;
    dataset_rows: number;
    artifact_sha256: string;
    last_error?: string | null;
  };
  recent_activity: {
    id: string;
    action: string;
    resource_type: string;
    resource_id?: string | null;
    created_at: string;
  }[];
}

interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  is_verified: boolean;
  plan_code: string;
  subscription_status: string;
  estimates_used_this_month: number;
  total_predictions: number;
  created_at: string;
}

export const AdminPage: React.FC = () => {
  const qc = useQueryClient();
  const [userSearch, setUserSearch] = useState('');
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [planEdits, setPlanEdits] = useState<Record<string, { price_mad: string; quota: string }>>({});

  const { data: overview, isLoading } = useQuery<AdminOverview>({
    queryKey: ['admin-overview'],
    queryFn: async () => (await api.get('/admin/overview')).data,
  });

  const { data: users } = useQuery<AdminUser[]>({
    queryKey: ['admin-users', userSearch],
    queryFn: async () => (await api.get('/admin/users', { params: userSearch ? { search: userSearch } : {} })).data,
  });

  const { data: plans } = useQuery<Plan[]>({
    queryKey: ['admin-plans'],
    queryFn: async () => (await api.get('/admin/plans')).data,
  });

  const { data: payments } = useQuery<PaymentRecord[]>({
    queryKey: ['admin-payments'],
    queryFn: async () => (await api.get('/admin/payments')).data,
  });

  const toggleUserMut = useMutation({
    mutationFn: async ({ id, is_active }: { id: string; is_active: boolean }) =>
      api.patch(`/admin/users/${id}/status`, { is_active }),
    onSuccess: () => {
      setMsg('User account status updated.');
      qc.invalidateQueries({ queryKey: ['admin-users'] });
    },
    onError: (e) => setErr(extractApiError(e)),
  });

  const updatePlanMut = useMutation({
    mutationFn: async ({ id, price_mad_centimes, monthly_quota }: { id: string; price_mad_centimes: number; monthly_quota: number }) =>
      api.patch(`/admin/plans/${id}`, { price_mad_centimes, monthly_quota }),
    onSuccess: () => {
      setMsg('Plan pricing & quota updated.');
      qc.invalidateQueries({ queryKey: ['admin-plans'] });
      qc.invalidateQueries({ queryKey: ['plans'] });
    },
    onError: (e) => setErr(extractApiError(e)),
  });

  const refundMut = useMutation({
    mutationFn: async (paymentId: string) => api.post(`/admin/payments/${paymentId}/refund`),
    onSuccess: () => {
      setMsg('Payment marked as refunded.');
      qc.invalidateQueries({ queryKey: ['admin-payments'] });
      qc.invalidateQueries({ queryKey: ['admin-overview'] });
    },
    onError: (e) => setErr(extractApiError(e)),
  });

  if (isLoading || !overview) return <LoadingScreen label="Loading admin panel..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Administration Panel"
        subtitle="Manage users, configurable subscription plans, payments, ML service health, and audit activity."
      />

      {msg && <Alert tone="success">{msg}</Alert>}
      {err && <Alert tone="error">{err}</Alert>}

      {/* Admin KPIs */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-[#64748B]">
            <span>USERS</span>
            <Users className="h-4 w-4 text-[#2563EB]" />
          </div>
          <div className="mt-1 text-2xl font-bold">{overview.kpis.total_users}</div>
          <div className="text-xs text-[#64748B]">
            {overview.kpis.paid_users} paid · {overview.kpis.free_users} free
          </div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-[#64748B]">
            <span>MONTHLY REVENUE</span>
            <DollarSign className="h-4 w-4 text-[#059669]" />
          </div>
          <div className="mt-1 text-2xl font-bold">{formatNumber(overview.kpis.monthly_revenue_mad)} MAD</div>
          <div className="text-xs text-[#64748B]">{overview.kpis.failed_payments} failed payments</div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-[#64748B]">
            <span>TOTAL ESTIMATES</span>
            <Activity className="h-4 w-4 text-[#2563EB]" />
          </div>
          <div className="mt-1 text-2xl font-bold">{overview.kpis.total_estimations}</div>
          <div className="text-xs text-[#64748B]">{overview.kpis.active_subscriptions} active subs</div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-[#64748B]">
            <span>ML SERVICE</span>
            <ShieldCheck className="h-4 w-4 text-[#059669]" />
          </div>
          <div className="mt-1 text-lg font-bold">
            {overview.ml_health.loaded ? 'CatBoost Healthy' : 'Error'}
          </div>
          <div className="text-xs text-[#64748B]">
            {formatNumber(overview.ml_health.dataset_rows)} dataset rows
          </div>
        </Card>
      </div>

      {/* Plan Configuration */}
      <Card className="p-5">
        <h2 className="mb-4 text-sm font-bold">Configurable Subscription Plans</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {(plans || []).map((p) => {
            const edit = planEdits[p.id] || {
              price_mad: String(p.price_mad),
              quota: String(p.monthly_quota),
            };
            return (
              <div key={p.id} className="rounded-lg border border-[#E2E8F0] p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-bold">{p.name} ({p.code})</span>
                  <Badge tone="blue">{p.monthly_quota}/mo</Badge>
                </div>
                <div>
                  <label className="text-xs text-[#64748B]">Price (MAD/month)</label>
                  <input
                    type="number"
                    value={edit.price_mad}
                    onChange={(e) =>
                      setPlanEdits((prev) => ({ ...prev, [p.id]: { ...edit, price_mad: e.target.value } }))
                    }
                    className="mt-1 w-full rounded border border-[#E2E8F0] px-2.5 py-1.5 text-sm"
                  />
                </div>
                <div>
                  <label className="text-xs text-[#64748B]">Monthly Quota</label>
                  <input
                    type="number"
                    value={edit.quota}
                    onChange={(e) =>
                      setPlanEdits((prev) => ({ ...prev, [p.id]: { ...edit, quota: e.target.value } }))
                    }
                    className="mt-1 w-full rounded border border-[#E2E8F0] px-2.5 py-1.5 text-sm"
                  />
                </div>
                <Button
                  size="sm"
                  className="w-full"
                  onClick={() =>
                    updatePlanMut.mutate({
                      id: p.id,
                      price_mad_centimes: Math.round(Number(edit.price_mad) * 100),
                      monthly_quota: Number(edit.quota),
                    })
                  }
                >
                  Save Plan Config
                </Button>
              </div>
            );
          })}
        </div>
      </Card>

      {/* User Management */}
      <Card className="overflow-hidden">
        <div className="flex flex-col justify-between gap-3 border-b border-[#E2E8F0] px-5 py-3.5 sm:flex-row sm:items-center">
          <h2 className="text-sm font-bold">User Management</h2>
          <div className="relative w-64">
            <Search className="absolute left-3 top-2 h-4 w-4 text-[#64748B]" />
            <input
              type="text"
              placeholder="Search email or name..."
              value={userSearch}
              onChange={(e) => setUserSearch(e.target.value)}
              className="w-full rounded-lg border border-[#E2E8F0] py-1.5 pl-9 pr-3 text-xs"
            />
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-[#F8FAFC] text-xs uppercase text-[#64748B]">
              <tr>
                <th className="px-4 py-2.5">User</th>
                <th className="px-4 py-2.5">Role / Plan</th>
                <th className="px-4 py-2.5">Usage (Month)</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {(users || []).map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-2.5">
                    <div className="font-medium">{u.full_name}</div>
                    <div className="text-xs text-[#64748B]">{u.email}</div>
                  </td>
                  <td className="px-4 py-2.5 text-xs">
                    <Badge tone={u.role === 'ADMIN' ? 'green' : 'blue'}>{u.role}</Badge>{' '}
                    <span className="ml-1 font-semibold">{u.plan_code}</span>
                  </td>
                  <td className="px-4 py-2.5 text-xs">
                    {u.estimates_used_this_month} this mo ({u.total_predictions} total)
                  </td>
                  <td className="px-4 py-2.5">
                    <Badge tone={u.is_active ? 'green' : 'red'}>
                      {u.is_active ? 'Active' : 'Suspended'}
                    </Badge>
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    {u.role !== 'ADMIN' && (
                      <Button
                        size="sm"
                        variant={u.is_active ? 'outline' : 'primary'}
                        onClick={() => toggleUserMut.mutate({ id: u.id, is_active: !u.is_active })}
                      >
                        {u.is_active ? 'Suspend' : 'Reactivate'}
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Payments & Audit */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="overflow-hidden">
          <div className="border-b border-[#E2E8F0] px-5 py-3.5">
            <h2 className="text-sm font-bold">Recent Payments</h2>
          </div>
          <div className="divide-y divide-[#E2E8F0]">
            {(payments || []).slice(0, 8).map((p) => (
              <div key={p.id} className="flex items-center justify-between px-5 py-3 text-xs">
                <div>
                  <div className="font-mono font-semibold">{p.merchant_reference}</div>
                  <div className="text-[#64748B]">
                    {p.plan_code} · {formatNumber(p.amount_mad)} MAD · {p.status}
                  </div>
                </div>
                {p.status === 'succeeded' && (
                  <Button size="sm" variant="outline" onClick={() => refundMut.mutate(p.id)}>
                    Refund
                  </Button>
                )}
              </div>
            ))}
          </div>
        </Card>

        <Card className="overflow-hidden">
          <div className="border-b border-[#E2E8F0] px-5 py-3.5">
            <h2 className="text-sm font-bold">System Audit Activity</h2>
          </div>
          <div className="divide-y divide-[#E2E8F0]">
            {overview.recent_activity.slice(0, 8).map((a) => (
              <div key={a.id} className="px-5 py-2.5 text-xs">
                <div className="font-semibold text-[#0F172A]">{a.action}</div>
                <div className="text-[#64748B]">
                  {a.resource_type} {a.resource_id || ''} · {formatDateTime(a.created_at)}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};
