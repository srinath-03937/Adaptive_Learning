import React, { useEffect, useState } from 'react';
import { Bookmark, ExternalLink, Plus } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { Certification } from '../types';
import { AlertBanner, Badge, PageHeader, Spinner } from '../components/ui';

export const CertificationsPage: React.FC = () => {
  const [certs, setCerts] = useState<Certification[]>([]);
  const [savedOnly, setSavedOnly] = useState(false);
  const [difficulty, setDifficulty] = useState('');
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ name: '', provider: '', description: '', official_url: '', difficulty: 'Beginner' });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    apiClient
      .get<Certification[]>('/certifications', {
        params: { saved_only: savedOnly || undefined, difficulty: difficulty || undefined },
      })
      .then((res) => setCerts(res.data))
      .catch((err) => setError(extractApiError(err, 'Failed to load certifications.')))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [savedOnly, difficulty]);

  const toggleSave = async (id: string) => {
    await apiClient.post(`/certifications/${id}/save`);
    load();
  };

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiClient.post('/certifications', { ...form, cost_status: 'Unverified' });
      setShowAdd(false);
      setForm({ name: '', provider: '', description: '', official_url: '', difficulty: 'Beginner' });
      load();
    } catch (err) {
      setError(extractApiError(err, 'Could not add certification.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="Certifications & Official Opportunities"
        subtitle="Curated opportunities with explicit verification status—deadlines and fees are never fabricated."
        actions={
          <button onClick={() => setShowAdd(!showAdd)} className="btn-primary">
            <Plus className="h-4 w-4" /> Add Opportunity
          </button>
        }
      />
      {error && <div className="mb-4"><AlertBanner type="error" message={error} /></div>}

      {showAdd && (
        <form onSubmit={handleAdd} className="card p-5 mb-6 grid grid-cols-1 md:grid-cols-2 gap-3">
          <input className="input-field" placeholder="Certification name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <input className="input-field" placeholder="Provider" value={form.provider} onChange={(e) => setForm({ ...form, provider: e.target.value })} required />
          <input className="input-field md:col-span-2" placeholder="Official URL (https://...)" value={form.official_url} onChange={(e) => setForm({ ...form, official_url: e.target.value })} required />
          <textarea className="input-field md:col-span-2" rows={2} placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} required />
          <div className="flex items-center gap-2">
            <select className="input-field" value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}>
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </select>
            <button type="submit" className="btn-primary shrink-0">Save</button>
          </div>
        </form>
      )}

      <div className="flex flex-wrap items-center gap-3 mb-5">
        <select className="input-field w-40" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
          <option value="">All levels</option>
          <option value="Beginner">Beginner</option>
          <option value="Intermediate">Intermediate</option>
          <option value="Advanced">Advanced</option>
        </select>
        <label className="inline-flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
          <input type="checkbox" checked={savedOnly} onChange={(e) => setSavedOnly(e.target.checked)} className="rounded" />
          Saved only
        </label>
      </div>

      {loading ? (
        <Spinner label="Loading certifications..." />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {certs.map((c) => (
            <div key={c.id} className="card p-6 flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between gap-2 mb-2">
                  <div className="flex flex-wrap gap-1.5">
                    <Badge variant="brand">{c.provider}</Badge>
                    <Badge variant="neutral">{c.difficulty}</Badge>
                    <Badge variant={c.is_verified ? 'success' : 'warning'}>
                      {c.is_verified ? 'Official Source' : 'Unverified'}
                    </Badge>
                  </div>
                  <button onClick={() => toggleSave(c.id)} className="text-slate-400 hover:text-amber-500" aria-label="Save certification">
                    <Bookmark className={`h-5 w-5 ${c.is_saved ? 'fill-amber-500 text-amber-500' : ''}`} />
                  </button>
                </div>
                <h3 className="font-bold text-slate-900 mb-1">{c.name}</h3>
                <p className="text-sm text-slate-600 mb-3">{c.description}</p>
                <div className="text-xs text-slate-600 space-y-1 mb-4">
                  <p><strong>Cost:</strong> {c.cost_status} {!c.cost_verified && '(Unverified)'}</p>
                  <p><strong>Deadline:</strong> {c.deadline_verified && c.deadline ? c.deadline : 'Check official site (unverified)'}</p>
                  {c.eligibility && <p><strong>Eligibility:</strong> {c.eligibility}</p>}
                </div>
              </div>
              <a href={c.official_url} target="_blank" rel="noreferrer" className="btn-secondary w-full text-xs">
                Visit Official Portal <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
