import React, { useEffect, useState } from 'react';
import { alertsAPI } from '../services/api';
import Badge from '../components/Badge';
import { AlertTriangle, CheckCircle2, Eye, ShieldAlert } from 'lucide-react';

const AlertsPage = () => {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('');

  useEffect(() => {
    fetchAlerts();
  }, [statusFilter]);

  const fetchAlerts = async () => {
    setLoading(true);
    try {
      const params = statusFilter ? { status: statusFilter } : {};
      const res = await alertsAPI.getAlerts(params);
      setAlerts(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateStatus = async (alertId, newStatus) => {
    try {
      await alertsAPI.updateAlertStatus(alertId, newStatus);
      fetchAlerts();
    } catch (err) {
      alert('Failed to update alert status');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Health Alerts & Interventions</h1>
          <p className="text-xs text-slate-400 font-medium">Automated Trigger Center for High-Risk Livestock Vitals</p>
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-xs text-slate-300 outline-none"
        >
          <option value="">All Alert Statuses</option>
          <option value="OPEN">OPEN Alerts</option>
          <option value="ACKNOWLEDGED">ACKNOWLEDGED Alerts</option>
          <option value="RESOLVED">RESOLVED Alerts</option>
        </select>
      </div>

      <div className="space-y-4">
        {loading ? (
          <div className="text-center py-12 text-slate-400 text-sm">Loading health alerts...</div>
        ) : alerts.length === 0 ? (
          <div className="text-center py-12 text-slate-500 text-sm">No health alerts recorded.</div>
        ) : (
          alerts.map((alert) => (
            <div
              key={alert.alert_id}
              className={`p-5 rounded-2xl glass-card border flex flex-col md:flex-row md:items-center justify-between gap-4 transition ${
                alert.severity === 'CRITICAL' || alert.severity === 'HIGH'
                  ? 'border-rose-500/40 bg-rose-500/5'
                  : 'border-slate-800'
              }`}
            >
              <div className="space-y-2">
                <div className="flex items-center gap-3">
                  <Badge text={alert.severity} />
                  <span className="font-bold text-white text-base font-mono">{alert.tag_number}</span>
                  <span className="text-xs text-slate-400 font-mono">
                    {new Date(alert.created_at).toLocaleString()}
                  </span>
                </div>
                <p className="text-sm text-slate-200">{alert.message}</p>
                {alert.resolved_at && (
                  <p className="text-[11px] text-emerald-400 font-mono">
                    Resolved at: {new Date(alert.resolved_at).toLocaleString()}
                  </p>
                )}
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {alert.status === 'OPEN' && (
                  <button
                    onClick={() => handleUpdateStatus(alert.alert_id, 'ACKNOWLEDGED')}
                    className="px-3.5 py-2 bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 font-semibold rounded-xl text-xs border border-amber-500/40 transition"
                  >
                    Acknowledge
                  </button>
                )}
                {alert.status !== 'RESOLVED' && (
                  <button
                    onClick={() => handleUpdateStatus(alert.alert_id, 'RESOLVED')}
                    className="px-3.5 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl text-xs transition"
                  >
                    Mark Resolved
                  </button>
                )}
                <Badge text={alert.status} />
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default AlertsPage;
