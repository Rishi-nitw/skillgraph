import React, { useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { apiFetch } from '../api';
import { Badge, Button, Card, Loader } from '../components/ui';

export const AWSActivity: React.FC = () => {
  const [activity, setActivity] = useState<any>(null);
  const [health, setHealth] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [checking, setChecking] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const a = await apiFetch('/api/aws/activity');
      setActivity(a);
    } finally {
      setLoading(false);
    }
  };

  const runHealth = async () => {
    setChecking(true);
    try {
      const h = await apiFetch('/api/health/aws');
      setHealth(h);
    } finally {
      setChecking(false);
    }
  };

  useEffect(() => {
    load();
    runHealth();
  }, []);

  if (loading) return <Loader label="Loading AWS proof activity..." />;

  const statusTone = (s: string) => (s === 'pass' ? 'green' : s === 'fail' ? 'red' : 'amber');

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">AWS Proof & Activity Panel</h1>
          <p className="text-sm text-slate-500">
            Live backend call metadata only. CloudWatch log group:{' '}
            <code className="px-1.5 py-0.5 rounded bg-slate-100 text-xs">{activity?.cloudwatch_log_group}</code>
          </p>
        </div>
        <Button variant="secondary" onClick={() => { load(); runHealth(); }} disabled={checking}>
          <RefreshCw className={`w-4 h-4 ${checking ? 'animate-spin' : ''}`} /> Run Live Check
        </Button>
      </div>

      {health && (
        <div className="grid md:grid-cols-3 gap-4">
          {Object.entries(health.checks || {}).map(([name, info]: [string, any]) => (
            <Card key={name}>
              <div className="flex items-center justify-between">
                <span className="font-bold uppercase text-slate-900">{name}</span>
                <Badge tone={statusTone(info.status)}>{info.status}</Badge>
              </div>
              <p className="text-xs text-slate-500 mt-2">{info.message || info.model_id || info.table || info.bucket || 'Connected'}</p>
              {info.latency_ms && <p className="text-xs text-slate-400 mt-1">Latency: {info.latency_ms} ms</p>}
            </Card>
          ))}
        </div>
      )}

      <Card className="overflow-x-auto p-0">
        <table className="w-full text-xs">
          <thead className="bg-slate-50 border-b border-slate-200 text-left uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Time</th>
              <th className="px-4 py-3">Service</th>
              <th className="px-4 py-3">Operation</th>
              <th className="px-4 py-3">Mode</th>
              <th className="px-4 py-3">Region</th>
              <th className="px-4 py-3">Details</th>
              <th className="px-4 py-3">Latency</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(activity?.events || []).map((ev: any, idx: number) => (
              <tr key={idx}>
                <td className="px-4 py-2.5 text-slate-500 whitespace-nowrap">{ev.timestamp?.slice(11, 19)}</td>
                <td className="px-4 py-2.5 font-semibold text-slate-900">{ev.service}</td>
                <td className="px-4 py-2.5 text-slate-700">{ev.operation}</td>
                <td className="px-4 py-2.5">
                  <Badge tone={ev.is_aws ? 'green' : 'slate'}>{ev.is_aws ? 'AWS' : 'not AWS'}</Badge>
                </td>
                <td className="px-4 py-2.5 text-slate-600">{ev.region}</td>
                <td className="px-4 py-2.5 text-slate-600">{ev.model_id || ev.object_key || ev.table_name || ev.note || '—'}</td>
                <td className="px-4 py-2.5 text-slate-600">{ev.latency_ms ? `${ev.latency_ms} ms` : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </div>
  );
};
