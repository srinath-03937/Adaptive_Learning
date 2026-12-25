import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { BookOpen, FileUp, Send, Sparkles, Trash2 } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { CourseSummary, RagAskResponse, RagDocument } from '../types';
import { AlertBanner, Badge, EmptyState, PageHeader, Spinner } from '../components/ui';

export const RagExamPrepPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [courses, setCourses] = useState<CourseSummary[]>([]);
  const [loadingCourses, setLoadingCourses] = useState(true);
  const [domain, setDomain] = useState(searchParams.get('domain') || '');
  const [docs, setDocs] = useState<RagDocument[]>([]);
  const [question, setQuestion] = useState('');
  const [conversationId, setConversationId] = useState<string | undefined>(undefined);
  const [answers, setAnswers] = useState<RagAskResponse[]>([]);
  const [asking, setAsking] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [docTitle, setDocTitle] = useState('');
  const [chapter, setChapter] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loadingDocs, setLoadingDocs] = useState(false);

  useEffect(() => {
    apiClient
      .get<CourseSummary[]>('/courses')
      .then((res) => {
        setCourses(res.data);
        if (!domain && res.data.length > 0) {
          const ragCourse = res.data.find((c) => c.requires_rag) || res.data[0];
          setDomain(ragCourse.domain);
        }
      })
      .finally(() => setLoadingCourses(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadDocs = (targetDomain: string) => {
    if (!targetDomain) return;
    setLoadingDocs(true);
    apiClient
      .get<RagDocument[]>('/rag/documents', { params: { domain: targetDomain } })
      .then((res) => setDocs(res.data))
      .catch((err) => setError(extractApiError(err, 'Failed to load reference documents.')))
      .finally(() => setLoadingDocs(false));
  };

  useEffect(() => {
    if (domain) loadDocs(domain);
  }, [domain]);

  if (loadingCourses) return <Spinner label="Loading your courses..." />;

  if (courses.length === 0) {
    return (
      <div>
        <PageHeader title="Exam Preparation & RAG Tutor" subtitle="Textbook-grounded Q&A for your selected courses." />
        <EmptyState
          icon={<Sparkles className="h-6 w-6" />}
          title="No courses added yet"
          description="Search and start any course first. The platform will automatically determine if it requires textbook RAG and fetch official notes if available."
          action={<Link to="/courses" className="btn-primary">Search Any Course</Link>}
        />
      </div>
    );
  }

  const activeCourse = courses.find((c) => c.domain === domain || c.title === domain);
  const domainOptions = Array.from(new Set(courses.map((c) => c.domain)));

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || !domain) return;
    setAsking(true);
    setError(null);
    try {
      const { data } = await apiClient.post<RagAskResponse>('/rag/ask', {
        question: question.trim(),
        domain,
        conversation_id: conversationId,
        top_k: 5,
        similarity_threshold: 0.15,
      });
      setConversationId(data.conversation_id);
      setAnswers((prev) => [data, ...prev]);
      setQuestion('');
    } catch (err) {
      setError(extractApiError(err, 'Failed to query RAG engine.'));
    } finally {
      setAsking(false);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !domain) return;
    setUploading(true);
    setError(null);
    const form = new FormData();
    form.append('file', file);
    form.append('title', docTitle.trim() || file.name);
    form.append('domain', domain);
    form.append('source_name', 'Authorized Reference Material');
    if (chapter.trim()) form.append('chapter', chapter.trim());
    try {
      await apiClient.post('/rag/documents', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setFile(null);
      setDocTitle('');
      setChapter('');
      loadDocs(domain);
    } catch (err) {
      setError(extractApiError(err, 'Document upload failed.'));
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteDoc = async (docId: string) => {
    try {
      await apiClient.delete(`/rag/documents/${docId}`);
      loadDocs(domain);
    } catch (err) {
      setError(extractApiError(err, 'Could not delete document.'));
    }
  };

  return (
    <div>
      <PageHeader
        title="Exam Preparation & RAG Tutor"
        subtitle="Textbook-grounded Q&A with citations when official notes are available, and transparent Gemini LLM fallback when unavailable."
        actions={
          <select
            className="input-field w-56"
            value={domain}
            onChange={(e) => {
              setDomain(e.target.value);
              setConversationId(undefined);
              setAnswers([]);
            }}
            aria-label="Select course domain"
          >
            {domainOptions.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        }
      />
      {error && <div className="mb-4"><AlertBanner type="error" message={error} /></div>}

      {activeCourse && !activeCourse.requires_rag && (
        <div className="mb-5">
          <AlertBanner
            type="info"
            title="RAG Not Required for This Track"
            message={activeCourse.rag_category_reason || 'This course is categorized as a practical/skill track, though you can still upload reference PDFs if desired.'}
          />
        </div>
      )}

      {activeCourse && activeCourse.requires_rag && activeCourse.official_notes_status === 'unavailable' && (
        <div className="mb-5">
          <AlertBanner
            type="warning"
            title="Official Notes Not Available"
            message={
              activeCourse.official_notes_message ||
              'Official downloadable notes were not found for this course. Questions will be answered directly by the Gemini LLM, or you can upload your own authorized PDF/TXT notes.'
            }
          />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-5">
          <form onSubmit={handleAsk} className="card p-5 space-y-3">
            <label htmlFor="rag-question" className="text-sm font-semibold text-slate-800 flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-brand-600" /> Ask a Question ({domain})
            </label>
            <div className="flex gap-2">
              <input
                id="rag-question"
                className="input-field"
                placeholder={`Ask anything about ${domain}...`}
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
              />
              <button type="submit" className="btn-primary shrink-0" disabled={asking}>
                <Send className="h-4 w-4" /> {asking ? 'Searching...' : 'Ask'}
              </button>
            </div>
          </form>

          {answers.map((ans, idx) => (
            <div key={idx} className="card p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-semibold text-slate-900">{ans.question}</h3>
                <div className="flex items-center gap-2">
                  <Badge variant="neutral">{ans.llm_mode}</Badge>
                  <Badge variant={ans.has_sufficient_evidence ? 'success' : 'warning'}>
                    {ans.has_sufficient_evidence ? `Grounded (${Math.round(ans.top_similarity_score * 100)}%)` : 'No RAG Citations'}
                  </Badge>
                </div>
              </div>
              {ans.notice && <AlertBanner type="info" message={ans.notice} />}
              <div>
                <p className="text-xs font-semibold uppercase text-brand-700 mb-1">Answer</p>
                <p className="text-sm text-slate-900 whitespace-pre-line leading-relaxed">{ans.direct_answer}</p>
              </div>
              <div>
                <p className="text-xs font-semibold uppercase text-slate-500 mb-1">Explanation</p>
                <p className="text-sm text-slate-700 whitespace-pre-line leading-relaxed">{ans.detailed_explanation}</p>
              </div>
              {ans.important_concepts.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {ans.important_concepts.map((c, i) => <Badge key={i} variant="brand">{c}</Badge>)}
                </div>
              )}
              {ans.citations.length > 0 && (
                <div className="border-t border-slate-100 pt-3">
                  <p className="text-xs font-semibold uppercase text-slate-500 mb-2">Verified Source Citations</p>
                  <div className="space-y-2">
                    {ans.citations.map((cit, i) => (
                      <div key={i} className="text-xs bg-slate-50 p-3 rounded-lg border border-slate-200">
                        <p className="font-semibold text-slate-800">
                          [{i + 1}] {cit.source_name} — {cit.chapter || cit.document_title} (p. {cit.page_number ?? 'N/A'})
                        </p>
                        <p className="text-slate-600 mt-1">{cit.excerpt}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>

        <div className="space-y-5">
          <form onSubmit={handleUpload} className="card p-5 space-y-3">
            <h2 className="font-semibold text-sm text-slate-900 flex items-center gap-2">
              <FileUp className="h-4 w-4 text-brand-600" /> Upload Authorized Material
            </h2>
            <input
              type="file"
              accept=".pdf,.txt,.md"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="text-xs text-slate-600 w-full"
              required
            />
            <input className="input-field text-xs" placeholder="Document title" value={docTitle} onChange={(e) => setDocTitle(e.target.value)} required />
            <input className="input-field text-xs" placeholder="Chapter (optional)" value={chapter} onChange={(e) => setChapter(e.target.value)} />
            <button type="submit" className="btn-secondary w-full text-xs" disabled={uploading || !file}>
              {uploading ? 'Indexing Chunks...' : 'Upload & Embed'}
            </button>
          </form>

          <div className="card p-5">
            <h2 className="font-semibold text-sm text-slate-900 flex items-center gap-2 mb-3">
              <BookOpen className="h-4 w-4 text-brand-600" /> Indexed Corpus ({docs.length})
            </h2>
            {loadingDocs ? (
              <Spinner label="Loading corpus..." />
            ) : docs.length === 0 ? (
              <p className="text-xs text-slate-500">
                No official documents indexed for <strong>{domain}</strong> yet.
              </p>
            ) : (
              <div className="space-y-2.5">
                {docs.map((d) => (
                  <div key={d.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <p className="font-semibold text-slate-800">{d.title}</p>
                      {!d.is_shared && (
                        <button onClick={() => handleDeleteDoc(d.id)} className="text-slate-400 hover:text-rose-600" aria-label="Delete document">
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                    <p className="text-slate-500 mt-1">{d.chunk_count} chunks • {d.file_type.toUpperCase()}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
