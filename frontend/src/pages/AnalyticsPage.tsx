import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiClient, extractApiError } from '../services/apiClient';
import { AnalyticsDashboard } from '../types';
import { AlertBanner, PageHeader, Spinner } from '../components/ui';

interface ProgressData {
  quiz_trend: { date: string; quiz: string; score: number }[];
  mastery_breakdown: Record<string, number>;
}

const PIE_COLORS: Record<string, string> = {
  mastered: '#059669',
  developing: '#d97706',
  weak: '#e11d48',
};

export const AnalyticsPage: React.FC = () => {
  const [dash, setDash] = useState<AnalyticsDashboard | null>(null);
  const [prog, setProg] = useState<ProgressData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiClient.get<AnalyticsDashboard>('/analytics/dashboard'),
      apiClient.get<ProgressData>('/analytics/progress'),
    ])
      .then(([dRes, pRes]) => {
        setDash(dRes.data);
        setProg(pRes.data);
      })
      .catch((err) => setError(extractApiError(err, 'Failed to load analytics.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner label="Computing analytics from learning records..." />;
  if (error || !dash || !prog) return <AlertBanner type="error" message={error || 'No analytics data.'} />;

  const pieData = Object.entries(prog.mastery_breakdown)
    .filter(([, val]) => val > 0)
    .map(([name, value]) => ({ name, value }));

  return (
    <div>
      <PageHeader
        title="Learning Analytics"
        subtitle="Computed directly from your recorded study sessions, quiz attempts, and BKT mastery history."
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <h2 className="font-semibold text-slate-900 text-sm mb-4">Quiz Score Trend</h2>
          {prog.quiz_trend.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={prog.quiz_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" fontSize={12} />
                  <YAxis domain={[0, 100]} unit="%" fontSize={12} />
                  <Tooltip />
                  <Line type="monotone" dataKey="score" stroke="#4f46e5" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-16 text-center">Complete quizzes to chart score progression.</p>
          )}
        </div>

        <div className="card p-6">
          <h2 className="font-semibold text-slate-900 text-sm mb-4">Topic Mastery Breakdown</h2>
          {pieData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} label>
                    {pieData.map((entry) => (
                      <Cell key={entry.name} fill={PIE_COLORS[entry.name] || '#64748b'} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-16 text-center">No mastery records available yet.</p>
          )}
        </div>

        <div className="card p-6 lg:col-span-2">
          <h2 className="font-semibold text-slate-900 text-sm mb-4">Topic-wise Mastery Probability (%)</h2>
          {dash.topic_mastery.length > 0 ? (
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dash.topic_mastery}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="topic_title" fontSize={11} />
                  <YAxis domain={[0, 100]} unit="%" fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="mastery_pct" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-12 text-center">Attempt topic quizzes to populate mastery bars.</p>
          )}
        </div>
      </div>
    </div>
  );
};
