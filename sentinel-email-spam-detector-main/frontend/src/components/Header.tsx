import React from 'react';
import { ShieldCheck, Cpu } from 'lucide-react';

interface HeaderProps {
  title: string;
  subtitle: string;
  modelFitted: boolean;
}

export const Header: React.FC<HeaderProps> = ({
  title,
  subtitle,
  modelFitted,
}) => {
  return (
    <header className="border-b border-white/10 bg-[#0d1322]/80 backdrop-blur-md px-8 py-5 flex items-center justify-between sticky top-0 z-10">
      <div>
        <h1 className="text-xl font-bold tracking-tight text-white flex items-center gap-2">
          {title}
        </h1>
        <p className="text-xs text-slate-400 mt-0.5">{subtitle}</p>
      </div>

      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white/[0.03] border border-white/10 text-xs text-slate-300 font-mono">
          <Cpu className="w-3.5 h-3.5 text-indigo-400" />
          <span>Multinomial Naive Bayes</span>
        </div>

        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-xs text-emerald-400 font-mono">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
          <span>{modelFitted ? 'MODEL FITTED' : 'INITIALIZING'}</span>
        </div>
      </div>
    </header>
  );
};
