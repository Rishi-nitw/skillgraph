import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Link2, FileText } from 'lucide-react';
import { apiFetch } from '../api';
import { Badge, Button, Card, EmptyState, Loader, Toast } from '../components/ui';

export const Jobs: React.FC = () => {
  const navigate = useNavigate();
  const [jobs, setJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [mode, setMode] = useState<'url' | 'paste'>('url');
  const [jobUrl, setJobUrl] = useState('');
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
      if (mode === 'url') {
        await apiFetch('/api/jobs/from-url', {
          method: 'POST',
          body: JSON.stringify({
            url: jobUrl,
            title: title || undefined,
            company: company || undefined,
          }),
        });
        setJobUrl('');
      } else {
        await apiFetch('/api/jobs', {
          method: 'POST',
          body: JSON.stringify({ title, company, description }),
        });
        setDescription('');
      }
      setTitle('');
      setCompany('');
      setToast({ msg: 'Job requirements fetched & saved!', type: 'success' });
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
        <p className="text-sm text-slate-500">Paste a public job link from Google/career pages or paste the description text manually.</p>
      </div>

      <Card>
        <div className="flex gap-2 mb-4">
          <button
            type="button"
            onClick={() => setMode('url')}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
              mode === 'url' ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
            }`}
          >
            <Link2 className="w-3.5 h-3.5" /> Add Job Link
          </button>
          <button
            type="button"
            onClick={() => setMode('paste')}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
              mode === 'paste' ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
            }`}
          >
            <FileText className="w-3.5 h-3.5" /> Paste Description
          </button>
        </div>

        <form onSubmit={createJob} className="space-y-3">
          {mode === 'url' && (
            <input
              required
              type="url"
              placeholder="Paste public job URL (e.g. https://careers.example.com/job/123)"
              value={jobUrl}
              onChange={(e) => setJobUrl(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm focus:ring-2 focus:ring-indigo-500 outline-none"
            />
          )}

          <div className="grid sm:grid-cols-2 gap-3">
            <input
              required={mode === 'paste'}
              placeholder={mode === 'url' ? 'Job title (optional — auto-detected)' : 'Job title (e.g. Junior Backend Developer)'}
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

          {mode === 'paste' && (
            <textarea
              required
              rows={4}
              placeholder="Paste job description here..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          )}

          <Button type="submit" disabled={submitting}>
            {submitting
              ? mode === 'url'
                ? 'Fetching job link & extracting...'
                : 'Extracting requirements...'
              : mode === 'url'
              ? 'Fetch Link & Extract Requirements'
              : 'Save & Extract Requirements'}
          </Button>
          {mode === 'url' && (
            <p className="text-xs text-slate-500">
              Note: Some sites block automated fetching or require login. If a link cannot be fetched, switch to <strong>Paste Description</strong>.
            </p>
          )}
        </form>
      </Card>

      {jobs.length === 0 ? (
        <EmptyState title="No saved jobs yet" description="Add a job link or paste a description above to begin gap analysis." />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {jobs.map((job) => (
            <Card key={job.id} className="flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-semibold text-slate-900">{job.title}</h3>
                    <p className="text-xs text-slate-500">{job.company || 'Company not specified'}</p>
                    {job.source_url && (
                      <a href={job.source_url} target="_blank" rel="noreferrer" className="text-xs text-indigo-600 hover:underline inline-block mt-0.5">
                        View source link
                      </a>
                    )}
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
