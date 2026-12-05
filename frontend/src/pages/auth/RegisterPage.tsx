import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Building2, CheckCircle2 } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { api } from '@/services/api';
import { extractApiError } from '@/lib/format';
import { Alert, Button, Card } from '@/components/ui/Components';

const schema = z.object({
  full_name: z.string().min(2, 'Full name is required'),
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(8, 'Minimum 8 characters required'),
  company: z.string().optional(),
  phone: z.string().optional(),
});

type FormValues = z.infer<typeof schema>;

export const RegisterPage: React.FC = () => {
  const { register: registerUser, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: FormValues) => {
    setError(null);
    try {
      const resp = await registerUser(values);
      if (resp.dev_verification_token) {
        setDevToken(resp.dev_verification_token);
      } else {
        navigate('/app/overview');
      }
    } catch (err) {
      setError(extractApiError(err, 'Registration failed.'));
    }
  };

  const handleVerifyDev = async () => {
    if (!devToken) return;
    setVerifying(true);
    try {
      await api.post('/auth/verify-email', { token: devToken });
      await refreshUser();
      navigate('/app/overview');
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F8FAFC] px-4 py-12">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center">
          <Link to="/" className="inline-flex items-center gap-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#2563EB] text-white">
              <Building2 className="h-5 w-5" />
            </div>
            <span className="text-xl font-bold text-[#0F172A]">ImmoPredict Maroc</span>
          </Link>
          <h1 className="mt-4 text-2xl font-bold text-[#0F172A]">Create your free account</h1>
          <p className="mt-1 text-sm text-[#64748B]">
            Includes 3 AI property estimates per month on the Free plan
          </p>
        </div>

        <Card className="p-6">
          {error && <Alert tone="error" className="mb-4">{error}</Alert>}

          {devToken ? (
            <div className="space-y-4">
              <Alert tone="success" title="Account created">
                <div className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#059669]" />
                  <span>
                    Verify your email to complete onboarding. In development mode, you can verify immediately below.
                  </span>
                </div>
              </Alert>
              <Button onClick={handleVerifyDev} loading={verifying} className="w-full">
                Verify Email &amp; Enter Dashboard
              </Button>
              <Button variant="outline" onClick={() => navigate('/app/overview')} className="w-full">
                Skip to Dashboard
              </Button>
            </div>
          ) : (
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div>
                <label className="mb-1 block text-sm font-medium">Full Name</label>
                <input
                  type="text"
                  {...register('full_name')}
                  placeholder="Youssef El Amrani"
                  className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                />
                {errors.full_name && <p className="mt-1 text-xs text-red-600">{errors.full_name.message}</p>}
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium">Email</label>
                <input
                  type="email"
                  {...register('email')}
                  placeholder="youssef@immobiliere.ma"
                  className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                />
                {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-sm font-medium">Company (optional)</label>
                  <input
                    type="text"
                    {...register('company')}
                    placeholder="Atlas Realty"
                    className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-sm font-medium">Phone (optional)</label>
                  <input
                    type="text"
                    {...register('phone')}
                    placeholder="+212 6..."
                    className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium">Password</label>
                <input
                  type="password"
                  {...register('password')}
                  placeholder="At least 8 characters"
                  className="w-full rounded-lg border border-[#E2E8F0] px-3 py-2 text-sm focus:border-[#2563EB] focus:outline-none"
                />
                {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
              </div>

              <Button type="submit" loading={isSubmitting} className="w-full">
                Create Free Account
              </Button>
            </form>
          )}

          <div className="mt-5 border-t border-[#E2E8F0] pt-4 text-center text-sm text-[#64748B]">
            Already registered?{' '}
            <Link to="/login" className="font-semibold text-[#2563EB] hover:underline">
              Sign in
            </Link>
          </div>
        </Card>
      </div>
    </div>
  );
};
