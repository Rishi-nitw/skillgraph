import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ShieldAlert, ShieldCheck } from 'lucide-react';
import { fetchPublicCredential } from '../api';
import { Badge, Card, Loader } from '../components/ui';

export const CredentialPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    fetchPublicCredential(id)
      .then(setData)
      .catch((err: any) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <Loader label="Verifying SkillGraph credential..." />;

  if (error || !data) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
        <Card className="max-w-md w-full text-center space-y-3 p-8">
          <ShieldAlert className="w-10 h-10 text-rose-600 mx-auto" />
          <h1 className="text-xl font-bold text-slate-900">Credential Unavailable</h1>
          <p className="text-sm text-slate-600">{error || 'This credential could not be found.'}</p>
          <Link to="/" className="text-sm font-medium text-indigo-600 hover:underline inline-block mt-2">
            Back to SkillGraph
          </Link>
        </Card>
      </div>
    );
  }

  const p = data.payload;
  const pageUrl = window.location.href;

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-indigo-50/40 py-10 px-4">
      <div className="max-w-2xl mx-auto space-y-5">
        <div className="flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-indigo-600 text-white flex items-center justify-center font-bold">S</div>
            <span className="font-bold text-slate-900">SkillGraph Credential</span>
          </Link>
          <Badge tone={data.signature_valid ? 'green' : 'red'}>
            {data.signature_valid ? 'Signature valid' : 'Signature invalid'}
          </Badge>
        </div>

        <Card className="space-y-5 p-6 sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-5">
            <div>
              <p className="text-xs uppercase tracking-wide text-slate-500 font-semibold">Issued to</p>
              <h1 className="text-2xl font-bold text-slate-900 mt-0.5">{p.display_name}</h1>
              <p className="text-xs text-slate-500 mt-1">
                Credential ID: <code>{p.credential_id}</code> · Issued {p.issued_at?.slice(0, 10)}
              </p>
            </div>
            <div className="text-right">
              <p className="text-xs uppercase tracking-wide text-slate-500 font-semibold">Readiness Coverage</p>
              <p className="text-3xl font-extrabold text-indigo-600">{p.readiness_score}%</p>
            </div>
          </div>

          <div className="flex items-center gap-2 p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-700">
            {data.signature_valid ? (
              <ShieldCheck className="w-5 h-5 text-emerald-600 shrink-0" />
            ) : (
              <ShieldAlert className="w-5 h-5 text-rose-600 shrink-0" />
            )}
            <span>
              Cryptographic check ({data.algorithm}):{' '}
              <strong>{data.signature_valid ? 'Verified unmodified since issuance.' : 'Payload tampering detected!'}</strong>
            </span>
          </div>

          <div>
            <h2 className="text-sm font-semibold text-slate-900 mb-3">
              Proven Skills ({(p.skills || []).length}) — Claimed-only keywords excluded
            </h2>
            {(p.skills || []).length === 0 ? (
              <p className="text-sm text-slate-500">No Demonstrated or Verified skills yet.</p>
            ) : (
              <div className="space-y-2">
                {p.skills.map((s: any) => (
                  <div key={s.name} className="p-3 rounded-xl border border-slate-200 flex items-center justify-between gap-2 text-sm">
                    <div>
                      <p className="font-semibold text-slate-900">{s.name}</p>
                      <p className="text-xs text-slate-500">Evidence: {s.evidence_source || '—'}</p>
                    </div>
                    <Badge tone={s.evidence_status === 'verified' ? 'green' : 'indigo'}>{s.evidence_status}</Badge>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="pt-4 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-500">
            <div>
              <p>Public URL: <code className="break-all">{pageUrl}</code></p>
              <p className="mt-1">Note: Signature proves unmodified SkillGraph data, not employer endorsement.</p>
            </div>
            <svg width="56" height="56" viewBox="0 0 28 28" className="border border-slate-200 rounded-lg p-1 bg-white shrink-0" aria-label="Credential marker">
              <rect x="2" y="2" width="8" height="8" fill="#0f172a" />
              <rect x="4" y="4" width="4" height="4" fill="#fff" />
              <rect x="18" y="2" width="8" height="8" fill="#0f172a" />
              <rect x="20" y="4" width="4" height="4" fill="#fff" />
              <rect x="2" y="18" width="8" height="8" fill="#0f172a" />
              <rect x="4" y="20" width="4" height="4" fill="#fff" />
              <rect x="12" y="12" width="4" height="4" fill="#4f46e5" />
              <rect x="18" y="18" width="4" height="4" fill="#0f172a" />
              <rect x="22" y="22" width="4" height="4" fill="#4f46e5" />
            </svg>
          </div>
        </Card>
      </div>
    </div>
  );
};
