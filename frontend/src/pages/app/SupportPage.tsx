import React from 'react';
import { HelpCircle, ShieldCheck } from 'lucide-react';
import { Card, PageHeader } from '@/components/ui/Components';

export const SupportPage: React.FC = () => (
  <div className="space-y-6">
    <PageHeader
      title="Help & Support"
      subtitle="Documentation, valuation methodology notes, and billing support."
    />

    <div className="grid gap-6 md:grid-cols-2">
      <Card className="p-6">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#2563EB]">
          <HelpCircle className="h-4 w-4" />
          Valuation Methodology
        </div>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-[#64748B]">
          <li>Predictions use the preserved CatBoostRegressor model trained on 36,973 listings (2020–2026).</li>
          <li>The ±10% price range and 0–100 property score are indicative heuristics, not formal appraisals.</li>
          <li>Market Intelligence reflects advertised listing data, distinct from notarized closing prices.</li>
        </ul>
      </Card>

      <Card className="p-6">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#059669]">
          <ShieldCheck className="h-4 w-4" />
          Billing & Moroccan Gateways
        </div>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-[#64748B]">
          <li>Plans are billed in Moroccan Dirhams (MAD).</li>
          <li>Production gateways support Payzone Morocco and CMI 3D-Secure once merchant credentials are configured.</li>
          <li>Subscriptions only activate upon verified cryptographic payment webhooks.</li>
        </ul>
      </Card>
    </div>
  </div>
);
