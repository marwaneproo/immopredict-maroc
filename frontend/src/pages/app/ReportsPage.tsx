import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Download, FileText } from 'lucide-react';
import { api } from '@/services/api';
import { formatDateTime } from '@/lib/format';
import { Button, Card, EmptyState, LoadingScreen, PageHeader } from '@/components/ui/Components';
import type { ReportItem } from '@/types/api';

export const ReportsPage: React.FC = () => {
  const { data, isLoading } = useQuery<ReportItem[]>({
    queryKey: ['reports'],
    queryFn: async () => (await api.get('/reports')).data,
  });

  const handleRedownload = async (r: ReportItem) => {
    const res = await api.post(`/reports/${r.prediction_id}/pdf`, null, { responseType: 'blob' });
    const blob = new Blob([res.data], { type: 'application/pdf' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${r.report_number}.pdf`;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <PageHeader title="PDF Reports" subtitle="Generated AI valuation PDF reports linked to your account." />
      {isLoading ? (
        <LoadingScreen label="Loading reports..." />
      ) : !data?.length ? (
        <EmptyState
          icon={<FileText className="h-6 w-6" />}
          title="No PDF reports generated yet"
          description="Export a PDF valuation report from the AI Estimator or My Estimates (available on Pro & Business plans)."
        />
      ) : (
        <Card className="overflow-hidden">
          <table className="w-full text-left text-sm">
            <thead className="bg-[#F8FAFC] text-xs uppercase text-[#64748B]">
              <tr>
                <th className="px-5 py-3">Report Number</th>
                <th className="px-5 py-3">Title</th>
                <th className="px-5 py-3">Size</th>
                <th className="px-5 py-3">Created</th>
                <th className="px-5 py-3 text-right">Download</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E8F0]">
              {data.map((r) => (
                <tr key={r.id}>
                  <td className="px-5 py-3 font-mono text-xs">{r.report_number}</td>
                  <td className="px-5 py-3 font-medium">{r.title}</td>
                  <td className="px-5 py-3 text-xs text-[#64748B]">{Math.round(r.file_size_bytes / 1024)} KB</td>
                  <td className="px-5 py-3 text-xs text-[#64748B]">{formatDateTime(r.created_at)}</td>
                  <td className="px-5 py-3 text-right">
                    <Button variant="outline" size="sm" onClick={() => handleRedownload(r)}>
                      <Download className="h-3.5 w-3.5" />
                      PDF
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
};
