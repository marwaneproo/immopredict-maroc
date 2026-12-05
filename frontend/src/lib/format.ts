export function formatMAD(value: number | undefined | null): string {
  if (value === undefined || value === null || Number.isNaN(value)) return '—';
  return `${Math.round(value).toLocaleString('fr-MA')} MAD`;
}

export function formatNumber(value: number | undefined | null): string {
  if (value === undefined || value === null || Number.isNaN(value)) return '—';
  return Math.round(value).toLocaleString('fr-MA');
}

export function formatDate(iso?: string | null): string {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleDateString('en-GB', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  } catch {
    return iso;
  }
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString('en-GB', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return iso;
  }
}

export function extractApiError(err: unknown, fallback = 'An unexpected error occurred.'): string {
  const anyErr = err as { response?: { data?: { detail?: string; code?: string } }; message?: string };
  if (anyErr?.response?.data?.detail) {
    return anyErr.response.data.detail;
  }
  if (anyErr?.message) return anyErr.message;
  return fallback;
}
