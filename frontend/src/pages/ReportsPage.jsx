import React from 'react';
import { reportsAPI } from '../services/api';
import { FileSpreadsheet, Download, Database, ShieldAlert, HeartPulse } from 'lucide-react';

const ReportsPage = () => {
  const handleExportCSV = () => {
    window.location.href = reportsAPI.exportCSV();
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Reports & Dataset Export</h1>
          <p className="text-xs text-slate-400 font-medium">Export Complete System Observations & DBMS Data Dump</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="p-6 rounded-2xl glass-card border border-slate-800 space-y-4">
          <div className="w-12 h-12 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
            <FileSpreadsheet className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white">Full Health Vitals CSV Export</h3>
            <p className="text-xs text-slate-400 mt-1 leading-relaxed">
              Export all recorded animal health observations, temperatures, heart rates, activity levels, feeding metrics, and clinical notes directly to CSV format.
            </p>
          </div>
          <button
            onClick={handleExportCSV}
            disabled={!navigator.onLine}
            className="w-full py-3 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center justify-center gap-2 text-xs transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Download className="w-4 h-4" /> Download Health Report CSV
          </button>
          {!navigator.onLine && (
            <p className="text-[11px] text-amber-400 font-medium text-center">
              * Direct CSV dataset export requires an active connection to the database server.
            </p>
          )}
        </div>


        <div className="p-6 rounded-2xl glass-card border border-slate-800 space-y-4">
          <div className="w-12 h-12 rounded-xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400">
            <Database className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white">DBMS Schema Proofs & Views</h3>
            <p className="text-xs text-slate-400 mt-1 leading-relaxed">
              All 15 database tables are maintained in 3NF normalization. Query views include High Risk Animals, Vaccination Schedules, and Treatment Logs.
            </p>
          </div>
          <div className="p-3 bg-slate-950 border border-slate-800 rounded-xl text-[11px] font-mono text-emerald-400">
            MySQL 8.0 / SQLite Hybrid Engine ACTIVE
          </div>
        </div>
      </div>
    </div>
  );
};

export default ReportsPage;
