import React, { useState } from 'react';
import {
  ShieldAlert,
  ShieldCheck,
  Zap,
  RotateCcw,
  AlertTriangle,
  Info,
  Clock,
  Sparkles,
} from 'lucide-react';
import { api } from '../services/api';
import type { PredictResponse } from '../types';

const PRESETS = [
  {
    name: 'Phishing: Credential Harvest',
    category: 'High Threat',
    text: 'URGENT: Security Incident Alert for your Corporate Single Sign-On account. Suspicious login activity was detected from an unrecognized IP address in Moscow, Russia. Your access will be quarantined within 60 minutes unless you verify your identity, current password, and multi-factor token at our secure incident response portal: http://sso-auth-remediation-service.net/login',
  },
  {
    name: 'Scam: Wire Transfer Urgency',
    category: 'Financial Fraud',
    text: 'Final Notice: Overdue Invoice #INV-948291. The outstanding balance of $14,850.00 is past due. To prevent legal escalation and immediate credit bureau reporting, execute payment immediately via wire transfer to the offshore escrow coordinates provided in the attached document. Contact the finance legal department immediately.',
  },
  {
    name: 'Benign: Engineering Standup',
    category: 'Legitimate',
    text: 'Hi team, please find attached the architecture review document and sprint planning notes from our morning sync. We finalized the API schema for the authentication microservice and scheduled the staging deployment for Thursday at 2:00 PM EST. Let me know if you have any blockers before tomorrow\'s standup.',
  },
  {
    name: 'Benign: Logistics Shipping Receipt',
    category: 'Transactional',
    text: 'Your order #402-9812938 from Industrial Supplies Direct has shipped via FedEx Ground. Tracking Number: 984729104829. Estimated delivery is Friday, November 2nd before 4:30 PM. A signature is required upon delivery at your facility\'s receiving dock.',
  },
];

