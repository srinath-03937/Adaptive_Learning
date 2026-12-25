import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { CheckCircle2, GraduationCap } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { extractApiError } from '../services/apiClient';
import { AlertBanner } from '../components/ui';

const registerSchema = z.object({
  full_name: z.string().min(2, 'Enter your full name'),
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  preferred_language: z.enum(['English', 'Telugu']),
  education_level: z.string().optional(),
});
type RegisterForm = z.infer<typeof registerSchema>;

export const RegisterPage: React.FC = () => {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: { preferred_language: 'English' },
  });

  const onSubmit = async (values: RegisterForm) => {
    setError(null);
    try {
      await registerUser(values);
      navigate('/courses');
    } catch (err) {
      setError(extractApiError(err, 'Registration failed. Please try again.'));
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
              Start learning smarter in 2 minutes.
            </h2>
            <ul className="space-y-2.5 text-sm text-slate-300">
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Search &amp; learn any course or exam</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> English &amp; Telugu explanations</li>
              <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Structured notes, flashcards &amp; quizzes</li>
            </ul>
          </div>
          <p className="text-xs text-slate-500">Adaptive Learning &amp; Intelligent Education Platform</p>
        </div>

        <div className="p-8 sm:p-10">
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-slate-900">Create account</h1>
            <p className="text-sm text-slate-500 mt-1">Set up your adaptive learning profile</p>
          </div>

          {error && (
            <div className="mb-4">
              <AlertBanner type="error" message={error} />
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <div>
              <label htmlFor="full_name" className="block text-sm font-medium text-slate-700 mb-1">Full name</label>
              <input id="full_name" className="input-field" placeholder="Srinivas Rao" {...register('full_name')} />
              {errors.full_name && <p className="text-xs text-rose-600 mt-1">{errors.full_name.message}</p>}
            </div>

            <div>
              <label htmlFor="reg_email" className="block text-sm font-medium text-slate-700 mb-1">Email address</label>
              <input id="reg_email" type="email" className="input-field" placeholder="you@example.com" {...register('email')} />
              {errors.email && <p className="text-xs text-rose-600 mt-1">{errors.email.message}</p>}
            </div>

            <div>
              <label htmlFor="reg_password" className="block text-sm font-medium text-slate-700 mb-1">Password</label>
              <input id="reg_password" type="password" className="input-field" placeholder="At least 8 characters" {...register('password')} />
              {errors.password && <p className="text-xs text-rose-600 mt-1">{errors.password.message}</p>}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="lang" className="block text-sm font-medium text-slate-700 mb-1">Language</label>
                <select id="lang" className="input-field" {...register('preferred_language')}>
                  <option value="English">English</option>
                  <option value="Telugu">Telugu</option>
                </select>
              </div>
              <div>
                <label htmlFor="edu" className="block text-sm font-medium text-slate-700 mb-1">Level (optional)</label>
                <input id="edu" className="input-field" placeholder="Undergraduate" {...register('education_level')} />
              </div>
            </div>

            <button type="submit" className="btn-primary w-full py-2.5" disabled={isSubmitting}>
              {isSubmitting ? 'Creating account...' : 'Create Account'}
            </button>
          </form>

          <p className="text-center text-sm text-slate-600 mt-6">
            Already have an account?{' '}
            <Link to="/login" className="text-brand-600 font-semibold hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
