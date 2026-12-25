import React, { useEffect, useState } from 'react';
import { AlertTriangle, Brain, ShieldCheck, TrendingUp } from 'lucide-react';
import { apiClient, extractApiError } from '../services/apiClient';
import { CompletionRisk, PerformancePrediction, TopicMastery } from '../types';
import { AlertBanner, Badge, PageHeader, ProgressBar, Spinner } from '../components/ui';

interface ModelMeta {
  model_name: string;
  version: string;
  algorithm: string;
  dataset_name: string;
  is_demo_trained: boolean;
  metrics: Record<string, number>;
  baseline_metrics: Record<string, number>;
}

export const AdaptiveInsightsPage: React.FC = () => {
  const [mastery, setMastery] = useState<TopicMastery[]>([]);
  const [perf, setPerf] = useState<PerformancePrediction | null>(null);
  const [risk, setRisk] = useState<CompletionRisk | null>(null);
  const [models, setModels] = useState<ModelMeta[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiClient.get<{ items: TopicMastery[] }>('/ml/mastery'),
      apiClient.get<PerformancePrediction>('/ml/performance'),
      apiClient.get<CompletionRisk>('/ml/completion-risk'),
      apiClient.get<{ models: ModelMeta[] }>('/ml/models'),
    ])
      .then(([mRes, pRes, rRes, modRes]) => {
        setMastery(mRes.data.items);
        setPerf(pRes.data);
        setRisk(rRes.data);
        setModels(modRes.data.models);
      })
      .catch((err) => setError(extractApiError(err, 'Failed to load adaptive ML insights.')))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Spinner label="Loading ML intelligence outputs..." />;

  return (
    <div>
      <PageHeader
        title="Adaptive Intelligence Engine"
        subtitle="Transparent outputs from all four ML models: BKT, XGBoost Regressor, Hybrid Recommender, and Completion-Risk Classifier."
      />
      {error && <div className="mb-4"><AlertBanner type="error" message={error} /></div>}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        {/* Performance Prediction */}
        <div className="card p-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold text-slate-900 flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-brand-600" /> Performance Prediction (XGBoost)
            </h2>
            {perf?.is_demo_prediction && <Badge variant="warning">Demo-Trained Model</Badge>}
          </div>
          {!perf?.available ? (
            <AlertBanner type="warning" message={perf?.status_message || 'Model artifact not trained yet.'} />
          ) : (
            <div className="space-y-4">
              <div className="flex items-baseline gap-3">
                <span className="text-4xl font-bold text-slate-900">{perf.predicted_score}%</span>
                <span className="text-xs text-slate-500">
                  Range: {perf.confidence_low}% – {perf.confidence_high}%
                </span>
              </div>
              <p className="text-xs text-slate-500">{perf.status_message} (version: {perf.model_version})</p>
              {Object.keys(perf.feature_importance).length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-slate-600 uppercase mb-2">Top Contributing Features</p>
                  <div className="space-y-2">
                    {Object.entries(perf.feature_importance).slice(0, 5).map(([k, v]) => (
                      <div key={k} className="text-xs">
                        <div className="flex justify-between mb-0.5">
                          <span className="text-slate-700">{k.replace(/_/g, ' ')}</span>
                          <span className="font-medium">{(v * 100).toFixed(1)}%</span>
                        </div>
                        <ProgressBar value={v * 100} />
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {perf.improvement_areas.length > 0 && (
                <ul className="text-xs text-slate-700 bg-slate-50 p-3 rounded-lg space-y-1">
                  {perf.improvement_areas.map((a, i) => <li key={i}>• {a}</li>)}
                </ul>
              )}
            </div>
          )}
        </div>

        {/* Completion Risk */}
        <div className="card p-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold text-slate-900 flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-600" /> Completion &amp; Deadline Risk
            </h2>
            {risk?.is_demo_prediction && <Badge variant="warning">Demo-Trained Model</Badge>}
          </div>
          {!risk?.available ? (
            <AlertBanner type="warning" message={risk?.status_message || 'Model artifact not trained yet.'} />
          ) : (
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <span className="text-4xl font-bold text-slate-900">
                  {Math.round((risk.risk_probability || 0) * 100)}%
                </span>
                <Badge variant={risk.risk_level === 'high' ? 'danger' : risk.risk_level === 'medium' ? 'warning' : 'success'}>
                  {risk.risk_level?.toUpperCase()} RISK
                </Badge>
              </div>
              <div>
                <p className="text-xs font-semibold text-slate-600 uppercase mb-1.5">Contributing Factors</p>
                <ul className="text-sm text-slate-700 space-y-1">
                  {risk.contributing_factors.map((f, i) => <li key={i}>• {f}</li>)}
                </ul>
              </div>
              <div className="bg-emerald-50/70 border border-emerald-100 rounded-lg p-3">
                <p className="text-xs font-semibold text-emerald-800 uppercase mb-1">Supportive Corrective Actions</p>
                <ul className="text-xs text-emerald-900 space-y-1">
                  {risk.corrective_actions.map((a, i) => <li key={i}>• {a}</li>)}
                </ul>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* BKT Topic Mastery */}
      <div className="card p-6 mb-6">
        <h2 className="font-semibold text-slate-900 flex items-center gap-2 mb-4">
          <Brain className="h-4 w-4 text-brand-600" /> Topic Mastery Estimates (Bayesian Knowledge Tracing)
        </h2>
        {mastery.length === 0 ? (
          <p className="text-sm text-slate-500">Attempt at least one quiz to initialize BKT topic mastery tracking.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {mastery.map((m) => (
              <div key={m.topic_id} className="p-4 rounded-lg border border-slate-200">
                <div className="flex items-start justify-between gap-2 mb-2">
                  <span className="text-sm font-medium text-slate-900">{m.topic_title}</span>
                  <Badge variant={m.status === 'mastered' ? 'success' : m.status === 'weak' ? 'danger' : 'warning'}>
                    {m.status}
                  </Badge>
                </div>
                <ProgressBar
                  value={m.mastery_probability * 100}
                  colorClass={m.status === 'mastered' ? 'bg-emerald-500' : m.status === 'weak' ? 'bg-rose-500' : 'bg-amber-500'}
                />
                <p className="text-xs text-slate-500 mt-2">
                  {(m.mastery_probability * 100).toFixed(1)}% mastery • {m.correct_count}/{m.attempt_count} correct
                </p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Registered Model Evaluation Registry */}
      <div className="card p-6">
        <h2 className="font-semibold text-slate-900 flex items-center gap-2 mb-4">
          <ShieldCheck className="h-4 w-4 text-emerald-600" /> Model Evaluation Registry ({models.length} trained artifact{models.length === 1 ? '' : 's'})
        </h2>
        {models.length === 0 ? (
          <AlertBanner
            type="info"
            message="No trained model artifacts found in backend/app/ml/artifacts. Run `python scripts/train_demo_models.py` to train clearly-labeled demo models with real evaluation metrics."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-2 pr-4">Model</th>
                  <th className="py-2 pr-4">Algorithm</th>
                  <th className="py-2 pr-4">Dataset</th>
                  <th className="py-2 pr-4">Metrics</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {models.map((mod) => (
                  <tr key={`${mod.model_name}-${mod.version}`}>
                    <td className="py-3 pr-4 font-medium text-slate-900">
                      {mod.model_name}
                      <span className="block text-xs text-slate-500">{mod.version}</span>
                    </td>
                    <td className="py-3 pr-4 text-slate-700 text-xs">{mod.algorithm}</td>
                    <td className="py-3 pr-4 text-xs">
                      {mod.dataset_name}
                      {mod.is_demo_trained && <span className="ml-2"><Badge variant="warning">Demo</Badge></span>}
                    </td>
                    <td className="py-3 pr-4 text-xs font-mono text-slate-600">
                      {Object.entries(mod.metrics).map(([k, v]) => `${k}: ${v}`).join(' • ')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
