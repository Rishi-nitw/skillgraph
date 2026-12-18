import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../api';
import { Badge, Button, Card, EmptyState, Loader, Toast } from '../components/ui';

export const Jobs: React.FC = () => {
  const navigate = useNavigate();
  const [jobs, setJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [title, setTitle] = useState('');
  const [company, setCompany] = useState('');
  const [description, setDescription] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      setJobs(await apiFetch<any[]>('/api/jobs'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createJob = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiFetch('/api/jobs', {
        method: 'POST',
        body: JSON.stringify({ title, company, description }),
      });
      setTitle('');
      setCompany('');
      setDescription('');
      setToast({ msg: 'Job description parsed & saved!', type: 'success' });
      load();
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    } finally {
      setSubmitting(false);
    }
  };

  const runAnalysis = async (jobId: string) => {
    try {
      await apiFetch(`/api/analysis/${jobId}`, { method: 'POST' });
      navigate('/gap-analysis');
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    }
  };

  if (loading) return <Loader label="Loading jobs..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Job Intelligence</h1>
        <p className="text-sm text-slate-500">Paste a job description to extract Must-have, Preferred, and Nice-to-have skills.</p>
      </div>

      <Card>
        <form onSubmit={createJob} className="space-y-3">
          <div className="grid sm:grid-cols-2 gap-3">
            <input
              required
              placeholder="Job title (e.g. Junior Backend Developer)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
            <input
              placeholder="Company (optional)"
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <textarea
            required
            rows={4}
            placeholder="Paste job description here..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
          />
          <Button type="submit" disabled={submitting}>
            {submitting ? 'Extracting requirements...' : 'Save & Extract Requirements'}
          </Button>
        </form>
      </Card>

      {jobs.length === 0 ? (
        <EmptyState title="No saved jobs yet" description="Add a job description above to begin gap analysis." />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {jobs.map((job) => (
            <Card key={job.id} className="flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-semibold text-slate-900">{job.title}</h3>
                    <p className="text-xs text-slate-500">{job.company || 'Company not specified'}</p>
                  </div>
                  {job.is_sample && <Badge tone="amber">Sample</Badge>}
                </div>
                <div className="flex flex-wrap gap-1.5 mt-3">
                  {(job.requirements || []).slice(0, 8).map((r: any) => (
                    <Badge key={r.skill} tone={r.importance === 'must_have' ? 'red' : r.importance === 'preferred' ? 'amber' : 'slate'}>
                      {r.skill}
                    </Badge>
                  ))}
                </div>
              </div>
              <Button onClick={() => runAnalysis(job.id)} size="sm">
                Run Gap Analysis
              </Button>
            </Card>
          ))}
        </div>
      )}

      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
