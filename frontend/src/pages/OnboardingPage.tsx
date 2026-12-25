import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Compass, Loader2, Sparkles } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { useAuth } from '../hooks/useAuth';
import { Roadmap } from '../types';
import { AlertBanner } from '../components/ui';

function defaultTargetDate(): string {
  const d = new Date();
  d.setDate(d.getDate() + 45);
  return d.toISOString().split('T')[0];
}

const PROFICIENCY_OPTIONS = [
  { value: 'Complete Beginner', label: 'Complete Beginner', desc: 'I have no prior knowledge.' },
  { value: 'Beginner', label: 'Beginner', desc: 'I understand basic concepts.' },
  { value: 'Intermediate', label: 'Intermediate', desc: 'I know the fundamentals and have some practical experience.' },
  { value: 'Advanced', label: 'Advanced', desc: 'I have strong knowledge and want to develop advanced skills.' },
] as const;

const OBJECTIVE_OPTIONS = [
  'Learn from scratch',
  'Academic preparation',
  'Interview and placement preparation',
  'Competitive examination preparation',
  'Build practical projects',
  'Professional skill development',
  'Advanced specialization',
  'Custom goal',
];

export const OnboardingPage: React.FC = () => {
  const navigate = useNavigate();
  const { refreshProfile } = useAuth();

  const [step, setStep] = useState(1);
  const [courseTitle, setCourseTitle] = useState('');
  const [skillLevel, setSkillLevel] = useState<'Complete Beginner' | 'Beginner' | 'Intermediate' | 'Advanced'>('Beginner');
  const [objective, setObjective] = useState('Learn from scratch');
  const [goalDescription, setGoalDescription] = useState('');
  const [hoursPerDay, setHoursPerDay] = useState(1.5);
  const [daysPerWeek, setDaysPerWeek] = useState(5);
  const [language, setLanguage] = useState<'English' | 'Telugu'>('English');
  const [hasDeadline, setHasDeadline] = useState(true);
  const [targetDate, setTargetDate] = useState(defaultTargetDate());

  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async () => {
    setError(null);
    setGenerating(true);
    try {
      const dailyMinutes = Math.max(15, Math.min(720, Math.round(hoursPerDay * 60)));
      const { data: roadmap } = await apiClient.post<Roadmap>('/roadmaps/generate', {
        course_title: courseTitle.trim(),
        skill_level: skillLevel,
        preferred_language: language,
        learning_objective: objective,
        goal_description: goalDescription.trim() || undefined,
        daily_study_minutes: dailyMinutes,
        days_per_week: daysPerWeek,
        target_completion_date: hasDeadline ? targetDate : null,
      });
      await apiClient.post('/profile/onboarding', {
        selected_course_id: roadmap.course_id,
        skill_level: skillLevel,
        preferred_language: language,
        daily_study_minutes: dailyMinutes,
        days_per_week: daysPerWeek,
        target_completion_date: hasDeadline ? targetDate : null,
        learning_objective: objective,
      });
      await refreshProfile();
      navigate('/roadmap');
    } catch (err) {
      setError(extractApiError(err, 'Failed to generate roadmap with Gemini AI. Please verify GEMINI_API_KEY and retry.'));
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <div className="mb-8 text-center">
        <div className="inline-flex h-12 w-12 rounded-2xl bg-brand-50 text-brand-600 items-center justify-center mb-3">
          <Compass className="h-6 w-6" />
        </div>
        <h1 className="text-2xl font-bold text-slate-900">Create Learning Roadmap</h1>
        <p className="text-sm text-slate-500 mt-1">
          Step {step} of 6 — Gemini AI builds a tailored curriculum and realistic study schedule for any course.
        </p>
        <div className="mt-4 flex gap-1.5 max-w-xs mx-auto">
          {[1, 2, 3, 4, 5, 6].map((n) => (
            <div key={n} className={`h-1.5 flex-1 rounded-full ${n <= step ? 'bg-brand-600' : 'bg-slate-200'}`} />
          ))}
        </div>
      </div>

      {error && (
        <div className="mb-4 space-y-2">
          <AlertBanner type="error" message={error} />
        </div>
      )}

      <div className="card p-6 sm:p-8 space-y-6">
        {step === 1 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-slate-900">What would you like to learn?</h2>
            <p className="text-sm text-slate-500">
              Enter any subject, programming stack, certification, or exam (e.g., Machine Learning, Full Stack Web Development, Digital Marketing, Cybersecurity, Mathematics).
            </p>
            <input
              className="input-field"
              placeholder="Enter any course or subject..."
              value={courseTitle}
              onChange={(e) => setCourseTitle(e.target.value)}
              autoFocus
            />
          </div>
        )}

        {step === 2 && (
          <div className="space-y-3">
            <h2 className="text-lg font-bold text-slate-900">What is your current proficiency level in this subject?</h2>
            {PROFICIENCY_OPTIONS.map((opt) => (
              <button
                type="button"
                key={opt.value}
                onClick={() => setSkillLevel(opt.value)}
                className={`w-full text-left p-4 rounded-xl border transition ${
                  skillLevel === opt.value
                    ? 'border-brand-600 bg-brand-50/60 ring-1 ring-brand-600'
                    : 'border-slate-200 hover:border-slate-300'
                }`}
              >
                <p className="font-semibold text-sm text-slate-900">{opt.label}</p>
                <p className="text-xs text-slate-500 mt-0.5">{opt.desc}</p>
              </button>
            ))}
          </div>
        )}

        {step === 3 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-slate-900">What is your primary learning goal?</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              {OBJECTIVE_OPTIONS.map((obj) => (
                <button
                  type="button"
                  key={obj}
                  onClick={() => setObjective(obj)}
                  className={`text-left p-3 rounded-xl border text-sm font-medium transition ${
                    objective === obj
                      ? 'border-brand-600 bg-brand-50 text-brand-900'
                      : 'border-slate-200 hover:border-slate-300 text-slate-700'
                  }`}
                >
                  {obj}
                </button>
              ))}
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Optional goal description</label>
              <textarea
                rows={2}
                className="input-field"
                placeholder="Any specific focus areas, projects, or exam syllabus details..."
                value={goalDescription}
                onChange={(e) => setGoalDescription(e.target.value)}
              />
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-slate-900">How much time can you study?</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Hours available per day</label>
                <input
                  type="number"
                  step="0.5"
                  min="0.5"
                  max="12"
                  className="input-field"
                  value={hoursPerDay}
                  onChange={(e) => setHoursPerDay(Number(e.target.value))}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Days available per week</label>
                <select className="input-field" value={daysPerWeek} onChange={(e) => setDaysPerWeek(Number(e.target.value))}>
                  {[1, 2, 3, 4, 5, 6, 7].map((d) => (
                    <option key={d} value={d}>{d} day{d > 1 ? 's' : ''} / week</option>
                  ))}
                </select>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Preferred explanation language</label>
              <select className="input-field" value={language} onChange={(e) => setLanguage(e.target.value as 'English' | 'Telugu')}>
                <option value="English">English</option>
                <option value="Telugu">Telugu</option>
              </select>
            </div>
          </div>
        )}

        {step === 5 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-slate-900">Select your target completion date</h2>
            <div className="flex flex-col gap-3">
              <label className="flex items-center gap-2.5 text-sm font-medium text-slate-800 cursor-pointer">
                <input type="radio" checked={hasDeadline} onChange={() => setHasDeadline(true)} />
                Set a target completion date
              </label>
              {hasDeadline && (
                <input
                  type="date"
                  className="input-field max-w-xs"
                  value={targetDate}
                  min={new Date().toISOString().split('T')[0]}
                  onChange={(e) => setTargetDate(e.target.value)}
                />
              )}
              <label className="flex items-center gap-2.5 text-sm font-medium text-slate-800 cursor-pointer">
                <input type="radio" checked={!hasDeadline} onChange={() => setHasDeadline(false)} />
                Open-ended learning plan without a fixed deadline
              </label>
            </div>
          </div>
        )}

        {step === 6 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-brand-600" /> Ready to Generate Your Roadmap
            </h2>
            <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-sm space-y-1.5 text-slate-700">
              <p><strong>Course:</strong> {courseTitle}</p>
              <p><strong>Proficiency:</strong> {skillLevel}</p>
              <p><strong>Objective:</strong> {objective}</p>
              <p><strong>Study Pace:</strong> {hoursPerDay} hrs/day • {daysPerWeek} days/week • {language}</p>
              <p><strong>Deadline:</strong> {hasDeadline ? targetDate : 'Flexible / Open-ended'}</p>
            </div>
            {generating && (
              <div className="flex items-center gap-2.5 text-sm text-brand-700 bg-brand-50 p-3.5 rounded-xl">
                <Loader2 className="h-4 w-4 animate-spin shrink-0" />
                Gemini AI is designing modules, topics, subtopics, and scheduling tasks...
              </div>
            )}
          </div>
        )}

        <div className="flex items-center justify-between pt-4 border-t border-slate-100">
          {step > 1 ? (
            <button type="button" onClick={() => setStep(step - 1)} className="btn-secondary" disabled={generating}>
              <ArrowLeft className="h-4 w-4" /> Back
            </button>
          ) : (
            <div />
          )}

          {step < 6 ? (
            <button
              type="button"
              onClick={() => setStep(step + 1)}
              className="btn-primary"
              disabled={step === 1 && courseTitle.trim().length < 2}
            >
              Continue <ArrowRight className="h-4 w-4" />
            </button>
          ) : (
            <button type="button" onClick={handleGenerate} className="btn-primary" disabled={generating}>
              {generating ? 'Generating with Gemini...' : error ? 'Retry Generation' : 'Generate Roadmap'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
