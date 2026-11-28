import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  LayoutDashboard, Building2, Binary, HeartPulse, Utensils,
  Syringe, Stethoscope, AlertTriangle, FileSpreadsheet, Users, ShieldAlert, Cpu
} from 'lucide-react';

const Sidebar = () => {
  const { user } = useAuth();
  const role = user?.role || 'FARMER';

  const navItemClass = ({ isActive }) =>
    `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
      isActive
        ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 shadow-sm'
        : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
    }`;

  return (
    <aside className="w-64 bg-slate-900/95 border-r border-slate-800 p-4 shrink-0 flex flex-col justify-between hidden md:flex min-h-[calc(100vh-4rem)]">
      <div className="space-y-6">
        <div>
          <div className="px-3 mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-500 font-mono">
            Navigation
          </div>
          <nav className="space-y-1">
            <NavLink to="/dashboard" className={navItemClass}>
              <LayoutDashboard className="w-4 h-4" />
              <span>Dashboard</span>
            </NavLink>

            {role !== 'VETERINARIAN' && (
              <NavLink to="/farms" className={navItemClass}>
                <Building2 className="w-4 h-4" />
                <span>{role === 'ADMIN' ? 'All Farms' : 'My Farms'}</span>
              </NavLink>
            )}

            <NavLink to="/livestock" className={navItemClass}>
              <Binary className="w-4 h-4" />
              <span>{role === 'VETERINARIAN' ? 'Assigned Livestock' : 'Livestock Registry'}</span>
            </NavLink>
          </nav>
        </div>

        <div>
          <div className="px-3 mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-500 font-mono">
            Health & Clinical
          </div>
          <nav className="space-y-1">
            <NavLink to="/health-records" className={navItemClass}>
              <HeartPulse className="w-4 h-4" />
              <span>Health Records</span>
            </NavLink>

            {role !== 'VETERINARIAN' && (
              <NavLink to="/feeding" className={navItemClass}>
                <Utensils className="w-4 h-4" />
                <span>Feeding Logs</span>
              </NavLink>
            )}

            <NavLink to="/vaccinations" className={navItemClass}>
              <Syringe className="w-4 h-4" />
              <span>Vaccinations</span>
            </NavLink>

            <NavLink to="/disease-history" className={navItemClass}>
              <Stethoscope className="w-4 h-4" />
              <span>Disease History</span>
            </NavLink>

            <NavLink to="/treatments" className={navItemClass}>
              <Stethoscope className="w-4 h-4 text-cyan-400" />
              <span>Treatments</span>
            </NavLink>
          </nav>
        </div>

        <div>
          <div className="px-3 mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-500 font-mono">
            AI Analytics & Risk
          </div>
          <nav className="space-y-1">
            <NavLink to="/ai-predictions" className={navItemClass}>
              <Cpu className="w-4 h-4 text-emerald-400" />
              <span>AI Predictions</span>
            </NavLink>

            <NavLink to="/alerts" className={navItemClass}>
              <AlertTriangle className="w-4 h-4 text-rose-400" />
              <span>Health Alerts</span>
            </NavLink>

            <NavLink to="/reports" className={navItemClass}>
              <FileSpreadsheet className="w-4 h-4" />
              <span>Reports & CSV</span>
            </NavLink>
          </nav>
        </div>

        {role === 'ADMIN' && (
          <div>
            <div className="px-3 mb-2 text-[11px] font-bold uppercase tracking-wider text-slate-500 font-mono">
              Administration
            </div>
            <nav className="space-y-1">
              <NavLink to="/users" className={navItemClass}>
                <Users className="w-4 h-4 text-cyan-400" />
                <span>User Management</span>
              </NavLink>
            </nav>
          </div>
        )}
      </div>

      <div className="pt-4 border-t border-slate-800 text-[11px] text-slate-500 text-center font-mono">
        SmartLivestock Platform v1.0
      </div>
    </aside>
  );
};

export default Sidebar;
