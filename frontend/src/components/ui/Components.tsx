import React from 'react';
import { Loader2 } from 'lucide-react';
import { clsx } from 'clsx';

export const Card: React.FC<{
  children: React.ReactNode;
  className?: string;
}> = ({ children, className }) => (
  <div
    className={clsx(
      'rounded-xl border border-[#E2E8F0] bg-white shadow-sm',
      className
    )}
  >
    {children}
  </div>
);

export const Button: React.FC<
  React.ButtonHTMLAttributes<HTMLButtonElement> & {
    variant?: 'primary' | 'secondary' | 'outline' | 'danger' | 'ghost';
    size?: 'sm' | 'md' | 'lg';
    loading?: boolean;
  }
> = ({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled,
  className,
  ...props
}) => {
  const variants = {
    primary: 'bg-[#2563EB] text-white hover:bg-[#1D4ED8] shadow-sm',
    secondary: 'bg-[#0F172A] text-white hover:bg-[#1E293B]',
    outline: 'border border-[#E2E8F0] bg-white text-[#0F172A] hover:bg-[#F8FAFC]',
    danger: 'bg-red-600 text-white hover:bg-red-700',
    ghost: 'text-[#64748B] hover:bg-[#F1F5F9] hover:text-[#0F172A]',
  };
  const sizes = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-6 py-3 text-base',
  };
  return (
    <button
      disabled={disabled || loading}
      className={clsx(
        'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed',
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" />}
      {children}
    </button>
  );
};

export const Badge: React.FC<{
  children: React.ReactNode;
  tone?: 'blue' | 'green' | 'amber' | 'red' | 'slate';
  className?: string;
}> = ({ children, tone = 'slate', className }) => {
  const tones = {
    blue: 'bg-blue-50 text-[#2563EB] border-blue-200',
    green: 'bg-emerald-50 text-[#059669] border-emerald-200',
    amber: 'bg-amber-50 text-amber-700 border-amber-200',
    red: 'bg-red-50 text-red-700 border-red-200',
    slate: 'bg-slate-100 text-[#64748B] border-slate-200',
  };
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium',
        tones[tone],
        className
      )}
    >
      {children}
    </span>
  );
};

export const Alert: React.FC<{
  tone?: 'info' | 'success' | 'warning' | 'error';
  title?: string;
  children: React.ReactNode;
  className?: string;
}> = ({ tone = 'info', title, children, className }) => {
  const tones = {
    info: 'border-blue-200 bg-blue-50/70 text-[#0F172A]',
    success: 'border-emerald-200 bg-emerald-50 text-emerald-950',
    warning: 'border-amber-200 bg-amber-50 text-amber-950',
    error: 'border-red-200 bg-red-50 text-red-900',
  };
  return (
    <div className={clsx('rounded-lg border p-3.5 text-sm', tones[tone], className)}>
      {title && <div className="mb-1 font-semibold">{title}</div>}
      <div>{children}</div>
    </div>
  );
};

export const PageHeader: React.FC<{
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
    <div>
      <h1 className="text-2xl font-bold tracking-tight text-[#0F172A]">{title}</h1>
      {subtitle && <p className="mt-1 text-sm text-[#64748B]">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
  </div>
);

export const EmptyState: React.FC<{
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <Card className="flex flex-col items-center justify-center p-10 text-center">
    <div className="mb-3 rounded-full bg-slate-100 p-3 text-[#64748B]">{icon}</div>
    <h3 className="text-base font-semibold text-[#0F172A]">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-[#64748B]">{description}</p>
    {action && <div className="mt-4">{action}</div>}
  </Card>
);

export const LoadingScreen: React.FC<{ label?: string }> = ({ label = 'Loading...' }) => (
  <div className="flex min-h-[260px] flex-col items-center justify-center gap-2 text-sm text-[#64748B]">
    <Loader2 className="h-6 w-6 animate-spin text-[#2563EB]" />
    <span>{label}</span>
  </div>
);
