import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, GitCompare, History, Search, Trash2 } from 'lucide-react';
import { api } from '@/services/api';
import { extractApiError, formatDate, formatMAD } from '@/lib/format';
import { Alert, Badge, Button, Card, EmptyState, LoadingScreen, PageHeader } from '@/components/ui/Components';
import type { Prediction } from '@/types/api';

export const MyEstimatesPage: React.FC = () => {
  const qc = useQueryClient();
  const [search, setSearch] = useState('');
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [selected, setSelected] = useState<Prediction | null>(null);
  const [error, setError] = useState<string | null>(null);

  const { data, isLoading } = useQuery<{ total: number; history_limited_to?: number | null; items: Prediction[] }>({
    queryKey: ['predictions', search],
    queryFn: async () => (await api.get('/predictions', { params: search ? { search } : {} })).data,
  });

  const deleteMut = useMutation({
    mutationFn: async (id: string) => api.delete(`/predictions/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['predictions'] });
      qc.invalidateQueries({ queryKey: ['dashboard'] });
    },
    onError: (err) => setError(extractApiError(err)),
  });

  const toggleCompare = (id: string) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 2 ? [...prev, id] : [prev[1], id]
    );
  };

  const handleDownloadPdf = async (pred: Prediction) => {
    setError(null);
    try {
      const res = await api.post(`/reports/${pred.id}/pdf`, null, { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${pred.reference_code}.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractApiError(err));
    }
  };

  const compared = (data?.items || []).filter((p) => compareIds.includes(p.id));

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Estimates"
        subtitle="Search your persisted valuations, export PDF reports, and compare two properties."
      />

      {error && <Alert tone="error">{error}</Alert>}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative max-w-sm flex-1">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-[#64748B]" />
          <input
            type="text"
            placeholder="Search by ref, city, neighborhood..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-lg border border-[#E2E8F0] bg-white py-2 pl-9 pr-3 text-sm focus:border-[#2563EB] focus:outline-none"
          />
        </div>
        {data?.history_limited_to && (
          <Badge tone="amber">Free plan shows latest {data.history_limited_to} records</Badge>
        )}
      </div>

      {compared.length === 2 && (
        <Card className="border-[#2563EB] bg-blue-50/40 p-5">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#0F172A]">
              <GitCompare className="h-4 w-4 text-[#2563EB]" />
              Side-by-Side Comparison
            </div>
            <Button variant="ghost" size="sm" onClick={() => setCompareIds([])}>
              Clear
            </Button>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {compared.map((p) => (
              <div key={p.id} className="rounded-lg border border-[#E2E8F0] bg-white p-4 text-sm">
                <div className="font-mono text-xs text-[#64748B]">{p.reference_code}</div>
                <div className="mt-1 font-bold">{p.type_bien} · {p.ville} ({p.quartier})</div>
                <div className="mt-2 text-xl font-extrabold text-[#2563EB]">{formatMAD(p.estimated_price_mad)}</div>
                <div className="mt-1 text-xs text-[#64748B]">
                  {formatMAD(p.price_per_m2_mad)}/m² · {p.superficie} m² · {p.standing}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {isLoading ? (
        <LoadingScreen label="Loading estimation history..." />
      ) : !data?.items.length ? (
        <EmptyState
          icon={<History className="h-6 w-6" />}
          title="No estimations found"
          description="Run an estimation in the AI Estimator to start building your valuation history."
        />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-[#F8FAFC] text-xs uppercase text-[#64748B]">
                <tr>
                  <th className="px-4 py-3">Compare</th>
                  <th className="px-4 py-3">Reference</th>
                  <th className="px-4 py-3">Property</th>
                  <th className="px-4 py-3">Estimated Price</th>
                  <th className="px-4 py-3">Date</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2E8F0]">
                {data.items.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={compareIds.includes(p.id)}
                        onChange={() => toggleCompare(p.id)}
                        aria-label={`Compare ${p.reference_code}`}
                      />
                    </td>
                    <td className="px-4 py-3 font-mono text-xs">
                      <button onClick={() => setSelected(p)} className="text-[#2563EB] hover:underline">
                        {p.reference_code}
                      </button>
                    </td>
                    <td className="px-4 py-3">
                      <div className="font-medium">{p.ville} · {p.quartier}</div>
                      <div className="text-xs text-[#64748B]">{p.type_bien} · {p.superficie} m² · {p.standing}</div>
                    </td>
                    <td className="px-4 py-3 font-bold text-[#0F172A]">{formatMAD(p.estimated_price_mad)}</td>
                    <td className="px-4 py-3 text-xs text-[#64748B]">{formatDate(p.created_at)}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex gap-1.5">
                        <Button variant="outline" size="sm" onClick={() => handleDownloadPdf(p)}>
                          <Download className="h-3.5 w-3.5" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => deleteMut.mutate(p.id)}>
                          <Trash2 className="h-3.5 w-3.5 text-red-600" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {selected && (
        <Card className="border-[#2563EB] p-5">
          <div className="flex items-center justify-between">
            <h3 className="font-bold">{selected.reference_code} — {selected.ville} ({selected.quartier})</h3>
            <Button variant="ghost" size="sm" onClick={() => setSelected(null)}>Close</Button>
          </div>
          <div className="mt-3 grid gap-3 text-sm sm:grid-cols-3">
            <div>Estimated: <strong>{formatMAD(selected.estimated_price_mad)}</strong></div>
            <div>Price / m²: <strong>{formatMAD(selected.price_per_m2_mad)}</strong></div>
            <div>Indicative Score: <strong>{selected.indicative_score}/100</strong></div>
          </div>
        </Card>
      )}
    </div>
  );
};
