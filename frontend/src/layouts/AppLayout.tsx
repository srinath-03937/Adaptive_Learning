import React, { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  Brain,
  BrainCircuit,
  ClipboardCheck,
  FileText,
  LayoutDashboard,
  Map,
  Menu,
  Settings,
  X,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { ThemeToggle } from '../hooks/useTheme';

interface NavGroup {
  label: string;
  to: string;
  icon: React.FC<{ className?: string }>;
  matches: string[];
  subLinks?: { label: string; to: string }[];
}

const navGroups: NavGroup[] = [
  {
    label: 'Dashboard',
    to: '/dashboard',
    icon: LayoutDashboard,
    matches: ['/dashboard', '/analytics'],
    subLinks: [
      { label: 'Overview', to: '/dashboard' },
      { label: 'Detailed Analytics', to: '/analytics' },
    ],
  },
  {
    label: 'Learning & Roadmaps',
    to: '/roadmap',
    icon: Map,
    matches: ['/roadmap', '/courses', '/topics', '/certifications'],
    subLinks: [
      { label: 'My Roadmaps', to: '/roadmap' },
      { label: 'Explore Courses', to: '/courses' },
      { label: 'Certifications', to: '/certifications' },
    ],
  },
  {
    label: 'Videos & Notes',
    to: '/notes',
    icon: FileText,
    matches: ['/notes', '/resources', '/videos', '/lectures', '/revision'],
    subLinks: [
      { label: 'Lecture Notes', to: '/notes' },
      { label: 'Process Video', to: '/lectures/process' },
      { label: 'YouTube Resources', to: '/resources' },
      { label: 'Revision & Flashcards', to: '/revision' },
    ],
  },
  {
    label: 'Assessments',
    to: '/assessments',
    icon: ClipboardCheck,
    matches: ['/assessments'],
  },
  {
    label: 'AI & Exam Prep',
    to: '/rag',
    icon: Brain,
    matches: ['/rag', '/adaptive'],
    subLinks: [
      { label: 'RAG Exam Tutor', to: '/rag' },
      { label: 'Adaptive ML Insights', to: '/adaptive' },
    ],
  },
];

function getInitials(name?: string): string {
  if (!name) return 'AL';
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('');
}

export const AppLayout: React.FC = () => {
  const { user } = useAuth();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const accountRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setAccountOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (accountRef.current && !accountRef.current.contains(e.target as Node)) {
        setAccountOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const activeGroup = navGroups.find((g) =>
    g.matches.some((m) => location.pathname === m || location.pathname.startsWith(`${m}/`))
  );

  return (
    <div className="min-h-screen flex">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Dual-Theme Bento Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 flex flex-col border-r transition-transform duration-200 lg:static lg:translate-x-0
        bg-white border-slate-200/80 text-[#20212B]
        dark:bg-[#0D0D10]/90 dark:backdrop-blur-xl dark:border-white/10 dark:text-[#FAFAFA] ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-slate-200/80 dark:border-white/10">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-[#6554D9] dark:bg-[#7C5CFA] text-white flex items-center justify-center shadow-sm">
              <BrainCircuit className="h-5 w-5" />
            </div>
            <span className="font-display font-bold text-base tracking-tight">AdaptLearn</span>
          </div>
          <div className="flex items-center gap-1">
            <button
              className="lg:hidden p-1.5 text-[#626575] dark:text-[#A8B4CA]"
              onClick={() => setSidebarOpen(false)}
              aria-label="Close sidebar"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-5 space-y-1.5" aria-label="Main navigation">
          {navGroups.map(({ label, to, icon: Icon, matches }) => {
            const isGroupActive = matches.some(
              (m) => location.pathname === m || location.pathname.startsWith(`${m}/`)
            );
            return (
              <NavLink
                key={to}
                to={to}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-semibold transition-all ${
                  isGroupActive
                    ? 'bg-[#EAE4FF] text-[#4C3BBF] dark:bg-violet-500/20 dark:text-[#FAFAFA] dark:border dark:border-violet-400/30'
                    : 'text-[#626575] hover:bg-[#F2F0EC] hover:text-[#20212B] dark:text-zinc-400 dark:hover:bg-[#18181D] dark:hover:text-[#FAFAFA]'
                }`}
              >
                <Icon className={`h-4 w-4 shrink-0 ${isGroupActive ? 'text-[#6554D9] dark:text-[#A78BFA]' : ''}`} />
                <span className="truncate">{label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-3 border-t border-slate-200/80 dark:border-white/10">
          <div className="flex items-center justify-between gap-2 px-1">
            <Link
              to="/profile"
              onClick={() => setSidebarOpen(false)}
              className={`flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-semibold transition flex-1 ${
                location.pathname === '/profile'
                  ? 'bg-[#EAE4FF] text-[#4C3BBF] dark:bg-violet-500/20 dark:text-[#FAFAFA] dark:border dark:border-violet-400/30'
                  : 'text-[#626575] hover:bg-[#F2F0EC] hover:text-[#20212B] dark:text-zinc-400 dark:hover:bg-[#18181D] dark:hover:text-[#FAFAFA]'
              }`}
            >
              <Settings className="h-4 w-4 shrink-0" />
              <span>Settings</span>
            </Link>
            <ThemeToggle className="px-2.5 py-2" />
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 sm:h-16 bg-white/90 dark:bg-[#0D0D10]/85 backdrop-blur-xl border-b border-slate-200/80 dark:border-white/10 px-4 sm:px-6 lg:px-8 flex items-center justify-between gap-3 sticky top-0 z-20">
          <div className="flex items-center gap-2.5 min-w-0">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-1.5 rounded-lg text-[#626575] dark:text-zinc-400 hover:bg-[#F2F0EC] dark:hover:bg-[#18181D]"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="lg:hidden font-display font-bold text-sm truncate">AdaptLearn</span>
          </div>

          <div className="relative" ref={accountRef}>
            <button
              type="button"
              onClick={() => setAccountOpen((prev) => !prev)}
              className="h-9 w-9 rounded-full bg-[#EAE4FF] text-[#6554D9] dark:bg-violet-500/20 dark:text-violet-200 border border-[#6554D9]/20 dark:border-violet-400/30 flex items-center justify-center text-xs font-bold hover:opacity-90 focus:outline-none focus:ring-2 focus:ring-[#6554D9]/40 transition"
              aria-label="Account details"
              aria-expanded={accountOpen}
            >
              {getInitials(user?.full_name)}
            </button>

            {accountOpen && (
              <div className="absolute right-0 mt-2 w-64 rounded-2xl border border-slate-200/80 dark:border-white/10 bg-white dark:bg-[#141418] shadow-elevated p-3.5 z-30">
                <p className="text-xs font-semibold text-[#20212B] dark:text-[#FAFAFA] truncate">
                  {user?.full_name || 'Learner'}
                </p>
                <p className="text-xs text-[#626575] dark:text-zinc-400 truncate mt-0.5">
                  {user?.email || 'No email'}
                </p>
                <div className="mt-3 pt-2.5 border-t border-slate-200/70 dark:border-white/10">
                  <Link
                    to="/profile"
                    onClick={() => setAccountOpen(false)}
                    className="flex items-center gap-2 text-xs font-semibold text-[#6554D9] dark:text-[#A78BFA] hover:underline"
                  >
                    <Settings className="h-3.5 w-3.5" /> Manage Profile &amp; Settings
                  </Link>
                </div>
              </div>
            )}
          </div>
        </header>

        {/* Contextual Sub-Navigation Bar */}
        {activeGroup?.subLinks && activeGroup.subLinks.length > 1 && (
          <div className="bg-white/75 dark:bg-[#0D0D10]/75 backdrop-blur-xl border-b border-slate-200/70 dark:border-white/10 px-4 sm:px-6 lg:px-8">
            <div className="max-w-7xl mx-auto flex items-center gap-2 overflow-x-auto py-2.5">
              {activeGroup.subLinks.map((sub) => {
                const subActive = location.pathname === sub.to;
                return (
                  <Link
                    key={sub.to}
                    to={sub.to}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition ${
                      subActive
                        ? 'bg-[#EAE4FF] text-[#4C3BBF] border border-[#6554D9]/20 dark:bg-violet-500/20 dark:text-[#FAFAFA] dark:border-violet-400/30'
                        : 'text-[#626575] hover:bg-[#F2F0EC] hover:text-[#20212B] dark:text-zinc-400 dark:hover:bg-[#18181D] dark:hover:text-[#FAFAFA]'
                    }`}
                  >
                    {sub.label}
                  </Link>
                );
              })}
            </div>
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
