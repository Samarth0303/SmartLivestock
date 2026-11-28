import React from 'react';

const Badge = ({ type, text }) => {
  const normalized = (text || '').toUpperCase();

  let colorClasses = 'bg-slate-800 text-slate-300 border-slate-700';

  if (normalized === 'HIGH' || normalized === 'CRITICAL' || normalized === 'SICK' || normalized === 'OPEN') {
    colorClasses = 'bg-rose-500/10 text-rose-400 border-rose-500/30';
  } else if (normalized === 'MEDIUM' || normalized === 'UNDER OBSERVATION' || normalized === 'ACKNOWLEDGED') {
    colorClasses = 'bg-amber-500/10 text-amber-400 border-amber-500/30';
  } else if (normalized === 'LOW' || normalized === 'HEALTHY' || normalized === 'RECOVERED' || normalized === 'RESOLVED' || normalized === 'COMPLETED') {
    colorClasses = 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
  } else if (normalized === 'ONGOING' || normalized === 'UPCOMING') {
    colorClasses = 'bg-cyan-500/10 text-cyan-400 border-cyan-500/30';
  }

  return (
    <span className={`px-2.5 py-1 text-xs font-semibold rounded-full border ${colorClasses} inline-flex items-center gap-1.5`}>
      <span className="w-1.5 h-1.5 rounded-full bg-current"></span>
      {text}
    </span>
  );
};

export default Badge;
