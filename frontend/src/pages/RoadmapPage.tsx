import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Calendar,
  CheckCircle2,
  Circle,
  Clock,
  MoreVertical,
  Pause,
  Play,
  Plus,
  RefreshCw,
  RotateCcw,
  Trash2,
} from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { Roadmap, RoadmapTask } from '../types';
import { AlertBanner, Badge, EmptyState, PageHeader, ProgressBar, Spinner } from '../components/ui';

export const RoadmapPage: React.FC = () => {
  const [roadmaps, setRoadmaps] = useState<Roadmap[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [adapting, setAdapting] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [editing, setEditing] = useState(false);
  const [editTitle, setEditTitle] = useState('');
  const [editDailyMins, setEditDailyMins] = useState(60);
  const [deleting, setDeleting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sessionMins, setSessionMins] = useState(30);

  const loadRoadmaps = () => {
    setLoading(true);
    apiClient
      .get<Roadmap[]>('/roadmaps')
      .then((res) => {
        setRoadmaps(res.data);
        if (res.data.length > 0 && (!selectedId || !res.data.some((r) => r.id === selectedId))) {
          setSelectedId(res.data[0].id);
        }
      })
      .catch((err) => setError(extractApiError(err, 'Failed to load roadmaps.')))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadRoadmaps();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const active = roadmaps.find((r) => r.id === selectedId) || roadmaps[0];

  const toggleTask = async (task: RoadmapTask) => {
    const nextStatus = task.status === 'completed' ? 'pending' : 'completed';
    try {
      await apiClient.patch(`/roadmaps/tasks/${task.id}`, { status: nextStatus });
      loadRoadmaps();
    } catch (err) {
      setError(extractApiError(err, 'Could not update task status.'));
    }
  };

  const handleAdapt = async () => {
    if (!active) return;
    setAdapting(true);
    setError(null);
    setMessage(null);
    try {
      const { data } = await apiClient.post<{ roadmap: Roadmap; actions: string[] }>(
        `/roadmaps/${active.id}/adapt`,
        { reason: 'Manual adaptive schedule refresh' }
      );
      setMessage(data.actions.length ? data.actions.join(' ') : 'Roadmap is already optimal and on schedule.');
      loadRoadmaps();
    } catch (err) {
      setError(extractApiError(err, 'Adaptation failed.'));
    } finally {
      setAdapting(false);
    }
  };

  const handleTogglePause = async () => {
    if (!active) return;
    setMenuOpen(false);
    const nextStatus = active.status === 'paused' ? 'active' : 'paused';
    await apiClient.put(`/roadmaps/${active.id}`, { status: nextStatus });
    setMessage(`Roadmap ${nextStatus === 'paused' ? 'paused' : 'resumed'}.`);
    loadRoadmaps();
  };

  const handleRegenerate = async () => {
    if (!active) return;
    setMenuOpen(false);
    setAdapting(true);
    try {
      await apiClient.post(`/roadmaps/${active.id}/regenerate`);
      setMessage('Roadmap regenerated while preserving completed tasks.');
      loadRoadmaps();
    } catch (err) {
      setError(extractApiError(err, 'Failed to regenerate roadmap.'));
    } finally {
      setAdapting(false);
    }
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!active) return;
    await apiClient.put(`/roadmaps/${active.id}`, {
      title: editTitle.trim(),
      daily_study_minutes: Number(editDailyMins),
    });
    setEditing(false);
    setMessage('Roadmap updated.');
    loadRoadmaps();
  };

  const handleDeleteConfirm = async () => {
    if (!active) return;
    setDeleting(true);
    setError(null);
    try {
      await apiClient.delete(`/roadmaps/${active.id}`);
      setConfirmDelete(false);
      setSelectedId(null);
      setMessage('Roadmap and its scheduled tasks were deleted.');
      loadRoadmaps();
    } catch (err) {
      setError(extractApiError(err, 'Could not delete roadmap.'));
    } finally {
      setDeleting(false);
    }
  };

  const handleLogSession = async () => {
    if (!active) return;
    try {
      await apiClient.post('/roadmaps/sessions', {
        course_id: active.course_id,
        duration_minutes: Number(sessionMins),
        notes: 'Logged from roadmap page',
      });
      setMessage(`Logged ${sessionMins}-minute study session.`);
    } catch (err) {
      setError(extractApiError(err, 'Failed to log session.'));
    }
  };

  if (loading) return <Spinner label="Loading your adaptive roadmap..." />;

  if (!active) {
    return (
      <div>
        <PageHeader
          title="Learning Roadmaps"
          subtitle="Personalized daily and weekly study plans generated for any course."
          actions={<Link to="/onboarding" className="btn-primary"><Plus className="h-4 w-4" /> Create Learning Roadmap</Link>}
        />
        <EmptyState
          icon={<Calendar className="h-6 w-6" />}
          title="No roadmap created yet"
          description="Create a personalized learning roadmap for any subject—Gemini AI will design the modules, topics, and schedule."
          action={<Link to="/onboarding" className="btn-primary">Create Learning Roadmap</Link>}
        />
      </div>
    );
  }

  const completedCount = active.tasks.filter((t) => t.status === 'completed').length;

  return (
    <div>
      <PageHeader
        title={active.title}
        subtitle={`${active.target_completion_date ? `Target: ${active.target_completion_date}` : 'Flexible schedule'} • ${active.daily_study_minutes} min/day • ${active.days_per_week} days/wk • ${active.preferred_language}`}
        actions={
          <div className="flex items-center gap-2 relative">
            <Link to="/onboarding" className="btn-secondary">
              <Plus className="h-4 w-4" /> Create Roadmap
            </Link>
            <button onClick={handleAdapt} className="btn-primary" disabled={adapting}>
              <RefreshCw className={`h-4 w-4 ${adapting ? 'animate-spin' : ''}`} /> Adapt
            </button>
            <button
              onClick={() => setConfirmDelete(true)}
              className="btn-secondary text-rose-600 hover:bg-rose-50 px-2.5"
              title="Delete roadmap"
              aria-label="Delete roadmap"
            >
              <Trash2 className="h-4 w-4" />
            </button>
            <button
              onClick={() => setMenuOpen(!menuOpen)}
              className="btn-secondary px-2.5"
              aria-label="Roadmap actions"
            >
              <MoreVertical className="h-4 w-4" />
            </button>

            {menuOpen && (
              <div className="absolute right-0 top-11 z-20 w-48 card p-1.5 shadow-elevated">
                <button
                  onClick={() => {
                    setMenuOpen(false);
                    setEditTitle(active.title);
                    setEditDailyMins(active.daily_study_minutes);
                    setEditing(true);
                  }}
                  className="w-full text-left px-3 py-2 text-sm rounded-lg hover:bg-slate-100"
                >
                  Edit Roadmap
                </button>
                <button
                  onClick={handleRegenerate}
                  className="w-full text-left px-3 py-2 text-sm rounded-lg hover:bg-slate-100 flex items-center gap-2"
                >
                  <RotateCcw className="h-3.5 w-3.5" /> Regenerate
                </button>
                <button
                  onClick={handleTogglePause}
                  className="w-full text-left px-3 py-2 text-sm rounded-lg hover:bg-slate-100 flex items-center gap-2"
                >
                  {active.status === 'paused' ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
                  {active.status === 'paused' ? 'Resume Roadmap' : 'Pause Roadmap'}
                </button>
                <button
                  onClick={() => {
                    setMenuOpen(false);
                    setConfirmDelete(true);
                  }}
                  className="w-full text-left px-3 py-2 text-sm rounded-lg text-rose-600 hover:bg-rose-50 flex items-center gap-2"
                >
                  <Trash2 className="h-3.5 w-3.5" /> Delete Roadmap
                </button>
              </div>
            )}
          </div>
        }
      />

      {error && <div className="mb-4"><AlertBanner type="error" message={error} /></div>}
      {message && <div className="mb-4"><AlertBanner type="success" message={message} /></div>}
      {active.status === 'paused' && (
        <div className="mb-4"><AlertBanner type="warning" message="This roadmap is currently paused. Use the actions menu to resume." /></div>
      )}

      {editing && (
        <form onSubmit={handleSaveEdit} className="card p-5 mb-6 flex flex-col sm:flex-row gap-3 items-end">
          <div className="flex-1 w-full">
            <label className="block text-xs font-medium text-slate-600 mb-1">Roadmap Title</label>
            <input className="input-field" value={editTitle} onChange={(e) => setEditTitle(e.target.value)} required />
          </div>
          <div className="w-full sm:w-40">
            <label className="block text-xs font-medium text-slate-600 mb-1">Daily Minutes</label>
            <input type="number" min={15} max={720} className="input-field" value={editDailyMins} onChange={(e) => setEditDailyMins(Number(e.target.value))} required />
          </div>
          <button type="submit" className="btn-primary">Save</button>
          <button type="button" onClick={() => setEditing(false)} className="btn-secondary">Cancel</button>
        </form>
      )}

      {confirmDelete && (
        <div className="card p-5 mb-6 border-rose-200 bg-rose-50/50 space-y-3">
          <h3 className="font-bold text-rose-900">Delete &ldquo;{active.title}&rdquo;?</h3>
          <p className="text-sm text-rose-800">
            Deleting this roadmap will permanently remove its scheduled tasks ({completedCount} completed task{completedCount === 1 ? '' : 's'} in this schedule). Your account profile, quiz history, and saved lecture notes will be preserved.
          </p>
          <div className="flex gap-2">
            <button onClick={handleDeleteConfirm} className="btn-danger" disabled={deleting}>
              {deleting ? 'Deleting...' : 'Confirm Delete'}
            </button>
            <button onClick={() => setConfirmDelete(false)} className="btn-secondary">Cancel</button>
          </div>
        </div>
      )}

      {active.feasibility_message && (
        <div className="mb-6">
          <AlertBanner
            type={active.is_feasible ? 'info' : 'warning'}
            title={active.is_feasible ? 'Schedule Summary' : 'Feasibility Warning'}
            message={active.feasibility_message}
          />
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div className="card p-5 md:col-span-2">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-semibold text-slate-800">Overall Completion</span>
            <span className="text-sm font-bold text-brand-700">{active.completion_percentage}%</span>
          </div>
          <ProgressBar value={active.completion_percentage} />
          <p className="text-xs text-slate-500 mt-2">
            Estimated completion: {active.estimated_completion_date} • Status: <strong className="capitalize">{active.status}</strong>
          </p>
        </div>

        <div className="card p-5 flex flex-col justify-between">
          <span className="text-sm font-semibold text-slate-800 mb-2">Log Study Session</span>
          <div className="flex gap-2">
            <input
              type="number"
              min={5}
              max={360}
              value={sessionMins}
              onChange={(e) => setSessionMins(Number(e.target.value))}
              className="input-field w-24"
              aria-label="Study minutes"
            />
            <button onClick={handleLogSession} className="btn-secondary flex-1">Log min</button>
          </div>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 bg-slate-50 flex items-center justify-between">
          <h2 className="font-semibold text-sm text-slate-800">Scheduled Tasks ({active.tasks.length})</h2>
          {roadmaps.length > 1 && (
            <select
              className="input-field w-auto py-1 text-xs"
              value={active.id}
              onChange={(e) => setSelectedId(e.target.value)}
            >
              {roadmaps.map((r) => (
                <option key={r.id} value={r.id}>{r.title}</option>
              ))}
            </select>
          )}
        </div>
        <div className="divide-y divide-slate-100">
          {active.tasks.map((task) => {
            const done = task.status === 'completed';
            return (
              <div key={task.id} className="p-4 sm:px-5 flex items-start gap-3 hover:bg-slate-50 transition">
                <button
                  onClick={() => toggleTask(task)}
                  className="mt-0.5 text-slate-400 hover:text-brand-600 transition shrink-0"
                  aria-label={`Mark ${task.title} as ${done ? 'pending' : 'completed'}`}
                >
                  {done ? <CheckCircle2 className="h-5 w-5 text-emerald-600" /> : <Circle className="h-5 w-5" />}
                </button>
                <div className="flex-1 min-w-0">
                  {task.module_title && (
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400 mb-0.5">
                      {task.module_title}
                    </p>
                  )}
                  <div className="flex flex-wrap items-center gap-2">
                    <Link
                      to={`/topics/${task.topic_id}`}
                      className={`text-sm font-medium ${done ? 'line-through text-slate-400' : 'text-slate-900 hover:text-brand-600'}`}
                    >
                      {task.title}
                    </Link>
                    <Badge variant={task.task_type === 'Practice' ? 'warning' : task.task_type === 'Assessment' ? 'brand' : 'default'}>
                      {task.task_type}
                    </Badge>
                    <Badge variant="neutral">{task.difficulty}</Badge>
                  </div>
                  {task.subtopic_title && (
                    <p className="text-xs text-slate-600 mt-1">Subtopics: {task.subtopic_title}</p>
                  )}
                  <p className="text-xs text-slate-500 mt-0.5">{task.description}</p>
                  {task.adaptation_reason && (
                    <p className="text-xs text-brand-700 mt-1 font-medium">Adaptive note: {task.adaptation_reason}</p>
                  )}
                </div>
                <div className="text-right text-xs text-slate-500 shrink-0">
                  <p className="font-medium text-slate-700">{task.scheduled_date}</p>
                  <p className="inline-flex items-center gap-1 mt-0.5"><Clock className="h-3 w-3" /> {task.estimated_minutes}m</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
