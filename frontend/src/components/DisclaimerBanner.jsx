import React from 'react';
import { AlertTriangle } from 'lucide-react';

const DisclaimerBanner = () => {
  return (
    <div className="bg-amber-950/60 border border-amber-500/30 rounded-xl p-3.5 flex items-center gap-3 text-amber-200 text-xs sm:text-sm font-medium glass-panel mb-6">
      <div className="p-2 bg-amber-500/20 rounded-lg shrink-0">
        <AlertTriangle className="w-5 h-5 text-amber-400" />
      </div>
      <div>
        <span className="font-bold uppercase tracking-wider text-amber-400 mr-2">System Notice:</span>
        AI output is a risk estimate for monitoring purposes and is NOT a veterinary diagnosis. Always consult a licensed veterinarian for medical decisions.
      </div>
    </div>
  );
};

export default DisclaimerBanner;
