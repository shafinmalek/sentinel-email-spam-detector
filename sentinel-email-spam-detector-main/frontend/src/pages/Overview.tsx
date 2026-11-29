import React from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  Database,
  BarChart2,
  Cpu,
  Layers,
  ArrowRight,
  TrendingUp,
} from 'lucide-react';
import { MetricCard } from '../components/MetricCard';
import type { DatasetSummary, EvaluateResponse, ModelStatus } from '../types';

interface OverviewProps {
  summary: DatasetSummary | null;
  evaluation: EvaluateResponse | null;
  status: ModelStatus | null;
  onNavigate: (tab: 'analyzer' | 'analytics' | 'explorer' | 'settings') => void;
  isLoading: boolean;
}

export const Overview: React.FC<OverviewProps> = ({
  summary,
  evaluation,
  status,
  onNavigate,
  isLoading,
}) => {
  if (isLoading && !summary) {
    return (
      <div className="flex items-center justify-center py-20 text-slate-400 font-mono text-sm">
        <div className="w-5 h-5 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mr-3" />
        Loading system telemetry...
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-7xl">
      {/* Hero Banner */}
      <div className="bg-gradient-to-r from-indigo-950/40 via-[#111827] to-[#111827] border border-indigo-500/30 rounded-2xl p-6 sm:p-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-6 shadow-xl">
        <div className="space-y-2 max-w-2xl">
          <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/30 text-indigo-300 text-xs font-mono font-medium">
            <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 animate-ping" />
            AUTONOMOUS THREAT TRIAGE READY
          </div>
          <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
            Real-Time Natural Language Email Threat Intelligence
          </h2>
          <p className="text-sm text-slate-400 leading-relaxed">
            SENTINEL transforms inbound email payloads into high-dimensional TF-IDF feature matrices and performs Bayesian conditional likelihood triage to intercept spam, phishing, and executive impersonation attacks.
          </p>
        </div>

        <button
          onClick={() => onNavigate('analyzer')}
          className="shrink-0 flex items-center gap-2 px-5 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-sm transition-all shadow-lg shadow-indigo-600/30 hover:shadow-indigo-600/50 hover:-translate-y-0.5 active:translate-y-0"
        >
          Launch Threat Analyzer
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Top Level Metric Grid */}
      <div>
        <div className="text-xs font-bold uppercase tracking-wider text-slate-500 font-mono mb-3">
          Validation Performance (Held-out Test Split)
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <MetricCard
            label="Overall Accuracy"
            value={evaluation ? `${(evaluation.accuracy * 100).toFixed(1)}%` : '--'}
            badge="GLOBAL"
            caption="Proportion of test samples classified correctly"
            icon={TrendingUp}
            accentColor="indigo"
          />
          <MetricCard
            label="Threat Precision"
            value={evaluation ? `${(evaluation.precision * 100).toFixed(1)}%` : '--'}
            badge="CRITICAL"
            caption="Protects legitimate messages from false spam alerts"
            icon={ShieldCheck}
            accentColor="emerald"
          />
          <MetricCard
            label="Threat Recall"
            value={evaluation ? `${(evaluation.recall * 100).toFixed(1)}%` : '--'}
            badge="SAFETY"
            caption="Catches high-risk phishing and spam intrusions"
            icon={ShieldAlert}
            accentColor="rose"
          />
          <MetricCard
            label="F1 Harmonic Score"
            value={evaluation ? `${(evaluation.f1_score * 100).toFixed(1)}%` : '--'}
            badge="BALANCED"
            caption="Harmonic equilibrium between Precision & Recall"
            icon={BarChart2}
            accentColor="cyan"
          />
        </div>
      </div>

      {/* Corpus Intelligence & Active Architecture */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Corpus Breakdown */}
        <div className="bg-[#111827] border border-white/10 rounded-xl p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2 text-white font-bold text-sm tracking-tight font-mono">
                <Database className="w-4 h-4 text-indigo-400" />
                CORPUS INTELLIGENCE SUMMARY
              </div>
              <button
                onClick={() => onNavigate('explorer')}
                className="text-xs text-indigo-400 hover:text-indigo-300 font-mono flex items-center gap-1"
              >
                Inspect Records &rarr;
              </button>
            </div>

            <div className="space-y-4">
              <div className="p-3.5 rounded-lg bg-white/[0.02] border border-white/5 space-y-2">
                <div className="flex items-center justify-between text-xs text-slate-400 font-mono">
                  <span>Active Source</span>
                  <span className="text-white font-semibold truncate max-w-[220px]" title={summary?.source}>
                    {summary?.source || 'Loading...'}
                  </span>
                </div>
                <div className="flex items-center justify-between text-xs text-slate-400 font-mono">
                  <span>Total Verified Records</span>
                  <span className="text-white font-bold">{summary?.total || 0} emails</span>
                </div>
              </div>

              {/* Threat vs Benign Distribution Bar */}
              {summary && (
                <div className="space-y-2">
                  <div className="flex justify-between text-xs text-slate-400 font-mono">
                    <span className="text-rose-400 font-semibold">
                      Spam Threats: {summary.spam_count} ({(summary.spam_ratio * 100).toFixed(1)}%)
                    </span>
                    <span className="text-emerald-400 font-semibold">
                      Benign: {summary.ham_count} ({(summary.ham_ratio * 100).toFixed(1)}%)
                    </span>
                  </div>
                  <div className="w-full h-3 bg-slate-800 rounded-full overflow-hidden flex">
                    <div
                      className="bg-rose-500 h-full transition-all duration-500"
                      style={{ width: `${summary.spam_ratio * 100}%` }}
                    />
                    <div
                      className="bg-emerald-500 h-full transition-all duration-500"
                      style={{ width: `${summary.ham_ratio * 100}%` }}
                    />
                  </div>
                </div>
              )}

              <div className="grid grid-cols-2 gap-3 pt-1">
                <div className="p-3 rounded-lg bg-white/[0.02] border border-white/5">
                  <div className="text-[11px] text-slate-400 font-mono">Avg Word Length (Threats)</div>
                  <div className="text-lg font-bold text-white font-mono mt-0.5">
                    {summary?.avg_words_spam ?? '--'} words
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-white/[0.02] border border-white/5">
                  <div className="text-[11px] text-slate-400 font-mono">Avg Word Length (Benign)</div>
                  <div className="text-lg font-bold text-white font-mono mt-0.5">
                    {summary?.avg_words_ham ?? '--'} words
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Pipeline Architecture State */}
        <div className="bg-[#111827] border border-white/10 rounded-xl p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2 text-white font-bold text-sm tracking-tight font-mono">
                <Cpu className="w-4 h-4 text-cyan-400" />
                ACTIVE ENGINE ARCHITECTURE
              </div>
              <button
                onClick={() => onNavigate('settings')}
                className="text-xs text-indigo-400 hover:text-indigo-300 font-mono flex items-center gap-1"
              >
                Configure &rarr;
              </button>
            </div>

            <div className="space-y-3 font-mono text-xs">
              <div className="flex items-center justify-between p-3 rounded-lg bg-white/[0.02] border border-white/5">
                <span className="text-slate-400 flex items-center gap-2">
                  <Layers className="w-3.5 h-3.5 text-indigo-400" />
                  Vectorization Pipeline
                </span>
                <span className="text-indigo-300 font-semibold">TfidfVectorizer</span>
              </div>

              <div className="flex items-center justify-between p-3 rounded-lg bg-white/[0.02] border border-white/5">
                <span className="text-slate-400">N-Gram Feature Extraction</span>
                <span className="text-white">
                  {status ? `(${status.ngram_range[0]}, ${status.ngram_range[1]}) Collocations` : 'Unigram + Bigram'}
                </span>
              </div>

              <div className="flex items-center justify-between p-3 rounded-lg bg-white/[0.02] border border-white/5">
                <span className="text-slate-400">Laplace Smoothing (α)</span>
                <span className="text-emerald-400 font-bold">α = {status?.alpha ?? 1.0}</span>
              </div>

              <div className="flex items-center justify-between p-3 rounded-lg bg-white/[0.02] border border-white/5">
                <span className="text-slate-400">Held-Out Test Split Ratio</span>
                <span className="text-white">
                  {status ? `${status.test_split_ratio * 100}% evaluation` : '20% evaluation'}
                </span>
              </div>

              <div className="flex items-center justify-between p-3 rounded-lg bg-white/[0.02] border border-white/5">
                <span className="text-slate-400">Probabilistic Inference</span>
                <span className="text-cyan-300 font-semibold">MultinomialNB</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
