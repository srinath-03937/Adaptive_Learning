import React, { useEffect, useState } from 'react';
import { CheckCircle2, ClipboardCheck, Sparkles, Trash2, XCircle } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { AssessmentHistoryItem, QuizAttemptResult, QuizDetail, QuizSummary } from '../types';
import { AlertBanner, Badge, PageHeader, Spinner } from '../components/ui';

export const AssessmentsPage: React.FC = () => {
  const [quizzes, setQuizzes] = useState<QuizSummary[]>([]);
  const [history, setHistory] = useState<AssessmentHistoryItem[]>([]);
  const [activeQuiz, setActiveQuiz] = useState<QuizDetail | null>(null);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [result, setResult] = useState<QuizAttemptResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = () => {
    setLoading(true);
    Promise.all([
      apiClient.get<QuizSummary[]>('/quizzes'),
      apiClient.get<AssessmentHistoryItem[]>('/assessments/history'),
    ])
      .then(([qRes, hRes]) => {
        setQuizzes(qRes.data);
        setHistory(hRes.data);
      })
      .catch((err) => setError(extractApiError(err, 'Failed to load assessments.')))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const startQuiz = async (quizId: string) => {
    setError(null);
    setResult(null);
    setAnswers({});
    const { data } = await apiClient.get<QuizDetail>(`/quizzes/${quizId}`);
    setActiveQuiz(data);
  };

  const handleSubmit = async () => {
    if (!activeQuiz) return;
    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        answers: activeQuiz.questions.map((q) => ({
          question_id: q.id,
          selected_option_index: answers[q.id] ?? 0,
        })),
        time_spent_seconds: 120,
      };
      const { data } = await apiClient.post<QuizAttemptResult>(`/quizzes/${activeQuiz.id}/submit`, payload);
      setResult(data);
      setActiveQuiz(null);
      loadData();
    } catch (err) {
      setError(extractApiError(err, 'Could not submit quiz.'));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <Spinner label="Loading assessments..." />;

  return (
    <div>
      <PageHeader
        title="Assessments & Quizzes"
        subtitle="Every submission triggers BKT mastery updates, performance prediction, recommendations, and roadmap adaptation."
      />
      {error && <div className="mb-4"><AlertBanner type="error" message={error} /></div>}

      {/* Result Banner */}
      {result && (
        <div className="card p-6 mb-6 border-brand-200 bg-brand-50/20">
          <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
            <div>
              <h2 className="text-lg font-bold text-slate-900">{result.quiz_title} — Results</h2>
              <p className="text-sm text-slate-600">
                Score: <strong>{result.score_percentage}%</strong> ({result.correct_count}/{result.total_questions} correct)
              </p>
            </div>
            {result.updated_mastery !== null && result.updated_mastery !== undefined && (
              <Badge variant={result.mastery_status === 'mastered' ? 'success' : result.mastery_status === 'weak' ? 'danger' : 'warning'}>
                BKT Mastery: {Math.round(result.updated_mastery * 100)}% ({result.mastery_status})
              </Badge>
            )}
          </div>

          {result.adaptive_actions.length > 0 && (
            <div className="rounded-lg bg-white border border-brand-100 p-4 mb-4">
              <p className="text-xs font-semibold text-brand-700 uppercase flex items-center gap-1 mb-2">
                <Sparkles className="h-3.5 w-3.5" /> Adaptive Feedback Loop Executed
              </p>
              <ul className="text-sm text-slate-700 space-y-1">
                {result.adaptive_actions.map((a, i) => <li key={i}>• {a}</li>)}
              </ul>
            </div>
          )}

          <div className="space-y-3">
            {result.reviews.map((rev, idx) => (
              <div key={rev.question_id} className="p-3.5 rounded-lg bg-white border border-slate-200 text-sm">
                <div className="flex items-start gap-2">
                  {rev.is_correct ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600 mt-0.5 shrink-0" />
                  ) : (
                    <XCircle className="h-4 w-4 text-rose-600 mt-0.5 shrink-0" />
                  )}
                  <div>
                    <p className="font-medium text-slate-900">Q{idx + 1}. {rev.prompt}</p>
                    <p className="text-xs text-slate-600 mt-1">{rev.explanation}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Active Quiz Player */}
      {activeQuiz ? (
        <div className="card p-6 space-y-6">
          <div className="flex items-center justify-between border-b border-slate-100 pb-4">
            <div>
              <h2 className="text-lg font-bold text-slate-900">{activeQuiz.title}</h2>
              <p className="text-xs text-slate-500 mt-0.5">{activeQuiz.description}</p>
            </div>
            <button onClick={() => setActiveQuiz(null)} className="btn-secondary text-xs">Cancel</button>
          </div>
          {activeQuiz.questions.map((q, qIdx) => (
            <div key={q.id} className="space-y-2.5">
              <p className="text-sm font-semibold text-slate-900">
                {qIdx + 1}. {q.prompt}
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {q.options.map((opt, oIdx) => {
                  const selected = answers[q.id] === oIdx;
                  return (
                    <button
                      type="button"
                      key={oIdx}
                      onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: oIdx }))}
                      className={`text-left px-4 py-2.5 rounded-lg border text-sm transition ${
                        selected
                          ? 'border-brand-600 bg-brand-50 text-brand-900 font-medium'
                          : 'border-slate-200 hover:border-slate-300 text-slate-700'
                      }`}
                    >
                      {opt}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
          <button onClick={handleSubmit} className="btn-primary px-6 py-2.5" disabled={submitting}>
            {submitting ? 'Submitting & Running Adaptive Engine...' : 'Submit Assessment'}
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 grid grid-cols-1 md:grid-cols-2 gap-4">
            {quizzes.length === 0 ? (
              <div className="md:col-span-2 card p-8 text-center text-sm text-slate-500">
                No quizzes available yet. Start a course or create a roadmap to generate diagnostic checkpoints.
              </div>
            ) : (
              quizzes.map((qz) => (
                <div key={qz.id} className="card p-5 flex flex-col justify-between">
                  <div>
                    <div className="flex items-center gap-2 mb-2">
                      <Badge variant="brand">{qz.difficulty}</Badge>
                      <Badge variant="neutral">{qz.question_count} Questions</Badge>
                    </div>
                    <h3 className="font-semibold text-slate-900 mb-1">{qz.title}</h3>
                    <p className="text-xs text-slate-600 mb-4">{qz.description}</p>
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => startQuiz(qz.id)} className="btn-primary flex-1 text-xs">
                      <ClipboardCheck className="h-3.5 w-3.5" /> Start Quiz
                    </button>
                    <button
                      onClick={async () => {
                        await apiClient.delete(`/quizzes/${qz.id}`);
                        loadData();
                      }}
                      className="btn-secondary text-rose-600 hover:bg-rose-50 px-3"
                      title="Delete quiz"
                      aria-label={`Delete ${qz.title}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="card p-5">
            <h2 className="font-semibold text-slate-900 text-sm mb-3">Attempt History</h2>
            {history.length === 0 ? (
              <p className="text-xs text-slate-500 py-4">No quizzes attempted yet.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {history.slice(0, 8).map((h) => (
                  <div key={h.id} className="py-2.5 flex items-center justify-between gap-2 text-xs">
                    <div className="min-w-0 pr-2">
                      <p className="font-medium text-slate-800 truncate">{h.quiz_title}</p>
                      <p className="text-slate-500">{h.correct_count}/{h.total_questions} correct</p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <Badge variant={h.score_percentage >= 75 ? 'success' : h.score_percentage >= 50 ? 'warning' : 'danger'}>
                        {h.score_percentage}%
                      </Badge>
                      <button
                        onClick={async () => {
                          await apiClient.delete(`/assessments/history/${h.id}`);
                          loadData();
                        }}
                        className="text-slate-400 hover:text-rose-600 p-1"
                        title="Delete attempt"
                        aria-label={`Delete ${h.quiz_title} attempt`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
