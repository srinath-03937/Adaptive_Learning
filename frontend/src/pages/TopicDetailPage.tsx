import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ClipboardCheck, PlaySquare } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { Topic } from '../types';
import { AlertBanner, Badge, PageHeader, Spinner } from '../components/ui';

export const TopicDetailPage: React.FC = () => {
  const { topicId } = useParams();
  const [topic, setTopic] = useState<Topic | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiClient
      .get<Topic>(`/courses/topics/${topicId}`)
      .then((res) => setTopic(res.data))
      .catch((err) => setError(extractApiError(err, 'Topic not found.')))
      .finally(() => setLoading(false));
  }, [topicId]);

  if (loading) return <Spinner label="Loading topic details..." />;
  if (error || !topic) return <AlertBanner type="error" message={error || 'Topic not found.'} />;

  return (
    <div>
      <Link to={`/courses/${topic.course_id}`} className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800 mb-4">
        <ArrowLeft className="h-4 w-4" /> Back to Course
      </Link>
      <PageHeader
        title={topic.title}
        subtitle={topic.description}
        actions={
          <>
            <Link to={`/resources?topic=${encodeURIComponent(topic.title)}`} className="btn-secondary">
              <PlaySquare className="h-4 w-4" /> Find Videos
            </Link>
            <Link to="/assessments" className="btn-primary">
              <ClipboardCheck className="h-4 w-4" /> Practice Quiz
            </Link>
          </>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card p-6">
          <h2 className="font-semibold text-slate-900 mb-4">Subtopics Breakdown</h2>
          <div className="space-y-3">
            {topic.subtopics.map((st, i) => (
              <div key={st.id} className="p-4 rounded-lg border border-slate-200 flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-slate-900">
                    {i + 1}. {st.title}
                  </p>
                  {st.description && <p className="text-xs text-slate-500 mt-0.5">{st.description}</p>}
                </div>
                <Badge variant="neutral">{st.estimated_minutes} min</Badge>
              </div>
            ))}
          </div>
        </div>
        <div className="card p-6 space-y-4">
          <h2 className="font-semibold text-slate-900">Topic Metadata</h2>
          <div className="text-sm space-y-2 text-slate-600">
            <p><strong className="text-slate-800">Difficulty:</strong> {topic.difficulty}</p>
            <p><strong className="text-slate-800">Estimated time:</strong> {topic.estimated_minutes} minutes</p>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500 mb-2">Key Terms</p>
            <div className="flex flex-wrap gap-1.5">
              {topic.keywords.map((kw) => <Badge key={kw} variant="brand">{kw}</Badge>)}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
