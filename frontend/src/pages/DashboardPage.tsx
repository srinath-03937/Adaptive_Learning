import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Brain,
  CheckCircle2,
  Clock,
  Flame,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiClient, extractApiError } from '../services/apiClient';
import { useAuth } from '../hooks/useAuth';
import { useTheme } from '../hooks/useTheme';
import { AnalyticsDashboard } from '../types';
import { AlertBanner, Badge, PageHeader, ProgressBar, Spinner } from '../components/ui';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const { resolvedTheme } = useTheme();
  const [data, setData] = useState<AnalyticsDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiClient
      .get<AnalyticsDashboard>('/analytics/dashboard')
      .then((res) => setData(res.data))
      .catch((err) => setError(extractApiError(err, 'Unable to load dashboard.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner label="Loading your learning dashboard..." />;
  if (error || !data) return <AlertBanner type="error" message={error || 'No dashboard data available.'} />;

  const barColor = resolvedTheme === 'dark' ? '#A78BFA' : '#6554D9';

  return (
    <div>
      <PageHeader
        title={`Welcome back, ${user?.full_name?.split(' ')[0] || 'Learner'}`}
        subtitle="Your live progress, adaptive recommendations, and study priorities."
        actions={
          <Link to="/roadmap" className="btn-primary">
            View Roadmap <ArrowRight className="h-4 w-4" />
          </Link>
        }
      />

      {/* Hero Bento Action Card */}
      <div className="bento-lavender p-6 mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3.5">
          <div className="h-11 w-11 rounded-2xl bg-[#6554D9] dark:bg-[#7C5CFA] text-white flex items-center justify-center shrink-0 shadow-sm">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-[#4C3BBF] dark:text-violet-300 mb-0.5">
              Recommended Next Action
            </p>
            <p className="text-sm sm:text-base font-semibold">{data.recommended_next_action}</p>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2 sm:shrink-0">
          <Link to="/assessments" className="btn-secondary text-xs py-2">Take Quiz</Link>
          <Link to="/rag" className="btn-primary text-xs py-2">Open Exam Prep (RAG)</Link>
        </div>
      </div>

      {/* Bento KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5 mb-6">
        <div className="bento-mint p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-emerald-900 dark:text-emerald-200">Course Completion</span>
            <div className="h-8 w-8 rounded-xl bg-white/80 dark:bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 flex items-center justify-center">
              <CheckCircle2 className="h-4 w-4" />
            </div>
          </div>
          <p className="text-2xl font-extrabold">{data.overall_completion_pct}%</p>
          <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-1">
            {data.topics_completed} completed • {data.topics_pending} pending
          </p>
          <div className="mt-3">
            <ProgressBar value={data.overall_completion_pct} colorClass="bg-emerald-600 dark:bg-emerald-400" />
          </div>
        </div>

        <div className="card-interactive p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-[#626575] dark:text-[#A8B4CA]">Weekly Study Time</span>
            <div className="h-8 w-8 rounded-xl bg-[#EAE4FF] dark:bg-violet-500/20 text-[#6554D9] dark:text-violet-300 flex items-center justify-center">
              <Clock className="h-4 w-4" />
            </div>
          </div>
          <p className="text-2xl font-extrabold">{data.weekly_study_minutes} min</p>
          <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-1">
            Total: {data.total_study_minutes} min • Consistency: {data.learning_consistency_pct}%
          </p>
        </div>

        <div className="bento-peach p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-orange-900 dark:text-orange-200">Predicted Performance</span>
            <div className="h-8 w-8 rounded-xl bg-white/80 dark:bg-cyan-500/20 text-orange-600 dark:text-cyan-300 flex items-center justify-center">
              <TrendingUp className="h-4 w-4" />
            </div>
          </div>
          {data.prediction_available && data.predicted_score !== null && data.predicted_score !== undefined ? (
            <>
              <p className="text-2xl font-extrabold">{data.predicted_score}%</p>
              <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-1">
                {data.has_demo_data ? 'Demo-trained XGBoost' : 'XGBoost estimate'}
              </p>
            </>
          ) : (
            <>
              <p className="text-lg font-bold">Not ready yet</p>
              <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-1">Take a quiz to generate estimate</p>
            </>
          )}
        </div>

        <div className="bento-butter p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-semibold text-amber-900 dark:text-amber-200">Completion Risk</span>
            <div className="h-8 w-8 rounded-xl bg-white/80 dark:bg-amber-500/20 text-amber-700 dark:text-amber-300 flex items-center justify-center">
              <AlertTriangle className="h-4 w-4" />
            </div>
          </div>
          {data.completion_risk_level ? (
            <div className="mt-1">
              <Badge
                variant={
                  data.completion_risk_level === 'high'
                    ? 'danger'
                    : data.completion_risk_level === 'medium'
                    ? 'warning'
                    : 'success'
                }
              >
                {data.completion_risk_level.toUpperCase()} RISK
              </Badge>
              <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-2">
                {Math.round((data.completion_risk_probability || 0) * 100)}% probability
              </p>
            </div>
          ) : (
            <>
              <p className="text-lg font-bold">Pending</p>
              <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-1">Updates after quiz/session activity</p>
            </>
          )}
        </div>
      </div>

      {/* Asymmetric Bento Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card p-6">
          <h2 className="text-base font-bold mb-4 flex items-center gap-2">
            <Flame className="h-4 w-4 text-[#6554D9] dark:text-[#A78BFA]" /> Daily Study Activity (Last 7 Days)
          </h2>
          {data.daily_activity.some((d) => d.minutes > 0) ? (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.daily_activity}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.2)" />
                  <XAxis dataKey="date" tickFormatter={(v: string) => v.slice(5)} fontSize={12} />
                  <YAxis fontSize={12} unit="m" />
                  <Tooltip />
                  <Bar dataKey="minutes" fill={barColor} radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-48 flex items-center justify-center text-sm text-[#626575] dark:text-[#A8B4CA] bg-slate-50 rounded-2xl border border-dashed border-slate-200">
              No study sessions logged this week yet. Log time from your roadmap to track activity.
            </div>
          )}
        </div>

        <div className="card p-6">
          <h2 className="text-base font-bold mb-3 flex items-center gap-2">
            <Brain className="h-4 w-4 text-rose-500" /> Weak Topics to Revise
          </h2>
          {data.weak_topics.length === 0 ? (
            <p className="text-sm text-[#626575] dark:text-[#A8B4CA] py-8 text-center">
              No weak topics flagged yet. Complete quizzes so BKT can estimate topic mastery.
            </p>
          ) : (
            <div className="space-y-3">
              {data.weak_topics.map((wt) => (
                <div key={wt.topic_id} className="p-3.5 rounded-2xl bg-rose-50/70 dark:bg-rose-500/10 border border-rose-200/70 dark:border-rose-400/20">
                  <div className="flex justify-between text-sm font-semibold mb-1.5">
                    <span className="truncate">{wt.topic_title}</span>
                    <span className="text-rose-700 dark:text-rose-300">{wt.mastery_pct}%</span>
                  </div>
                  <ProgressBar value={wt.mastery_pct} colorClass="bg-rose-500" />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-2 card p-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-base font-bold flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[#6554D9] dark:text-[#A78BFA]" /> Upcoming Study Tasks
            </h2>
            <Link to="/roadmap" className="text-xs font-semibold text-[#6554D9] dark:text-[#A78BFA] hover:underline">
              Open full roadmap
            </Link>
          </div>
          {data.upcoming_tasks.length === 0 ? (
            <p className="text-sm text-[#626575] dark:text-[#A8B4CA] py-4">
              No active roadmap tasks yet. Create a roadmap to see your upcoming tasks.
            </p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.upcoming_tasks.map((t) => (
                <div key={t.id} className="py-3.5 flex items-center justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold">{t.title}</p>
                    <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-0.5">
                      {t.scheduled_date} • {t.estimated_minutes} min • {t.task_type}
                    </p>
                  </div>
                  <Badge variant={t.status === 'overdue' ? 'danger' : t.priority === 1 ? 'warning' : 'neutral'}>
                    {t.status === 'overdue' ? 'Overdue' : `P${t.priority}`}
                  </Badge>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card p-6">
          <h2 className="text-base font-bold mb-3">Recent Activity</h2>
          {data.recent_activity.length === 0 ? (
            <p className="text-sm text-[#626575] dark:text-[#A8B4CA] py-4">Your recent quizzes and study sessions will appear here.</p>
          ) : (
            <div className="space-y-3">
              {data.recent_activity.map((act, i) => (
                <div key={i} className="flex items-start gap-2.5 text-sm">
                  <div className="h-2 w-2 rounded-full bg-[#6554D9] dark:bg-[#67E8F9] mt-2 shrink-0" />
                  <div>
                    <p className="font-semibold">{act.title}</p>
                    <p className="text-xs text-[#626575] dark:text-[#A8B4CA]">{act.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
