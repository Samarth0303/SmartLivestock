import React, { useEffect, useState } from 'react';
import { feedingAPI, livestockAPI } from '../services/api';
import { Utensils, Plus } from 'lucide-react';

const FeedingPage = () => {
  const [records, setRecords] = useState([]);
  const [animals, setAnimals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [formData, setFormData] = useState({
    animal_id: '',
    feed_type: 'Green Fodder & Silage',
    quantity: 15.0,
    water_quantity: 40.0,
    notes: ''
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [fRes, aRes] = await Promise.all([
        feedingAPI.getFeedingRecords(),
        livestockAPI.getLivestock()
      ]);
      setRecords(fRes.data);
      setAnimals(aRes.data);
      if (aRes.data.length > 0 && !formData.animal_id) {
        setFormData((prev) => ({ ...prev, animal_id: aRes.data[0].animal_id }));
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await feedingAPI.createFeedingRecord(formData);
      setShowModal(false);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to submit feeding log');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Feeding & Nutrition Logs</h1>
          <p className="text-xs text-slate-400 font-medium">Diet, Fodder Intake, and Hydration Tracking</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center gap-2 text-sm transition"
        >
          <Plus className="w-4 h-4" />
          <span>Log Feeding Session</span>
        </button>
      </div>

      <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
        {loading ? (
          <div className="text-center py-12 text-slate-400 text-sm">Loading feeding logs...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px] border-b border-slate-800">
                <tr>
                  <th className="py-3.5 px-4">Feeding Time</th>
                  <th className="py-3.5 px-4">Animal Tag</th>
                  <th className="py-3.5 px-4">Feed Type</th>
                  <th className="py-3.5 px-4">Quantity (kg)</th>
                  <th className="py-3.5 px-4">Water Quantity (L)</th>
                  <th className="py-3.5 px-4">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {records.map((r) => (
                  <tr key={r.feeding_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3.5 px-4 font-mono text-slate-400">{new Date(r.feeding_time).toLocaleString()}</td>
                    <td className="py-3.5 px-4 font-bold text-white font-mono">{r.tag_number}</td>
                    <td className="py-3.5 px-4 font-semibold text-slate-200">{r.feed_type}</td>
                    <td className="py-3.5 px-4 font-bold text-emerald-400">{r.quantity} kg</td>
                    <td className="py-3.5 px-4 font-bold text-cyan-400">{r.water_quantity} L</td>
                    <td className="py-3.5 px-4 text-slate-400">{r.notes || 'Routine feed'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 max-w-md w-full space-y-4">
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <Utensils className="w-5 h-5 text-emerald-400" /> Log Animal Feed Session
            </h3>
            <form onSubmit={handleSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Select Animal Tag</label>
                <select
                  value={formData.animal_id}
                  onChange={(e) => setFormData({...formData, animal_id: e.target.value})}
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                >
                  {animals.map((a) => (
                    <option key={a.animal_id} value={a.animal_id}>{a.tag_number} ({a.species})</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Feed Type</label>
                <input
                  type="text" required value={formData.feed_type}
                  onChange={(e) => setFormData({...formData, feed_type: e.target.value})}
                  placeholder="Green Fodder & Concentrate"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Quantity (kg)</label>
                  <input
                    type="number" step="0.5" required value={formData.quantity}
                    onChange={(e) => setFormData({...formData, quantity: parseFloat(e.target.value)})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Water Quantity (L)</label>
                  <input
                    type="number" step="0.5" required value={formData.water_quantity}
                    onChange={(e) => setFormData({...formData, water_quantity: parseFloat(e.target.value)})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Notes</label>
                <input
                  type="text" value={formData.notes}
                  onChange={(e) => setFormData({...formData, notes: e.target.value})}
                  placeholder="Morning feed session"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                />
              </div>

              <div className="flex justify-end gap-3 pt-3">
                <button
                  type="button" onClick={() => setShowModal(false)}
                  className="px-4 py-2 bg-slate-800 text-slate-300 rounded-xl font-semibold hover:bg-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-emerald-500 text-slate-950 rounded-xl font-bold hover:bg-emerald-400"
                >
                  Save Log
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default FeedingPage;
