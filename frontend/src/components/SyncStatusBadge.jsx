import React, { useState, useEffect } from 'react';
import { syncManager } from '../services/offlineSync';
import {
  Wifi, WifiOff, RefreshCw, AlertCircle, CloudUpload,
  CheckCircle2, ChevronDown, X
} from 'lucide-react';

const SyncStatusBadge = () => {
  const [status, setStatus] = useState({
    isOnline: navigator.onLine,
    isSyncing: false,
    pendingCount: 0,
    failedCount: 0,
    lastSyncTime: null,
    failedItems: []
  });

  const [isOpen, setIsOpen] = useState(false);

  useEffect(() => {
    const unsubscribe = syncManager.subscribe((newStatus) => {
      setStatus(newStatus);
    });
    return () => unsubscribe();
  }, []);

  const handleManualSync = async () => {
    await syncManager.syncNow();
  };

  const handleRetryFailed = async () => {
    await syncManager.retryFailed();
  };

  const handleDismiss = async (id) => {
    await syncManager.dismissFailed(id);
  };

  const formatTime = (isoString) => {
    if (!isoString) return 'Never';
    const date = new Date(isoString);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };

  return (
    <div className="relative">
      {/* Indicator Pill */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={`flex items-center gap-2 px-3 py-1.5 rounded-xl border text-xs font-semibold transition-all shadow-sm ${
          !status.isOnline
            ? 'bg-amber-500/10 border-amber-500/30 text-amber-300 hover:bg-amber-500/20'
            : status.failedCount > 0
            ? 'bg-rose-500/10 border-rose-500/30 text-rose-300 hover:bg-rose-500/20'
            : status.isSyncing
            ? 'bg-cyan-500/10 border-cyan-500/30 text-cyan-300 hover:bg-cyan-500/20'
            : status.pendingCount > 0
            ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300 hover:bg-emerald-500/20'
            : 'bg-slate-800/80 border-slate-700 text-slate-300 hover:bg-slate-800 hover:text-white'
        }`}
        title="Offline & Sync Status"
      >
        {!status.isOnline ? (
          <>
            <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
            <WifiOff className="w-3.5 h-3.5" />
            <span className="hidden md:inline">Offline</span>
            {status.pendingCount > 0 && (
              <span className="bg-amber-500/20 text-amber-300 px-1.5 py-0.5 rounded-md text-[10px] font-mono">
                {status.pendingCount}
              </span>
            )}
          </>
        ) : status.failedCount > 0 ? (
          <>
            <span className="w-2 h-2 rounded-full bg-rose-400" />
            <AlertCircle className="w-3.5 h-3.5 text-rose-400" />
            <span>{status.failedCount} Failed</span>
          </>
        ) : status.isSyncing ? (
          <>
            <RefreshCw className="w-3.5 h-3.5 animate-spin text-cyan-400" />
            <span className="hidden md:inline">Syncing...</span>
          </>
        ) : status.pendingCount > 0 ? (
          <>
            <CloudUpload className="w-3.5 h-3.5 text-emerald-400" />
            <span>{status.pendingCount} Queued</span>
          </>
        ) : (
          <>
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            <Wifi className="w-3.5 h-3.5 text-emerald-400" />
            <span className="hidden md:inline">Online</span>
          </>
        )}
        <ChevronDown className="w-3 h-3 text-slate-400" />
      </button>

      {/* Sync Status Dropdown Drawer */}
      {isOpen && (
        <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-slate-900 border border-slate-800 rounded-2xl shadow-2xl p-4 z-50 text-xs text-slate-300 space-y-3 backdrop-blur-xl">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
            <div className="flex items-center gap-2">
              <div className={`p-1.5 rounded-lg ${status.isOnline ? 'bg-emerald-500/10 text-emerald-400' : 'bg-amber-500/10 text-amber-400'}`}>
                {status.isOnline ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
              </div>
              <div>
                <h4 className="font-bold text-white">
                  {status.isOnline ? 'System Connected' : 'Offline Mode (Local Storage)'}
                </h4>
                <p className="text-[10px] text-slate-400 font-mono">
                  Last Synced: {formatTime(status.lastSyncTime)}
                </p>
              </div>
            </div>
            <button
              onClick={() => setIsOpen(false)}
              className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {/* Status Counts */}
          <div className="grid grid-cols-2 gap-2 text-center font-mono">
            <div className="bg-slate-950/60 p-2.5 rounded-xl border border-slate-800/80">
              <span className="text-[10px] text-slate-400 block uppercase">Pending Sync</span>
              <span className={`text-base font-bold ${status.pendingCount > 0 ? 'text-amber-400' : 'text-slate-300'}`}>
                {status.pendingCount}
              </span>
            </div>
            <div className="bg-slate-950/60 p-2.5 rounded-xl border border-slate-800/80">
              <span className="text-[10px] text-slate-400 block uppercase">Failed</span>
              <span className={`text-base font-bold ${status.failedCount > 0 ? 'text-rose-400' : 'text-slate-300'}`}>
                {status.failedCount}
              </span>
            </div>
          </div>

          {/* Information Notice */}
          <div className="bg-slate-950/40 border border-slate-800 rounded-xl p-2.5 text-[11px] text-slate-400 leading-relaxed">
            {status.isOnline ? (
              <p className="flex items-center gap-1.5 text-emerald-400/90 font-medium">
                <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                All local records are synchronized with the central database.
              </p>
            ) : (
              <p className="text-amber-300/90">
                You can view and create livestock, health records, and feedings offline. They are saved in browser IndexedDB and will sync automatically upon reconnection.
              </p>
            )}
          </div>

          {/* Failed Items List */}
          {status.failedItems && status.failedItems.length > 0 && (
            <div className="space-y-2 border-t border-slate-800 pt-2.5">
              <span className="text-[10px] font-bold text-rose-400 uppercase tracking-wider block">
                Failed Mutations ({status.failedItems.length})
              </span>
              <div className="max-h-40 overflow-y-auto space-y-1.5 pr-1">
                {status.failedItems.map((item) => (
                  <div key={item.id} className="p-2 rounded-lg bg-rose-500/10 border border-rose-500/20 text-[11px] flex items-start justify-between gap-2">
                    <div>
                      <span className="font-semibold text-rose-300 capitalize">{item.entity_type}</span>
                      <p className="text-slate-300 text-[10px] mt-0.5">{item.error_message || 'Validation error'}</p>
                    </div>
                    <button
                      onClick={() => handleDismiss(item.id)}
                      className="text-slate-400 hover:text-rose-400 text-[10px] underline shrink-0"
                    >
                      Dismiss
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-2 pt-1 border-t border-slate-800">
            {status.failedCount > 0 && (
              <button
                onClick={handleRetryFailed}
                disabled={!status.isOnline || status.isSyncing}
                className="flex-1 py-2 px-3 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-bold text-xs disabled:opacity-50 transition"
              >
                Retry Failed
              </button>
            )}
            <button
              onClick={handleManualSync}
              disabled={!status.isOnline || status.isSyncing}
              className="flex-1 py-2 px-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs disabled:opacity-50 transition flex items-center justify-center gap-1.5"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${status.isSyncing ? 'animate-spin' : ''}`} />
              <span>{status.isSyncing ? 'Syncing...' : 'Sync Now'}</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
};

export default SyncStatusBadge;