export const EmailAnalyzer: React.FC = () => {
  const [inputText, setInputText] = useState(PRESETS[0].text);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleAnalyze = async () => {
    if (!inputText.trim()) {
      setError('Please provide email message content before triggering payload analysis.');
      return;
    }

    setIsAnalyzing(true);
    setError(null);
    try {
      const response = await api.predict(inputText);
      setResult(response);
    } catch (err: any) {
      setError(err?.message || 'An error occurred during threat inference.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleClear = () => {
    setInputText('');
    setResult(null);
    setError(null);
  };

  const charCount = inputText.length;
  const wordCount = inputText.trim() ? inputText.trim().split(/\s+/).length : 0;

  return (
    <div className="space-y-6 max-w-7xl">
      {/* Workspace Header */}
      <div>
        <h2 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
          Inbound Email Threat Payload Workspace
        </h2>
        <p className="text-xs text-slate-400 mt-1">
          Inspect message headers, body tokens, and linguistic markers to detect phishing, scams, and unsolicited bulk mail.
        </p>
      </div>

      {/* Preset Scenarios Toolbar */}
      <div className="space-y-2">
        <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 font-mono flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
          One-Click Threat Simulation Presets
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {PRESETS.map((preset) => (
            <button
              key={preset.name}
              onClick={() => {
                setInputText(preset.text);
                setResult(null);
                setError(null);
              }}
              className="px-3.5 py-2.5 rounded-lg bg-[#111827] border border-white/10 hover:border-indigo-500/40 text-left transition-all duration-150 group"
            >
              <div className="text-xs font-semibold text-slate-200 group-hover:text-white truncate">
                {preset.name}
              </div>
              <div className="text-[10px] text-slate-500 font-mono mt-0.5">
                Category: <span className="text-slate-400">{preset.category}</span>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Input Editor Area */}
      <div className="bg-[#111827] border border-white/10 rounded-xl p-5 space-y-4">
        <div className="flex items-center justify-between text-xs text-slate-400 font-mono">
          <span>RAW MESSAGE PAYLOAD</span>
          <div className="flex items-center gap-3">
            <span>Chars: <strong className="text-white">{charCount}</strong></span>
            <span>Tokens: <strong className="text-white">{wordCount}</strong></span>
          </div>
        </div>

        <textarea
          value={inputText}
          onChange={(e) => {
            setInputText(e.target.value);
            if (error) setError(null);
          }}
          placeholder="Paste full email subject and body content here for automated threat triage..."
          rows={6}
          className="w-full bg-[#0a0f1d] border border-white/10 rounded-lg p-4 text-sm font-mono text-slate-100 placeholder-slate-600 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500 transition-all resize-y"
        />

        {/* Action Buttons */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="flex items-center gap-3">
            <button
              onClick={handleAnalyze}
              disabled={isAnalyzing}
              className="flex items-center gap-2 px-6 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold text-sm transition-all shadow-lg shadow-indigo-600/30"
            >
              {isAnalyzing ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  Analyzing Threat Vector...
                </>
              ) : (
                <>
                  <Zap className="w-4 h-4 text-indigo-200" />
                  Inspect Email Payload
                </>
              )}
            </button>

            <button
              onClick={handleClear}
              disabled={isAnalyzing || (!inputText && !result)}
              className="flex items-center gap-1.5 px-4 py-2.5 rounded-lg bg-white/[0.04] hover:bg-white/[0.08] text-slate-300 disabled:opacity-30 text-xs font-mono transition-colors"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Clear
            </button>
          </div>

          <div className="text-xs text-slate-500 font-mono flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-slate-600" />
            Inference: Sublinear TF-IDF + Logistic Regression (C=2.0) [Production]
          </div>
        </div>

        {error && (
          <div className="p-3.5 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2 font-mono">
            <AlertTriangle className="w-4 h-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {/* Results Section */}
      {result && (
        <div className="space-y-6 animate-fadeIn">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Unmistakable Verdict Banner */}
            {result.label === 'spam' ? (
              <div className="bg-gradient-to-br from-rose-950/40 via-[#111827] to-[#111827] border border-rose-500/40 rounded-xl p-6 shadow-xl flex flex-col justify-between">
                <div className="space-y-3">
                  <div className="inline-flex items-center gap-2 px-2.5 py-0.5 rounded bg-rose-500 text-white font-mono text-[11px] font-bold tracking-wider uppercase">
                    HIGH THREAT VECTOR DETECTED
                  </div>
                  <h3 className="text-2xl font-black tracking-tight text-rose-200 flex items-center gap-2.5">
                    <ShieldAlert className="w-7 h-7 text-rose-400" />
                    SPAM / MALICIOUS PAYLOAD
                  </h3>
                  <p className="text-xs text-slate-300 leading-relaxed">
                    Message exhibits elevated n-gram collocations commonly associated with deceptive phishing lures, credential scams, or unsolicited commercial distributions.
                  </p>
                </div>

                <div className="mt-6 pt-4 border-t border-rose-500/20 flex items-center justify-between text-xs font-mono">
                  <span className="text-slate-400">Recommended Posture</span>
                  <span className="px-2.5 py-1 rounded bg-rose-500/20 text-rose-300 font-bold border border-rose-500/30">
                    QUARANTINE & FLAG FOR AUDIT
                  </span>
                </div>
              </div>
            ) : (
              <div className="bg-gradient-to-br from-emerald-950/40 via-[#111827] to-[#111827] border border-emerald-500/40 rounded-xl p-6 shadow-xl flex flex-col justify-between">
                <div className="space-y-3">
                  <div className="inline-flex items-center gap-2 px-2.5 py-0.5 rounded bg-emerald-600 text-white font-mono text-[11px] font-bold tracking-wider uppercase">
                    VERIFIED INBOX TRAFFIC
                  </div>
                  <h3 className="text-2xl font-black tracking-tight text-emerald-200 flex items-center gap-2.5">
                    <ShieldCheck className="w-7 h-7 text-emerald-400" />
                    LEGITIMATE / HAM CORRESPONDENCE
                  </h3>
                  <p className="text-xs text-slate-300 leading-relaxed">
                    Linguistic structure matches standard corporate, transactional, or personal communication patterns. No anomalous phishing signals recognized.
                  </p>
                </div>

                <div className="mt-6 pt-4 border-t border-emerald-500/20 flex items-center justify-between text-xs font-mono">
                  <span className="text-slate-400">Recommended Posture</span>
                  <span className="px-2.5 py-1 rounded bg-emerald-500/20 text-emerald-300 font-bold border border-emerald-500/30">
                    CLEAR FOR INBOX DELIVERY
                  </span>
                </div>
              </div>
            )}

            {/* Probability Distribution Meter */}
            <div className="bg-[#111827] border border-white/10 rounded-xl p-6 flex flex-col justify-between">
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-slate-400 font-mono mb-4">
                  Calibrated Decision Probability Distribution
                </div>

                <div className="space-y-4 font-mono text-xs">
                  <div>
                    <div className="flex justify-between mb-1.5">
                      <span className="text-rose-400 font-semibold flex items-center gap-1.5">
                        <span className="w-2 h-2 rounded-full bg-rose-500" />
                        Malicious Threat Probability
                      </span>
                      <span className="text-white font-bold">
                        {(result.probabilities.spam * 100).toFixed(2)}%
                      </span>
                    </div>
                    <div className="w-full h-3 bg-slate-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-rose-500 to-rose-400 rounded-full transition-all duration-500"
                        style={{ width: `${Math.max(result.probabilities.spam * 100, 2)}%` }}
                      />
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between mb-1.5">
                      <span className="text-emerald-400 font-semibold flex items-center gap-1.5">
                        <span className="w-2 h-2 rounded-full bg-emerald-500" />
                        Legitimate / Benign Likelihood
                      </span>
                      <span className="text-white font-bold">
                        {(result.probabilities.ham * 100).toFixed(2)}%
                      </span>
                    </div>
                    <div className="w-full h-3 bg-slate-800 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-emerald-500 to-emerald-400 rounded-full transition-all duration-500"
                        style={{ width: `${Math.max(result.probabilities.ham * 100, 2)}%` }}
                      />
                    </div>
                  </div>
                </div>
              </div>

              {/* Probabilistic Guardrail Notice */}
              <div className="mt-4 p-3 rounded-lg bg-white/[0.02] border border-white/5 text-[11px] text-slate-400 leading-relaxed flex items-start gap-2">
                <Info className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />
                <span>
                  <strong>Statistical Assessment Notice:</strong> Output probabilities reflect calibrated decision confidence under the active SENTINEL machine learning model based on extracted lexical features and token attribution weights. These metrics serve as an automated triage tool, not absolute truth.
                </span>
              </div>
            </div>
          </div>

          {/* Explainable AI: Feature Attribution Cards */}
          {result.top_indicators && result.top_indicators.length > 0 && (
            <div className="bg-[#111827] border border-white/10 rounded-xl p-6">
              <div className="mb-4">
                <h3 className="text-sm font-bold uppercase tracking-wider text-white font-mono">
                  Explainable AI // Token Influence Telemetry
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Extracted vocabulary tokens possessing the highest log-likelihood differential in this message:
                </p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
                {result.top_indicators.map((ind, idx) => {
                  const isThreat = ind.inclination === 'spam';
                  return (
                    <div
                      key={idx}
                      className={`p-3.5 rounded-lg bg-[#151e33] border transition-all duration-150 ${
                        isThreat
                          ? 'border-l-4 border-l-rose-500 border-white/5'
                          : 'border-l-4 border-l-emerald-500 border-white/5'
                      }`}
                    >
                      <div className="font-mono font-bold text-white text-sm truncate" title={ind.word}>
                        "{ind.word}"
                      </div>
                      <div
                        className={`text-[10px] font-bold uppercase tracking-wider font-mono mt-1 ${
                          isThreat ? 'text-rose-400' : 'text-emerald-400'
                        }`}
                      >
                        {isThreat ? 'Pushes Threat' : 'Pushes Benign'}
                      </div>
                      <div className="mt-2 pt-2 border-t border-white/5 text-[11px] font-mono text-slate-400 space-y-0.5">
                        <div className="flex justify-between">
                          <span>Impact:</span>
                          <span className="text-white">{ind.score.toFixed(3)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span>TF-IDF:</span>
                          <span className="text-slate-300">{ind.tfidf_weight.toFixed(3)}</span>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
