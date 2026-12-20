import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles } from 'lucide-react';
import { apiFetch, fetchRoleMatcher } from '../api';
import { Badge, Button, Card, EmptyState, Loader, Toast } from '../components/ui';

export const RoleMatcher: React.FC = () => {
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  useEffect(() => {
    fetchRoleMatcher()
      .then(setData)
      .catch((err: any) => setToast({ msg: err.message, type: 'error' }))
      .finally(() => setLoading(false));
  }, []);

  const runAnalysis = async (jobId: string) => {
    try {
      await apiFetch(`/api/analysis/${jobId}`, { method: 'POST' });
      navigate('/gap-analysis');
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    }
  };

  if (loading) return <Loader label="Ranking your target roles..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Role Matcher</h1>
        <p className="text-sm text-slate-500">Compare your current skills against all saved jobs at once.</p>
      </div>

      {!data || (data.jobs || []).length === 0 ? (
        <EmptyState
          title="No jobs to compare"
          description={data?.message || 'Save multiple job descriptions or click Load Sample Data on the Dashboard.'}
          action={<Button onClick={() => navigate('/jobs')}>Go to Job Analysis</Button>}
        />
      ) : (
        <>
          {(data.unlock_skills || []).length > 0 && (
            <Card className="bg-indigo-50/60 border-indigo-200 space-y-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-indigo-600" />
                <h2 className="font-semibold text-slate-900">Unlock Skills (Highest Cross-Role Impact)</h2>
              </div>
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {data.unlock_skills.map((u: any) => (
                  <div key={u.skill} className="p-3 rounded-xl bg-white border border-indigo-100 text-sm">
                    <p className="font-bold text-slate-900">{u.skill}</p>
                    <p className="text-xs text-slate-600 mt-0.5">
                      Improves <strong>{u.jobs_helped}</strong> of <strong>{u.total_jobs}</strong> target roles by{' '}
                      <strong className="text-indigo-600">+{u.total_delta} pts</strong> total
                    </p>
                  </div>
                ))}
              </div>
            </Card>
          )}

          <div className="grid md:grid-cols-2 gap-4">
            {data.jobs.map((job: any) => {
              const isBest = job.job_id === data.best_fit_job_id;
              return (
                <Card key={job.job_id} className={`space-y-3 ${isBest ? 'border-emerald-400 ring-1 ring-emerald-200' : ''}`}>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-bold text-slate-900">{job.title}</h3>
                      <p className="text-xs text-slate-500">{job.company || 'Company not specified'}</p>
                    </div>
                    <div className="flex gap-1.5">
                      {isBest && <Badge tone="green">Best fit</Badge>}
                      {job.is_sample && <Badge tone="amber">Sample</Badge>}
                    </div>
                  </div>
                  <div>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-600">Readiness Coverage</span>
                      <span className="font-bold text-slate-900">{job.readiness_score}%</span>
                    </div>
                    <div className="w-full h-2 rounded-full bg-slate-100 overflow-hidden">
                      <div className="h-full bg-indigo-600 rounded-full" style={{ width: `${Math.min(100, job.readiness_score)}%` }} />
                    </div>
                  </div>
                  {(job.top_missing || []).length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      <span className="text-xs text-slate-500 mr-1">Top gaps:</span>
                      {job.top_missing.map((s: string) => (
                        <Badge key={s} tone="red">{s}</Badge>
                      ))}
                    </div>
                  )}
                  <Button size="sm" onClick={() => runAnalysis(job.job_id)}>
                    Run full analysis
                  </Button>
                </Card>
              );
            })}
          </div>
        </>
      )}

      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
