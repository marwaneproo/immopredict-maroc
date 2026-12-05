import React from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bookmark, Trash2 } from 'lucide-react';
import { api } from '@/services/api';
import { formatDate, formatMAD } from '@/lib/format';
import { Button, Card, EmptyState, LoadingScreen, PageHeader } from '@/components/ui/Components';
import type { SavedProperty } from '@/types/api';

export const SavedPropertiesPage: React.FC = () => {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery<SavedProperty[]>({
    queryKey: ['saved-properties'],
    queryFn: async () => (await api.get('/predictions/saved/list')).data,
  });

  const removeMut = useMutation({
    mutationFn: async (id: string) => api.delete(`/predictions/saved/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['saved-properties'] }),
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Saved Properties" subtitle="Your bookmarked property valuations for quick follow-up." />
      {isLoading ? (
        <LoadingScreen label="Loading saved properties..." />
      ) : !data?.length ? (
        <EmptyState
          icon={<Bookmark className="h-6 w-6" />}
          title="No saved properties"
          description="Bookmark any estimate from the AI Estimator to track it here."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {data.map((item) => (
            <Card key={item.id} className="flex flex-col justify-between p-5">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-semibold text-[#0F172A]">{item.label}</h3>
                  <Button variant="ghost" size="sm" onClick={() => removeMut.mutate(item.id)}>
                    <Trash2 className="h-4 w-4 text-red-600" />
                  </Button>
                </div>
                <p className="mt-1 text-xs text-[#64748B]">
                  {item.prediction.ville} · {item.prediction.quartier} · {item.prediction.superficie} m²
                </p>
                <div className="mt-4 text-2xl font-bold text-[#2563EB]">
                  {formatMAD(item.prediction.estimated_price_mad)}
                </div>
                <div className="text-xs text-[#64748B]">
                  {formatMAD(item.prediction.price_per_m2_mad)} / m²
                </div>
              </div>
              <div className="mt-4 border-t border-[#E2E8F0] pt-3 text-xs text-[#64748B]">
                Ref: {item.prediction.reference_code} · Saved {formatDate(item.created_at)}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};
