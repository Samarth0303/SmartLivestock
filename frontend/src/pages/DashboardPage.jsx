import React, { useEffect, useState } from 'react';
import { dashboardAPI } from '../services/api';
import DisclaimerBanner from '../components/DisclaimerBanner';
import Badge from '../components/Badge';
import {
  Activity, HeartPulse, AlertTriangle, Syringe, Stethoscope,
  CheckCircle2, Eye, ShieldAlert, ChevronRight, Binary
} from 'lucide-react';
import {
  PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer
} from 'recharts';

const DashboardPage = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboardStats();
  }, []);

  const fetchDashboardStats = async () => {
    try {
      const res = await dashboardAPI.getStats();
      setStats(res.data);
    } catch (err) {
      console.error('Failed to load dashboard stats:', err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="flex items-center gap-3 text-emerald-400 font-semibold animate-pulse">
          <Activity className="w-6 h-6 animate-spin" />
          <span>Loading Livestock Analytics...</span>
        </div>
      </div>
    );
  }

  const statusColors = ['#10B981', '#F59E0B', '#EF4444', '#3B82F6'];

  return (
    <div className="space-y-6 pb-12">
      <DisclaimerBanner />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">System Dashboard</h1>
          <p className="text-xs text-slate-400 font-medium">Real-Time Livestock Health & AI Disease Risk Analytics</p>
        </div>
      </div>

      {/* Stat Cards Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-2xl glass-card border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold uppercase tracking-wider">Total Livestock</span>
            <Binary className="w-5 h-5 text-emerald-400" />
          </div>
          <div className="text-3xl font-black text-white">{stats?.total_animals || 0}</div>
          <div className="text-[11px] text-emerald-400 flex items-center gap-1 font-medium">
            <span>{stats?.healthy_count || 0} Healthy Vitals</span>
          </div>
        </div>

        <div className="p-4 rounded-2xl glass-card border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold uppercase tracking-wider">High Risk Animals</span>
            <ShieldAlert className="w-5 h-5 text-rose-400" />
          </div>
          <div className="text-3xl font-black text-rose-400">{stats?.high_risk_count || 0}</div>
          <div className="text-[11px] text-rose-400 flex items-center gap-1 font-medium">
            <span>Flagged by AI Model</span>
          </div>
        </div>

        <div className="p-4 rounded-2xl glass-card border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold uppercase tracking-wider">Open Health Alerts</span>
            <AlertTriangle className="w-5 h-5 text-amber-400" />
          </div>
          <div className="text-3xl font-black text-amber-400">{stats?.open_alerts_count || 0}</div>
          <div className="text-[11px] text-amber-400 flex items-center gap-1 font-medium">
            <span>Require Action</span>
          </div>
        </div>

        <div className="p-4 rounded-2xl glass-card border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400">
            <span className="text-xs font-semibold uppercase tracking-wider">Vaccinations Due</span>
            <Syringe className="w-5 h-5 text-cyan-400" />
          </div>
          <div className="text-3xl font-black text-cyan-400">{stats?.vaccinations_due_count || 0}</div>
          <div className="text-[11px] text-cyan-400 flex items-center gap-1 font-medium">
            <span>Next 7 Days</span>
          </div>
        </div>
      </div>

      {/* Analytics Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Chart 1: Species Breakdown */}
        <div className="p-6 rounded-2xl glass-card border border-slate-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-white">Livestock Species Distribution</h3>
            <span className="text-xs font-mono text-slate-400">Registry Count</span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={stats?.species_distribution || []}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={90}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {(stats?.species_distribution || []).map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={statusColors[index % statusColors.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px' }}
                  itemStyle={{ color: '#10b981' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="flex flex-wrap justify-center gap-4 text-xs font-medium">
            {(stats?.species_distribution || []).map((item, idx) => (
              <div key={item.name} className="flex items-center gap-2">
                <span className="w-3 h-3 rounded-full" style={{ backgroundColor: statusColors[idx % statusColors.length] }}></span>
                <span className="text-slate-300">{item.name}: <strong className="text-white">{item.value}</strong></span>
              </div>
            ))}
          </div>
        </div>

        {/* Chart 2: AI Risk Level Distribution */}
        <div className="p-6 rounded-2xl glass-card border border-slate-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-white">AI Disease Risk Distribution</h3>
            <span className="text-xs font-mono text-slate-400">ML Predictions</span>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats?.risk_distribution || []}>
                <XAxis dataKey="name" stroke="#64748b" fontSize={12} />
                <YAxis stroke="#64748b" fontSize={12} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px' }}
                  itemStyle={{ color: '#38bdf8' }}
                />
                <Bar dataKey="value" radius={[8, 8, 0, 0]}>
                  {(stats?.risk_distribution || []).map((entry, index) => (
                    <Cell key={`bar-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Alerts Feed */}
      <div className="p-6 rounded-2xl glass-card border border-slate-800 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-rose-400" />
            Recent System Health Alerts
          </h3>
          <span className="text-xs text-slate-400">Automated AI & Vitals Triggers</span>
        </div>

        <div className="space-y-3">
          {(stats?.recent_alerts || []).length === 0 ? (
            <div className="p-6 text-center text-slate-500 text-sm">No active alerts recorded.</div>
          ) : (
            (stats?.recent_alerts || []).map((alert) => (
              <div key={alert.alert_id} className="p-4 rounded-xl bg-slate-900/80 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Badge text={alert.severity} />
                    <span className="font-bold text-white text-sm">{alert.tag_number}</span>
                    <span className="text-xs text-slate-400 font-mono">
                      {new Date(alert.created_at).toLocaleString()}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">{alert.message}</p>
                </div>
                <Badge text={alert.status} />
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;
