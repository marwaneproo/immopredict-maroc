import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { Building2, Lock, Mail } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { extractApiError } from '@/lib/format';
import { Alert, Button, Card } from '@/components/ui/Components';

const schema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

type FormValues = z.infer<typeof schema>;

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: FormValues) => {
    setError(null);
    try {
      const user = await login(values.email, values.password);
      const from = (location.state as { from?: { pathname?: string } })?.from?.pathname;
      navigate(from || (user.role === 'ADMIN' ? '/app/admin' : '/app/overview'), { replace: true });
    } catch (err) {
      setError(extractApiError(err, 'Invalid email or password.'));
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
          <h1 className="mt-4 text-2xl font-bold text-[#0F172A]">Sign in to your account</h1>
          <p className="mt-1 text-sm text-[#64748B]">
            Access AI valuations, market intelligence, and reports
          </p>
        </div>

        <Card className="p-6">
          {error && <Alert tone="error" className="mb-4">{error}</Alert>}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-[#0F172A]">Email</label>
              <div className="relative">
                <Mail className="absolute left-3 top-2.5 h-4 w-4 text-[#64748B]" />
                <input
                  type="email"
                  autoComplete="email"
                  {...register('email')}
                  placeholder="you@agency.ma"
                  className="w-full rounded-lg border border-[#E2E8F0] py-2 pl-9 pr-3 text-sm focus:border-[#2563EB] focus:outline-none"
                />
              </div>
              {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label className="text-sm font-medium text-[#0F172A]">Password</label>
                <Link to="/reset-password" className="text-xs font-medium text-[#2563EB] hover:underline">
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-[#64748B]" />
                <input
                  type="password"
                  autoComplete="current-password"
                  {...register('password')}
                  placeholder="••••••••"
                  className="w-full rounded-lg border border-[#E2E8F0] py-2 pl-9 pr-3 text-sm focus:border-[#2563EB] focus:outline-none"
                />
              </div>
              {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
            </div>

            <Button type="submit" loading={isSubmitting} className="w-full">
              Sign In
            </Button>
          </form>

          <div className="mt-5 border-t border-[#E2E8F0] pt-4 text-center text-sm text-[#64748B]">
            Don&apos;t have an account?{' '}
            <Link to="/register" className="font-semibold text-[#2563EB] hover:underline">
              Start Free
            </Link>
          </div>
        </Card>
      </div>
    </div>
  );
};
