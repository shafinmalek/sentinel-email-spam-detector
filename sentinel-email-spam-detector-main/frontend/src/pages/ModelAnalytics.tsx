import React from 'react';
import {
  TrendingUp,
  ShieldCheck,
  ShieldAlert,
  BarChart2,
  AlertCircle,
  HelpCircle,
} from 'lucide-react';
import { MetricCard } from '../components/MetricCard';
import { ConfusionMatrix } from '../components/ConfusionMatrix';
import type { EvaluateResponse } from '../types';

interface ModelAnalyticsProps {
  evaluation: EvaluateResponse | null;
  isLoading: boolean;
}

export const ModelAnalytics: React.FC<ModelAnalyticsProps> = ({
  evaluation,
  isLoading,
}) => {
  if (isLoading && !evaluation) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-400 font-mono text-sm">
        <div className="w-5 h-5 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mr-3" />
        Calculating empirical validation metrics...
      </div>
    );
  }

  if (!evaluation) {
    return (
      <div className="p-8 rounded-xl bg-[#111827] border border-white/10 text-center text-slate-400 font-mono text-xs">
        No evaluation data currently available. Please trigger model training in Settings.
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-7xl">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold tracking-tight text-white">
          Model Evaluation & Validation Telemetry
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Empirical classification performance computed strictly on held-out test data from the active corpus.
        </p>
      </div>

      {/* Honest Validation Banner */}
      <div className="p-4 rounded-xl bg-indigo-950/30 border border-indigo-500/30 text-xs font-mono text-indigo-200 flex items-start gap-3">
        <AlertCircle className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />
        <div>
          <strong>Validation Integrity Notice:</strong> Metrics are strictly evaluated on{' '}
          <strong className="text-white">{evaluation.total_samples} held-out test samples</strong> via stratified splitting.
          Scores are derived directly from scikit-learn without synthetic or invented numbers.
        </div>
      </div>

      {/* Core KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          label="Accuracy"
          value={`${(evaluation.accuracy * 100).toFixed(1)}%`}
          badge="GLOBAL"
          caption="Overall test split instances correctly classified"
          icon={TrendingUp}
          accentColor="indigo"
        />
        <MetricCard
          label="Threat Precision"
          value={`${(evaluation.precision * 100).toFixed(1)}%`}
          badge="HIGH PRIORITY"
          caption="Accuracy of flagged spam. Crucial to prevent legitimate email loss"
          icon={ShieldCheck}
          accentColor="emerald"
        />
        <MetricCard
          label="Threat Recall"
          value={`${(evaluation.recall * 100).toFixed(1)}%`}
          badge="DEFENSE"
          caption="Proportion of actual threats caught before inbox infiltration"
          icon={ShieldAlert}
          accentColor="rose"
        />
        <MetricCard
          label="F1-Score"
          value={`${(evaluation.f1_score * 100).toFixed(1)}%`}
          badge="HARMONIC"
          caption="Harmonic balance between false alarms and missed threats"
          icon={BarChart2}
          accentColor="cyan"
        />
      </div>

      {/* Confusion Matrix & Operational Explanations */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7">
          <ConfusionMatrix
            breakdown={evaluation.breakdown}
            matrix={evaluation.confusion_matrix}
          />
        </div>

        {/* Operational Error Analysis */}
        <div className="lg:col-span-5 bg-[#111827] border border-white/10 rounded-xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-white font-bold text-sm tracking-tight font-mono">
            <HelpCircle className="w-4 h-4 text-indigo-400" />
            OPERATIONAL ERROR TRADE-OFFS
          </div>

          <div className="space-y-3 text-xs leading-relaxed">
            <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-200">
              <strong className="text-rose-300 block font-mono text-[11px] uppercase mb-1">
                Type I Error (False Alarm / False Positive)
              </strong>
              A legitimate client message or employee email is mistakenly categorized as spam and quarantined.
              In business, this risks missed contracts or client SLA breaches. High <em>Precision</em> protects against this.
            </div>

            <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-200">
              <strong className="text-amber-300 block font-mono text-[11px] uppercase mb-1">
                Type II Error (Missed Infiltration / False Negative)
              </strong>
              A deceptive phishing email bypasses the filter and reaches an employee's inbox.
              High <em>Recall</em> ensures threats are intercepted before users can click malicious links.
            </div>
          </div>
        </div>
      </div>

      {/* Detailed Classification Report Table */}
      <div className="bg-[#111827] border border-white/10 rounded-xl p-6">
        <div className="mb-4">
          <h3 className="text-sm font-bold uppercase tracking-wider text-white font-mono">
            Scikit-Learn Classification Report
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Per-class precision, recall, and harmonic F1 score breakdown
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-xs">
            <thead>
              <tr className="border-b border-white/10 text-slate-400 uppercase text-[11px]">
                <th className="py-3 px-4">Class</th>
                <th className="py-3 px-4">Precision</th>
                <th className="py-3 px-4">Recall</th>
                <th className="py-3 px-4">F1-Score</th>
                <th className="py-3 px-4 text-right">Evaluation Support</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              <tr className="hover:bg-white/[0.02]">
                <td className="py-3 px-4 font-semibold text-emerald-400">
                  Benign Correspondence (Ham)
                </td>
                <td className="py-3 px-4 text-slate-200">
                  {(evaluation.per_class.ham.precision * 100).toFixed(1)}%
                </td>
                <td className="py-3 px-4 text-slate-200">
                  {(evaluation.per_class.ham.recall * 100).toFixed(1)}%
                </td>
                <td className="py-3 px-4 text-slate-200">
                  {(evaluation.per_class.ham.f1 * 100).toFixed(1)}%
                </td>
                <td className="py-3 px-4 text-right text-slate-400">
                  {evaluation.per_class.ham.support} samples
                </td>
              </tr>
              <tr className="hover:bg-white/[0.02]">
                <td className="py-3 px-4 font-semibold text-rose-400">
                  Malicious Threat (Spam)
                </td>
                <td className="py-3 px-4 text-slate-200">
                  {(evaluation.per_class.spam.precision * 100).toFixed(1)}%
                </td>
                <td className="py-3 px-4 text-slate-200">
                  {(evaluation.per_class.spam.recall * 100).toFixed(1)}%
                </td>
                <td className="py-3 px-4 text-slate-200">
                  {(evaluation.per_class.spam.f1 * 100).toFixed(1)}%
                </td>
                <td className="py-3 px-4 text-right text-slate-400">
                  {evaluation.per_class.spam.support} samples
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
