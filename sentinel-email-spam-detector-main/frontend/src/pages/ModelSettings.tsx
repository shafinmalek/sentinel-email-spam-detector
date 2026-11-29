import React, { useState, useEffect } from 'react';
import {
  Sliders,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  Shield,
  Layers,
  KeyRound,
  Lock,
} from 'lucide-react';
import { api } from '../services/api';
import type { ModelStatus, EvaluateResponse } from '../types';

interface ModelSettingsProps {
  status: ModelStatus | null;
  onModelRetrained: (evalResults: EvaluateResponse) => void;
}

export const ModelSettings: React.FC<ModelSettingsProps> = ({
  status,
  onModelRetrained,
}) => {
  // Decision threshold state
  const [activeThreshold, setActiveThreshold] = useState<number>(0.50);
  const [thresholdInput, setThresholdInput] = useState<number>(0.50);
  const [thresholdAdminKey, setThresholdAdminKey] = useState<string>('');
  const [isUpdatingThreshold, setIsUpdatingThreshold] = useState<boolean>(false);
  const [thresholdFeedback, setThresholdFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  // Retraining state
  const [testSize, setTestSize] = useState(status?.test_split_ratio ?? 0.20);
  const [alpha, setAlpha] = useState(status?.alpha ?? 1.0);
  const [ngramMax, setNgramMax] = useState(status?.ngram_range?.[1] ?? 2);
  const [maxFeatures, setMaxFeatures] = useState(3000);
  const [retrainAdminKey, setRetrainAdminKey] = useState<string>('');
  const [isRetraining, setIsRetraining] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  useEffect(() => {
    // Fetch live operating threshold on mount
    api.getThreshold()
      .then((res) => {
        setActiveThreshold(res.threshold);
        setThresholdInput(res.threshold);
      })
      .catch((err) => {
        console.warn('Could not fetch operating threshold:', err);
      });
  }, []);

  const handleUpdateThreshold = async () => {
    if (!thresholdAdminKey.trim()) {
      setThresholdFeedback({
        type: 'error',
        message: 'Admin API Key is required to update operational decision thresholds.',
      });
      return;
    }

    setIsUpdatingThreshold(true);
    setThresholdFeedback(null);
    try {
      const res = await api.setThreshold(thresholdInput, thresholdAdminKey.trim());
      setActiveThreshold(res.threshold);
      setThresholdFeedback({
        type: 'success',
        message: `Decision threshold successfully updated to ${res.threshold.toFixed(2)}. Setting is persisted to disk.`,
      });
      setThresholdAdminKey('');
    } catch (err: any) {
      setThresholdFeedback({
        type: 'error',
        message: err.message || 'Authentication failed: Invalid administrative credentials.',
      });
    } finally {
      setIsUpdatingThreshold(false);
    }
  };

  const handleRetrain = async () => {
    if (!retrainAdminKey.trim()) {
      setFeedback({
        type: 'error',
        message: 'Admin API Key is required to execute server-side model retraining.',
      });
      return;
    }

    setIsRetraining(true);
    setFeedback(null);
    try {
      const results = await api.retrainModel(
        {
          test_size: testSize,
          alpha,
          ngram_max: ngramMax,
          max_features: maxFeatures,
        },
        retrainAdminKey.trim(),
      );
      setFeedback({
        type: 'success',
        message: `Pipeline retrained successfully. New Accuracy: ${(results.accuracy * 100).toFixed(1)}% | F1 Score: ${(results.f1_score * 100).toFixed(1)}%`,
      });
      onModelRetrained(results);
      setRetrainAdminKey('');
    } catch (err: any) {
      setFeedback({
        type: 'error',
        message: err.message || 'Authentication failed: Unauthorized model retraining attempt.',
      });
    } finally {
      setIsRetraining(false);
    }
  };

  return (
    <div className="space-y-8 max-w-4xl">
      {/* Page Header */}
      <div>
        <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
          Model Security Governance & Decision Thresholds
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Monitor operating classification thresholds and administer model parameters under authenticated governance.
        </p>
      </div>

      {/* Threshold Governance Panel */}
      <div className="bg-[#111827] border border-white/10 rounded-xl p-6 space-y-6">
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <h3 className="text-sm font-bold uppercase tracking-wider text-white font-mono flex items-center gap-2">
              <Shield className="w-4 h-4 text-emerald-400" />
              Spam Decision Operating Threshold
            </h3>
            <p className="text-xs text-slate-400">
              Calibrated boundary for classifying emails as spam: P(spam) &ge; T.
            </p>
          </div>
          <div className="text-right">
            <div className="text-xs font-mono text-slate-400">Active Production Threshold</div>
            <div className="text-lg font-bold font-mono text-emerald-400">
              T = {activeThreshold.toFixed(2)}
              <span className="text-[10px] ml-1.5 px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
                {activeThreshold === 0.50 ? 'Default Balanced' : activeThreshold === 0.60 ? 'Conservative High-Precision' : 'Custom'}
              </span>
            </div>
          </div>
        </div>

        {thresholdFeedback && (
          <div
            className={`p-3.5 rounded-lg border text-xs font-mono flex items-center gap-2.5 ${
              thresholdFeedback.type === 'success'
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
            }`}
          >
            {thresholdFeedback.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            )}
            <span>{thresholdFeedback.message}</span>
          </div>
        )}

        {/* Operating Point Presets */}
        <div className="space-y-2">
          <label className="text-xs font-mono text-slate-300 font-semibold">Select Operating Point</label>
          <div className="grid grid-cols-2 gap-3">
            <button
              type="button"
              onClick={() => setThresholdInput(0.50)}
              className={`p-3 rounded-lg border text-left transition-all ${
                thresholdInput === 0.50
                  ? 'bg-emerald-500/10 border-emerald-500/40 text-white'
                  : 'bg-white/[0.02] border-white/5 text-slate-400 hover:text-white'
              }`}
            >
              <div className="text-xs font-bold font-mono">T = 0.50 (General Purpose Default)</div>
              <div className="text-[11px] text-slate-400 mt-1">Accuracy: 96.34% | Spam Recall: 96.86% | FPR: 4.17%</div>
            </button>

            <button
              type="button"
              onClick={() => setThresholdInput(0.60)}
              className={`p-3 rounded-lg border text-left transition-all ${
                thresholdInput === 0.60
                  ? 'bg-indigo-500/10 border-indigo-500/40 text-white'
                  : 'bg-white/[0.02] border-white/5 text-slate-400 hover:text-white'
              }`}
            >
              <div className="text-xs font-bold font-mono">T = 0.60 (Conservative Security Mode)</div>
              <div className="text-[11px] text-slate-400 mt-1">Accuracy: 95.56% | Precision: 98.33% | FPR: 1.56%</div>
            </button>
          </div>
        </div>

        {/* Custom Slider */}
        <div className="space-y-2 pt-2">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-slate-300">Target Operating Threshold:</span>
            <span className="text-white font-bold">{thresholdInput.toFixed(2)}</span>
          </div>
          <input
            type="range"
            min="0.20"
            max="0.80"
            step="0.01"
            value={thresholdInput}
            onChange={(e) => setThresholdInput(parseFloat(e.target.value))}
            className="w-full accent-emerald-500 cursor-pointer"
          />
        </div>

        {/* Admin Key & Submit */}
        <div className="pt-4 border-t border-white/5 flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          <div className="relative flex-1">
            <KeyRound className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="password"
              placeholder="Enter Admin API Key to authorize change..."
              value={thresholdAdminKey}
              onChange={(e) => setThresholdAdminKey(e.target.value)}
              className="w-full pl-9 pr-3 py-2 bg-[#0b0f19] border border-white/10 rounded-lg text-xs font-mono text-white placeholder-slate-600 focus:outline-none focus:border-emerald-500"
            />
          </div>
          <button
            onClick={handleUpdateThreshold}
            disabled={isUpdatingThreshold || thresholdInput === activeThreshold}
            className="px-5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 text-white font-semibold text-xs transition-all shadow-lg shadow-emerald-600/20 flex items-center justify-center gap-2"
          >
            <Lock className="w-3.5 h-3.5" />
            {isUpdatingThreshold ? 'Authorizing...' : 'Apply Threshold'}
          </button>
        </div>
      </div>

      {/* Retraining Governance Panel */}
      <div className="bg-[#111827] border border-white/10 rounded-xl p-6 space-y-6 opacity-95">
        <div>
          <h3 className="text-sm font-bold uppercase tracking-wider text-white font-mono flex items-center gap-2">
            <Sliders className="w-4 h-4 text-indigo-400" />
            Administrative Model Retraining (Protected)
          </h3>
          <p className="text-xs text-slate-400 mt-1">
            Recompiles the vectorizer and fits a custom estimator. Protected by rate limiting and admin credentials.
          </p>
        </div>

        {feedback && (
          <div
            className={`p-3.5 rounded-lg border text-xs font-mono flex items-center gap-2.5 ${
              feedback.type === 'success'
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
            }`}
          >
            {feedback.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            )}
            <span>{feedback.message}</span>
          </div>
        )}

        {/* Test Size Split */}
        <div className="space-y-2">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-white font-semibold flex items-center gap-2">
              <Shield className="w-3.5 h-3.5 text-indigo-400" />
              Held-Out Evaluation Split Ratio
            </span>
            <span className="text-indigo-300 font-bold px-2 py-0.5 rounded bg-indigo-500/15 border border-indigo-500/30">
              {(testSize * 100).toFixed(0)}% Test / {((1 - testSize) * 100).toFixed(0)}% Train
            </span>
          </div>
          <input
            type="range"
            min="0.15"
            max="0.35"
            step="0.05"
            value={testSize}
            onChange={(e) => setTestSize(parseFloat(e.target.value))}
            className="w-full accent-indigo-500 cursor-pointer"
          />
        </div>

        {/* Laplace Smoothing Alpha */}
        <div className="space-y-2 pt-4 border-t border-white/5">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-white font-semibold flex items-center gap-2">
              <Sliders className="w-3.5 h-3.5 text-emerald-400" />
              Smoothing Parameter (α)
            </span>
            <span className="text-emerald-300 font-bold px-2 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30">
              α = {alpha.toFixed(1)}
            </span>
          </div>
          <input
            type="range"
            min="0.1"
            max="2.0"
            step="0.1"
            value={alpha}
            onChange={(e) => setAlpha(parseFloat(e.target.value))}
            className="w-full accent-emerald-500 cursor-pointer"
          />
        </div>

        {/* N-Gram Feature Range */}
        <div className="space-y-2 pt-4 border-t border-white/5">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-white font-semibold flex items-center gap-2">
              <Layers className="w-3.5 h-3.5 text-cyan-400" />
              N-Gram Extraction Length
            </span>
            <span className="text-cyan-300 font-bold px-2 py-0.5 rounded bg-cyan-500/15 border border-cyan-500/30">
              {ngramMax === 1 ? 'Unigrams (1, 1)' : ngramMax === 2 ? 'Unigrams + Bigrams (1, 2)' : 'Up to Trigrams (1, 3)'}
            </span>
          </div>
          <div className="grid grid-cols-3 gap-3">
            {[
              { val: 1, label: 'Unigrams Only (1, 1)' },
              { val: 2, label: 'Unigrams + Bigrams (1, 2)' },
              { val: 3, label: 'Up to Trigrams (1, 3)' },
            ].map((opt) => (
              <button
                key={opt.val}
                type="button"
                onClick={() => setNgramMax(opt.val)}
                className={`p-2.5 rounded-lg border text-left transition-all ${
                  ngramMax === opt.val
                    ? 'bg-cyan-500/10 border-cyan-500/40 text-white'
                    : 'bg-white/[0.02] border-white/5 text-slate-400 hover:text-white'
                }`}
              >
                <div className="text-xs font-bold font-mono">{opt.label}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Max Features */}
        <div className="space-y-2 pt-4 border-t border-white/5">
          <div className="flex items-center justify-between text-xs font-mono">
            <span className="text-white font-semibold">Max Vocabulary Features</span>
            <span className="text-slate-200 font-bold">{maxFeatures} features</span>
          </div>
          <input
            type="range"
            min="1000"
            max="5000"
            step="500"
            value={maxFeatures}
            onChange={(e) => setMaxFeatures(parseInt(e.target.value, 10))}
            className="w-full accent-indigo-500 cursor-pointer"
          />
        </div>

        {/* Retrain Action with Admin Key */}
        <div className="pt-4 border-t border-white/10 flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          <div className="relative flex-1">
            <KeyRound className="w-4 h-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="password"
              placeholder="Enter Admin API Key to authorize retraining..."
              value={retrainAdminKey}
              onChange={(e) => setRetrainAdminKey(e.target.value)}
              className="w-full pl-9 pr-3 py-2 bg-[#0b0f19] border border-white/10 rounded-lg text-xs font-mono text-white placeholder-slate-600 focus:outline-none focus:border-indigo-500"
            />
          </div>

          <button
            onClick={handleRetrain}
            disabled={isRetraining}
            className="flex items-center justify-center gap-2 px-6 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold text-xs transition-all shadow-lg shadow-indigo-600/30"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isRetraining ? 'animate-spin' : ''}`} />
            {isRetraining ? 'Fitting Estimator...' : 'Retrain Pipeline'}
          </button>
        </div>
      </div>
    </div>
  );
};
