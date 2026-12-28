import React from 'react';
import { AlertCircle, CheckCircle2, Info, Loader2 } from 'lucide-react';

export const Badge: React.FC<{
  children: React.ReactNode;
  variant?: 'default' | 'brand' | 'success' | 'warning' | 'danger' | 'neutral';
}> = ({ children, variant = 'default' }) => {
  const styles: Record<string, string> = {
    default: 'bg-slate-100 text-slate-700 dark:bg-[#18181D] dark:text-zinc-200',
    brand: 'bg-[#EAE4FF] text-[#4C3BBF] border border-[#6554D9]/20 dark:bg-violet-500/20 dark:text-violet-200 dark:border-violet-400/30',
    success: 'bg-[#DDF3E8] text-emerald-800 border border-emerald-500/20 dark:bg-emerald-500/20 dark:text-emerald-200 dark:border-emerald-400/30',
    warning: 'bg-[#FFF1C7] text-amber-900 border border-amber-500/25 dark:bg-amber-500/20 dark:text-amber-200 dark:border-amber-400/30',
    danger: 'bg-rose-50 text-rose-700 border border-rose-200 dark:bg-rose-500/20 dark:text-rose-200 dark:border-rose-400/30',
    neutral: 'bg-[#F2F0EC] text-[#626575] border border-slate-200 dark:bg-[#18181D] dark:text-zinc-400 dark:border-white/10',
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${styles[variant]}`}>
      {children}
    </span>
  );
};

export const Spinner: React.FC<{ label?: string }> = ({ label = 'Loading...' }) => (
  <div className="flex flex-col items-center justify-center py-12 text-[#626575] dark:text-[#A8B4CA]">
    <Loader2 className="h-7 w-7 animate-spin text-[#6554D9] dark:text-[#A78BFA] mb-2" />
    <p className="text-sm">{label}</p>
  </div>
);

export const AlertBanner: React.FC<{
  type?: 'error' | 'warning' | 'success' | 'info';
  title?: string;
  message: string;
}> = ({ type = 'info', title, message }) => {
  const styles = {
    error: 'bg-rose-50 border-rose-200 text-rose-800 dark:bg-rose-950/50 dark:border-rose-500/30 dark:text-rose-200',
    warning: 'bg-[#FFF1C7]/80 border-amber-300/70 text-amber-950 dark:bg-amber-950/40 dark:border-amber-500/30 dark:text-amber-200',
    success: 'bg-[#DDF3E8] border-emerald-300/70 text-emerald-900 dark:bg-emerald-950/40 dark:border-emerald-500/30 dark:text-emerald-200',
    info: 'bg-[#EAE4FF]/70 border-[#6554D9]/25 text-[#20212B] dark:bg-violet-950/40 dark:border-violet-500/30 dark:text-violet-100',
  };
  const Icon = type === 'success' ? CheckCircle2 : type === 'info' ? Info : AlertCircle;
  return (
    <div className={`flex items-start gap-3 rounded-2xl border px-4 py-3 text-sm ${styles[type]}`} role="alert">
      <Icon className="h-4 w-4 mt-0.5 shrink-0" />
      <div>
        {title && <p className="font-semibold mb-0.5">{title}</p>}
        <p>{message}</p>
      </div>
    </div>
  );
};

export const EmptyState: React.FC<{
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}> = ({ icon, title, description, action }) => (
  <div className="card p-10 text-center flex flex-col items-center justify-center">
    {icon && (
      <div className="mb-3 rounded-2xl bg-[#EAE4FF] text-[#6554D9] dark:bg-violet-500/20 dark:text-violet-300 p-3.5">
        {icon}
      </div>
    )}
    <h3 className="text-base font-semibold text-[#20212B] dark:text-[#F1F5FF] mb-1">{title}</h3>
    <p className="text-sm text-[#626575] dark:text-[#A8B4CA] max-w-md mb-4">{description}</p>
    {action}
  </div>
);

export const ProgressBar: React.FC<{ value: number; colorClass?: string; showLabel?: boolean }> = ({
  value,
  colorClass = 'bg-[#6554D9] dark:bg-[#A78BFA]',
  showLabel = false,
}) => {
  const clamped = Math.min(100, Math.max(0, value));
  return (
    <div className="w-full">
      <div className="h-2 w-full rounded-full bg-slate-200 dark:bg-[#18181D] overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-300 ${colorClass}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
      {showLabel && <span className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-1 block">{clamped.toFixed(0)}%</span>}
    </div>
  );
};

export const PageHeader: React.FC<{
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, actions }) => (
  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
    <div className="min-w-0">
      <h1 className="text-xl sm:text-2xl font-bold text-[#20212B] dark:text-[#F1F5FF] tracking-tight break-words">{title}</h1>
      {subtitle && <p className="text-sm text-[#626575] dark:text-[#A8B4CA] mt-1">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2 sm:shrink-0">{actions}</div>}
  </div>
);

export function formatDuration(seconds?: number | null): string {
  if (!seconds) return 'N/A';
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  if (hrs > 0) return `${hrs}h ${mins}m`;
  return `${mins} min`;
}
