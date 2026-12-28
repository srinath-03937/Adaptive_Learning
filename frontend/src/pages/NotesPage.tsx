import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bookmark,
  ChevronDown,
  ChevronUp,
  Download,
  FileText,
  Plus,
  RefreshCw,
  Search,
  Trash2,
} from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { GeneratedNote } from '../types';
import { AlertBanner, Badge, EmptyState, PageHeader, Spinner } from '../components/ui';

type NoteTab =
  | 'overview'
  | 'summary'
  | 'chapters'
  | 'topics'
  | 'formulas_code'
  | 'flashcards'
  | 'questions'
  | 'revision'
  | 'transcript';

const TABS: { id: NoteTab; label: string }[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'summary', label: 'Full Summary' },
  { id: 'chapters', label: 'Chapters' },
  { id: 'topics', label: 'Detailed Notes' },
  { id: 'formulas_code', label: 'Formulas & Code' },
  { id: 'flashcards', label: 'Flashcards' },
  { id: 'questions', label: 'Practice Questions' },
  { id: 'revision', label: 'Revision Sheet' },
  { id: 'transcript', label: 'Transcript' },
];

export const NotesPage: React.FC = () => {
  const [notes, setNotes] = useState<GeneratedNote[]>([]);
  const [selected, setSelected] = useState<GeneratedNote | null>(null);
  const [activeTab, setActiveTab] = useState<NoteTab>('overview');
  const [query, setQuery] = useState('');
  const [transcriptText, setTranscriptText] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const [regenerating, setRegenerating] = useState(false);
  const [expandedTopics, setExpandedTopics] = useState<Record<number, boolean>>({ 0: true });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadNotes = () => {
    setLoading(true);
    apiClient
      .get<GeneratedNote[]>('/notes', { params: { q: query || undefined } })
      .then((res) => {
        setNotes(res.data);
        if (res.data.length > 0 && !selected) setSelected(res.data[0]);
      })
      .catch((err) => setError(extractApiError(err, 'Failed to load notes.')))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadNotes();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    setTranscriptText(null);
    if (activeTab === 'transcript' && selected?.lecture_id) {
      apiClient
        .get<{ full_text: string }>(`/lectures/${selected.lecture_id}/transcript`)
        .then((res) => setTranscriptText(res.data.full_text))
        .catch(() => setTranscriptText('Transcript unavailable for this note.'));
    }
  }, [activeTab, selected?.id, selected?.lecture_id]);

  const handleSaveEdit = async () => {
    if (!selected) return;
    const { data } = await apiClient.put<GeneratedNote>(`/notes/${selected.id}`, {
      content_markdown: draft,
    });
    setSelected(data);
    setEditing(false);
    loadNotes();
  };

  const handleBookmark = async (note: GeneratedNote) => {
    const { data } = await apiClient.put<GeneratedNote>(`/notes/${note.id}`, {
      is_bookmarked: !note.is_bookmarked,
    });
    setSelected(data);
    loadNotes();
  };

  const handleDelete = async (noteId: string) => {
    await apiClient.delete(`/notes/${noteId}`);
    setSelected(null);
    loadNotes();
  };

  const handleRegenerate = async () => {
    if (!selected?.lecture_id) return;
    setRegenerating(true);
    setError(null);
    try {
      await apiClient.post(`/lectures/${selected.lecture_id}/regenerate-notes`);
      const res = await apiClient.get<GeneratedNote[]>('/notes');
      setNotes(res.data);
      const updated = res.data.find((n) => n.lecture_id === selected.lecture_id) || res.data[0];
      if (updated) setSelected(updated);
    } catch (err) {
      setError(extractApiError(err, 'Failed to regenerate notes.'));
    } finally {
      setRegenerating(false);
    }
  };

  const handleDownload = (note: GeneratedNote) => {
    const blob = new Blob([note.content_markdown], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${note.title.replace(/[^a-z0-9]+/gi, '_')}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <Spinner label="Loading lecture notes..." />;

  const sd = (selected?.structured_data || {}) as Record<string, any>;
  const overview = (sd.overview || {}) as Record<string, any>;
  const chapters = (sd.chapters || []) as any[];
  const topicNotes = (sd.topic_notes || sd.topic_explanations || []) as any[];
  const formulas = (sd.formulas_and_rules || []) as string[];
  const codeExamples = (sd.code_examples || sd.code_snippets || []) as any[];
  const practiceQuestions = (sd.practice_questions || sd.practice_quiz || []) as any[];

  return (
    <div>
      <PageHeader
        title="Lecture Notes"
        subtitle="AI-synthesized lecture study guides with overview, chapters, detailed notes, flashcards, and practice questions."
        actions={
          <Link to="/lectures/process" className="btn-primary">
            <Plus className="h-4 w-4" /> Process Lecture
          </Link>
        }
      />
      {error && <div className="mb-4"><AlertBanner type="error" message={error} /></div>}

      <div className="mb-5 flex flex-col sm:flex-row gap-2">
        <div className="relative flex-1 sm:max-w-md">
          <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            className="input-field pl-10"
            placeholder="Search saved notes..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadNotes()}
          />
        </div>
        <button onClick={loadNotes} className="btn-secondary">Search</button>
      </div>

      {notes.length === 0 ? (
        <EmptyState
          icon={<FileText className="h-6 w-6" />}
          title="No notes yet"
          description="Process an educational YouTube lecture to generate comprehensive structured notes, flashcards, and practice questions."
          action={<Link to="/lectures/process" className="btn-primary">Process Your First Lecture</Link>}
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          <div className="space-y-2.5">
            {notes.map((n) => (
              <button
                key={n.id}
                onClick={() => {
                  setSelected(n);
                  setEditing(false);
                }}
                className={`w-full text-left card p-4 transition ${
                  selected?.id === n.id ? 'border-brand-600 ring-1 ring-brand-600' : 'hover:border-slate-300'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-sm font-semibold text-slate-900 line-clamp-2">{n.title}</h3>
                  {n.is_bookmarked && <Bookmark className="h-4 w-4 text-amber-500 fill-amber-500 shrink-0" />}
                </div>
                <div className="flex items-center gap-2 mt-2">
                  <Badge variant="brand">AI Study Guide</Badge>
                  <span className="text-xs text-slate-500">{n.flashcards.length} cards</span>
                </div>
              </button>
            ))}
          </div>

          {selected && (
            <div className="lg:col-span-3 card p-4 sm:p-6 space-y-5 min-w-0">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-slate-100">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">{selected.title}</h2>
                  {selected.llm_model_used && (
                    <p className="text-xs text-slate-500 mt-0.5">Synthesized by: {selected.llm_model_used}</p>
                  )}
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {selected.lecture_id && (
                    <button onClick={handleRegenerate} className="btn-secondary text-xs" disabled={regenerating}>
                      <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? 'animate-spin' : ''}`} /> Regenerate
                    </button>
                  )}
                  <button onClick={() => handleBookmark(selected)} className="btn-secondary text-xs px-2.5" aria-label="Bookmark note">
                    <Bookmark className={`h-4 w-4 ${selected.is_bookmarked ? 'fill-amber-500 text-amber-500' : ''}`} />
                  </button>
                  <button onClick={() => handleDownload(selected)} className="btn-secondary text-xs px-2.5" aria-label="Download markdown">
                    <Download className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => {
                      setDraft(selected.content_markdown);
                      setEditing(!editing);
                    }}
                    className="btn-secondary text-xs"
                  >
                    {editing ? 'Cancel' : 'Edit'}
                  </button>
                  <button onClick={() => handleDelete(selected.id)} className="btn-secondary text-xs text-rose-600 hover:bg-rose-50 px-2.5" aria-label="Delete note">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              {selected.uncertainty_disclosure && (
                <AlertBanner type="info" message={selected.uncertainty_disclosure} />
              )}

              {editing ? (
                <div className="space-y-3">
                  <textarea
                    rows={16}
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    className="input-field font-mono text-xs"
                  />
                  <button onClick={handleSaveEdit} className="btn-primary">Save Changes</button>
                </div>
              ) : (
                <>
                  <div className="flex flex-wrap gap-1.5 border-b border-slate-200 dark:border-white/10 pb-3">
                    {TABS.map((t) => (
                      <button
                        key={t.id}
                        onClick={() => setActiveTab(t.id)}
                        className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                          activeTab === t.id
                            ? 'bg-brand-600 text-white'
                            : 'bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-[#18181D] dark:text-zinc-300 dark:border dark:border-white/10 dark:hover:bg-[#222229]'
                        }`}
                      >
                        {t.label}
                      </button>
                    ))}
                  </div>

                  {activeTab === 'overview' && (
                    <div className="space-y-4 text-sm text-slate-700">
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200">
                        <p><strong>Instructor:</strong> {overview.instructor || 'Course Instructor'}</p>
                        <p><strong>Duration:</strong> {overview.duration || 'N/A'}</p>
                        <p><strong>Subject:</strong> {overview.subject || selected.title}</p>
                      </div>
                      {overview.overall_summary && <p className="leading-relaxed">{overview.overall_summary}</p>}
                      {Array.isArray(overview.learning_objectives) && overview.learning_objectives.length > 0 && (
                        <div>
                          <h3 className="font-semibold text-slate-900 mb-2">Learning Objectives</h3>
                          <ul className="list-disc pl-5 space-y-1">
                            {overview.learning_objectives.map((obj: string, i: number) => <li key={i}>{obj}</li>)}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}

                  {activeTab === 'summary' && (
                    <div className="text-sm text-slate-700 whitespace-pre-line leading-relaxed">
                      {sd.complete_summary || selected.content_markdown}
                    </div>
                  )}

                  {activeTab === 'chapters' && (
                    <div className="space-y-2.5">
                      {chapters.map((ch, i) => (
                        <div key={i} className="p-3.5 rounded-xl border border-slate-200 flex items-start justify-between gap-3">
                          <div>
                            <p className="font-semibold text-sm text-slate-900">{ch.title}</p>
                            {ch.description && <p className="text-xs text-slate-600 mt-0.5">{ch.description}</p>}
                          </div>
                          {selected.youtube_video_id ? (
                            <a
                              href={`https://www.youtube.com/watch?v=${selected.youtube_video_id}&t=${Math.floor(ch.start_seconds || 0)}s`}
                              target="_blank"
                              rel="noreferrer"
                              className="text-xs font-mono font-semibold text-brand-600 hover:underline shrink-0"
                            >
                              {ch.timestamp} ↗
                            </a>
                          ) : (
                            <Badge variant="neutral">{ch.timestamp}</Badge>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {activeTab === 'topics' && (
                    <div className="space-y-3">
                      {topicNotes.map((tn, i) => {
                        const isOpen = expandedTopics[i] ?? true;
                        return (
                          <div key={i} className="border border-slate-200 rounded-xl overflow-hidden">
                            <button
                              type="button"
                              onClick={() => setExpandedTopics((p) => ({ ...p, [i]: !isOpen }))}
                              className="w-full px-4 py-3 bg-slate-50 flex items-center justify-between text-left"
                            >
                              <span className="font-semibold text-sm text-slate-900">
                                {tn.topic || tn.heading} <span className="text-xs font-mono text-brand-600 ml-2">{tn.timestamp}</span>
                              </span>
                              {isOpen ? <ChevronUp className="h-4 w-4 text-slate-500" /> : <ChevronDown className="h-4 w-4 text-slate-500" />}
                            </button>
                            {isOpen && (
                              <div className="p-4 text-sm text-slate-700 space-y-2">
                                <p className="leading-relaxed">{tn.explanation}</p>
                                {Array.isArray(tn.core_concepts) && tn.core_concepts.length > 0 && (
                                  <ul className="list-disc pl-5 text-xs space-y-1">
                                    {tn.core_concepts.map((c: string, j: number) => <li key={j}>{c}</li>)}
                                  </ul>
                                )}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {activeTab === 'formulas_code' && (
                    <div className="space-y-4">
                      {formulas.length > 0 && (
                        <div>
                          <h3 className="font-semibold text-sm text-slate-900 mb-2">Formulas &amp; Rules</h3>
                          <ul className="list-disc pl-5 text-sm text-slate-700 space-y-1">
                            {formulas.map((f, i) => <li key={i}>{f}</li>)}
                          </ul>
                        </div>
                      )}
                      {codeExamples.length > 0 && (
                        <div className="space-y-3">
                          <h3 className="font-semibold text-sm text-slate-900">Code Examples</h3>
                          {codeExamples.map((ce, i) => (
                            <div key={i} className="border border-slate-200 rounded-xl p-4 space-y-2">
                              <p className="font-semibold text-sm text-slate-900">{ce.title}</p>
                              <pre className="bg-slate-900 text-slate-100 p-3 rounded-lg text-xs overflow-x-auto">{ce.code}</pre>
                              {ce.explanation && <p className="text-xs text-slate-600">{ce.explanation}</p>}
                            </div>
                          ))}
                        </div>
                      )}
                      {formulas.length === 0 && codeExamples.length === 0 && (
                        <p className="text-sm text-slate-500">No formulas or code examples were present in this lecture.</p>
                      )}
                    </div>
                  )}

                  {activeTab === 'flashcards' && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      {selected.flashcards.map((fc) => (
                        <div key={fc.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50/60">
                          <p className="text-xs font-semibold text-brand-700 mb-1">Q: {fc.front_question}</p>
                          <p className="text-xs text-slate-700">A: {fc.back_answer}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {activeTab === 'questions' && (
                    <div className="space-y-3">
                      {practiceQuestions.length === 0 ? (
                        <p className="text-sm text-slate-500">No practice questions generated for this note.</p>
                      ) : (
                        practiceQuestions.map((pq, i) => (
                          <div key={i} className="p-4 rounded-xl border border-slate-200 space-y-1.5 text-sm">
                            <div className="flex items-center justify-between">
                              <span className="font-semibold text-slate-900">Q{i + 1}. {pq.question}</span>
                              {pq.type && <Badge variant="neutral">{pq.type}</Badge>}
                            </div>
                            <p className="text-xs text-emerald-700 font-medium">Answer: {pq.correct_answer}</p>
                            {pq.explanation && <p className="text-xs text-slate-600">{pq.explanation}</p>}
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {activeTab === 'revision' && (
                    <div className="space-y-4 text-sm text-slate-700">
                      {sd.revision_summary && <p className="whitespace-pre-line leading-relaxed">{sd.revision_summary}</p>}
                      {Array.isArray(sd.key_takeaways) && sd.key_takeaways.length > 0 && (
                        <div>
                          <h3 className="font-semibold text-slate-900 mb-2">Key Takeaways</h3>
                          <ul className="list-disc pl-5 space-y-1">
                            {sd.key_takeaways.map((k: string, i: number) => <li key={i}>{k}</li>)}
                          </ul>
                        </div>
                      )}
                    </div>
                  )}

                  {activeTab === 'transcript' && (
                    <div className="bg-slate-50 p-4 rounded-xl border border-slate-200 text-xs text-slate-700 whitespace-pre-wrap leading-relaxed max-h-96 overflow-y-auto">
                      {transcriptText || 'Loading transcript...'}
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
