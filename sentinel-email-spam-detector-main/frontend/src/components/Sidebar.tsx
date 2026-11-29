import React from 'react';
import {
  Shield,
  Activity,
  ShieldAlert,
  BarChart3,
  Database,
  Sliders,
  Terminal,
} from 'lucide-react';

export type NavTab = 'overview' | 'analyzer' | 'analytics' | 'explorer' | 'settings';

interface SidebarProps {
  activeTab: NavTab;
  onTabChange: (tab: NavTab) => void;
  corpusSource?: string;
  isBackendHealthy: boolean;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  onTabChange,
  corpusSource,
  isBackendHealthy,
}) => {
  const navItems: { id: NavTab; label: string; icon: React.FC<{ className?: string }>; description: string }[] = [
    {
      id: 'overview',
      label: 'System Overview',
      icon: Activity,
      description: 'Corpus stats & quick metrics',
    },
    {
      id: 'analyzer',
      label: 'Email Analyzer',
      icon: ShieldAlert,
      description: 'Threat triage & XAI tokens',
    },
    {
      id: 'analytics',
      label: 'Model Analytics',
      icon: BarChart3,
      description: 'Confusion matrix & reports',
    },
    {
      id: 'explorer',
      label: 'Dataset Explorer',
      icon: Database,
      description: 'Corpus search & CSV upload',
    },
    {
      id: 'settings',
      label: 'Model Settings',
      icon: Sliders,
      description: 'Hyperparameters & retrain',
    },
  ];

  return (
    <aside className="w-72 bg-[#0d1322] border-r border-white/10 flex flex-col justify-between shrink-0 h-screen sticky top-0 select-none">
      <div>
        {/* Brand Header */}
        <div className="p-5 border-b border-white/10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-indigo-600/20 border border-indigo-500/40 flex items-center justify-center text-indigo-400">
              <Shield className="w-5 h-5 text-indigo-400" />
            </div>
            <div>
              <div className="font-bold tracking-tight text-white flex items-center gap-1.5 text-base">
                SENTINEL
                <span className="text-[10px] px-1.5 py-0.5 rounded bg-indigo-500/20 text-indigo-300 font-mono border border-indigo-500/30">
                  ML
                </span>
              </div>
              <p className="text-xs text-slate-400">Mail Threat Intelligence</p>
            </div>
          </div>
        </div>

        {/* Navigation Items */}
        <nav className="p-3 space-y-1">
          <div className="px-3 py-2 text-[11px] font-bold uppercase tracking-wider text-slate-500 font-mono">
            Platform Modules
          </div>
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onTabChange(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-left transition-all duration-150 group ${
                  isActive
                    ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-600/25 font-semibold'
                    : 'text-slate-400 hover:text-white hover:bg-white/[0.04]'
                }`}
              >
                <Icon
                  className={`w-5 h-5 shrink-0 transition-colors ${
                    isActive ? 'text-white' : 'text-slate-400 group-hover:text-indigo-400'
                  }`}
                />
                <div className="min-w-0">
                  <div className="text-sm font-medium leading-none">{item.label}</div>
                  <div className={`text-[11px] mt-1 truncate ${isActive ? 'text-indigo-100' : 'text-slate-500'}`}>
                    {item.description}
                  </div>
                </div>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Footer System Telemetry */}
      <div className="p-4 border-t border-white/10 bg-[#0b0f19]/80 space-y-3">
        <div className="flex items-center justify-between text-xs">
          <span className="text-slate-400 font-mono flex items-center gap-1.5">
            <Terminal className="w-3.5 h-3.5 text-slate-500" />
            ENGINE
          </span>
          <span className="text-slate-300 font-mono text-[11px]">TF-IDF + M-NB</span>
        </div>

        <div className="flex items-center justify-between text-xs">
          <span className="text-slate-400 font-mono">API STATUS</span>
          <span
            className={`inline-flex items-center gap-1.5 text-[11px] font-mono px-2 py-0.5 rounded-full border ${
              isBackendHealthy
                ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
                : 'bg-rose-500/10 text-rose-400 border-rose-500/20'
            }`}
          >
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                isBackendHealthy ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'
              }`}
            />
            {isBackendHealthy ? 'ONLINE' : 'CONNECTING...'}
          </span>
        </div>

        {corpusSource && (
          <div className="pt-1 text-[11px] text-slate-500 truncate font-mono border-t border-white/5" title={corpusSource}>
            Corpus: <span className="text-slate-400">{corpusSource}</span>
          </div>
        )}
      </div>
    </aside>
  );
};
