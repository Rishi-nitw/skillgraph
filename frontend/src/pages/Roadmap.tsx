import React, { useEffect, useState } from 'react';
import { apiFetch } from '../api';
import { Badge, Button, Card, EmptyState, Loader, Toast } from '../components/ui';

export const Roadmap: React.FC = () => {
  const [roadmap, setRoadmap] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const list = await apiFetch<any[]>('/api/roadmap');
      setRoadmap(list[0] || null);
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
      const rm = await apiFetch('/api/roadmap/generate', {
        method: 'POST',
        body: JSON.stringify({ analysis_id: analyses[0].id }),
      });
      setRoadmap(rm);
      setToast({ msg: 'Roadmap generated!', type: 'success' });
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    } finally {
      setGenerating(false);
    }
  };

  const updateTask = async (taskId: string, status: string) => {
    if (!roadmap) return;
    const updated = await apiFetch(`/api/roadmap/${roadmap.id}/tasks/${taskId}`, {
      method: 'PUT',
      body: JSON.stringify({ status }),
    });
    setRoadmap(updated);
  };

  if (loading) return <Loader label="Loading roadmap..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Learning Roadmap</h1>
          {roadmap && (
            <p className="text-sm text-slate-500">
              {roadmap.total_hours}h total · ~{roadmap.estimated_weeks} weeks at {roadmap.hours_per_week}h/week ·{' '}
              <span className="font-semibold text-indigo-600">{roadmap.completion_pct}% complete</span>
            </p>
          )}
        </div>
        <Button onClick={generate} disabled={generating}>
          {generating ? 'Generating...' : roadmap ? 'Regenerate Roadmap' : 'Generate Roadmap'}
        </Button>
      </div>

      {!roadmap ? (
        <EmptyState
          title="No roadmap generated yet"
          description="Generate a priority-ordered roadmap sized to your weekly study hours."
          action={<Button onClick={generate}>Generate Roadmap</Button>}
        />
      ) : (
        <div className="space-y-3">
          {(roadmap.tasks || []).map((t: any) => (
            <Card key={t.id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <Badge tone="indigo">{t.phase}</Badge>
                  <Badge tone="slate">{t.duration_hours}h</Badge>
                  <span className="font-semibold text-slate-900">{t.title}</span>
                </div>
                <p className="text-sm text-slate-600 mt-1">{t.reason}</p>
                <p className="text-xs text-slate-500 mt-1">Deliverable: {t.deliverable}</p>
              </div>
              <select
                value={t.status}
                onChange={(e) => updateTask(t.id, e.target.value)}
                className="px-3 py-2 rounded-xl border border-slate-300 text-xs font-medium bg-white"
              >
                <option value="not_started">Not started</option>
                <option value="in_progress">In progress</option>
                <option value="completed">Completed</option>
              </select>
            </Card>
          ))}
        </div>
      )}
      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
