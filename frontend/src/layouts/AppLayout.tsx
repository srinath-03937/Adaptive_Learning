import React, { useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Brain,
  ClipboardCheck,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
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
  {
    label: 'Settings',
    to: '/profile',
    icon: Settings,
    matches: ['/profile'],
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
  const { user, profile, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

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
        dark:bg-[#0E1528]/95 dark:border-[rgba(180,195,230,0.14)] dark:text-[#F1F5FF] ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-slate-200/80 dark:border-[rgba(180,195,230,0.12)]">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-[#6554D9] dark:bg-[#7C5CFA] text-white flex items-center justify-center shadow-sm">
              <GraduationCap className="h-5 w-5" />
            </div>
            <div className="leading-tight">
              <span className="font-display font-bold text-sm block tracking-tight">AdaptLearn</span>
              <span className="text-[11px] text-[#626575] dark:text-[#A8B4CA]">Bento Workspace</span>
            </div>
          </div>
          <div className="flex items-center gap-1">
            <ThemeToggle className="hidden lg:inline-flex px-2 py-1.5" />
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
                    ? 'bg-[#EAE4FF] text-[#4C3BBF] dark:bg-violet-500/20 dark:text-[#F1F5FF] dark:border dark:border-violet-400/30'
                    : 'text-[#626575] hover:bg-[#F2F0EC] hover:text-[#20212B] dark:text-[#A8B4CA] dark:hover:bg-[#1D2940] dark:hover:text-[#F1F5FF]'
                }`}
              >
                <Icon className={`h-4 w-4 shrink-0 ${isGroupActive ? 'text-[#6554D9] dark:text-[#A78BFA]' : ''}`} />
                <span className="truncate">{label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-3 border-t border-slate-200/80 dark:border-[rgba(180,195,230,0.12)]">
          <div className="flex items-center justify-between gap-2 px-2.5 py-2 rounded-2xl bg-[#F8F7F4] dark:bg-[#151D30] border border-slate-200/70 dark:border-[rgba(180,195,230,0.14)]">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="h-8 w-8 rounded-xl bg-[#EAE4FF] text-[#6554D9] dark:bg-violet-500/20 dark:text-violet-200 flex items-center justify-center text-xs font-bold shrink-0">
                {getInitials(user?.full_name)}
              </div>
              <div className="min-w-0">
                <p className="text-xs font-semibold truncate">{user?.full_name || 'Learner'}</p>
                <p className="text-[11px] text-[#626575] dark:text-[#A8B4CA] truncate">
                  {profile?.preferred_language || user?.preferred_language || 'English'}
                </p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="p-1.5 rounded-lg text-[#626575] hover:bg-rose-50 hover:text-rose-600 dark:text-[#A8B4CA] dark:hover:bg-rose-500/20 dark:hover:text-rose-300 transition"
              title="Log out"
              aria-label="Log out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden h-14 bg-white/90 dark:bg-[#151D30]/90 backdrop-blur border-b border-slate-200/80 dark:border-[rgba(180,195,230,0.14)] px-4 flex items-center justify-between sticky top-0 z-20">
          <button
            onClick={() => setSidebarOpen(true)}
            className="p-1.5 rounded-lg text-[#626575] dark:text-[#A8B4CA] hover:bg-[#F2F0EC] dark:hover:bg-[#1D2940]"
            aria-label="Open menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="font-display font-bold text-sm">AdaptLearn</span>
          <ThemeToggle className="px-2 py-1.5" />
        </header>

        {/* Contextual Sub-Navigation Bar */}
        {activeGroup?.subLinks && activeGroup.subLinks.length > 1 && (
          <div className="bg-white/75 dark:bg-[#151D30]/75 backdrop-blur border-b border-slate-200/70 dark:border-[rgba(180,195,230,0.12)] px-4 sm:px-6 lg:px-8">
            <div className="max-w-7xl mx-auto flex items-center gap-2 overflow-x-auto py-2.5">
              {activeGroup.subLinks.map((sub) => {
                const subActive = location.pathname === sub.to;
                return (
                  <Link
                    key={sub.to}
                    to={sub.to}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition ${
                      subActive
                        ? 'bg-[#EAE4FF] text-[#4C3BBF] border border-[#6554D9]/20 dark:bg-violet-500/20 dark:text-[#F1F5FF] dark:border-violet-400/30'
                        : 'text-[#626575] hover:bg-[#F2F0EC] hover:text-[#20212B] dark:text-[#A8B4CA] dark:hover:bg-[#1D2940] dark:hover:text-[#F1F5FF]'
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
