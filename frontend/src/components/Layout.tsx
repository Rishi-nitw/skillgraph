import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Activity,
  Briefcase,
  CheckSquare,
  Code2,
  Compass,
  FileText,
  GitBranch,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  UserCircle,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { Badge } from './ui';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Overview', icon: LayoutDashboard },
  { to: '/resume', label: 'Resume', icon: FileText },
  { to: '/jobs', label: 'Job Analysis', icon: Briefcase },
  { to: '/matcher', label: 'Role Matcher', icon: Briefcase },
  { to: '/gap-analysis', label: 'Gap Analysis', icon: Activity },
  { to: '/skillgraph', label: 'SkillGraph', icon: GitBranch },
  { to: '/roadmap', label: 'Roadmap', icon: Compass },
  { to: '/projects', label: 'Projects', icon: Code2 },
  { to: '/github', label: 'GitHub Evidence', icon: Code2 },
  { to: '/assessments', label: 'Assessments', icon: CheckSquare },
  { to: '/aws-activity', label: 'AWS Activity', icon: Activity },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, modes, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const badgeTone = (val?: string) => (val === 'AWS Connected' ? 'green' : val === 'AI Demo Mode' ? 'amber' : 'slate');

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-white border-r border-slate-200 flex flex-col transition-transform lg:static lg:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="p-5 flex items-center justify-between border-b border-slate-100">
          <Link to="/dashboard" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-indigo-600 text-white flex items-center justify-center font-bold">S</div>
            <span className="font-bold text-slate-900 tracking-tight">SkillGraph</span>
          </Link>
          <button className="lg:hidden" onClick={() => setOpen(false)}>
            <X className="w-5 h-5 text-slate-500" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = location.pathname === item.to;
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={() => setOpen(false)}
                className={`flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition ${
                  active ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-100">
          <div className="flex items-center gap-2.5 mb-3">
            <UserCircle className="w-8 h-8 text-slate-400" />
            <div className="min-w-0">
              <p className="text-sm font-semibold text-slate-900 truncate">{user?.full_name || 'Student'}</p>
              <p className="text-xs text-slate-500 truncate">{user?.email}</p>
            </div>
          </div>
          <button
            onClick={() => {
              logout();
              navigate('/');
            }}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-medium text-slate-600 hover:bg-slate-100 border border-slate-200"
          >
            <LogOut className="w-3.5 h-3.5" /> Sign out
          </button>
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-4 lg:px-8 flex items-center justify-between gap-4 sticky top-0 z-30">
          <button className="lg:hidden" onClick={() => setOpen(true)}>
            <Menu className="w-5 h-5 text-slate-700" />
          </button>
          <div className="flex items-center gap-2 flex-wrap">
            {modes && (
              <>
                <Badge tone={badgeTone(modes.badges.storage)}>Storage: {modes.badges.storage}</Badge>
                <Badge tone={badgeTone(modes.badges.db)}>DB: {modes.badges.db}</Badge>
                <Badge tone={badgeTone(modes.badges.ai)}>AI: {modes.badges.ai}</Badge>
              </>
            )}
          </div>
          <Link to="/aws-activity" className="text-xs font-medium text-indigo-600 hover:underline whitespace-nowrap">
            AWS Proof Panel
          </Link>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
