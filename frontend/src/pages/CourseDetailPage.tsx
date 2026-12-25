import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, ChevronRight, Clock, Sparkles, Trash2 } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { CourseDetail } from '../types';
import { AlertBanner, Badge, PageHeader, Spinner } from '../components/ui';

export const CourseDetailPage: React.FC = () => {
  const { courseId } = useParams();
  const navigate = useNavigate();
  const [course, setCourse] = useState<CourseDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);

  useEffect(() => {
    apiClient
      .get<CourseDetail>(`/courses/${courseId}`)
      .then((res) => setCourse(res.data))
      .catch((err) => setError(extractApiError(err, 'Unable to load course.')))
      .finally(() => setLoading(false));
  }, [courseId]);

  const handleStartRoadmap = async () => {
    if (!course) return;
    setGenerating(true);
    const target = new Date();
    target.setDate(target.getDate() + 21);
    try {
      await apiClient.post('/roadmaps/generate', {
        course_id: course.id,
        skill_level: course.difficulty || 'Beginner',
        preferred_language: 'English',
        daily_study_minutes: 60,
        target_completion_date: target.toISOString().split('T')[0],
      });
      navigate('/roadmap');
    } catch (err) {
      setError(extractApiError(err, 'Failed to generate roadmap.'));
    } finally {
      setGenerating(false);
    }
  };

  if (loading) return <Spinner label="Loading course modules..." />;
  if (error || !course) return <AlertBanner type="error" message={error || 'Course not found.'} />;

  return (
    <div>
      <Link to="/courses" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800 mb-4">
        <ArrowLeft className="h-4 w-4" /> Back to My Learning
      </Link>
      <PageHeader
        title={course.title}
        subtitle={course.description}
        actions={
          <div className="flex gap-2">
            {course.requires_rag && (
              <Link to={`/rag?domain=${encodeURIComponent(course.domain)}`} className="btn-secondary">
                Open Exam Prep (RAG)
              </Link>
            )}
            <button onClick={handleStartRoadmap} className="btn-primary" disabled={generating}>
              <Sparkles className="h-4 w-4" /> {generating ? 'Generating...' : 'Generate Roadmap'}
            </button>
            <button
              onClick={async () => {
                if (!window.confirm(`Delete "${course.title}" and its associated roadmaps?`)) return;
                await apiClient.delete(`/courses/${course.id}`);
                navigate('/courses');
              }}
              className="btn-secondary text-rose-600 hover:bg-rose-50 px-3"
              title="Delete course"
              aria-label="Delete course"
            >
              <Trash2 className="h-4 w-4" />
            </button>
          </div>
        }
      />

      {/* RAG Categorization & Official Notes Status */}
      <div className="card p-5 mb-6 space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant={course.requires_rag ? 'brand' : 'neutral'}>
            {course.requires_rag ? 'RAG Required (Syllabus / Textbook Track)' : 'No RAG Required (Practice & Video Track)'}
          </Badge>
          <Badge
            variant={
              course.official_notes_status === 'available'
                ? 'success'
                : course.official_notes_status === 'unavailable'
                ? 'warning'
                : 'default'
            }
          >
            Official Notes: {course.official_notes_status.replace(/_/g, ' ')}
          </Badge>
        </div>
        {course.rag_category_reason && (
          <p className="text-sm text-slate-700">{course.rag_category_reason}</p>
        )}
        {course.official_notes_message && (
          <AlertBanner
            type={course.official_notes_status === 'unavailable' ? 'warning' : 'info'}
            message={course.official_notes_message}
          />
        )}
      </div>

      {course.official_notes_status === 'unavailable' && course.llm_fallback_notes && (
        <div className="card p-6 mb-6 border-amber-200 bg-amber-50/30">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-bold text-slate-900">AI Study &amp; Preparation Guide (LLM Fallback)</h2>
            <Badge variant="warning">Official Notes Not Available</Badge>
          </div>
          <pre className="whitespace-pre-wrap font-sans text-sm text-slate-700 leading-relaxed">
            {course.llm_fallback_notes}
          </pre>
        </div>
      )}

      <div className="space-y-6">
        {course.modules.map((mod) => (
          <div key={mod.id} className="card overflow-hidden">
            <div className="bg-slate-50 px-5 py-4 border-b border-slate-200 flex items-center justify-between">
              <div>
                <h2 className="font-semibold text-slate-900">{mod.title}</h2>
                {mod.description && <p className="text-xs text-slate-500 mt-0.5">{mod.description}</p>}
              </div>
              <Badge variant="neutral">{mod.estimated_minutes} min</Badge>
            </div>
            <div className="divide-y divide-slate-100">
              {mod.topics.map((topic) => (
                <Link
                  key={topic.id}
                  to={`/topics/${topic.id}`}
                  className="flex items-center justify-between px-5 py-4 hover:bg-slate-50 transition"
                >
                  <div className="min-w-0 pr-4">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-sm text-slate-900">{topic.title}</span>
                      <Badge variant={topic.difficulty === 'Advanced' ? 'warning' : 'default'}>{topic.difficulty}</Badge>
                    </div>
                    <p className="text-xs text-slate-500 mt-1 line-clamp-1">{topic.description}</p>
                  </div>
                  <div className="flex items-center gap-3 shrink-0 text-xs text-slate-500">
                    <span className="inline-flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> {topic.estimated_minutes}m</span>
                    <ChevronRight className="h-4 w-4" />
                  </div>
                </Link>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
