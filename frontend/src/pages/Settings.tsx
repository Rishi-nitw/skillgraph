import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import { Button, Card, ConfirmDialog, Toast } from '../components/ui';

export const Settings: React.FC = () => {
  const { user, logout, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [targetRole, setTargetRole] = useState(user?.target_role || '');
  const [hours, setHours] = useState(user?.hours_per_week || 8);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  const save = async () => {
    try {
      await apiFetch('/api/profile', {
        method: 'PUT',
        body: JSON.stringify({ target_role: targetRole, hours_per_week: Number(hours) }),
      });
      await refreshUser();
      setToast({ msg: 'Profile updated.', type: 'success' });
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    }
  };

  const deleteAll = async () => {
    try {
      await apiFetch('/api/profile/data', { method: 'DELETE' });
      logout();
      navigate('/');
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    }
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Profile & Settings</h1>
        <p className="text-sm text-slate-500">Manage preferences, privacy, and data deletion.</p>
      </div>

      <Card className="space-y-4">
        <div>
          <label className="block text-xs font-medium text-slate-700 mb-1">Target Role</label>
          <input value={targetRole} onChange={(e) => setTargetRole(e.target.value)} className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm" />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-700 mb-1">Weekly Study Hours</label>
          <input type="number" min={1} max={80} value={hours} onChange={(e) => setHours(Number(e.target.value))} className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm" />
        </div>
        <Button onClick={save}>Save Changes</Button>
      </Card>

      <Card className="border-rose-200 bg-rose-50/40 space-y-2">
        <h2 className="font-semibold text-rose-900">Privacy & Data Handling</h2>
        <p className="text-sm text-rose-800/80">
          Emails, phone numbers, and street addresses are redacted before resume text is sent to Amazon Bedrock. Deleting your data permanently removes your profile, analyses, roadmaps, and stored resume files.
        </p>
        <Button variant="danger" size="sm" onClick={() => setConfirmOpen(true)}>
          Delete My Data
        </Button>
      </Card>

      <ConfirmDialog
        open={confirmOpen}
        title="Permanently delete all your data?"
        description="This action cannot be undone. All resumes, job descriptions, analyses, and roadmaps will be deleted."
        onConfirm={deleteAll}
        onCancel={() => setConfirmOpen(false)}
      />
      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
