import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, GitBranch, ShieldCheck, Sparkles } from 'lucide-react';
import { SkillGraphView } from '../components/SkillGraphView';
import { Button } from '../components/ui';

const PREVIEW_NODES = [
  { id: 'Python', position: { x: 20, y: 80 }, data: { label: 'Python (Claimed)', color_key: 'partial' } },
  { id: 'SQL', position: { x: 20, y: 190 }, data: { label: 'SQL (Claimed)', color_key: 'partial' } },
  { id: 'REST', position: { x: 250, y: 40 }, data: { label: 'REST APIs (Demonstrated)', color_key: 'demonstrated' } },
  { id: 'FastAPI', position: { x: 250, y: 140 }, data: { label: 'FastAPI (Missing)', color_key: 'missing' } },
  { id: 'PostgreSQL', position: { x: 250, y: 240 }, data: { label: 'PostgreSQL (Missing)', color_key: 'missing' } },
  { id: 'Docker', position: { x: 480, y: 100 }, data: { label: 'Docker (Missing)', color_key: 'missing' } },
  { id: 'AWS', position: { x: 480, y: 210 }, data: { label: 'AWS (Missing)', color_key: 'missing' } },
];
const PREVIEW_EDGES = [
  { id: 'e1', source: 'Python', target: 'FastAPI', animated: true },
  { id: 'e2', source: 'REST', target: 'FastAPI', animated: true },
  { id: 'e3', source: 'SQL', target: 'PostgreSQL', animated: true },
  { id: 'e4', source: 'FastAPI', target: 'Docker', animated: true },
  { id: 'e5', source: 'Docker', target: 'AWS', animated: true },
];

export const Landing: React.FC = () => (
  <div className="min-h-screen bg-gradient-to-b from-slate-50 via-white to-indigo-50/40">
    <header className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
      <div className="flex items-center gap-2">
        <div className="w-9 h-9 rounded-xl bg-indigo-600 text-white flex items-center justify-center font-bold text-lg">S</div>
        <span className="font-bold text-xl text-slate-900">SkillGraph</span>
      </div>
      <div className="flex items-center gap-3">
        <Link to="/login" className="text-sm font-medium text-slate-700 hover:text-indigo-600 px-3 py-2">
          Sign in
        </Link>
        <Link to="/register">
          <Button>Get Started</Button>
        </Link>
      </div>
    </header>

    <main className="max-w-7xl mx-auto px-6 py-12 lg:py-20">
      <div className="grid lg:grid-cols-2 gap-12 items-center">
        <div>
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 text-xs font-semibold border border-indigo-200">
            <Sparkles className="w-3.5 h-3.5" /> Powered by Amazon Bedrock + Deterministic Scoring
          </span>
          <h1 className="text-4xl lg:text-5xl font-extrabold text-slate-900 tracking-tight mt-5 leading-tight">
            Know what you need. <br />
            Learn what matters. <br />
            <span className="text-indigo-600">Build what proves it.</span>
          </h1>
          <p className="text-lg text-slate-600 mt-5 max-w-xl">
            Generic resume analyzers only count keywords. SkillGraph maps your resume against real job descriptions, builds a prerequisite dependency graph, and upgrades skills only when backed by GitHub code or verified assessments.
          </p>
          <div className="flex flex-wrap gap-3 mt-8">
            <Link to="/register">
              <Button>
                Start Free <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
            <Link to="/login">
              <Button variant="secondary">I already have an account</Button>
            </Link>
          </div>
          <div className="grid sm:grid-cols-3 gap-4 mt-10 text-sm text-slate-600">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-600" /> Explainable math
            </div>
            <div className="flex items-center gap-2">
              <GitBranch className="w-4 h-4 text-indigo-600" /> Prerequisite graph
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-amber-600" /> Evidence rules
            </div>
          </div>
        </div>

        <div>
          <div className="bg-white p-4 rounded-3xl shadow-xl border border-slate-200">
            <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-3 px-1">
              Live SkillGraph Preview (Sample)
            </p>
            <SkillGraphView nodes={PREVIEW_NODES} edges={PREVIEW_EDGES} height="340px" />
          </div>
        </div>
      </div>
    </main>
  </div>
);
