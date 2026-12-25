import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, FileText, Star } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { Resource } from '../types';
import { AlertBanner, Badge, PageHeader, Spinner } from '../components/ui';

function getYoutubeId(url: string): string {
  const m = url.match(/(?:v=|youtu\.be\/|embed\/)([A-Za-z0-9_-]{11})/);
  return m ? m[1] : '';
}

export const VideoPlayerPage: React.FC = () => {
  const { resourceId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const startSec = Number(searchParams.get('t') || 0);

  const [resource, setResource] = useState<Resource | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [rating, setRating] = useState(5);

  useEffect(() => {
    apiClient
      .get<Resource>(`/resources/${resourceId}`)
      .then((res) => {
        setResource(res.data);
        apiClient.post('/resources/interactions', {
          resource_id: res.data.id,
          topic_id: res.data.topic_id,
          interaction_type: 'opened',
        }).catch(() => {});
      })
      .catch((err) => setError(extractApiError(err, 'Resource not found.')))
      .finally(() => setLoading(false));
  }, [resourceId]);

  const markCompleted = async () => {
    if (!resource) return;
    await apiClient.post('/resources/interactions', {
      resource_id: resource.id,
      topic_id: resource.topic_id,
      interaction_type: 'completed',
      watch_progress_pct: 100,
      completed: true,
    });
    setFeedback('Marked lecture as completed. Your recommendation profile has been updated.');
  };

  const submitRating = async () => {
    if (!resource) return;
    await apiClient.post('/resources/interactions', {
      resource_id: resource.id,
      topic_id: resource.topic_id,
      interaction_type: 'feedback',
      feedback_rating: rating,
    });
    setFeedback(`Thank you! Recorded ${rating}/5 helpfulness rating.`);
  };

  if (loading) return <Spinner label="Loading video player..." />;
  if (error || !resource) return <AlertBanner type="error" message={error || 'Resource not found.'} />;

  const videoId = getYoutubeId(resource.url);
  const embedUrl = videoId
    ? `https://www.youtube.com/embed/${videoId}?rel=0&enablejsapi=1${startSec > 0 ? `&start=${Math.floor(startSec)}` : ''}`
    : '';

  return (
    <div>
      <Link to="/resources" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800 mb-4">
        <ArrowLeft className="h-4 w-4" /> Back to Resources
      </Link>
      <PageHeader
        title={resource.title}
        subtitle={`${resource.channel_name || 'YouTube'} • ${resource.language} • ${resource.difficulty}`}
        actions={
          <button
            onClick={() => navigate(`/lectures/process?url=${encodeURIComponent(resource.url)}&title=${encodeURIComponent(resource.title)}`)}
            className="btn-primary"
          >
            <FileText className="h-4 w-4" /> Generate Structured Notes
          </button>
        }
      />

      {feedback && <div className="mb-4"><AlertBanner type="success" message={feedback} /></div>}

      <div className="card overflow-hidden mb-6">
        {embedUrl ? (
          <div className="aspect-video bg-black">
            <iframe
              src={embedUrl}
              title={resource.title}
              className="w-full h-full"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
            />
          </div>
        ) : (
          <div className="p-8 text-center text-sm text-slate-600">
            External resource: <a href={resource.url} target="_blank" rel="noreferrer" className="text-brand-600 underline">{resource.url}</a>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card p-6">
          <h2 className="font-semibold text-slate-900 mb-2">About this Lecture</h2>
          <p className="text-sm text-slate-600 leading-relaxed mb-4">{resource.description}</p>
          <div className="flex flex-wrap gap-2">
            {resource.tags.map((t) => <Badge key={t} variant="default">{t}</Badge>)}
          </div>
        </div>
        <div className="card p-6 space-y-4">
          <h2 className="font-semibold text-slate-900">Track Learning Outcome</h2>
          <button onClick={markCompleted} className="btn-primary w-full">
            <CheckCircle2 className="h-4 w-4" /> Mark Completed
          </button>
          <div className="border-t border-slate-100 pt-4">
            <p className="text-xs font-medium text-slate-600 mb-2">Rate educational usefulness</p>
            <div className="flex items-center gap-2 mb-3">
              {[1, 2, 3, 4, 5].map((n) => (
                <button
                  key={n}
                  onClick={() => setRating(n)}
                  className={`p-1 rounded ${n <= rating ? 'text-amber-500' : 'text-slate-300'}`}
                  aria-label={`Rate ${n} stars`}
                >
                  <Star className="h-5 w-5 fill-current" />
                </button>
              ))}
            </div>
            <button onClick={submitRating} className="btn-secondary w-full text-xs">Submit Rating</button>
          </div>
        </div>
      </div>
    </div>
  );
};
