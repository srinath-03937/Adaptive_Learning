import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  Brain,
  CheckCircle2,
  FileText,
  GraduationCap,
  Map,
  Search,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import { ThemeToggle } from '../hooks/useTheme';

const features = [
  {
    icon: Map,
    bentoClass: 'bento-lavender',
    iconClass: 'bg-white/80 text-[#6554D9] dark:bg-violet-500/20 dark:text-violet-300',
    title: 'Dynamic Roadmaps for Any Subject',
    desc: 'Search any course or exam—Gemini AI builds a feasibility-checked, prerequisite-ordered study plan.',
  },
  {
    icon: Brain,
    bentoClass: 'bento-peach',
    iconClass: 'bg-white/80 text-orange-600 dark:bg-cyan-500/20 dark:text-cyan-300',
    title: '4-Model ML Engine',
    desc: 'Bayesian Knowledge Tracing, XGBoost performance prediction, hybrid recommendations, and risk alerts.',
  },
  {
    icon: FileText,
    bentoClass: 'bento-mint',
    iconClass: 'bg-white/80 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300',
    title: 'Two-Tier Lecture Notes',
    desc: 'Caption extraction with Whisper audio fallback producing structured notes, flashcards, and quizzes.',
  },
  {
    icon: Sparkles,
    bentoClass: 'bento-butter',
    iconClass: 'bg-white/80 text-amber-700 dark:bg-violet-500/20 dark:text-violet-300',
    title: 'Smart RAG Categorization',
    desc: 'Automatically detects textbook-heavy courses, fetches official notes when available, or uses LLM guidance.',
  },
];

