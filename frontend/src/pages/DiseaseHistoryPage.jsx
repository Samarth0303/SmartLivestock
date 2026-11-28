import React, { useEffect, useState } from 'react';
import { diseasesAPI, livestockAPI } from '../services/api';
import Badge from '../components/Badge';
import { Stethoscope, Plus } from 'lucide-react';

const DiseaseHistoryPage = () => {
  const [history, setHistory] = useState([]);
  const [diseases, setDiseases] = useState([]);
  const [animals, setAnimals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);

  const [formData, setFormData] = useState({
    animal_id: '',
    disease_id: '',
    diagnosis_date: new Date().toISOString().split('T')[0],
    symptoms: '',
    diagnosis_notes: '',
    status: 'Active'
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [hRes, dRes, aRes] = await Promise.all([
        diseasesAPI.getDiseaseHistory(),
        diseasesAPI.getDiseases(),
        livestockAPI.getLivestock()
      ]);
      setHistory(hRes.data);
      setDiseases(dRes.data);
      setAnimals(aRes.data);

      if (aRes.data.length > 0 && !formData.animal_id) {
        setFormData((prev) => ({ ...prev, animal_id: aRes.data[0].animal_id }));
      }
      if (dRes.data.length > 0 && !formData.disease_id) {
        setFormData((prev) => ({ ...prev, disease_id: dRes.data[0].disease_id }));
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
      await diseasesAPI.createDiseaseHistory(formData);
      setShowModal(false);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to record disease diagnosis');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Disease History & Diagnoses</h1>
          <p className="text-xs text-slate-400 font-medium">Epidemiological Records & Veterinary Diagnoses</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center gap-2 text-sm transition"
        >
          <Plus className="w-4 h-4" />
          <span>Log Disease Diagnosis</span>
        </button>
      </div>

      <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
        {loading ? (
          <div className="text-center py-12 text-slate-400 text-sm">Loading disease records...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px] border-b border-slate-800">
                <tr>
                  <th className="py-3.5 px-4">Diagnosis Date</th>
                  <th className="py-3.5 px-4">Animal Tag</th>
                  <th className="py-3.5 px-4">Disease Name</th>
                  <th className="py-3.5 px-4">Symptoms</th>
                  <th className="py-3.5 px-4">Diagnosed By</th>
                  <th className="py-3.5 px-4">Diagnosis Notes</th>
                  <th className="py-3.5 px-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {history.map((h) => (
                  <tr key={h.history_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3.5 px-4 font-mono text-slate-400">{h.diagnosis_date}</td>
                    <td className="py-3.5 px-4 font-bold text-white font-mono">{h.tag_number}</td>
                    <td className="py-3.5 px-4 font-bold text-rose-400">{h.disease_name}</td>
                    <td className="py-3.5 px-4">{h.symptoms}</td>
                    <td className="py-3.5 px-4">{h.diagnosed_by_name}</td>
                    <td className="py-3.5 px-4 text-slate-400">{h.diagnosis_notes}</td>
                    <td className="py-3.5 px-4"><Badge text={h.status} /></td>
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
              <Stethoscope className="w-5 h-5 text-emerald-400" /> Log Clinical Disease Diagnosis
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
                <label className="block text-slate-300 font-semibold mb-1">Select Disease</label>
                <select
                  value={formData.disease_id}
                  onChange={(e) => setFormData({...formData, disease_id: parseInt(e.target.value)})}
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                >
                  {diseases.map((d) => (
                    <option key={d.disease_id} value={d.disease_id}>{d.disease_name} [{d.severity}]</option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Diagnosis Date</label>
                  <input
                    type="date" required value={formData.diagnosis_date}
                    onChange={(e) => setFormData({...formData, diagnosis_date: e.target.value})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Condition Status</label>
                  <select
                    value={formData.status}
                    onChange={(e) => setFormData({...formData, status: e.target.value})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  >
                    <option value="Active">Active</option>
                    <option value="Recovered">Recovered</option>
                    <option value="Chronic">Chronic</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Symptoms Presented</label>
                <input
                  type="text" required value={formData.symptoms}
                  onChange={(e) => setFormData({...formData, symptoms: e.target.value})}
                  placeholder="Fever, cough, reduced appetite"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Diagnosis Notes</label>
                <textarea
                  value={formData.diagnosis_notes}
                  onChange={(e) => setFormData({...formData, diagnosis_notes: e.target.value})}
                  placeholder="Clinical observation notes"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none h-16"
                ></textarea>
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
                  Record Diagnosis
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default DiseaseHistoryPage;
