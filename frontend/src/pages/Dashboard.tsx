import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiFetch, createCredential } from '../api';
import { Badge, Button, Card, EmptyState, Loader, Stat, Toast } from '../components/ui';

export const Dashboard: React.FC = () => {
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [credUrl, setCredUrl] = useState<string>('');
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const data = await apiFetch('/api/dashboard/summary');
      setSummary(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const loadSample = async () => {
    try {
      const sample = await apiFetch('/api/profile/load-sample', { method: 'POST' });
      await apiFetch(`/api/analysis/${sample.job_id}`, { method: 'POST' });
      setToast({ msg: 'Sample data loaded & analyzed!', type: 'success' });
      load();
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    }
  };

  if (loading) return <Loader label="Loading dashboard..." />;

  const statusData = summary
    ? [
        { name: 'Strong', value: summary.counts.strong, color: '#10b981' },
        { name: 'Partial', value: summary.counts.partial, color: '#f59e0b' },
        { name: 'Verify', value: summary.counts.needs_verification, color: '#6366f1' },
        { name: 'Missing', value: summary.counts.missing, color: '#f43f5e' },
      ].filter((d) => d.value > 0)
    : [];

  const evidenceData = summary
    ? [
        { name: 'Claimed', value: summary.evidence_breakdown.claimed, color: '#94a3b8' },
        { name: 'Demonstrated', value: summary.evidence_breakdown.demonstrated, color: '#4f46e5' },
        { name: 'Verified', value: summary.evidence_breakdown.verified, color: '#10b981' },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Readiness Dashboard</h1>
          <p className="text-sm text-slate-500">
            Target role: <span className="font-semibold text-slate-800">{summary?.target_role}</span>
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={loadSample}>
            Load Sample Data
          </Button>
          <Button
            variant="secondary"
            onClick={async () => {
              try {
                const res = await createCredential();
                const full = `${window.location.origin}${res.public_path}`;
                setCredUrl(full);
                setToast({ msg: 'Shareable credential created!', type: 'success' });
              } catch (err: any) {
                setToast({ msg: err.message, type: 'error' });
              }
            }}
          >
            Create shareable credential
          </Button>
          <Link to="/gap-analysis">
            <Button>View Gap Formula</Button>
          </Link>
        </div>
      </div>

      {credUrl && (
        <Card className="bg-emerald-50 border-emerald-200 flex flex-wrap items-center justify-between gap-3 text-sm">
          <div>
            <p className="font-semibold text-emerald-900">Your shareable credential is ready</p>
            <a href={credUrl} target="_blank" rel="noreferrer" className="text-emerald-700 underline text-xs break-all">
              {credUrl}
            </a>
          </div>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => {
              navigator.clipboard?.writeText(credUrl);
              setToast({ msg: 'Link copied to clipboard!', type: 'success' });
            }}
          >
            Copy link
          </Button>
        </Card>
      )}

      {!summary?.has_analysis ? (
        <EmptyState
          title="No gap analysis yet"
          description="Upload a resume and add a job description — or click 'Load Sample Data' to explore SkillGraph with a fictional Junior Backend Developer profile."
          action={<Button onClick={loadSample}>Load Sample Data</Button>}
        />
      ) : (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Stat
              label="Readiness Coverage"
              value={`${summary.readiness_score}%`}
              sub={`Methodology v${summary.methodology_version} (not hiring probability)`}
            />
            <Stat label="Missing Skills" value={summary.counts.missing} sub={`of ${summary.total_required} required`} />
            <Stat label="Roadmap Progress" value={`${summary.roadmap_pct}%`} sub="Task completion" />
            <Stat
              label="Verified / Demonstrated"
              value={`${summary.evidence_breakdown.verified} / ${summary.evidence_breakdown.demonstrated}`}
              sub={`${summary.github_repos_analyzed} GitHub repos · ${summary.assessments_completed} quizzes`}
            />
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            <Card>
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-semibold text-slate-900">Gap Status Distribution</h2>
                <Badge tone="indigo">Deterministic</Badge>
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={statusData} dataKey="value" nameKey="name" outerRadius={90} label>
                      {statusData.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card>
              <h2 className="font-semibold text-slate-900 mb-4">Evidence Quality Breakdown</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={evidenceData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" />
                    <YAxis allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="value" radius={[8, 8, 0, 0]}>
                      {evidenceData.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <Card className="bg-indigo-50/50 border-indigo-100">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="font-semibold text-slate-900">Next Best Step</h3>
                <p className="text-sm text-slate-600 mt-0.5">
                  Explore your prerequisite graph, generate a roadmap, then verify missing skills via GitHub or quizzes.
                </p>
              </div>
              <div className="flex gap-2">
                <Link to="/skillgraph">
                  <Button variant="secondary" size="sm">Open SkillGraph</Button>
                </Link>
                <Link to="/roadmap">
                  <Button size="sm">Open Roadmap</Button>
                </Link>
              </div>
            </div>
          </Card>
        </>
      )}

      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
