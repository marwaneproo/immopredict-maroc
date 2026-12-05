import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '@/contexts/AuthContext';
import { LandingPage } from '@/pages/LandingPage';
import { LoginPage } from '@/pages/auth/LoginPage';
import { RegisterPage } from '@/pages/auth/RegisterPage';

vi.mock('@/services/api', () => ({
  getAccessToken: () => null,
  setAccessToken: vi.fn(),
  api: {
    get: vi.fn((url: string) => {
      if (url === '/market/public-coverage') {
        return Promise.resolve({
          data: {
            dataset_rows: 36973,
            cities_count: 6,
            neighborhoods_count: 60,
            villes: ['Casablanca', 'Rabat', 'Marrakech', 'Tanger', 'Fes', 'Agadir'],
            types: ['Appartement', 'Maison', 'Studio', 'Villa'],
            standings: ['Economique', 'Moyen', 'Haut standing', 'Luxe'],
            years_range: [2020, 2026],
            model_metrics: {
              notebook_test_split: { r2: 0.9794, mape: 8.85 },
              full_dataset_verified: { r2: 0.9769, mae_mad: 388209, rmse_mad: 932164, mape: 8.71 },
            },
            city_comparison: [
              { ville: 'Casablanca', listings: 11326, median_price_mad: 2500000, median_price_per_m2_mad: 21000 },
            ],
            property_type_distribution: [],
            data_disclaimer: 'Historical listing data (2020-2026).',
          },
        });
      }
      if (url === '/billing/plans') {
        return Promise.resolve({
          data: [
            {
              id: '1',
              code: 'FREE',
              name: 'Free',
              description: 'Starter plan',
              price_mad_centimes: 0,
              price_mad: 0,
              monthly_quota: 3,
              features: { analytics_level: 'basic', pdf_export: false },
              is_active: true,
              sort_order: 1,
            },
            {
              id: '2',
              code: 'PRO',
              name: 'Pro',
              description: 'Pro plan',
              price_mad_centimes: 9900,
              price_mad: 99,
              monthly_quota: 100,
              features: { analytics_level: 'advanced', pdf_export: true },
              is_active: true,
              sort_order: 2,
            },
          ],
        });
      }
      return Promise.resolve({ data: {} });
    }),
    post: vi.fn(),
    interceptors: {
      request: { use: vi.fn() },
      response: { use: vi.fn() },
    },
  },
}));

function wrap(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe('ImmoPredict Maroc Frontend', () => {
  it('renders commercial landing page with real coverage and plans', async () => {
    wrap(<LandingPage />);
    expect(screen.getByText('Understand the Moroccan Real Estate Market with AI.')).toBeInTheDocument();
    const matches = await screen.findAllByText(/36.?973/);
    expect(matches.length).toBeGreaterThan(0);
    expect(await screen.findByText('Pro')).toBeInTheDocument();
  });

  it('renders login page form fields', () => {
    wrap(<LoginPage />);
    expect(screen.getByText('Sign in to your account')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('you@agency.ma')).toBeInTheDocument();
  });

  it('renders registration page form fields', () => {
    wrap(<RegisterPage />);
    expect(screen.getByText('Create your free account')).toBeInTheDocument();
    expect(screen.getByText('Create Free Account')).toBeInTheDocument();
  });
});
