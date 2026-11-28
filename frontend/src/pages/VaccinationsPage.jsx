import React, { useEffect, useState } from 'react';
import { vaccinesAPI, livestockAPI } from '../services/api';
import { Syringe, Plus, Clock, Filter } from 'lucide-react';

const VaccinationsPage = () => {
  const [vaccinations, setVaccinations] = useState([]);
  const [vaccines, setVaccines] = useState([]);
  const [animals, setAnimals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [dueOnly, setDueOnly] = useState(false);
  const [showModal, setShowModal] = useState(false);

  const [formData, setFormData] = useState({
    animal_id: '',
    vaccine_id: '',
    vaccination_date: new Date().toISOString().split('T')[0],
    next_due_date: new Date(Date.now() + 180 * 86400000).toISOString().split('T')[0],
    notes: ''
  });

  useEffect(() => {
    fetchData();
  }, [dueOnly]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const params = dueOnly ? { due_within_days: 7 } : {};
      const [vxRes, catRes, aRes] = await Promise.all([
        vaccinesAPI.getVaccinations(params),
        vaccinesAPI.getVaccines(),
        livestockAPI.getLivestock()
      ]);
      setVaccinations(vxRes.data);
      setVaccines(catRes.data);
      setAnimals(aRes.data);

      if (aRes.data.length > 0 && !formData.animal_id) {
        setFormData((prev) => ({ ...prev, animal_id: aRes.data[0].animal_id }));
      }
      if (catRes.data.length > 0 && !formData.vaccine_id) {
        setFormData((prev) => ({ ...prev, vaccine_id: catRes.data[0].vaccine_id }));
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
      await vaccinesAPI.createVaccination(formData);
      setShowModal(false);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to record vaccination');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Immunization & Vaccination Records</h1>
          <p className="text-xs text-slate-400 font-medium">Preventive Healthcare & Upcoming Booster Schedule</p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => setDueOnly(!dueOnly)}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition ${
              dueOnly
                ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                : 'bg-slate-800 text-slate-300 border border-slate-700'
            }`}
          >
            <Clock className="w-4 h-4 text-amber-400" />
            <span>Due in 7 Days Only</span>
          </button>
          <button
            onClick={() => setShowModal(true)}
            className="px-4 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center gap-2 text-sm transition"
          >
            <Plus className="w-4 h-4" />
            <span>Administer Vaccine</span>
          </button>
        </div>
      </div>

      <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
        {loading ? (
          <div className="text-center py-12 text-slate-400 text-sm">Loading vaccinations...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px] border-b border-slate-800">
                <tr>
                  <th className="py-3.5 px-4">Animal Tag</th>
                  <th className="py-3.5 px-4">Vaccine Name</th>
                  <th className="py-3.5 px-4">Administered Date</th>
                  <th className="py-3.5 px-4">Next Due Date</th>
                  <th className="py-3.5 px-4">Booster Window</th>
                  <th className="py-3.5 px-4">Administered By</th>
                  <th className="py-3.5 px-4">Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {vaccinations.map((v) => (
                  <tr key={v.vaccination_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3.5 px-4 font-bold text-white font-mono">{v.tag_number}</td>
                    <td className="py-3.5 px-4 font-bold text-emerald-400">{v.vaccine_name}</td>
                    <td className="py-3.5 px-4 font-mono">{v.vaccination_date}</td>
                    <td className="py-3.5 px-4 font-mono font-bold text-cyan-400">{v.next_due_date}</td>
                    <td className="py-3.5 px-4">
                      <span className={`px-2.5 py-1 rounded-full font-bold text-[11px] ${
                        v.days_until_due <= 7
                          ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                          : 'bg-emerald-500/10 text-emerald-400'
                      }`}>
                        In {v.days_until_due} Days
                      </span>
                    </td>
                    <td className="py-3.5 px-4">{v.administered_by_name}</td>
                    <td className="py-3.5 px-4 text-slate-400">{v.notes || 'Booster intact'}</td>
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
              <Syringe className="w-5 h-5 text-emerald-400" /> Record Vaccine Administration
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
                <label className="block text-slate-300 font-semibold mb-1">Select Vaccine</label>
                <select
                  value={formData.vaccine_id}
                  onChange={(e) => setFormData({...formData, vaccine_id: parseInt(e.target.value)})}
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                >
                  {vaccines.map((v) => (
                    <option key={v.vaccine_id} value={v.vaccine_id}>{v.vaccine_name}</option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Vaccination Date</label>
                  <input
                    type="date" required value={formData.vaccination_date}
                    onChange={(e) => setFormData({...formData, vaccination_date: e.target.value})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Next Due Date</label>
                  <input
                    type="date" required value={formData.next_due_date}
                    onChange={(e) => setFormData({...formData, next_due_date: e.target.value})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Clinical Notes</label>
                <input
                  type="text" value={formData.notes}
                  onChange={(e) => setFormData({...formData, notes: e.target.value})}
                  placeholder="Routine annual booster"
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
                  Record Vaccination
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default VaccinationsPage;
