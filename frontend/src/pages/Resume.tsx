import React, { useEffect, useState } from 'react';
import { Trash2, UploadCloud } from 'lucide-react';
import { apiFetch } from '../api';
import { Badge, Button, Card, ConfirmDialog, EmptyState, Loader, Toast } from '../components/ui';

export const Resume: React.FC = () => {
  const [resumes, setResumes] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const list = await apiFetch<any[]>('/api/resume');
      setResumes(list);
      if (list.length && !selected) setSelected(list[0]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleUpload = async (file: File) => {
    setUploading(true);
    const form = new FormData();
    form.append('file', file);
    try {
      const res = await apiFetch('/api/resume/upload', { method: 'POST', body: form });
      setSelected(res);
      setToast({ msg: 'Resume uploaded & parsed! Review skills before confirming.', type: 'success' });
      load();
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    } finally {
      setUploading(false);
    }
  };

  const removeSkill = (idx: number) => {
    if (!selected) return;
    setSelected({ ...selected, skills: selected.skills.filter((_: any, i: number) => i !== idx) });
  };

  const confirmResume = async () => {
    if (!selected) return;
    try {
      const updated = await apiFetch(`/api/resume/${selected.id}/confirm`, {
        method: 'POST',
        body: JSON.stringify({
          skills: selected.skills,
          education: selected.education || [],
          experience: selected.experience || [],
          projects: selected.projects || [],
          certifications: selected.certifications || [],
        }),
      });
      setSelected(updated);
      setToast({ msg: 'Resume skills confirmed & saved (capped at Claimed).', type: 'success' });
      load();
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await apiFetch(`/api/resume/${deleteId}`, { method: 'DELETE' });
      if (selected?.id === deleteId) setSelected(null);
      setDeleteId(null);
      setToast({ msg: 'Resume deleted.', type: 'success' });
      load();
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    }
  };

  if (loading) return <Loader label="Loading resumes..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Resume Intelligence</h1>
        <p className="text-sm text-slate-500">Upload PDF, DOCX, or TXT (max 5MB). PII is stripped before AI extraction.</p>
      </div>

      <Card className="border-dashed border-2 border-indigo-200 bg-indigo-50/30 text-center py-8">
        <UploadCloud className="w-8 h-8 text-indigo-600 mx-auto mb-2" />
        <p className="text-sm font-medium text-slate-800">{uploading ? 'Extracting & analyzing...' : 'Select a resume file to upload'}</p>
        <input
          type="file"
          accept=".pdf,.docx,.txt"
          disabled={uploading}
          onChange={(e) => e.target.files?.[0] && handleUpload(e.target.files[0])}
          className="mt-3 text-sm"
        />
      </Card>

      {resumes.length === 0 ? (
        <EmptyState title="No resumes uploaded yet" description="Upload a resume above or load sample data from the Dashboard." />
      ) : (
        <div className="grid lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-1 space-y-2">
            <h2 className="font-semibold text-slate-900 mb-2">Uploaded Resumes</h2>
            {resumes.map((r) => (
              <div
                key={r.id}
                onClick={() => setSelected(r)}
                className={`p-3 rounded-xl border cursor-pointer flex items-center justify-between ${
                  selected?.id === r.id ? 'border-indigo-500 bg-indigo-50' : 'border-slate-200 hover:bg-slate-50'
                }`}
              >
                <div className="min-w-0">
                  <p className="text-sm font-medium text-slate-900 truncate">{r.filename}</p>
                  <div className="flex gap-1 mt-1">
                    {r.is_sample && <Badge tone="amber">Sample</Badge>}
                    <Badge tone={r.confirmed ? 'green' : 'slate'}>{r.confirmed ? 'Confirmed' : 'Needs Review'}</Badge>
                  </div>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setDeleteId(r.id);
                  }}
                  className="text-slate-400 hover:text-rose-600 p-1"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </Card>

          <Card className="lg:col-span-2">
            {selected && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="font-semibold text-slate-900">Editable Skill Review</h2>
                    <p className="text-xs text-slate-500">Resume keywords alone are capped at "Claimed" (0.4x evidence multiplier).</p>
                  </div>
                  <Button onClick={confirmResume}>Confirm & Save Skills</Button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {(selected.skills || []).map((s: any, idx: number) => (
                    <div key={`${s.name}-${idx}`} className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-100 border border-slate-200 text-sm">
                      <span className="font-medium text-slate-900">{s.name}</span>
                      <Badge tone="slate">{s.evidence_status}</Badge>
                      <button onClick={() => removeSkill(idx)} className="text-slate-400 hover:text-rose-600 text-xs">
                        ×
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </Card>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteId)}
        title="Delete resume?"
        description="This removes the file from storage and deletes the parsed record."
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
