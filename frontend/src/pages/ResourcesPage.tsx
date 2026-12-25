import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Bookmark, Play, Search } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { Resource, ResourceSearchResponse } from '../types';
import { AlertBanner, Badge, formatDuration, PageHeader, Spinner } from '../components/ui';

export const ResourcesPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [query, setQuery] = useState(searchParams.get('topic') || '');
  const [language, setLanguage] = useState('');
  const [difficulty, setDifficulty] = useState('');
  const [items, setItems] = useState<Resource[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSearch = async () => {
    setLoading(true);
    setError(null);
    try {
      const searchRes = await apiClient.get<ResourceSearchResponse>('/resources/search', {
        params: {
          q: query || undefined,
          language: language || undefined,
          difficulty: difficulty || undefined,
        },
      });
      setItems(searchRes.data.items);
      setNotice(searchRes.data.notice || null);
    } catch (err) {
      setError(extractApiError(err, 'Failed to load resources.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSearch();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [language, difficulty]);

  const handleSave = async (res: Resource) => {
    try {
      await apiClient.post('/resources/interactions', {
        resource_id: res.id,
        topic_id: res.topic_id,
        interaction_type: 'saved',
        saved: true,
      });
      setNotice(`Saved "${res.title}" to your resource history.`);
    } catch (err) {
      setError(extractApiError(err, 'Could not save resource.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="YouTube Resource Discovery"
        subtitle="Discover English and Telugu lectures, playlists, and AI-recommended explanations."
        actions={<Link to="/lectures/process" className="btn-primary">Process Video to Notes</Link>}
      />

      {/* Search & Filters */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          fetchSearch();
        }}
        className="card p-4 mb-6 flex flex-col sm:flex-row gap-3"
      >
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            className="input-field pl-9"
            placeholder="Search Python loops, OOP, Cell Structure, Photosynthesis..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <select className="input-field sm:w-36" value={language} onChange={(e) => setLanguage(e.target.value)}>
          <option value="">All languages</option>
          <option value="English">English</option>
          <option value="Telugu">Telugu</option>
        </select>
        <select className="input-field sm:w-36" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
          <option value="">All levels</option>
          <option value="Beginner">Beginner</option>
          <option value="Intermediate">Intermediate</option>
          <option value="Advanced">Advanced</option>
        </select>
        <button type="submit" className="btn-primary">Search</button>
      </form>

      {error && <div className="mb-4"><AlertBanner type="error" message={error} /></div>}
      {notice && <div className="mb-6"><AlertBanner type="info" message={notice} /></div>}

      {loading ? (
        <Spinner label="Finding educational videos..." />
      ) : (
        <section>
            <h2 className="text-base font-semibold text-slate-900 mb-3">All Results ({items.length})</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {items.map((res) => (
                <div key={res.id} className="card overflow-hidden flex flex-col">
                  {res.thumbnail_url && (
                    <img
                      src={res.thumbnail_url}
                      alt={res.title}
                      className="h-40 w-full object-cover bg-slate-200"
                      loading="lazy"
                      onError={(e) => {
                        e.currentTarget.style.display = 'none';
                      }}
                    />
                  )}
                  <div className="p-4 flex-1 flex flex-col justify-between">
                    <div>
                      <div className="flex flex-wrap gap-1.5 mb-2">
                        <Badge variant="default">{res.language}</Badge>
                        <Badge variant="neutral">{res.difficulty}</Badge>
                        <Badge variant="neutral">{formatDuration(res.duration_seconds)}</Badge>
                        {res.is_demo_data && <Badge variant="warning">Demo</Badge>}
                      </div>
                      <h3 className="font-semibold text-sm text-slate-900 mb-1 line-clamp-2">{res.title}</h3>
                      <p className="text-xs text-slate-500 mb-2">{res.channel_name}</p>
                      <p className="text-xs text-slate-600 line-clamp-2 mb-4">{res.description}</p>
                    </div>
                    <div className="flex gap-2">
                      <Link to={`/videos/${res.id}`} className="btn-primary text-xs flex-1">
                        <Play className="h-3.5 w-3.5" /> Watch
                      </Link>
                      <button
                        onClick={() => handleSave(res)}
                        className="btn-secondary text-xs px-2.5"
                        title="Save resource"
                        aria-label="Save resource"
                      >
                        <Bookmark className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </section>
      )}
    </div>
  );
};
