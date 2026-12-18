import React, { useEffect, useState } from 'react';
import { apiFetch } from '../api';
import { SkillGraphView } from '../components/SkillGraphView';
import { Badge, Button, Card, EmptyState, Loader, Toast } from '../components/ui';

export const SkillGraphPage: React.FC = () => {
  const [graph, setGraph] = useState<any>(null);
  const [selected, setSelected] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const analyses = await apiFetch<any[]>('/api/analysis');
        if (analyses.length > 0) {
          const g = await apiFetch(`/api/skillgraph/${analyses[0].id}`);
          setGraph(g);
        }
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const markLearning = async (skill: string) => {
    try {
      await apiFetch(`/api/skills/${encodeURIComponent(skill)}/progress`, {
        method: 'PUT',
        body: JSON.stringify({ status: 'learning' }),
      });
      setToast({ msg: `${skill} marked as learning (evidence still required for Demonstrated/Verified).`, type: 'success' });
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    }
  };

  if (loading) return <Loader label="Building SkillGraph..." />;
  if (!graph) {
    return <EmptyState title="No SkillGraph yet" description="Run a Gap Analysis first to generate your prerequisite dependency graph." />;
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Skill Dependency Graph</h1>
          <p className="text-sm text-slate-500">Click any node to inspect prerequisites, evidence rules, and official docs.</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <Badge tone="green">Demonstrated</Badge>
          <Badge tone="amber">Partial / Claimed</Badge>
          <Badge tone="red">Missing</Badge>
          <Badge tone="slate">Optional</Badge>
        </div>
      </div>

      <div className="grid lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2">
          <SkillGraphView nodes={graph.nodes || []} edges={graph.edges || []} onSelectNode={setSelected} height="540px" />
        </div>
        <Card className="lg:col-span-1">
          {!selected ? (
            <p className="text-sm text-slate-500">Select a skill node on the graph to view details.</p>
          ) : (
            <div className="space-y-3">
              <h2 className="text-lg font-bold text-slate-900">{selected.skill}</h2>
              <div className="flex gap-2">
                <Badge tone="indigo">{selected.category}</Badge>
                <Badge tone={selected.evidence_status === 'verified' || selected.evidence_status === 'demonstrated' ? 'green' : 'amber'}>
                  {selected.evidence_status}
                </Badge>
              </div>
              <p className="text-sm text-slate-600">{selected.why_it_matters}</p>
              <div className="text-xs text-slate-600 space-y-1 pt-2 border-t border-slate-100">
                <p>
                  <strong>Current / Required:</strong> {selected.current_proficiency} / {selected.required_proficiency}
                </p>
                <p>
                  <strong>Prerequisites:</strong> {(selected.prerequisites || []).join(', ') || 'None'}
                </p>
              </div>
              {(selected.resources || []).length > 0 && (
                <div className="pt-2 border-t border-slate-100">
                  <p className="text-xs font-semibold text-slate-700 mb-1">Official Resources</p>
                  {selected.resources.map((r: any, idx: number) =>
                    r.url ? (
                      <a key={idx} href={r.url} target="_blank" rel="noreferrer" className="block text-xs text-indigo-600 hover:underline">
                        {r.title}
                      </a>
                    ) : (
                      <p key={idx} className="text-xs text-slate-500">{r.title}</p>
                    )
                  )}
                </div>
              )}
              <Button size="sm" variant="secondary" onClick={() => markLearning(selected.skill)} className="w-full mt-2">
                Mark as Learning
              </Button>
            </div>
          )}
        </Card>
      </div>
      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
