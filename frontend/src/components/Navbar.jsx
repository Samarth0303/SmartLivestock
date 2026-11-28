import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { Activity, LogOut, User as UserIcon, Shield, Stethoscope, Tractor, AlertTriangle } from 'lucide-react';
import SyncStatusBadge from './SyncStatusBadge';

const Navbar = () => {
  const { user, logout, getPendingMutationCount } = useAuth();
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);
  const [pendingCount, setPendingCount] = useState(0);

  const getRoleIcon = (role) => {
    switch (role) {
      case 'ADMIN': return <Shield className="w-4 h-4 text-emerald-400" />;
      case 'VETERINARIAN': return <Stethoscope className="w-4 h-4 text-cyan-400" />;
      case 'FARMER': return <Tractor className="w-4 h-4 text-amber-400" />;
      default: return <UserIcon className="w-4 h-4" />;
    }
  };

  const handleLogoutClick = async () => {
    const count = await getPendingMutationCount();
    if (count > 0) {
      setPendingCount(count);
      setShowLogoutConfirm(true);
    } else {
      await logout({ discardPending: false });
    }
  };

  const handleConfirmKeep = async () => {
    setShowLogoutConfirm(false);
    await logout({ discardPending: false });
  };

  const handleConfirmDiscard = async () => {
    setShowLogoutConfirm(false);
    await logout({ discardPending: true });
  };

  return (
    <>
      <header className="h-16 border-b border-slate-800 bg-slate-900/90 backdrop-blur-md sticky top-0 z-40 px-4 sm:px-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-500 flex items-center justify-center shadow-glow-emerald">
            <Activity className="w-6 h-6 text-white" />
          </div>
          <div>
            <span className="font-bold text-lg text-white tracking-tight">Smart<span className="text-emerald-400">Livestock</span></span>
            <span className="text-[10px] text-slate-400 block -mt-1 font-mono uppercase tracking-widest">AI Health Platform</span>
          </div>
        </div>

        <div className="flex items-center gap-3 sm:gap-4">
          <SyncStatusBadge />
          {user && (
            <div className="flex items-center gap-3">
              <div className="hidden sm:flex flex-col items-end">
                <span className="text-sm font-semibold text-slate-200">{user.full_name}</span>
                <span className="text-xs text-slate-400 flex items-center gap-1">
                  {getRoleIcon(user.role)}
                  <span className="font-medium">{user.role}</span>
                </span>
              </div>

              <button
                onClick={handleLogoutClick}
                className="p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 hover:text-rose-400 transition-colors flex items-center gap-2 text-xs font-semibold"
                title="Sign Out"
              >
                <LogOut className="w-4 h-4" />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </div>
          )}
        </div>
      </header>

      {/* Logout Confirmation Modal for Pending Offline Data Protection */}
      {showLogoutConfirm && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 max-w-md w-full space-y-4 shadow-2xl">
            <div className="flex items-center gap-3 text-amber-400">
              <div className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/20">
                <AlertTriangle className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-white">Unsynchronized Changes Warning</h3>
                <p className="text-xs text-slate-400">You have offline changes pending sync</p>
              </div>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed">
              You have <strong className="text-amber-400">{pendingCount} offline change(s)</strong> that have not been uploaded to the central database server yet.
            </p>

            <div className="bg-slate-950/60 border border-slate-800 rounded-xl p-3 text-[11px] text-slate-400 space-y-1.5">
              <p><strong className="text-slate-200">Keep Offline Changes:</strong> Signs out safely. Your changes remain saved on this device and will sync when you sign back into this account.</p>
              <p><strong className="text-rose-400">Discard & Sign Out:</strong> Permanently deletes all your un-synced offline records.</p>
            </div>

            <div className="flex flex-col sm:flex-row gap-2 pt-2">
              <button
                onClick={() => setShowLogoutConfirm(false)}
                className="flex-1 py-2 px-3 rounded-xl bg-slate-800 text-slate-200 font-semibold text-xs hover:bg-slate-700 transition"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmKeep}
                className="flex-1 py-2 px-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs transition"
              >
                Keep Changes & Logout
              </button>
              <button
                onClick={handleConfirmDiscard}
                className="py-2 px-3 rounded-xl bg-rose-600/20 border border-rose-500/30 text-rose-300 font-bold text-xs hover:bg-rose-600/40 transition"
              >
                Discard
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};

export default Navbar;