export const LandingPage: React.FC = () => (
  <div className="min-h-screen">
    <header className="border-b border-slate-200/80 dark:border-[rgba(180,195,230,0.14)] sticky top-0 bg-white/85 dark:bg-[#0B1020]/85 backdrop-blur-md z-20">
      <div className="max-w-6xl mx-auto px-3 sm:px-6 h-16 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <div className="h-8 w-8 sm:h-9 sm:w-9 rounded-xl bg-[#6554D9] dark:bg-[#7C5CFA] text-white flex items-center justify-center shadow-sm shrink-0">
            <GraduationCap className="h-4 w-4 sm:h-5 sm:w-5" />
          </div>
          <div className="min-w-0">
            <span className="font-display font-bold text-sm sm:text-base tracking-tight">AdaptLearn</span>
            <span className="hidden sm:inline text-xs text-[#626575] dark:text-[#A8B4CA] ml-2 font-medium">
              Universal Learning AI
            </span>
          </div>
        </div>
        <div className="flex items-center gap-1.5 sm:gap-2.5 shrink-0">
          <ThemeToggle className="px-2 py-1.5 sm:px-2.5 sm:py-2" />
          <Link to="/login" className="text-xs sm:text-sm font-semibold text-[#20212B] dark:text-[#F1F5FF] hover:text-[#6554D9] dark:hover:text-[#A78BFA] px-1.5 sm:px-3 py-2 whitespace-nowrap">
            Log in
          </Link>
          <Link to="/register" className="btn-primary px-2.5 sm:px-4 py-1.5 sm:py-2 text-xs sm:text-sm whitespace-nowrap">
            Get Started <ArrowRight className="hidden sm:inline h-4 w-4" />
          </Link>
        </div>
      </div>
    </header>

    {/* Bento Hero Grid */}
    <section className="max-w-6xl mx-auto px-4 sm:px-6 py-12 lg:py-16">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        {/* Main Hero Bento Tile */}
        <div className="lg:col-span-7 card p-8 sm:p-10 flex flex-col justify-between">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full bg-[#EAE4FF] text-[#4C3BBF] dark:bg-violet-500/20 dark:text-violet-200 px-3.5 py-1.5 text-xs font-semibold mb-6">
              <Sparkles className="h-3.5 w-3.5" /> Universal Learning • Gemini AI • Adaptive ML • RAG
            </span>
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight leading-[1.1]">
              Adaptive Learning and Intelligent Education Platform
            </h1>
            <p className="mt-5 text-base sm:text-lg text-[#626575] dark:text-[#A8B4CA] leading-relaxed">
              Search and master <strong className="text-[#20212B] dark:text-[#F1F5FF] font-semibold">any course, subject, or competitive exam</strong>.
              The platform dynamically builds your syllabus, categorizes textbook RAG needs, adapts your roadmap, and tracks mastery.
            </p>
          </div>
          <div className="mt-8">
            <div className="flex flex-wrap items-center gap-3.5">
              <Link to="/register" className="btn-primary px-6 py-3 text-base">
                Start Learning Free <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/login" className="btn-secondary px-6 py-3 text-base">
                <BookOpen className="h-4 w-4" /> Sign In to Workspace
              </Link>
            </div>
            <div className="mt-6 flex flex-wrap items-center gap-5 text-xs font-medium text-[#626575] dark:text-[#A8B4CA]">
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" /> Any Course or Exam</span>
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" /> 4 Real ML Pipelines</span>
              <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" /> Auto Official Notes / LLM</span>
            </div>
          </div>
        </div>

        {/* Right Bento Stack */}
        <div className="lg:col-span-5 grid grid-cols-1 gap-6">
          <div className="bento-lavender p-6 flex flex-col justify-between">
            <div className="flex items-center justify-between mb-4">
              <span className="text-xs font-bold uppercase tracking-wider text-[#4C3BBF] dark:text-violet-300">
                Universal Course Engine
              </span>
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700 dark:text-cyan-300">
                <span className="h-2 w-2 rounded-full bg-emerald-500 dark:bg-cyan-400 animate-pulse" /> Dynamic
              </span>
            </div>
            <div className="p-3.5 rounded-xl bg-white/85 dark:bg-[#151D30]/90 border border-slate-200/70 dark:border-[rgba(180,195,230,0.16)] flex items-center gap-2.5 text-xs text-[#626575] dark:text-[#A8B4CA] mb-4">
              <Search className="h-4 w-4 text-[#6554D9] dark:text-[#A78BFA] shrink-0" />
              <span>Search any subject, certification, or exam...</span>
            </div>
            <div className="p-4 rounded-xl bg-white/85 dark:bg-[#151D30]/90 border border-slate-200/70 dark:border-[rgba(180,195,230,0.16)] flex items-center justify-between">
              <div>
                <p className="font-semibold text-sm">AI Curriculum &amp; RAG Check</p>
                <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-0.5">Categorizes textbook vs. practice track</p>
              </div>
              <span className="px-2.5 py-1 rounded-lg bg-[#EAE4FF] text-[#4C3BBF] dark:bg-violet-500/20 dark:text-violet-200 text-xs font-semibold">
                Gemini
              </span>
            </div>
          </div>

          <div className="bento-mint p-6 flex items-center justify-between">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-emerald-800 dark:text-emerald-300 mb-1">
                Adaptive Intelligence
              </p>
              <p className="font-bold text-base">BKT Mastery &amp; XGBoost</p>
              <p className="text-xs text-[#626575] dark:text-[#A8B4CA] mt-0.5">Updates after every quiz &amp; study session</p>
            </div>
            <div className="h-12 w-12 rounded-2xl bg-white/85 dark:bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 flex items-center justify-center shrink-0">
              <TrendingUp className="h-6 w-6" />
            </div>
          </div>
        </div>
      </div>
    </section>

    {/* Features Bento Grid */}
    <section className="max-w-6xl mx-auto px-4 sm:px-6 pb-16">
      <div className="text-center mb-8">
        <h2 className="text-2xl sm:text-3xl font-bold">
          Connected End-to-End Learning Workflow
        </h2>
        <p className="text-sm text-[#626575] dark:text-[#A8B4CA] mt-2">
          Nothing is hardcoded—your searched course drives the entire roadmap, resources, assessments, and RAG engine.
        </p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        {features.map(({ icon: Icon, bentoClass, iconClass, title, desc }) => (
          <div key={title} className={`${bentoClass} p-6 transition-transform duration-200 hover:-translate-y-0.5`}>
            <div className={`h-11 w-11 rounded-xl ${iconClass} flex items-center justify-center mb-4`}>
              <Icon className="h-5 w-5" />
            </div>
            <h3 className="font-bold mb-2">{title}</h3>
            <p className="text-sm text-[#626575] dark:text-[#A8B4CA] leading-relaxed">{desc}</p>
          </div>
        ))}
      </div>
    </section>

    <footer className="border-t border-slate-200/80 dark:border-[rgba(180,195,230,0.14)] bg-white/60 dark:bg-[#151D30]/60 py-8 text-center text-xs text-[#626575] dark:text-[#A8B4CA]">
      Adaptive Learning and Intelligent Education Platform • Universal Course Engine • Built with FastAPI, React, Gemini &amp; pgvector
    </footer>
  </div>
);
