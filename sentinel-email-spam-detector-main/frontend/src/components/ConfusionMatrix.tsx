import React from 'react';
import type { ConfusionMatrixBreakdown } from '../types';

interface ConfusionMatrixProps {
  breakdown: ConfusionMatrixBreakdown;
  matrix: number[][];
}

export const ConfusionMatrix: React.FC<ConfusionMatrixProps> = ({
  breakdown,
}) => {
  return (
    <div className="bg-[#111827] border border-white/10 rounded-xl p-6">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-sm font-bold uppercase tracking-wider text-white font-mono">
            Confusion Matrix Telemetry
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Cross-validation of empirical test samples: Actual vs Predicted
          </p>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full border-separate border-spacing-2 text-center">
          <thead>
            <tr>
              <th className="w-1/4"></th>
              <th className="p-3 text-xs font-mono uppercase tracking-wider text-slate-400 bg-white/[0.02] border border-white/5 rounded-lg">
                Predicted Benign (Ham)
              </th>
              <th className="p-3 text-xs font-mono uppercase tracking-wider text-slate-400 bg-white/[0.02] border border-white/5 rounded-lg">
                Predicted Threat (Spam)
              </th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="p-3 text-xs font-mono uppercase tracking-wider text-slate-300 font-semibold bg-white/[0.02] border border-white/5 rounded-lg text-left">
                Actual Benign
              </td>
              <td className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 transition-all hover:bg-emerald-500/15">
                <div className="text-2xl font-bold font-mono text-emerald-300">
                  {breakdown.true_negative}
                </div>
                <div className="text-[11px] font-bold text-emerald-400 uppercase tracking-wider mt-1">
                  True Negative (TN)
                </div>
                <div className="text-[10px] text-emerald-500/80 mt-0.5">
                  Legitimate delivered cleanly
                </div>
              </td>
              <td className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 transition-all hover:bg-rose-500/15">
                <div className="text-2xl font-bold font-mono text-rose-300">
                  {breakdown.false_positive}
                </div>
                <div className="text-[11px] font-bold text-rose-400 uppercase tracking-wider mt-1">
                  False Positive (FP)
                </div>
                <div className="text-[10px] text-rose-500/80 mt-0.5">
                  False Alarm: Benign sent to Spam!
                </div>
              </td>
            </tr>
            <tr>
              <td className="p-3 text-xs font-mono uppercase tracking-wider text-slate-300 font-semibold bg-white/[0.02] border border-white/5 rounded-lg text-left">
                Actual Threat
              </td>
              <td className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 transition-all hover:bg-amber-500/15">
                <div className="text-2xl font-bold font-mono text-amber-300">
                  {breakdown.false_negative}
                </div>
                <div className="text-[11px] font-bold text-amber-400 uppercase tracking-wider mt-1">
                  False Negative (FN)
                </div>
                <div className="text-[10px] text-amber-500/80 mt-0.5">
                  Infiltration: Threat reached inbox
                </div>
              </td>
              <td className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/30 transition-all hover:bg-indigo-500/15">
                <div className="text-2xl font-bold font-mono text-indigo-300">
                  {breakdown.true_positive}
                </div>
                <div className="text-[11px] font-bold text-indigo-400 uppercase tracking-wider mt-1">
                  True Positive (TP)
                </div>
                <div className="text-[10px] text-indigo-500/80 mt-0.5">
                  Threat successfully quarantined
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
};
