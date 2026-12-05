import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider } from '@/contexts/AuthContext';
import { AdminRoute, ProtectedRoute } from '@/components/ProtectedRoute';
import { AppLayout } from '@/layouts/AppLayout';
import { LandingPage } from '@/pages/LandingPage';
import { LoginPage } from '@/pages/auth/LoginPage';
import { RegisterPage } from '@/pages/auth/RegisterPage';
import { ResetPasswordPage } from '@/pages/auth/ResetPasswordPage';
import { OverviewPage } from '@/pages/app/OverviewPage';
import { EstimatorPage } from '@/pages/app/EstimatorPage';
import { MarketIntelligencePage } from '@/pages/app/MarketIntelligencePage';
import { MyEstimatesPage } from '@/pages/app/MyEstimatesPage';
import { SavedPropertiesPage } from '@/pages/app/SavedPropertiesPage';
import { ReportsPage } from '@/pages/app/ReportsPage';
import { SubscriptionPage } from '@/pages/app/SubscriptionPage';
import { BillingPage } from '@/pages/app/BillingPage';
import { SettingsPage } from '@/pages/app/SettingsPage';
import { SupportPage } from '@/pages/app/SupportPage';
import { AdminPage } from '@/pages/app/AdminPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/app" element={<AppLayout />}>
          <Route index element={<Navigate to="/app/overview" replace />} />
          <Route path="overview" element={<OverviewPage />} />
          <Route path="estimator" element={<EstimatorPage />} />
          <Route path="market" element={<MarketIntelligencePage />} />
          <Route path="estimates" element={<MyEstimatesPage />} />
          <Route path="saved" element={<SavedPropertiesPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="subscription" element={<SubscriptionPage />} />
          <Route path="billing" element={<BillingPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="support" element={<SupportPage />} />

          <Route element={<AdminRoute />}>
            <Route path="admin" element={<AdminPage />} />
          </Route>
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
