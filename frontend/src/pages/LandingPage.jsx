import React from 'react';
import { Link } from 'react-router-dom';
import { Activity, Shield, Cpu, Database, HeartPulse, CheckCircle2, ArrowRight } from 'lucide-react';

const LandingPage = () => {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Header */}
      <header className="h-20 border-b border-slate-800/80 px-6 max-w-7xl w-full mx-auto flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-400 flex items-center justify-center shadow-glow-emerald">
            <Activity className="w-7 h-7 text-white" />
          </div>
          <div>
            <span className="font-extrabold text-xl text-white tracking-tight">Smart<span className="text-emerald-400">Livestock</span></span>
            <span className="text-xs text-slate-400 block -mt-1 font-mono uppercase tracking-widest">AI & DBMS Architecture</span>
          </div>
        </div>

        <div className="flex items-center gap-4">
          <Link to="/login" className="px-4 py-2 rounded-xl text-sm font-semibold text-slate-300 hover:text-white transition">
            Sign In
          </Link>
          <Link to="/register" className="px-5 py-2.5 rounded-xl text-sm font-bold bg-emerald-500 hover:bg-emerald-400 text-slate-950 transition shadow-glow-emerald">
            Get Started
          </Link>
        </div>
      </header>

      {/* Hero Section */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-16 flex flex-col justify-center">
        <div className="text-center max-w-3xl mx-auto space-y-6">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-semibold uppercase tracking-wider">
            <Cpu className="w-4 h-4" /> AI-Powered DBMS Course Project
          </div>

          <h1 className="text-4xl sm:text-6xl font-black tracking-tight text-white leading-tight">
            Livestock Health Monitoring & <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 via-teal-300 to-cyan-400">Disease Risk Management</span>
          </h1>

          <p className="text-lg text-slate-300 font-normal leading-relaxed">
            A normalized 3NF MySQL database system integrated with FastAPI and Scikit-Learn Random Forest model for early disease risk estimation, automated alerts, and clinical treatment workflows.
          </p>

          <div className="pt-4 flex flex-wrap items-center justify-center gap-4">
            <Link to="/register" className="px-7 py-3.5 rounded-xl text-base font-bold bg-emerald-500 hover:bg-emerald-400 text-slate-950 transition flex items-center gap-2 shadow-glow-emerald">
              Explore Demo System <ArrowRight className="w-5 h-5" />
            </Link>
            <Link to="/login" className="px-7 py-3.5 rounded-xl text-base font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition">
              View Demo Logins
            </Link>
          </div>
        </div>

        {/* Feature Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-20">
          <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 glass-card">
            <div className="w-12 h-12 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 mb-4">
              <Database className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">3NF Normalized Relational Schema</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              15 normalized MySQL tables with foreign key cascades, unique tag constraints, indexed time-series vitals, procedures, triggers, and ACID transactions.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 glass-card">
            <div className="w-12 h-12 rounded-xl bg-cyan-500/10 border border-cyan-500/20 flex items-center justify-center text-cyan-400 mb-4">
              <Cpu className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">AI Disease Risk Estimation</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Scikit-learn Random Forest model trained to evaluate body temperature, heart rate, activity levels, and intake signals into LOW, MEDIUM, or HIGH risk scores.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800 glass-card">
            <div className="w-12 h-12 rounded-xl bg-rose-500/10 border border-rose-500/20 flex items-center justify-center text-rose-400 mb-4">
              <HeartPulse className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Role-Based Workflows</h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              Tailored dashboards and permissions for Farmers (vitals logging, farm overview), Veterinarians (clinical diagnoses & prescriptions), and System Admins.
            </p>
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800 py-6 text-center text-xs text-slate-500 font-mono">
        SmartLivestock DBMS & AI Architecture Project © 2026
      </footer>
    </div>
  );
};

export default LandingPage;
