import React, { useEffect, useState } from 'react';
import { apiFetch } from '../api';
import { Badge, Button, Card, EmptyState, Toast } from '../components/ui';

export const Assessments: React.FC = () => {
  const [quiz, setQuiz] = useState<any>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState<{ msg: string; type: 'success' | 'error' } | null>(null);

  const loadHistory = async () => {
    try {
      setHistory(await apiFetch<any[]>('/api/assessments/results'));
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const startQuiz = async () => {
    setLoading(true);
    setResult(null);
    setAnswers({});
    try {
      const analyses = await apiFetch<any[]>('/api/analysis');
      const q = await apiFetch('/api/assessments/generate', {
        method: 'POST',
        body: JSON.stringify({ analysis_id: analyses[0]?.id, question_count: 6 }),
      });
      setQuiz(q);
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const submit = async () => {
    if (!quiz) return;
    setLoading(true);
    try {
      const res = await apiFetch('/api/assessments/submit', {
        method: 'POST',
        body: JSON.stringify({
          assessment_id: quiz.id,
          answers: Object.entries(answers).map(([question_id, answer]) => ({ question_id, answer })),
        }),
      });
      setResult(res);
      setQuiz(null);
      setToast({ msg: `Assessment graded: ${res.score_pct}%`, type: 'success' });
      loadHistory();
    } catch (err: any) {
      setToast({ msg: err.message, type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Skill Verification Assessments</h1>
          <p className="text-sm text-slate-500">Passing questions upgrades skills to Verified (1.0x multiplier).</p>
        </div>
        <Button onClick={startQuiz} disabled={loading}>
          {loading ? 'Preparing...' : 'Start New Quiz'}
        </Button>
      </div>

      {quiz && (
        <Card className="space-y-5">
          {(quiz.questions || []).map((q: any, idx: number) => (
            <div key={q.id} className="space-y-2 pb-4 border-b border-slate-100 last:border-b-0">
              <div className="flex items-center gap-2">
                <Badge tone="indigo">{q.skill}</Badge>
                <span className="text-xs text-slate-500 uppercase">{q.type}</span>
              </div>
              <p className="font-medium text-slate-900">
                {idx + 1}. {q.prompt}
              </p>
              {q.type === 'short_answer' ? (
                <textarea
                  rows={2}
                  value={answers[q.id] || ''}
                  onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm"
                  placeholder="Write your short answer..."
                />
              ) : (
                <div className="flex flex-wrap gap-2">
                  {(q.options || []).map((opt: string) => (
                    <button
                      key={opt}
                      type="button"
                      onClick={() => setAnswers({ ...answers, [q.id]: opt })}
                      className={`px-3 py-1.5 rounded-xl border text-sm transition ${
                        answers[q.id] === opt ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
                      }`}
                    >
                      {opt}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
          <Button onClick={submit} disabled={loading}>
            Submit Quiz for Grading
          </Button>
        </Card>
      )}

      {result && (
        <Card className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-slate-900">Quiz Score: {result.score_pct}%</h2>
            <Badge tone={result.passed ? 'green' : 'amber'}>{result.passed ? 'Passed' : 'Needs Review'}</Badge>
          </div>
          {(result.skill_summary || []).length > 0 && (
            <div className="space-y-2">
              <p className="text-xs font-semibold uppercase text-slate-500">Per-Skill Verification Summary</p>
              <div className="grid sm:grid-cols-2 gap-2">
                {result.skill_summary.map((s: any) => (
                  <div key={s.skill} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs flex items-center justify-between gap-2">
                    <div>
                      <p className="font-semibold text-slate-900">{s.skill}</p>
                      <p className="text-slate-600">
                        {s.correct}/{s.questions} correct ({s.pct}%)
                        {!s.verified && s.questions < 2 && ' · Needs 2+ questions to verify'}
                      </p>
                    </div>
                    <Badge tone={s.verified ? 'green' : 'amber'}>{s.verified ? 'Verified' : 'Not Verified'}</Badge>
                  </div>
                ))}
              </div>
            </div>
          )}
          <div className="space-y-2">
            {(result.results || []).map((r: any) => (
              <div key={r.question_id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-sm">
                <div className="flex justify-between">
                  <span className="font-semibold text-slate-900">{r.skill}</span>
                  <Badge tone={r.passed ? 'green' : 'red'}>{r.score}%</Badge>
                </div>
                <p className="text-slate-600 mt-1">{r.explanation}</p>
              </div>
            ))}
          </div>
          <p className="text-xs text-slate-500">{result.limitations}</p>
        </Card>
      )}

      {!quiz && !result && history.length === 0 && (
        <EmptyState title="No assessments taken yet" description="Click 'Start New Quiz' to verify your must-have skills." />
      )}
      {toast && <Toast message={toast.msg} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
};
