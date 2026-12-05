import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Info } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '@/services/api';
import { formatMAD, formatNumber } from '@/lib/format';
import { Alert, Card, LoadingScreen, PageHeader } from '@/components/ui/Components';
import type { MarketOverview, MLMetadata } from '@/types/api';

export const MarketIntelligencePage: React.FC = () => {
  const [ville, setVille] = useState('');
  const [quartier, setQuartier] = useState('');
  const [typeBien, setTypeBien] = useState('');
  const [annee, setAnnee] = useState('');
  const [minSurface, setMinSurface] = useState('');
  const [maxPrice, setMaxPrice] = useState('');

  const { data: meta } = useQuery<MLMetadata>({
    queryKey: ['ml-metadata'],
    queryFn: async () => (await api.get('/market/metadata')).data,
  });

  const { data, isLoading } = useQuery<MarketOverview>({
    queryKey: ['market-analytics', ville, quartier, typeBien, annee, minSurface, maxPrice],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (ville) params.ville = ville;
      if (quartier) params.quartier = quartier;
      if (typeBien) params.type_bien = typeBien;
      if (annee) params.annee = annee;
      if (minSurface) params.min_surface = minSurface;
      if (maxPrice) params.max_price = maxPrice;
      return (await api.get('/market/analytics', { params })).data;
    },
  });

  const neighborhoods = ville && meta ? meta.quartiers_par_ville[ville] || [] : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Market Intelligence"
        subtitle="Explore Moroccan real estate listings across cities, neighborhoods, types, and time."
      />

      <Alert tone="info">
        <div className="flex items-start gap-2 text-xs">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#2563EB]" />
          <span>{data?.data_disclaimer || 'Market figures are derived from historical property listings (2020-2026), not completed notarized transactions.'}</span>
        </div>
      </Alert>

      {/* Filters */}
      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <select
            value={ville}
            onChange={(e) => {
              setVille(e.target.value);
              setQuartier('');
            }}
            className="rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm"
          >
            <option value="">All Cities</option>
            {(meta?.villes || []).map((v) => (
              <option key={v} value={v}>{v}</option>
            ))}
          </select>

          <select
            value={quartier}
            onChange={(e) => setQuartier(e.target.value)}
            disabled={!ville}
            className="rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm disabled:bg-slate-50"
          >
            <option value="">All Neighborhoods</option>
            {neighborhoods.map((q) => (
              <option key={q} value={q}>{q}</option>
            ))}
          </select>

          <select
            value={typeBien}
            onChange={(e) => setTypeBien(e.target.value)}
            className="rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm"
          >
            <option value="">All Types</option>
            {(meta?.types || []).map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>

          <select
            value={annee}
            onChange={(e) => setAnnee(e.target.value)}
            className="rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm"
          >
            <option value="">All Years (2020–2026)</option>
            {[2026, 2025, 2024, 2023, 2022, 2021, 2020].map((y) => (
              <option key={y} value={String(y)}>{y}</option>
            ))}
          </select>

          <input
            type="number"
            placeholder="Min Surface (m²)"
            value={minSurface}
            onChange={(e) => setMinSurface(e.target.value)}
            className="rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm"
          />

          <input
            type="number"
            placeholder="Max Price (MAD)"
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            className="rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm"
          />
        </div>
      </Card>

      {isLoading || !data ? (
        <LoadingScreen label="Computing market analytics..." />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="p-4">
              <div className="text-xs text-[#64748B]">FILTERED LISTINGS</div>
              <div className="mt-1 text-2xl font-bold">{formatNumber(data.filtered_listings)}</div>
              <div className="text-xs text-[#64748B]">of {formatNumber(data.total_listings)} total</div>
            </Card>
            <Card className="p-4">
              <div className="text-xs text-[#64748B]">MEDIAN LISTING PRICE</div>
              <div className="mt-1 text-2xl font-bold">{formatMAD(data.median_price_mad)}</div>
              <div className="text-xs text-[#64748B]">Avg: {formatMAD(data.avg_price_mad)}</div>
            </Card>
            <Card className="p-4">
              <div className="text-xs text-[#64748B]">MEDIAN PRICE / M²</div>
              <div className="mt-1 text-2xl font-bold text-[#2563EB]">{formatMAD(data.median_price_per_m2_mad)}</div>
              <div className="text-xs text-[#64748B]">Avg: {formatMAD(data.avg_price_per_m2_mad)}</div>
            </Card>
            <Card className="p-4">
              <div className="text-xs text-[#64748B]">MEDIAN SURFACE</div>
              <div className="mt-1 text-2xl font-bold">{data.median_surface_m2} m²</div>
              <div className="text-xs text-[#64748B]">Avg: {data.avg_surface_m2} m²</div>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-5">
              <h3 className="mb-3 text-sm font-semibold">Price Distribution (MAD)</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.price_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="bucket" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#2563EB" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-5">
              <h3 className="mb-3 text-sm font-semibold">Historical Listing Price / m² Trend</h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.yearly_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="annee" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(v: number) => [`${formatNumber(v)} MAD/m²`, 'Median / m²']} />
                    <Line type="monotone" dataKey="median_price_per_m2_mad" stroke="#059669" strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          {/* Neighborhood Table */}
          <Card className="overflow-hidden">
            <div className="border-b border-[#E2E8F0] px-5 py-3.5">
              <h3 className="text-sm font-semibold">Top Neighborhoods by Median Price / m²</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-[#F8FAFC] text-xs uppercase text-[#64748B]">
                  <tr>
                    <th className="px-5 py-2.5">City</th>
                    <th className="px-5 py-2.5">Neighborhood</th>
                    <th className="px-5 py-2.5">Listings</th>
                    <th className="px-5 py-2.5">Median Price</th>
                    <th className="px-5 py-2.5">Median / m²</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E2E8F0]">
                  {data.neighborhood_comparison.map((n, i) => (
                    <tr key={`${n.ville}-${n.quartier}-${i}`}>
                      <td className="px-5 py-2.5 font-medium">{n.ville}</td>
                      <td className="px-5 py-2.5">{n.quartier}</td>
                      <td className="px-5 py-2.5">{formatNumber(n.listings)}</td>
                      <td className="px-5 py-2.5">{formatMAD(n.median_price_mad)}</td>
                      <td className="px-5 py-2.5 font-semibold text-[#2563EB]">{formatMAD(n.median_price_per_m2_mad)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          {/* Comparable Listings Sample */}
          <Card className="overflow-hidden">
            <div className="border-b border-[#E2E8F0] px-5 py-3.5">
              <h3 className="text-sm font-semibold">Sample Historical Listings Matching Filters</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-[#F8FAFC] text-xs uppercase text-[#64748B]">
                  <tr>
                    <th className="px-5 py-2.5">Location</th>
                    <th className="px-5 py-2.5">Type &amp; Standing</th>
                    <th className="px-5 py-2.5">Surface</th>
                    <th className="px-5 py-2.5">Advertised Price</th>
                    <th className="px-5 py-2.5">Price / m²</th>
                    <th className="px-5 py-2.5">Year</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E2E8F0]">
                  {data.comparable_listings.map((c, idx) => (
                    <tr key={idx}>
                      <td className="px-5 py-2.5">{c.ville} · {c.quartier}</td>
                      <td className="px-5 py-2.5">{c.type_bien} ({c.standing})</td>
                      <td className="px-5 py-2.5">{c.superficie} m²</td>
                      <td className="px-5 py-2.5 font-semibold">{formatMAD(c.prix_mad)}</td>
                      <td className="px-5 py-2.5">{formatMAD(c.prix_par_m2_mad)}</td>
                      <td className="px-5 py-2.5">{c.annee}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
};
