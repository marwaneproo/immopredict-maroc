import React, { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, CreditCard, Receipt, ShieldCheck, XCircle } from 'lucide-react';
import { api } from '@/services/api';
import { extractApiError, formatDateTime, formatNumber } from '@/lib/format';
import { Alert, Badge, Button, Card, LoadingScreen, PageHeader } from '@/components/ui/Components';
import type { InvoiceRecord, PaymentRecord } from '@/types/api';

export const BillingPage: React.FC = () => {
  const [params, setParams] = useSearchParams();
  const sandboxRef = params.get('sandbox_ref');
  const qc = useQueryClient();
  const [feedback, setFeedback] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);

  const { data: payments, isLoading: payLoading } = useQuery<PaymentRecord[]>({
    queryKey: ['payments'],
    queryFn: async () => (await api.get('/billing/payments')).data,
  });

  const { data: invoices } = useQuery<InvoiceRecord[]>({
    queryKey: ['invoices'],
    queryFn: async () => (await api.get('/billing/invoices')).data,
  });

  const sandboxHookMut = useMutation({
    mutationFn: async ({ merchant_reference, outcome }: { merchant_reference: string; outcome: 'succeeded' | 'failed' }) =>
      (await api.post('/billing/sandbox/simulate-webhook', { merchant_reference, outcome })).data,
    onSuccess: (res) => {
      setFeedback({
        tone: res.payment_status === 'succeeded' ? 'success' : 'error',
        text:
          res.payment_status === 'succeeded'
            ? `Verified sandbox webhook processed (${res.merchant_reference}). Subscription activated & invoice issued.`
            : `Sandbox payment marked failed (${res.merchant_reference}). Subscription was NOT activated.`,
      });
      setParams({});
      qc.invalidateQueries({ queryKey: ['payments'] });
      qc.invalidateQueries({ queryKey: ['invoices'] });
      qc.invalidateQueries({ queryKey: ['subscription'] });
      qc.invalidateQueries({ queryKey: ['dashboard'] });
    },
    onError: (err) => setFeedback({ tone: 'error', text: extractApiError(err) }),
  });

  if (payLoading) return <LoadingScreen label="Loading billing history..." />;

  const pendingPayments = (payments || []).filter((p) => p.status === 'pending');

  return (
    <div className="space-y-6">
      <PageHeader
        title="Billing & Invoices"
        subtitle="Track checkout transactions, verified webhook confirmations, and MAD invoices."
      />

      {feedback && <Alert tone={feedback.tone}>{feedback.text}</Alert>}

      {(sandboxRef || pendingPayments.length > 0) && (
        <Card className="border-2 border-[#2563EB] bg-blue-50/40 p-5">
          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-5 w-5 text-[#2563EB]" />
            <div className="flex-1">
              <h3 className="text-sm font-bold text-[#0F172A]">
                Pending Checkout — Cryptographic Sandbox Verification
              </h3>
              <p className="mt-1 text-xs text-[#64748B]">
                Paid plans activate strictly via server-verified HMAC webhooks (never from frontend state alone).
                Select an outcome below to dispatch a signed sandbox webhook to <code>/api/v1/webhooks/payments/sandbox</code>.
              </p>
              <div className="mt-3 space-y-2">
                {(sandboxRef
                  ? pendingPayments.filter((p) => p.merchant_reference === sandboxRef)
                  : pendingPayments
                ).map((p) => (
                  <div
                    key={p.id}
                    className="flex flex-col justify-between gap-3 rounded-lg border border-[#E2E8F0] bg-white p-3 sm:flex-row sm:items-center"
                  >
                    <div className="text-xs">
                      <div className="font-mono font-semibold">{p.merchant_reference}</div>
                      <div className="text-[#64748B]">
                        {p.plan_name} · {formatNumber(p.amount_mad)} {p.currency} · Provider: {p.provider}
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <Button
                        size="sm"
                        onClick={() =>
                          sandboxHookMut.mutate({ merchant_reference: p.merchant_reference, outcome: 'succeeded' })
                        }
                        loading={sandboxHookMut.isPending}
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Confirm Paid (Signed Webhook)
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() =>
                          sandboxHookMut.mutate({ merchant_reference: p.merchant_reference, outcome: 'failed' })
                        }
                        loading={sandboxHookMut.isPending}
                      >
                        <XCircle className="h-3.5 w-3.5 text-red-600" />
                        Simulate Failure
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </Card>
      )}

      {/* Payments Table */}
      <Card className="overflow-hidden">
        <div className="flex items-center gap-2 border-b border-[#E2E8F0] px-5 py-3.5">
          <CreditCard className="h-4 w-4 text-[#2563EB]" />
          <h2 className="text-sm font-semibold">Payment Transactions</h2>
        </div>
        {!payments?.length ? (
          <div className="p-8 text-center text-sm text-[#64748B]">No payment transactions yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#F8FAFC] text-xs uppercase text-[#64748B]">
                <tr>
                  <th className="px-5 py-2.5">Reference</th>
                  <th className="px-5 py-2.5">Plan</th>
                  <th className="px-5 py-2.5">Provider</th>
                  <th className="px-5 py-2.5">Amount</th>
                  <th className="px-5 py-2.5">Status</th>
                  <th className="px-5 py-2.5">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {payments.map((p) => (
                  <tr key={p.id}>
                    <td className="px-5 py-2.5 font-mono text-xs">{p.merchant_reference}</td>
                    <td className="px-5 py-2.5">{p.plan_name}</td>
                    <td className="px-5 py-2.5 uppercase text-xs">{p.provider}</td>
                    <td className="px-5 py-2.5 font-semibold">{formatNumber(p.amount_mad)} {p.currency}</td>
                    <td className="px-5 py-2.5">
                      <Badge
                        tone={
                          p.status === 'succeeded'
                            ? 'green'
                            : p.status === 'failed'
                              ? 'red'
                              : p.status === 'refunded'
                                ? 'slate'
                                : 'amber'
                        }
                      >
                        {p.status}
                      </Badge>
                    </td>
                    <td className="px-5 py-2.5 text-xs text-[#64748B]">{formatDateTime(p.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Invoices Table */}
      <Card className="overflow-hidden">
        <div className="flex items-center gap-2 border-b border-[#E2E8F0] px-5 py-3.5">
          <Receipt className="h-4 w-4 text-[#059669]" />
          <h2 className="text-sm font-semibold">Invoices</h2>
        </div>
        {!invoices?.length ? (
          <div className="p-8 text-center text-sm text-[#64748B]">No invoices issued yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#F8FAFC] text-xs uppercase text-[#64748B]">
                <tr>
                  <th className="px-5 py-2.5">Invoice #</th>
                  <th className="px-5 py-2.5">Description</th>
                  <th className="px-5 py-2.5">Amount</th>
                  <th className="px-5 py-2.5">Status</th>
                  <th className="px-5 py-2.5">Issued</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {invoices.map((inv) => (
                  <tr key={inv.id}>
                    <td className="px-5 py-2.5 font-mono text-xs">{inv.invoice_number}</td>
                    <td className="px-5 py-2.5">{inv.line_items[0]?.description || 'Subscription'}</td>
                    <td className="px-5 py-2.5 font-semibold">{formatNumber(inv.amount_mad)} {inv.currency}</td>
                    <td className="px-5 py-2.5">
                      <Badge tone={inv.status === 'paid' ? 'green' : 'amber'}>{inv.status}</Badge>
                    </td>
                    <td className="px-5 py-2.5 text-xs text-[#64748B]">{formatDateTime(inv.issued_at)}</td>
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
