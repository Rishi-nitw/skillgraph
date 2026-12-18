import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiFetch } from '../api';
import { useAuth } from '../context/AuthContext';
import { Button, Card } from '../components/ui';

export const Onboarding: React.FC = () => {
  const { refreshUser } = useAuth();
  const navigate = useNavigate();
  const [targetRole, setTargetRole] = useState('Junior Backend Developer');
  const [hoursPerWeek, setHoursPerWeek] = useState(8);
  const [experienceLevel, setExperienceLevel] = useState('student');
  const [saving, setSaving] = useState(false);

  const saveAndContinue = async (loadSample: boolean) => {
    setSaving(true);
    try {
      await apiFetch('/api/profile', {
        method: 'PUT',
        body: JSON.stringify({
          target_role: targetRole,
          hours_per_week: Number(hoursPerWeek),
          experience_level: experienceLevel,
          onboarding_complete: true,
        }),
      });
      if (loadSample) {
        const sample = await apiFetch('/api/profile/load-sample', { method: 'POST' });
        await apiFetch(`/api/analysis/${sample.job_id}`, { method: 'POST' });
      }
      await refreshUser();
      navigate('/dashboard');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <Card className="w-full max-w-lg p-8">
        <h1 className="text-2xl font-bold text-slate-900">Personalize your SkillGraph</h1>
        <p className="text-sm text-slate-500 mt-1">Used to size your roadmap and prioritize skill gaps.</p>
        <div className="space-y-4 mt-6">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Target Role</label>
            <input
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Weekly Study Hours</label>
            <input
              type="number"
              min={1}
              max={60}
              value={hoursPerWeek}
              onChange={(e) => setHoursPerWeek(Number(e.target.value))}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Experience Level</label>
            <select
              value={experienceLevel}
              onChange={(e) => setExperienceLevel(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm bg-white"
            >
              <option value="student">Student</option>
              <option value="entry">Entry-level</option>
              <option value="early_career">Early Career (1-2 yrs)</option>
              <option value="career_switcher">Career Switcher</option>
            </select>
          </div>
        </div>
        <div className="flex flex-col sm:flex-row gap-3 mt-7">
          <Button disabled={saving} onClick={() => saveAndContinue(true)} className="flex-1">
            Save & Load Sample Data
          </Button>
          <Button variant="secondary" disabled={saving} onClick={() => saveAndContinue(false)} className="flex-1">
            Save & Start Empty
          </Button>
        </div>
      </Card>
    </div>
  );
};
