import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiFetch, fetchAnalysisRoi } from '../api';
import { SkillRoiResponse } from '../types';
import { Badge, Button, Card, EmptyState, Loader } from '../components/ui';

export const GapAnalysis: React.FC = () => {
  const [analyses, setAnalyses] = useState<any[]>([]);
  const [roiData, setRoiData] = useState<SkillRoiResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const list = await apiFetch<any[]>('/api/analysis');
        setAnalyses(list);
        if (list.length > 0) {
          try {
            const roi = await fetchAnalysisRoi(list[0].id);
            setRoiData(roi);
          } catch {
            // ROI optional if missing
          }
        }
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) return <Loader label="Loading gap analysis..." />;
  const current = analyses[0];

  if (!current) {
    return (
      <EmptyState
        title="No gap analysis found"
        description="Go to Job Analysis and click 'Run Gap Analysis' on a saved job description."
        action={
          <Link to="/jobs">
            <Button>Go to Job Analysis</Button>
          </Link>
        }
      />
    );
  }

  const tone = (s: string) =>
    s === 'strong' ? 'green' : s === 'partial' || s === 'needs_verification' ? 'amber' : s === 'optional' ? 'slate' : 'red';

  const actionableRoi = (roiData?.roi || []).filter((r) => r.delta_verified > 0);
  const top3 = actionableRoi.slice(0, 3);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Gap Analysis: {current.job_title}</h1>
          <p className="text-sm text-slate-500">
            Evidence-adjusted coverage: <span className="font-bold text-indigo-600">{current.readiness_score}%</span> (Methodology v{current.methodology_version})
          </p>
        </div>
        <Link to="/skillgraph">
          <Button>Open SkillGraph</Button>
        </Link>
      </div>

      <Card className="bg-slate-900 text-slate-100">
        <p className="text-xs uppercase tracking-wide text-indigo-300 font-semibold">Deterministic Formula</p>
        <p className="font-mono text-sm mt-1">{current.formula}</p>
        <p className="text-xs text-slate-400 mt-2">{current.disclaimer}</p>
      </Card>

      {top3.length > 0 && (
        <Card className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-semibold text-slate-900">Biggest Wins (Skill ROI)</h2>
              <p className="text-xs text-slate-500">
                Ranked by readiness points gained per estimated study hour if upgraded to Verified (1.0× evidence multiplier).
              </p>
            </div>
            <Badge tone="indigo">Max possible: {roiData?.max_possible_if_all_verified ?? 100}%</Badge>
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            {top3.map((r) => (
              <div key={r.skill} className="p-3 rounded-xl bg-indigo-50 border border-indigo-100">
                <p className="text-xs font-semibold text-indigo-600">#{r.rank} ROI</p>
                <p className="font-semibold text-slate-900 mt-0.5">
                  Learn {r.skill}: +{r.delta_verified.toFixed(1)} pts
                </p>
                <p className="text-xs text-slate-600">in ~{r.est_hours} hours ({r.points_per_hour.toFixed(2)} pts/hr)</p>
              </div>
            ))}
          </div>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={actionableRoi.slice(0, 8)} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" unit=" pts/hr" />
                <YAxis type="category" dataKey="skill" width={100} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="points_per_hour" fill="#4f46e5" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      )}

      <Card className="overflow-x-auto p-0">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 border-b border-slate-200 text-left text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Skill</th>
              <th className="px-4 py-3">Importance</th>
              <th className="px-4 py-3">Current / Req</th>
              <th className="px-4 py-3">Gap</th>
              <th className="px-4 py-3">Evidence</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(current.skills || []).map((s: any) => (
              <tr key={s.skill} className="hover:bg-slate-50">
                <td className="px-4 py-3 font-medium text-slate-900">{s.skill}</td>
                <td className="px-4 py-3 text-slate-600">{s.importance.replace('_', ' ')}</td>
                <td className="px-4 py-3 text-slate-600">
                  {s.current_proficiency} / {s.required_proficiency}
                </td>
                <td className="px-4 py-3 font-semibold text-slate-900">{s.gap}</td>
                <td className="px-4 py-3 text-slate-600">
                  {s.evidence_status} ({s.evidence_multiplier}x)
                </td>
                <td className="px-4 py-3">
                  <Badge tone={tone(s.status)}>{s.status.replace('_', ' ')}</Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
};
