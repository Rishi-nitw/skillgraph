import React, { useEffect, useState } from 'react';
import { apiFetch } from '../api';
import { Badge, Button, Card, EmptyState, Toast } from '../components/ui';

export const GitHubEvidence: React.FC = () => {
  const [repoUrl, setRepoUrl] = useState('');
  const [report, setReport] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  const loadHistory = async () => {
    try {
      const h = await apiFetch<any[]>('/api/github/history');
      setHistory(h);
      if (h.length && !report) setReport(h[0]);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const analyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiFetch('/api/github/analyze', {
        method: 'POST',
        body: JSON.stringify({ repo_url: repoUrl }),
      });
      setReport(res);
      setToast({ msg: 'Repository analyzed! Detected skills upgraded to Demonstrated.', type: 'success' });
      loadHistory();
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">GitHub Evidence Analyzer</h1>
        <p className="text-sm text-slate-500">Inspect public repositories to upgrade skills from Claimed to Demonstrated (0.8x multiplier).</p>
      </div>

      <Card>
        <form onSubmit={analyze} className="flex flex-col sm:flex-row gap-3">
          <input
            required
            placeholder="https://github.com/owner/repo"
            value={repoUrl}
            onChange={(e) => setRepoUrl(e.target.value)}
            className="flex-1 px-3 py-2 rounded-xl border border-slate-300 text-sm"
          />
          <Button type="submit" disabled={loading}>
            {loading ? 'Inspecting...' : 'Analyze Public Repo'}
          </Button>
        </form>
      </Card>

      {!report ? (
        <EmptyState title="No repository analyzed yet" description="Paste any public GitHub URL (e.g. https://github.com/tiangolo/fastapi) to extract evidence." />
      ) : (
        <Card className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-lg font-bold text-slate-900">
                {report.owner}/{report.repo}
              </h2>
              <p className="text-xs text-slate-500">{report.description}</p>
            </div>
            <Badge tone="green">Confidence: {Math.round((report.confidence || 0) * 100)}%</Badge>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500 mb-1.5">Skills Upgraded to Demonstrated</p>
            <div className="flex flex-wrap gap-1.5">
              {(report.skills_upgraded_to_demonstrated || []).map((s: string) => (
                <Badge key={s} tone="indigo">{s}</Badge>
              ))}
            </div>
          </div>
          <div className="grid md:grid-cols-2 gap-4 text-sm">
            <div>
              <p className="font-semibold text-emerald-700 mb-1">Evidence Found</p>
              <ul className="list-disc list-inside text-slate-600 space-y-1">
                {(report.evidence_found || []).map((item: string, i: number) => <li key={i}>{item}</li>)}
              </ul>
            </div>
            <div>
              <p className="font-semibold text-rose-700 mb-1">Evidence Not Found</p>
              <ul className="list-disc list-inside text-slate-600 space-y-1">
                {(report.evidence_not_found || []).map((item: string, i: number) => <li key={i}>{item}</li>)}
              </ul>
            </div>
          </div>
          <p className="text-xs text-slate-500 border-t border-slate-100 pt-3">{report.limitations}</p>
        </Card>
      )}
      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
