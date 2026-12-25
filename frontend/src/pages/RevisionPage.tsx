import React, { useEffect, useState } from 'react';
import { Bookmark, CheckCircle2, RotateCcw, Trash2 } from 'lucide-react';
import { apiClient } from '../services/apiClient';
import { Flashcard, GeneratedNote, TopicMastery } from '../types';
import { Badge, PageHeader, ProgressBar, Spinner } from '../components/ui';

export const RevisionPage: React.FC = () => {
  const [notes, setNotes] = useState<GeneratedNote[]>([]);
  const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
  const [weakTopics, setWeakTopics] = useState<TopicMastery[]>([]);
  const [flipped, setFlipped] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);

  const load = () => {
    Promise.all([
      apiClient.get<GeneratedNote[]>('/notes', { params: { bookmarked_only: true } }),
      apiClient.get<Flashcard[]>('/notes/flashcards/all'),
      apiClient.get<{ items: TopicMastery[] }>('/ml/mastery'),
    ])
      .then(([nRes, fRes, mRes]) => {
        setNotes(nRes.data);
        setFlashcards(fRes.data);
        setWeakTopics(mRes.data.items.filter((m) => m.status !== 'mastered'));
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const toggleMastered = async (fc: Flashcard) => {
    await apiClient.patch(`/notes/flashcards/${fc.id}`, {
      is_mastered: !fc.is_mastered,
      increment_review: true,
    });
    load();
  };

  if (loading) return <Spinner label="Loading revision workspace..." />;

  return (
    <div>
      <PageHeader
        title="Revision Workspace"
        subtitle="Mastery-prioritized review queue, bookmarked lecture notes, and active recall flashcards."
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <section>
            <h2 className="text-base font-semibold text-slate-900 mb-3 flex items-center gap-2">
              <RotateCcw className="h-4 w-4 text-brand-600" /> Flashcards ({flashcards.length})
            </h2>
            {flashcards.length === 0 ? (
              <div className="card p-6 text-sm text-slate-500">
                Process a lecture to automatically generate flashcards for spaced revision.
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {flashcards.map((fc) => {
                  const isFlipped = !!flipped[fc.id];
                  return (
                    <div key={fc.id} className="card p-5 flex flex-col justify-between min-h-[150px]">
                      <div
                        className="cursor-pointer"
                        onClick={() => setFlipped((p) => ({ ...p, [fc.id]: !p[fc.id] }))}
                      >
                        <Badge variant={isFlipped ? 'success' : 'brand'}>
                          {isFlipped ? 'Answer' : 'Question'}
                        </Badge>
                        <p className="text-sm text-slate-800 mt-3 leading-relaxed">
                          {isFlipped ? fc.back_answer : fc.front_question}
                        </p>
                      </div>
                      <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
                        <span className="text-slate-400">Click card to flip</span>
                        <div className="flex items-center gap-3">
                          <button
                            onClick={() => toggleMastered(fc)}
                            className={`inline-flex items-center gap-1 font-medium ${fc.is_mastered ? 'text-emerald-600' : 'text-slate-600 hover:text-brand-600'}`}
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" /> {fc.is_mastered ? 'Mastered' : 'Mark mastered'}
                          </button>
                          <button
                            onClick={async () => {
                              await apiClient.delete(`/notes/flashcards/${fc.id}`);
                              load();
                            }}
                            className="text-slate-400 hover:text-rose-600"
                            title="Delete flashcard"
                            aria-label="Delete flashcard"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          <section>
            <h2 className="text-base font-semibold text-slate-900 mb-3 flex items-center gap-2">
              <Bookmark className="h-4 w-4 text-amber-500" /> Bookmarked Notes ({notes.length})
            </h2>
            {notes.length === 0 ? (
              <div className="card p-6 text-sm text-slate-500">No bookmarked notes yet.</div>
            ) : (
              <div className="space-y-3">
                {notes.map((n) => (
                  <div key={n.id} className="card p-4">
                    <h3 className="font-semibold text-sm text-slate-900">{n.title}</h3>
                    <p className="text-xs text-slate-500 mt-1 line-clamp-2">{n.content_markdown}</p>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>

        <div className="card p-5 h-fit">
          <h2 className="font-semibold text-sm text-slate-900 mb-3">Priority Revision List</h2>
          {weakTopics.length === 0 ? (
            <p className="text-xs text-slate-500">No weak or developing topics flagged yet.</p>
          ) : (
            <div className="space-y-3">
              {weakTopics.map((wt) => (
                <div key={wt.topic_id} className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                  <div className="flex justify-between text-xs font-medium mb-1">
                    <span>{wt.topic_title}</span>
                    <span>{Math.round(wt.mastery_probability * 100)}%</span>
                  </div>
                  <ProgressBar value={wt.mastery_probability * 100} colorClass={wt.status === 'weak' ? 'bg-rose-500' : 'bg-amber-500'} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
