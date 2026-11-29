import React from 'react';

interface MetricCardProps {
  label: string;
  value: string | number;
  badge?: string;
  caption: string;
  icon?: React.FC<{ className?: string }>;
  accentColor?: 'indigo' | 'emerald' | 'rose' | 'amber' | 'cyan';
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  badge,
  caption,
  icon: Icon,
  accentColor = 'indigo',
}) => {
  const badgeColors = {
    indigo: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30',
    emerald: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    rose: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
    amber: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    cyan: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30',
  };

  return (
    <div className="bg-[#111827] border border-white/10 rounded-xl p-5 hover:border-indigo-500/40 transition-all duration-200 flex flex-col justify-between group">
      <div>
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400 font-mono">
            {label}
          </span>
          {badge && (
            <span className={`text-[10px] font-mono px-2 py-0.5 rounded border ${badgeColors[accentColor]}`}>
              {badge}
            </span>
          )}
        </div>
        <div className="mt-3 flex items-baseline justify-between">
          <span className="text-3xl font-extrabold tracking-tight text-white font-mono">
            {value}
          </span>
          {Icon && <Icon className="w-6 h-6 text-slate-600 group-hover:text-slate-400 transition-colors" />}
        </div>
      </div>
      <p className="mt-3 text-xs text-slate-500 leading-relaxed border-t border-white/5 pt-2.5">
        {caption}
      </p>
    </div>
  );
};
