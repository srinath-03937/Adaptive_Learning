import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, BookOpen, Clock, Layers, Search, Sparkles, Trash2 } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { CourseDetail, CourseSummary } from '../types';
import { AlertBanner, Badge, EmptyState, PageHeader, Spinner } from '../components/ui';

interface SuggestResult {
  existing_courses: { id: string; title: string; domain: string; requires_rag: boolean; description: string }[];
  dynamic_suggestions: { title: string; domain: string; requires_rag: boolean; summary: string }[];
}

export const CoursesPage: React.FC = () => {
  const navigate = useNavigate();
  const [courses, setCourses] = useState<CourseSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [suggestions, setSuggestions] = useState<SuggestResult | null>(null);
  const [building, setBuilding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadCourses = () => {
    setLoading(true);
    apiClient
      .get<CourseSummary[]>('/courses')
      .then((res) => setCourses(res.data))
      .catch((err) => setError(extractApiError(err, 'Failed to load courses.')))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadCourses();
  }, []);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim().length < 2) return;
    setSearching(true);
    setError(null);
    try {
      const { data } = await apiClient.get<SuggestResult>('/courses/suggest', {
        params: { q: query.trim() },
      });
      setSuggestions(data);
    } catch (err) {
      setError(extractApiError(err, 'Course search failed.'));
    } finally {
      setSearching(false);
    }
  };

  const handleStartCourse = async (title: string, existingId?: string) => {
    if (existingId) {
      navigate(`/onboarding?courseId=${existingId}`);
      return;
    }
    setBuilding(true);
    setError(null);
    try {
      const { data } = await apiClient.post<CourseDetail>('/courses/dynamic', {
        title,
        skill_level: 'Beginner',
        preferred_language: 'English',
        learning_objective: 'Skill development',
      });
      navigate(`/onboarding?courseId=${data.id}`);
    } catch (err) {
      setError(extractApiError(err, 'Could not build course.'));
    } finally {
      setBuilding(false);
    }
  };

  const handleDeleteCourse = async (courseId: string, courseTitle: string) => {
    if (!window.confirm(`Delete "${courseTitle}" and all of its modules and roadmaps?`)) return;
    try {
      await apiClient.delete(`/courses/${courseId}`);
      loadCourses();
    } catch (err) {
      setError(extractApiError(err, 'Could not delete course.'));
    }
  };

  if (loading) return <Spinner label="Loading your courses..." />;

  return (
    <div>
      <PageHeader
        title="Explore & Start Any Course"
        subtitle="Search any subject, programming stack, certification, or competitive exam—nothing is fixed."
      />
      {error && <div className="mb-4"><AlertBanner type="error" message={error} /></div>}

      {/* Universal Course Search Bar */}
      <form onSubmit={handleSearch} className="card p-5 mb-6 bg-indigo-50/40 border-indigo-200/80">
        <div className="flex items-center gap-2 mb-3">
          <Sparkles className="h-4 w-4 text-brand-600" />
          <h2 className="text-sm font-bold text-slate-900">Universal Course Search</h2>
        </div>
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
            <input
              className="input-field pl-10"
              placeholder="Search any course (e.g., Data Structures in C++, UPSC Polity, Organic Chemistry, Docker)..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              required
            />
          </div>
          <button type="submit" className="btn-primary shrink-0" disabled={searching || query.trim().length < 2}>
            {searching ? 'Searching...' : 'Search Courses'}
          </button>
        </div>

        {suggestions && (
          <div className="mt-4 space-y-2.5">
            {suggestions.existing_courses.map((c) => (
              <div key={c.id} className="p-3.5 rounded-xl bg-white border border-slate-200 flex items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-semibold text-slate-900">{c.title}</p>
                  <p className="text-xs text-slate-500">{c.description}</p>
                </div>
                <button type="button" onClick={() => handleStartCourse(c.title, c.id)} className="btn-primary text-xs shrink-0">
                  Plan Roadmap →
                </button>
              </div>
            ))}
            {suggestions.dynamic_suggestions.map((s, idx) => (
              <div key={idx} className="p-3.5 rounded-xl bg-white border border-slate-200 flex items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-semibold text-slate-900">{s.title}</p>
                    <Badge variant={s.requires_rag ? 'brand' : 'neutral'}>{s.requires_rag ? 'RAG Track' : 'Practice Track'}</Badge>
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">{s.summary}</p>
                </div>
                <button
                  type="button"
                  onClick={() => handleStartCourse(s.title)}
                  disabled={building}
                  className="btn-primary text-xs shrink-0"
                >
                  {building ? 'Building...' : 'Start Course →'}
                </button>
              </div>
            ))}
          </div>
        )}
      </form>

      {courses.length === 0 ? (
        <EmptyState
          icon={<Search className="h-6 w-6" />}
          title="No courses started yet"
          description="Use the Universal Course Search bar above to search for any subject, skill, or exam and generate your personalized roadmap."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {courses.map((course) => (
            <div key={course.id} className="card-interactive p-6 flex flex-col justify-between">
              <div>
                <div className="flex flex-wrap items-center gap-1.5 mb-3">
                  <Badge variant="brand">{course.domain}</Badge>
                  <Badge variant={course.requires_rag ? 'success' : 'neutral'}>
                    {course.requires_rag ? 'RAG Required' : 'No RAG Needed'}
                  </Badge>
                </div>
                <h2 className="text-lg font-bold text-slate-900 mb-2">{course.title}</h2>
                <p className="text-sm text-slate-600 mb-3 leading-relaxed">{course.description}</p>
                {course.official_notes_status === 'unavailable' && (
                  <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 mb-3">
                    Official notes unavailable online — LLM study guide ready.
                  </p>
                )}
                <div className="flex flex-wrap gap-4 text-xs text-slate-500 mb-5">
                  <span className="inline-flex items-center gap-1"><Layers className="h-3.5 w-3.5" /> {course.module_count} Modules</span>
                  <span className="inline-flex items-center gap-1"><BookOpen className="h-3.5 w-3.5" /> {course.topic_count} Topics</span>
                  <span className="inline-flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> ~{course.estimated_hours} hrs</span>
                </div>
              </div>
              <div className="flex gap-2">
                <Link to={`/courses/${course.id}`} className="btn-primary flex-1">
                  Open Course &amp; Plan <ArrowRight className="h-4 w-4" />
                </Link>
                <button
                  type="button"
                  onClick={() => handleDeleteCourse(course.id, course.title)}
                  className="btn-secondary text-rose-600 hover:bg-rose-50 px-3"
                  title="Delete course"
                  aria-label={`Delete ${course.title}`}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
