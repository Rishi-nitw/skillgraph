import React, { useEffect, useState } from 'react';
import { apiFetch } from '../api';
import { Badge, Button, Card, EmptyState, Loader, Toast } from '../components/ui';

export const Projects: React.FC = () => {
  const [projects, setProjects] = useState<any[]>([]);
  const [difficulty, setDifficulty] = useState('intermediate');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      setProjects(await apiFetch<any[]>('/api/projects'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const generate = async () => {
    setGenerating(true);
    try {
      const analyses = await apiFetch<any[]>('/api/analysis');
      if (!analyses.length) {
        setToast({ msg: 'Run a Gap Analysis first.', type: 'error' });
        return;
      }
      await apiFetch('/api/projects/generate', {
        method: 'POST',
        body: JSON.stringify({ analysis_id: analyses[0].id, difficulty, count: 2 }),
      });
      setToast({ msg: 'Portfolio projects generated!', type: 'success' });
      load();
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    } finally {
      setGenerating(false);
    }
  };

  if (loading) return <Loader label="Loading projects..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">AI Project Architect</h1>
          <p className="text-sm text-slate-500">Build portfolio projects that directly prove your top missing skills.</p>
        </div>
        <div className="flex items-center gap-2">
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white">
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
          <Button onClick={generate} disabled={generating}>
            {generating ? 'Designing...' : 'Generate Projects'}
          </Button>
        </div>
      </div>

      {projects.length === 0 ? (
        <EmptyState title="No projects generated yet" description="Click 'Generate Projects' to create blueprints targeting your missing skills." />
      ) : (
        <div className="grid md:grid-cols-2 gap-5">
          {projects.map((p) => (
            <Card key={p.id} className="space-y-3">
              <div className="flex items-start justify-between gap-2">
                <h3 className="font-bold text-slate-900">{p.title}</h3>
                <Badge tone="indigo">{p.difficulty}</Badge>
              </div>
              <p className="text-sm text-slate-600">{p.problem}</p>
              <div className="flex flex-wrap gap-1.5">
                {(p.skills_demonstrated || []).map((s: string) => (
                  <Badge key={s} tone="green">{s}</Badge>
                ))}
              </div>
              <div className="text-xs text-slate-600 space-y-1 pt-2 border-t border-slate-100">
                <p><strong>Architecture:</strong> {p.architecture}</p>
                <p><strong>Milestones:</strong> {(p.milestones || []).length} steps</p>
              </div>
            </Card>
          ))}
        </div>
      )}
      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
