import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { CheckCircle2, FileText, Loader2, Trash2, XCircle } from 'lucide-react';
import { apiClient, extractApiError, tokenStorage } from '../services/apiClient';
import { useAuth } from '../hooks/useAuth';
import { LectureStatus } from '../types';
import { AlertBanner, Badge, PageHeader, ProgressBar } from '../components/ui';

const STAGE_LABELS: Record<string, string> = {
  queued: 'Queued',
  fetching_captions: 'Fetching captions',
  transcribing_audio: 'Transcribing audio',
  processing_transcript: 'Processing transcript',
  generating_notes: 'Generating notes',
  synthesizing_lecture: 'Synthesizing lecture',
  saving_study_material: 'Saving study material',
  completed: 'Completed',
  failed: 'Failed',
};

export const LectureProcessingPage: React.FC = () => {
  const { user } = useAuth();
  const [searchParams] = useSearchParams();
  const [url, setUrl] = useState(searchParams.get('url') || '');
  const [title, setTitle] = useState(searchParams.get('title') || '');
  const [language, setLanguage] = useState<'English' | 'Telugu'>('English');
  const [authorized, setAuthorized] = useState(true);
  const [jobs, setJobs] = useState<LectureStatus[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadJobs = () => {
    if (!tokenStorage.getAccess()) return;
    apiClient.get<LectureStatus[]>('/lectures').then((res) => setJobs(res.data)).catch(() => {});
  };

  useEffect(() => {
    if (!user || !tokenStorage.getAccess()) return;
    loadJobs();
    const timer = setInterval(loadJobs, 5000);
    return () => clearInterval(timer);
  }, [user]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);
    try {
      const { data } = await apiClient.post<LectureStatus>('/lectures/process', {
        youtube_url_or_id: url.trim(),
        title: title.trim() || undefined,
        language,
        user_authorized: authorized,
      });
      setNotice(`Queued processing job ${data.job_id || data.id}. Tier 1 checks YouTube captions first; Tier 2 falls back to audio-only Groq Whisper if authorized.`);
      setUrl('');
      setTitle('');
      loadJobs();
    } catch (err) {
      setError(extractApiError(err, 'Could not start lecture processing.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="Lecture Transcription & Notes Generator"
        subtitle="Two-tier extraction: YouTube captions first, then yt-dlp + FFmpeg (20 MB chunks) + Groq Whisper fallback."
      />
      {error && <div className="mb-4"><AlertBanner type="error" message={error} /></div>}
      {notice && <div className="mb-4"><AlertBanner type="info" message={notice} /></div>}

      <form onSubmit={handleSubmit} className="card p-6 mb-8 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">YouTube Video URL or ID</label>
            <input
              className="input-field"
              placeholder="https://www.youtube.com/watch?v=..."
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Lecture Title (optional)</label>
            <input
              className="input-field"
              placeholder="Python Loops Full Lecture"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
        </div>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <select className="input-field w-36" value={language} onChange={(e) => setLanguage(e.target.value as 'English' | 'Telugu')}>
              <option value="English">English</option>
              <option value="Telugu">Telugu</option>
            </select>
            <label className="inline-flex items-center gap-2 text-xs text-slate-600 cursor-pointer">
              <input type="checkbox" checked={authorized} onChange={(e) => setAuthorized(e.target.checked)} className="rounded border-slate-300" />
              I confirm authorized educational processing for this video.
            </label>
          </div>
          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting ? 'Submitting...' : 'Process Lecture'}
          </button>
        </div>
      </form>

      <h2 className="text-base font-semibold text-slate-900 mb-3">Processing Jobs ({jobs.length})</h2>
      <div className="space-y-3">
        {jobs.map((job) => (
          <div key={job.id} className="card p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <div className="flex items-center gap-2">
                {job.status === 'completed' ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                ) : job.status === 'failed' ? (
                  <XCircle className="h-4 w-4 text-rose-600" />
                ) : (
                  <Loader2 className="h-4 w-4 text-brand-600 animate-spin" />
                )}
                <span className="font-semibold text-sm text-slate-900">{job.title}</span>
              </div>
              <div className="flex items-center gap-2">
                {job.extraction_method && <Badge variant="brand">{job.extraction_method}</Badge>}
                <Badge variant={job.status === 'completed' ? 'success' : job.status === 'failed' ? 'danger' : 'warning'}>
                  {STAGE_LABELS[job.status] || job.status} ({job.progress_pct}%)
                </Badge>
                <button
                  onClick={async () => {
                    await apiClient.delete(`/lectures/${job.id}`);
                    loadJobs();
                  }}
                  className="text-slate-400 hover:text-rose-600 p-1"
                  title="Delete lecture record"
                  aria-label={`Delete ${job.title}`}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
            <ProgressBar value={job.progress_pct} colorClass={job.status === 'failed' ? 'bg-rose-500' : 'bg-brand-600'} />
            {job.error_message && <p className="text-xs text-rose-700 mt-2">{job.error_message}</p>}
            {job.status === 'completed' && (
              <div className="mt-3">
                <Link to="/notes" className="inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:underline">
                  <FileText className="h-3.5 w-3.5" /> View Generated Notes &amp; Flashcards
                </Link>
              </div>
            )}
          </div>
        ))}
        {jobs.length === 0 && (
          <div className="card p-8 text-center text-sm text-slate-500">
            No lecture transcription jobs submitted yet.
          </div>
        )}
      </div>
    </div>
  );
};
