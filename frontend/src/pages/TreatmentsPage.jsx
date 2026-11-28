import React, { useEffect, useState } from 'react';
import { treatmentsAPI, livestockAPI, diseasesAPI } from '../services/api';
import Badge from '../components/Badge';
import { Stethoscope, Plus, Pill } from 'lucide-react';

const TreatmentsPage = () => {
  const [treatments, setTreatments] = useState([]);
  const [medicines, setMedicines] = useState([]);
  const [diseases, setDiseases] = useState([]);
  const [animals, setAnimals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);

  const [formData, setFormData] = useState({
    animal_id: '',
    disease_id: '',
    medicine_id: '',
    treatment_date: new Date().toISOString().split('T')[0],
    treatment_description: '',
    dosage: '20ml IM daily',
    duration: '5 days',
    status: 'Ongoing',
    notes: ''
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [tRes, mRes, dRes, aRes] = await Promise.all([
        treatmentsAPI.getTreatments(),
        treatmentsAPI.getMedicines(),
        diseasesAPI.getDiseases(),
        livestockAPI.getLivestock()
      ]);
      setTreatments(tRes.data);
      setMedicines(mRes.data);
      setDiseases(dRes.data);
      setAnimals(aRes.data);

      if (aRes.data.length > 0 && !formData.animal_id) {
        setFormData((prev) => ({ ...prev, animal_id: aRes.data[0].animal_id }));
      }
      if (mRes.data.length > 0 && !formData.medicine_id) {
        setFormData((prev) => ({ ...prev, medicine_id: mRes.data[0].medicine_id }));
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
      await treatmentsAPI.createTreatment(formData);
      setShowModal(false);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to submit treatment');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Clinical Treatments & Prescriptions</h1>
          <p className="text-xs text-slate-400 font-medium">Veterinary Interventions, Medication Courses, and Progress Tracking</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center gap-2 text-sm transition"
        >
          <Plus className="w-4 h-4" />
          <span>Record Treatment Course</span>
        </button>
      </div>

      <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
        {loading ? (
          <div className="text-center py-12 text-slate-400 text-sm">Loading treatments...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px] border-b border-slate-800">
                <tr>
                  <th className="py-3.5 px-4">Treatment Date</th>
                  <th className="py-3.5 px-4">Animal Tag</th>
                  <th className="py-3.5 px-4">Treatment Protocol</th>
                  <th className="py-3.5 px-4">Prescribed Medicine</th>
                  <th className="py-3.5 px-4">Dosage & Duration</th>
                  <th className="py-3.5 px-4">Veterinarian</th>
                  <th className="py-3.5 px-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {treatments.map((t) => (
                  <tr key={t.treatment_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3.5 px-4 font-mono text-slate-400">{t.treatment_date}</td>
                    <td className="py-3.5 px-4 font-bold text-white font-mono">{t.tag_number}</td>
                    <td className="py-3.5 px-4 font-semibold text-slate-200">{t.treatment_description}</td>
                    <td className="py-3.5 px-4 text-cyan-400 font-semibold">{t.medicine_name || 'N/A'}</td>
                    <td className="py-3.5 px-4">{t.dosage} ({t.duration})</td>
                    <td className="py-3.5 px-4">{t.veterinarian_name}</td>
                    <td className="py-3.5 px-4"><Badge text={t.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 max-w-lg w-full space-y-4 max-h-[90vh] overflow-y-auto">
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <Stethoscope className="w-5 h-5 text-emerald-400" /> Administer Clinical Treatment & Prescription
            </h3>
            <form onSubmit={handleSubmit} className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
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
                  <label className="block text-slate-300 font-semibold mb-1">Target Disease</label>
                  <select
                    value={formData.disease_id}
                    onChange={(e) => setFormData({...formData, disease_id: parseInt(e.target.value)})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  >
                    {diseases.map((d) => (
                      <option key={d.disease_id} value={d.disease_id}>{d.disease_name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Treatment Description</label>
                <input
                  type="text" required value={formData.treatment_description}
                  onChange={(e) => setFormData({...formData, treatment_description: e.target.value})}
                  placeholder="Intramammary and systemic antibiotic therapy"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Prescribed Medicine</label>
                  <select
                    value={formData.medicine_id}
                    onChange={(e) => setFormData({...formData, medicine_id: parseInt(e.target.value)})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  >
                    {medicines.map((m) => (
                      <option key={m.medicine_id} value={m.medicine_id}>{m.medicine_name} ({m.medicine_type})</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Status</label>
                  <select
                    value={formData.status}
                    onChange={(e) => setFormData({...formData, status: e.target.value})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  >
                    <option value="Planned">Planned</option>
                    <option value="Ongoing">Ongoing</option>
                    <option value="Completed">Completed</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Dosage</label>
                  <input
                    type="text" value={formData.dosage}
                    onChange={(e) => setFormData({...formData, dosage: e.target.value})}
                    placeholder="e.g. 20ml IM once daily"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Duration</label>
                  <input
                    type="text" value={formData.duration}
                    onChange={(e) => setFormData({...formData, duration: e.target.value})}
                    placeholder="e.g. 5 days"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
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
                  Execute Treatment
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default TreatmentsPage;
