import React, { useEffect, useState } from 'react';
import { healthRecordsAPI, livestockAPI } from '../services/api';
import DisclaimerBanner from '../components/DisclaimerBanner';
import Badge from '../components/Badge';
import { HeartPulse, Plus, Activity, Cpu, AlertTriangle, CheckCircle2 } from 'lucide-react';

const HealthRecordsPage = () => {
  const [records, setRecords] = useState([]);
  const [animals, setAnimals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [predictionOutput, setPredictionOutput] = useState(null);

  const [formData, setFormData] = useState({
    animal_id: '',
    body_temperature: 38.5,
    heart_rate: 65,
    activity_level: 'NORMAL',
    food_intake: 14.0,
    water_intake: 45.0,
    weight: 500.0,
    symptoms: '',
    notes: ''
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [rRes, aRes] = await Promise.all([
        healthRecordsAPI.getHealthRecords(),
        livestockAPI.getLivestock()
      ]);
      setRecords(rRes.data);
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
      const res = await healthRecordsAPI.createHealthRecord(formData);
      setPredictionOutput(res.data);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to submit health record');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <DisclaimerBanner />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Health Vitals & Observations</h1>
          <p className="text-xs text-slate-400 font-medium">Real-Time Clinical Vitals & Automated ML Risk Assessment</p>
        </div>
        <button
          onClick={() => {
            setPredictionOutput(null);
            setShowModal(true);
          }}
          className="px-4 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center gap-2 text-sm transition"
        >
          <Plus className="w-4 h-4" />
          <span>Record Vitals & Predict Risk</span>
        </button>
      </div>

      {/* Table */}
      <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
        {loading ? (
          <div className="text-center py-12 text-slate-400 text-sm">Loading health observations...</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px] border-b border-slate-800">
                <tr>
                  <th className="py-3.5 px-4">Recorded Time</th>
                  <th className="py-3.5 px-4">Animal Tag</th>
                  <th className="py-3.5 px-4">Body Temp (°C)</th>
                  <th className="py-3.5 px-4">Heart Rate (BPM)</th>
                  <th className="py-3.5 px-4">Activity</th>
                  <th className="py-3.5 px-4">Food Intake (kg)</th>
                  <th className="py-3.5 px-4">Water Intake (L)</th>
                  <th className="py-3.5 px-4">Weight (kg)</th>
                  <th className="py-3.5 px-4">Symptoms</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {records.map((r) => (
                  <tr key={r.health_record_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3.5 px-4 font-mono text-slate-400">{new Date(r.recorded_at).toLocaleString()}</td>
                    <td className="py-3.5 px-4 font-bold text-white font-mono">{r.tag_number}</td>
                    <td className="py-3.5 px-4 font-bold text-emerald-400">{r.body_temperature} °C</td>
                    <td className="py-3.5 px-4 font-semibold text-white">{r.heart_rate} BPM</td>
                    <td className="py-3.5 px-4">{r.activity_level}</td>
                    <td className="py-3.5 px-4">{r.food_intake} kg</td>
                    <td className="py-3.5 px-4">{r.water_intake} L</td>
                    <td className="py-3.5 px-4 font-semibold text-slate-200">{r.weight} kg</td>
                    <td className="py-3.5 px-4 text-slate-400">{r.symptoms || 'None'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Modal with Live ML Inference Result */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 max-w-lg w-full space-y-4 max-h-[90vh] overflow-y-auto">
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <HeartPulse className="w-5 h-5 text-emerald-400" />
              Record Health Vitals & Execute AI Model
            </h3>

            {predictionOutput ? (
              <div className="space-y-4 p-4 rounded-xl bg-slate-950 border border-slate-800">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                    <span className="font-bold text-white text-sm">Vitals & Prediction Saved!</span>
                  </div>
                  <Badge text={predictionOutput.ai_prediction.predicted_risk} />
                </div>

                <div className="space-y-1 text-xs">
                  <div className="flex justify-between text-slate-400">
                    <span>AI Disease Risk Score:</span>
                    <strong className="text-emerald-400 font-mono">{predictionOutput.ai_prediction.risk_score}%</strong>
                  </div>
                  <div className="flex justify-between text-slate-400">
                    <span>Evaluated Condition:</span>
                    <strong className="text-white">{predictionOutput.ai_prediction.possible_condition}</strong>
                  </div>
                </div>

                {predictionOutput.alert_created && (
                  <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-400 text-xs flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 shrink-0" />
                    <span>{predictionOutput.alert_message}</span>
                  </div>
                )}

                <div className="pt-2 flex justify-end">
                  <button
                    onClick={() => {
                      setPredictionOutput(null);
                      setShowModal(false);
                    }}
                    className="px-4 py-2 bg-emerald-500 text-slate-950 font-bold rounded-xl text-xs"
                  >
                    Done
                  </button>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-3 text-xs">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Select Animal Tag</label>
                  <select
                    value={formData.animal_id}
                    onChange={(e) => setFormData({...formData, animal_id: e.target.value})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  >
                    {animals.map((a) => (
                      <option key={a.animal_id} value={a.animal_id}>{a.tag_number} ({a.species} - {a.breed})</option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-slate-300 font-semibold mb-1">Body Temp (°C)</label>
                    <input
                      type="number" step="0.1" min="30" max="45" required value={formData.body_temperature}
                      onChange={(e) => setFormData({...formData, body_temperature: parseFloat(e.target.value)})}
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-300 font-semibold mb-1">Heart Rate (BPM)</label>
                    <input
                      type="number" required value={formData.heart_rate}
                      onChange={(e) => setFormData({...formData, heart_rate: parseInt(e.target.value)})}
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="block text-slate-300 font-semibold mb-1">Activity</label>
                    <select
                      value={formData.activity_level}
                      onChange={(e) => setFormData({...formData, activity_level: e.target.value})}
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                    >
                      <option value="LOW">LOW</option>
                      <option value="NORMAL">NORMAL</option>
                      <option value="HIGH">HIGH</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-300 font-semibold mb-1">Food (kg)</label>
                    <input
                      type="number" step="0.1" required value={formData.food_intake}
                      onChange={(e) => setFormData({...formData, food_intake: parseFloat(e.target.value)})}
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-300 font-semibold mb-1">Water (L)</label>
                    <input
                      type="number" step="0.1" required value={formData.water_intake}
                      onChange={(e) => setFormData({...formData, water_intake: parseFloat(e.target.value)})}
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-slate-300 font-semibold mb-1">Weight (kg)</label>
                    <input
                      type="number" step="0.5" required value={formData.weight}
                      onChange={(e) => setFormData({...formData, weight: parseFloat(e.target.value)})}
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-300 font-semibold mb-1">Observed Symptoms</label>
                    <input
                      type="text" value={formData.symptoms}
                      onChange={(e) => setFormData({...formData, symptoms: e.target.value})}
                      placeholder="e.g. Coughing, loss of appetite"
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
                    className="px-4 py-2 bg-emerald-500 text-slate-950 rounded-xl font-bold hover:bg-emerald-400 flex items-center gap-2"
                  >
                    <Cpu className="w-4 h-4" /> Save Vitals & Run AI Model
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default HealthRecordsPage;
