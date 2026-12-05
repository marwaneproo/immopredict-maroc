import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  Bookmark,
  Calculator,
  Check,
  Copy,
  Download,
  GitCompare,
  Sparkles,
} from 'lucide-react';
import { api } from '@/services/api';
import { extractApiError, formatDateTime, formatMAD, formatNumber } from '@/lib/format';
import { Alert, Badge, Button, Card, LoadingScreen, PageHeader } from '@/components/ui/Components';
import type { MLMetadata, Prediction } from '@/types/api';

export const EstimatorPage: React.FC = () => {
  const qc = useQueryClient();
  const { data: meta, isLoading: metaLoading } = useQuery<MLMetadata>({
    queryKey: ['ml-metadata'],
    queryFn: async () => (await api.get('/market/metadata')).data,
  });

  const [ville, setVille] = useState('Casablanca');
  const [quartier, setQuartier] = useState('');
  const [typeBien, setTypeBien] = useState('Appartement');
  const [standing, setStanding] = useState('Haut standing');
  const [superficie, setSuperficie] = useState(110);
  const [nbChambres, setNbChambres] = useState(3);
  const [nbSallesBain, setNbSallesBain] = useState(2);
  const [etage, setEtage] = useState(3);
  const [parking, setParking] = useState(true);
  const [ascenseur, setAscenseur] = useState(true);
  const [terrasse, setTerrasse] = useState(false);

  const [result, setResult] = useState<Prediction | null>(null);
  const [error, setError] = useState<{ message: string; code?: string } | null>(null);
  const [copied, setCopied] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [pdfError, setPdfError] = useState<string | null>(null);

  useEffect(() => {
    if (!meta) return;
    const list = meta.quartiers_par_ville[ville] || [];
    if (!list.includes(quartier)) {
      setQuartier(list[0] || '');
    }
  }, [meta, ville, quartier]);

  const estimateMutation = useMutation({
    mutationFn: async () => {
      const res = await api.post<Prediction>('/predictions', {
        ville,
        quartier,
        type_bien: typeBien,
        standing,
        superficie: Number(superficie),
        nb_chambres: Number(nbChambres),
        nb_salles_bain: Number(nbSallesBain),
        etage: Number(etage),
        parking,
        ascenseur,
        terrasse,
      });
      return res.data;
    },
    onSuccess: (data) => {
      setResult(data);
      setError(null);
      setSavedMsg(null);
      setPdfError(null);
      qc.invalidateQueries({ queryKey: ['dashboard'] });
      qc.invalidateQueries({ queryKey: ['subscription'] });
      qc.invalidateQueries({ queryKey: ['predictions'] });
    },
    onError: (err: unknown) => {
      const anyErr = err as { response?: { data?: { detail?: string; code?: string } } };
      setError({
        message: extractApiError(err, 'Estimation failed.'),
        code: anyErr?.response?.data?.code,
      });
    },
  });

  const handleCopy = async () => {
    if (!result) return;
    const text = `ImmoPredict Maroc Estimate (${result.reference_code})\n${result.type_bien} in ${result.quartier}, ${result.ville} (${result.superficie} m², ${result.standing})\nEstimated Price: ${formatMAD(result.estimated_price_mad)} (${formatMAD(result.price_per_m2_mad)}/m²)\nIndicative Range (±10%): ${formatMAD(result.indicative_range_low_mad)} - ${formatMAD(result.indicative_range_high_mad)}`;
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleSave = async () => {
    if (!result) return;
    setSaving(true);
    try {
      await api.post('/predictions/saved', {
        prediction_id: result.id,
        label: `${result.type_bien} ${result.quartier} (${result.superficie}m²)`,
      });
      setSavedMsg('Saved to your Saved Properties.');
      setResult({ ...result, is_saved: true });
      qc.invalidateQueries({ queryKey: ['saved-properties'] });
    } catch (err) {
      setPdfError(extractApiError(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!result) return;
    setPdfError(null);
    try {
      const res = await api.post(`/reports/${result.id}/pdf`, null, { responseType: 'blob' });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${result.reference_code}.pdf`;
      a.click();
      window.URL.revokeObjectURL(url);
      qc.invalidateQueries({ queryKey: ['reports'] });
    } catch (err) {
      setPdfError(extractApiError(err, 'Unable to generate PDF report.'));
    }
  };

  if (metaLoading || !meta) return <LoadingScreen label="Loading CatBoost model metadata..." />;

  const neighborhoods = meta.quartiers_par_ville[ville] || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Property Estimation Engine"
        subtitle={`Powered by ${meta.model_name} (${meta.model_version}) · Dynamic city & neighborhood feature encoding.`}
      />

      {error && (
        <Alert
          tone={error.code === 'quota_exceeded' ? 'warning' : 'error'}
          title={error.code === 'quota_exceeded' ? 'Monthly Estimate Quota Reached' : 'Estimation Error'}
        >
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <span>{error.message}</span>
            {error.code === 'quota_exceeded' && (
              <Link to="/app/subscription">
                <Button size="sm">Upgrade Plan</Button>
              </Link>
            )}
          </div>
        </Alert>
      )}

      <div className="grid gap-6 lg:grid-cols-5">
        {/* Form */}
        <Card className="p-6 lg:col-span-3">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              estimateMutation.mutate();
            }}
            className="space-y-5"
          >
            <div>
              <h2 className="text-sm font-semibold uppercase tracking-wider text-[#2563EB]">
                1. Location &amp; Category
              </h2>
              <div className="mt-3 grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0F172A]">City</label>
                  <select
                    value={ville}
                    onChange={(e) => setVille(e.target.value)}
                    className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  >
                    {meta.villes.map((v) => (
                      <option key={v} value={v}>{v}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0F172A]">Neighborhood</label>
                  <select
                    value={quartier}
                    onChange={(e) => setQuartier(e.target.value)}
                    className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  >
                    {neighborhoods.map((q) => (
                      <option key={q} value={q}>{q}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0F172A]">Property Type</label>
                  <select
                    value={typeBien}
                    onChange={(e) => setTypeBien(e.target.value)}
                    className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  >
                    {meta.types.map((t) => (
                      <option key={t} value={t}>{t}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0F172A]">Standing</label>
                  <select
                    value={standing}
                    onChange={(e) => setStanding(e.target.value)}
                    className="w-full rounded-lg border border-[#E2E8F0] bg-white px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  >
                    {meta.standings.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            <div className="border-t border-[#E2E8F0] pt-4">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-[#2563EB]">
                2. Structural Dimensions
              </h2>
              <div className="mt-3 grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0F172A]">
                    Surface Area (m²)
                  </label>
                  <input
                    type="number"
                    min={15}
                    max={2000}
                    required
                    value={superficie}
                    onChange={(e) => setSuperficie(Number(e.target.value))}
                    className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0F172A]">
                    Floor (0 = Ground Floor)
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={50}
                    required
                    value={etage}
                    onChange={(e) => setEtage(Number(e.target.value))}
                    className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0F172A]">Bedrooms</label>
                  <input
                    type="number"
                    min={1}
                    max={20}
                    required
                    value={nbChambres}
                    onChange={(e) => setNbChambres(Number(e.target.value))}
                    className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-[#0F172A]">Bathrooms</label>
                  <input
                    type="number"
                    min={1}
                    max={15}
                    required
                    value={nbSallesBain}
                    onChange={(e) => setNbSallesBain(Number(e.target.value))}
                    className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  />
                </div>
              </div>
            </div>

            <div className="border-t border-[#E2E8F0] pt-4">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-[#2563EB]">
                3. Amenities
              </h2>
              <div className="mt-3 grid grid-cols-3 gap-3">
                {[
                  { label: 'Parking', checked: parking, set: setParking },
                  { label: 'Elevator', checked: ascenseur, set: setAscenseur },
                  { label: 'Terrace', checked: terrasse, set: setTerrasse },
                ].map((am) => (
                  <label
                    key={am.label}
                    className={`flex cursor-pointer items-center gap-2 rounded-lg border p-3 text-sm font-medium transition-colors ${
                      am.checked
                        ? 'border-[#2563EB] bg-blue-50/70 text-[#2563EB]'
                        : 'border-[#E2E8F0] bg-white text-[#64748B]'
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={am.checked}
                      onChange={(e) => am.set(e.target.checked)}
                      className="rounded border-slate-300 text-[#2563EB]"
                    />
                    {am.label}
                  </label>
                ))}
              </div>
            </div>

            <Button type="submit" loading={estimateMutation.isPending} size="lg" className="w-full">
              <Calculator className="h-4 w-4" />
              Run AI Valuation
            </Button>
          </form>
        </Card>

        {/* Results Panel */}
        <div className="space-y-4 lg:col-span-2">
          {result ? (
            <Card className="overflow-hidden">
              <div className="bg-gradient-to-br from-[#0F172A] to-[#1E3A8A] p-6 text-white">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-blue-200">
                    Estimated Value
                  </span>
                  <Badge tone="blue" className="border-blue-400/30 bg-white/10 text-white">
                    {result.reference_code}
                  </Badge>
                </div>
                <div className="mt-2 text-3xl font-extrabold tracking-tight">
                  {formatMAD(result.estimated_price_mad)}
                </div>
                <div className="mt-1 text-sm text-blue-100">
                  ≈ {formatMAD(result.price_per_m2_mad)} / m²
                </div>

                <div className="mt-5 rounded-lg bg-white/10 p-3 text-xs">
                  <div className="flex items-center justify-between text-blue-100">
                    <span>Indicative Range (±10%, heuristic)</span>
                  </div>
                  <div className="mt-1 font-semibold text-white">
                    {formatMAD(result.indicative_range_low_mad)} – {formatMAD(result.indicative_range_high_mad)}
                  </div>
                </div>
              </div>

              <div className="space-y-4 p-5">
                <div className="flex items-center justify-between rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-3">
                  <div>
                    <div className="text-xs font-medium text-[#64748B]">
                      Indicative Property Score (heuristic)
                    </div>
                    <div className="text-lg font-bold text-[#0F172A]">{result.indicative_score} / 100</div>
                  </div>
                  <Sparkles className="h-5 w-5 text-[#2563EB]" />
                </div>

                {result.comparables && result.comparables.comparable_count > 0 && (
                  <div className="rounded-lg border border-[#E2E8F0] p-3 text-xs">
                    <div className="font-semibold text-[#0F172A]">
                      Historical Listing Comparison ({formatNumber(result.comparables.comparable_count)} listings)
                    </div>
                    <div className="mt-2 grid grid-cols-2 gap-2 text-[#64748B]">
                      <div>
                        Median Price: <strong className="text-[#0F172A]">{formatMAD(result.comparables.median_price_mad)}</strong>
                      </div>
                      <div>
                        Median / m²: <strong className="text-[#0F172A]">{formatMAD(result.comparables.median_price_per_m2_mad)}</strong>
                      </div>
                      <div className="col-span-2">
                        Percentile vs comparable listings: <strong>{result.comparables.price_per_m2_percentile}th</strong>
                      </div>
                    </div>
                  </div>
                )}

                <div className="text-[11px] text-[#64748B]">
                  <div>Model: {result.model_version} · {formatDateTime(result.created_at)}</div>
                  <div className="mt-1 flex items-start gap-1">
                    <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0 text-[#F59E0B]" />
                    <span>Indicative range and score are heuristics; valuation uses historical listing data.</span>
                  </div>
                </div>

                {savedMsg && <Alert tone="success">{savedMsg}</Alert>}
                {pdfError && <Alert tone="error">{pdfError}</Alert>}

                <div className="grid grid-cols-2 gap-2">
                  <Button variant="outline" size="sm" onClick={handleSave} loading={saving}>
                    <Bookmark className="h-3.5 w-3.5" />
                    {result.is_saved ? 'Saved' : 'Save'}
                  </Button>
                  <Button variant="outline" size="sm" onClick={handleDownloadPdf}>
                    <Download className="h-3.5 w-3.5" />
                    Export PDF
                  </Button>
                  <Button variant="outline" size="sm" onClick={handleCopy}>
                    {copied ? <Check className="h-3.5 w-3.5 text-[#059669]" /> : <Copy className="h-3.5 w-3.5" />}
                    {copied ? 'Copied' : 'Copy'}
                  </Button>
                  <Link to="/app/estimates">
                    <Button variant="outline" size="sm" className="w-full">
                      <GitCompare className="h-3.5 w-3.5" />
                      Compare / History
                    </Button>
                  </Link>
                </div>
              </div>
            </Card>
          ) : (
            <Card className="flex min-h-[380px] flex-col items-center justify-center p-8 text-center">
              <div className="mb-3 rounded-full bg-blue-50 p-3 text-[#2563EB]">
                <Calculator className="h-6 w-6" />
              </div>
              <h3 className="text-base font-semibold text-[#0F172A]">Ready for Valuation</h3>
              <p className="mt-1 max-w-xs text-sm text-[#64748B]">
                Configure the property attributes on the left and click <strong>Run AI Valuation</strong> to compute the CatBoost prediction.
              </p>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
};
