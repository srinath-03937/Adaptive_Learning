import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { CheckCircle2, GraduationCap } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { extractApiError } from '../services/apiClient';
import { AlertBanner } from '../components/ui';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});
type LoginForm = z.infer<typeof loginSchema>;

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: LoginForm) => {
    setError(null);
    try {
      const resp = await login(values.email, values.password);
      navigate(resp.onboarding_completed ? '/dashboard' : '/courses');
    } catch (err) {
      setError(extractApiError(err, 'Unable to sign in. Please verify your credentials.'));
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl card overflow-hidden grid grid-cols-1 md:grid-cols-2 shadow-elevated">
        <div className="hidden md:flex flex-col justify-between bg-slate-900 text-white p-8">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-brand-600 flex items-center justify-center">
              <GraduationCap className="h-5 w-5" />
            </div>
            <span className="font-display font-bold text-lg">AdaptLearn</span>
          </div>
          <div>
            <h2 className="text-2xl font-bold leading-snug mb-4">
              Your personalized study workspace awaits.
            </h2>
            <ul className="space-y-2.5 text-sm text-slate-300">
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Dynamic feasibility-checked roadmaps</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> BKT mastery &amp; XGBoost insights</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Cited Exam Prep RAG tutor</li>
            </ul>
          </div>
          <p className="text-xs text-slate-500">Adaptive Learning &amp; Intelligent Education Platform</p>
        </div>

        <div className="p-8 sm:p-10">
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-slate-900">Sign in</h1>
            <p className="text-sm text-slate-500 mt-1">Continue your personalized study plan</p>
          </div>

          {error && (
            <div className="mb-4">
              <AlertBanner type="error" message={error} />
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-slate-700 mb-1">
                Email address
              </label>
              <input id="email" type="email" className="input-field" placeholder="you@example.com" {...register('email')} />
              {errors.email && <p className="text-xs text-rose-600 mt-1">{errors.email.message}</p>}
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-slate-700 mb-1">
                Password
              </label>
              <input id="password" type="password" className="input-field" placeholder="••••••••" {...register('password')} />
              {errors.password && <p className="text-xs text-rose-600 mt-1">{errors.password.message}</p>}
            </div>

            <button type="submit" className="btn-primary w-full py-2.5" disabled={isSubmitting}>
              {isSubmitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <p className="text-center text-sm text-slate-600 mt-6">
            New to AdaptLearn?{' '}
            <Link to="/register" className="text-brand-600 font-semibold hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
