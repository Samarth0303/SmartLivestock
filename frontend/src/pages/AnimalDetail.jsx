import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  livestockAPI, healthRecordsAPI, aiAPI, diseasesAPI,
  vaccinesAPI, feedingAPI, treatmentsAPI
} from '../services/api';
import Badge from '../components/Badge';
import DisclaimerBanner from '../components/DisclaimerBanner';
import {
  Binary, HeartPulse, Cpu, Stethoscope, Syringe, Utensils,
  ArrowLeft, Calendar, Scale, MapPin, AlertTriangle, Activity,
  Image as ImageIcon, Upload, RefreshCw, ShieldAlert, AlertCircle
} from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid
} from 'recharts';

const AnimalDetail = () => {
  const { id } = useParams();
  const [animal, setAnimal] = useState(null);
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(true);

  // Tab Data States
  const [healthRecords, setHealthRecords] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [diseaseHistory, setDiseaseHistory] = useState([]);
  const [vaccinations, setVaccinations] = useState([]);
  const [feedingRecords, setFeedingRecords] = useState([]);
  const [treatments, setTreatments] = useState([]);

  // Image Screening State
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [cowImageMode, setCowImageMode] = useState('whole_animal'); // 'whole_animal' or 'lesion_closeup'
  const [imageLoading, setImageLoading] = useState(false);
  const [imageResult, setImageResult] = useState(null);
  const [imageError, setImageError] = useState(null);
  const imageAbortControllerRef = React.useRef(null);

  useEffect(() => {
    fetchAnimalData();
    return () => {
      if (imageAbortControllerRef.current) {
        imageAbortControllerRef.current.abort();
      }
    };
  }, [id]);

  const fetchAnimalData = async () => {
    setLoading(true);
    try {
      const aRes = await livestockAPI.getLivestockById(id);
      setAnimal(aRes.data);

      const [hr, ai, dh, vx, fd, tr] = await Promise.all([
        healthRecordsAPI.getHealthRecords({ animal_id: id }),
        aiAPI.getPredictions({ animal_id: id }),
        diseasesAPI.getDiseaseHistory({ animal_id: id }),
        vaccinesAPI.getVaccinations({ animal_id: id }),
        feedingAPI.getFeedingRecords({ animal_id: id }),
        treatmentsAPI.getTreatments({ animal_id: id })
      ]);

      setHealthRecords(hr.data);
      setPredictions(ai.data);
      setDiseaseHistory(dh.data);
      setVaccinations(vx.data);
      setFeedingRecords(fd.data);
      setTreatments(tr.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <div className="text-emerald-400 font-semibold animate-pulse flex items-center gap-2">
          <Activity className="w-5 h-5 animate-spin" /> Loading Animal Clinical Profile...
        </div>
      </div>
    );
  }

  if (!animal) {
    return (
      <div className="text-center py-12 text-slate-400">Animal record not found.</div>
    );
  }

  // Format vitals trend for Recharts
  const vitalsChartData = healthRecords.slice().reverse().map((r) => ({
    time: new Date(r.recorded_at).toLocaleDateString([], { month: 'short', day: 'numeric' }),
    temp: r.body_temperature,
    hr: r.heart_rate
  }));

  return (
    <div className="space-y-6 pb-12">
      <DisclaimerBanner />

      {/* Top Header */}
      <div className="flex items-center gap-3">
        <Link to="/livestock" className="p-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 transition">
          <ArrowLeft className="w-4 h-4" />
        </Link>
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-black text-white font-mono tracking-tight">{animal.tag_number}</h1>
            <Badge text={animal.status} />
          </div>
          <p className="text-xs text-slate-400 font-medium">
            {animal.species} • {animal.breed} • {animal.gender} • {animal.farm_name}
          </p>
        </div>
      </div>

      {/* Tabs Navigation */}
      <div className="flex overflow-x-auto gap-2 border-b border-slate-800 pb-2 text-xs font-semibold">
        {[
          { id: 'overview', label: 'Overview', icon: Binary },
          { id: 'image_screen', label: 'Image Screening', icon: ImageIcon },
          { id: 'vitals', label: 'Health Vitals', icon: HeartPulse },
          { id: 'ai', label: 'AI Predictions', icon: Cpu },
          { id: 'diseases', label: 'Disease History', icon: Stethoscope },
          { id: 'vaccines', label: 'Vaccinations', icon: Syringe },
          { id: 'feeding', label: 'Feeding Logs', icon: Utensils },
          { id: 'treatments', label: 'Treatments', icon: Stethoscope }
        ].map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-2.5 rounded-xl whitespace-nowrap flex items-center gap-2 transition ${
                activeTab === tab.id
                  ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30'
                  : 'text-slate-400 hover:text-slate-200 bg-slate-900/60'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Tab 1: Overview */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-2xl glass-card border border-slate-800">
              <span className="text-[10px] uppercase font-mono text-slate-500 block">Current Weight</span>
              <span className="text-xl font-bold text-white">{animal.current_weight} kg</span>
            </div>
            <div className="p-4 rounded-2xl glass-card border border-slate-800">
              <span className="text-[10px] uppercase font-mono text-slate-500 block">Date of Birth</span>
              <span className="text-xl font-bold text-white">{animal.date_of_birth}</span>
            </div>
            <div className="p-4 rounded-2xl glass-card border border-slate-800">
              <span className="text-[10px] uppercase font-mono text-slate-500 block">Acquisition Date</span>
              <span className="text-xl font-bold text-white">{animal.acquisition_date}</span>
            </div>
            <div className="p-4 rounded-2xl glass-card border border-slate-800">
              <span className="text-[10px] uppercase font-mono text-slate-500 block">Assigned Farm</span>
              <span className="text-xl font-bold text-emerald-400">{animal.farm_name}</span>
            </div>
          </div>

          {/* Vitals Trend preview */}
          {vitalsChartData.length > 0 && (
            <div className="p-6 rounded-2xl glass-card border border-slate-800 space-y-4">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <HeartPulse className="w-5 h-5 text-emerald-400" />
                Vitals History Trend (Body Temp °C)
              </h3>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={vitalsChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                    <XAxis dataKey="time" stroke="#64748b" fontSize={12} />
                    <YAxis domain={[37, 42]} stroke="#64748b" fontSize={12} />
                    <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px' }} />
                    <Line type="monotone" dataKey="temp" stroke="#10b981" strokeWidth={3} dot={{ fill: '#10b981' }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Vitals */}
      {activeTab === 'vitals' && (
        <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px]">
                <tr>
                  <th className="py-3 px-4">Recorded At</th>
                  <th className="py-3 px-4">Temp (°C)</th>
                  <th className="py-3 px-4">Heart Rate (BPM)</th>
                  <th className="py-3 px-4">Activity</th>
                  <th className="py-3 px-4">Food Intake (kg)</th>
                  <th className="py-3 px-4">Water Intake (L)</th>
                  <th className="py-3 px-4">Symptoms</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {healthRecords.map((r) => (
                  <tr key={r.health_record_id} className="hover:bg-slate-800/40">
                    <td className="py-3 px-4 font-mono text-slate-400">{new Date(r.recorded_at).toLocaleString()}</td>
                    <td className="py-3 px-4 font-bold text-emerald-400">{r.body_temperature} °C</td>
                    <td className="py-3 px-4 font-semibold text-white">{r.heart_rate} BPM</td>
                    <td className="py-3 px-4">{r.activity_level}</td>
                    <td className="py-3 px-4">{r.food_intake} kg</td>
                    <td className="py-3 px-4">{r.water_intake} L</td>
                    <td className="py-3 px-4 text-slate-400">{r.symptoms || 'None'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Tab 3: AI Predictions */}
      {activeTab === 'ai' && (
        <div className="space-y-4">
          {predictions.map((p) => (
            <div key={p.prediction_id} className="p-4 rounded-2xl glass-card border border-slate-800 space-y-2">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Badge text={p.predicted_risk} />
                  <span className="font-mono text-xs text-slate-400">{new Date(p.prediction_timestamp).toLocaleString()}</span>
                </div>
                <span className="text-sm font-bold text-white">Risk Score: {p.risk_score}%</span>
              </div>
              <p className="text-sm text-slate-200 font-semibold">{p.possible_condition}</p>
              <p className="text-[11px] text-amber-400/90 italic">{p.disclaimer}</p>
            </div>
          ))}
        </div>
      )}

      {/* Tab 4: Disease History */}
      {activeTab === 'diseases' && (
        <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px]">
              <tr>
                <th className="py-3 px-4">Diagnosis Date</th>
                <th className="py-3 px-4">Disease Name</th>
                <th className="py-3 px-4">Diagnosed By</th>
                <th className="py-3 px-4">Symptoms</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {diseaseHistory.map((dh) => (
                <tr key={dh.history_id}>
                  <td className="py-3 px-4 font-mono">{dh.diagnosis_date}</td>
                  <td className="py-3 px-4 font-bold text-white">{dh.disease_name}</td>
                  <td className="py-3 px-4">{dh.diagnosed_by_name}</td>
                  <td className="py-3 px-4">{dh.symptoms}</td>
                  <td className="py-3 px-4"><Badge text={dh.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 5: Vaccinations */}
      {activeTab === 'vaccines' && (
        <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px]">
              <tr>
                <th className="py-3 px-4">Vaccine</th>
                <th className="py-3 px-4">Administered Date</th>
                <th className="py-3 px-4">Next Due Date</th>
                <th className="py-3 px-4">Days Until Due</th>
                <th className="py-3 px-4">Administered By</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {vaccinations.map((v) => (
                <tr key={v.vaccination_id}>
                  <td className="py-3 px-4 font-bold text-white">{v.vaccine_name}</td>
                  <td className="py-3 px-4 font-mono">{v.vaccination_date}</td>
                  <td className="py-3 px-4 font-mono text-cyan-400 font-bold">{v.next_due_date}</td>
                  <td className="py-3 px-4">
                    <span className={`px-2 py-0.5 rounded-md font-bold ${v.days_until_due <= 7 ? 'bg-amber-500/20 text-amber-300' : 'bg-slate-800 text-slate-300'}`}>
                      {v.days_until_due} Days
                    </span>
                  </td>
                  <td className="py-3 px-4">{v.administered_by_name}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 6: Feeding Logs */}
      {activeTab === 'feeding' && (
        <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px]">
              <tr>
                <th className="py-3 px-4">Time</th>
                <th className="py-3 px-4">Feed Type</th>
                <th className="py-3 px-4">Feed Quantity (kg)</th>
                <th className="py-3 px-4">Water Quantity (L)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {feedingRecords.map((f) => (
                <tr key={f.feeding_id}>
                  <td className="py-3 px-4 font-mono">{new Date(f.feeding_time).toLocaleString()}</td>
                  <td className="py-3 px-4 font-semibold text-white">{f.feed_type}</td>
                  <td className="py-3 px-4">{f.quantity} kg</td>
                  <td className="py-3 px-4">{f.water_quantity} L</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 7: Treatments */}
      {activeTab === 'treatments' && (
        <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px]">
              <tr>
                <th className="py-3 px-4">Date</th>
                <th className="py-3 px-4">Description</th>
                <th className="py-3 px-4">Medicine</th>
                <th className="py-3 px-4">Dosage</th>
                <th className="py-3 px-4">Veterinarian</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {treatments.map((t) => (
                <tr key={t.treatment_id}>
                  <td className="py-3 px-4 font-mono">{t.treatment_date}</td>
                  <td className="py-3 px-4 font-semibold text-white">{t.treatment_description}</td>
                  <td className="py-3 px-4 text-cyan-400 font-semibold">{t.medicine_name || 'N/A'}</td>
                  <td className="py-3 px-4">{t.dosage}</td>
                  <td className="py-3 px-4">{t.veterinarian_name}</td>
                  <td className="py-3 px-4"><Badge text={t.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 8: Image Screening */}
      {activeTab === 'image_screen' && (
        <div className="space-y-6">
          <div className="p-6 rounded-2xl glass-card border border-slate-800 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800 pb-4">
              <div className="flex items-center gap-2.5 text-emerald-400">
                <div className="p-2 bg-emerald-500/15 rounded-xl border border-emerald-500/30">
                  <ImageIcon className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-white">
                    {animal.species} Photo Disease Screening for {animal.tag_number}
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Deep learning image disease classifier conditioned on registered species ({animal.species}).
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-[10px] font-mono font-bold bg-cyan-950/80 text-cyan-400 border border-cyan-800/60">
                  Tag: {animal.tag_number}
                </span>
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-[10px] font-mono font-bold bg-slate-900 text-slate-300 border border-slate-700">
                  Species: {animal.species}
                </span>
              </div>
            </div>

            {animal.species && animal.species.toLowerCase() === 'sheep' ? (
              <div className="p-6 bg-slate-900/80 border border-rose-500/40 rounded-2xl text-center space-y-3">
                <div className="w-12 h-12 mx-auto rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center justify-center text-rose-400">
                  <AlertCircle className="w-6 h-6" />
                </div>
                <h4 className="text-sm font-bold text-white">Image Screening Unavailable for Sheep</h4>
                <p className="text-xs text-slate-400 max-w-md mx-auto leading-relaxed">
                  The deep learning vision classifier currently supports Cows, Buffaloes, Goats, and Poultry. A disease classification model for Sheep is not yet available in the model registry.
                </p>
              </div>
            ) : (
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!imageFile) {
                    setImageError('Please select or drag an image file first.');
                    return;
                  }
                  if (imageFile.size > 10 * 1024 * 1024) {
                    setImageError('File size exceeds the 10 MB limit. Please select a smaller photo.');
                    return;
                  }
                  if (!navigator.onLine) {
                    setImageError('Image screening requires an active internet connection to the server.');
                    return;
                  }
                  if (imageAbortControllerRef.current) {
                    imageAbortControllerRef.current.abort();
                  }
                  const abortController = new AbortController();
                  imageAbortControllerRef.current = abortController;

                  setImageLoading(true);
                  setImageError(null);
                  const formData = new FormData();
                  formData.append('file', imageFile);
                  formData.append('animal_id', animal.animal_id);
                  if (animal.species?.toLowerCase() === 'cow') {
                    formData.append('image_mode', cowImageMode);
                  }
                  try {
                    const res = await aiAPI.predictCowImage(formData, { signal: abortController.signal });
                    setImageResult(res.data);
                  } catch (err) {
                    if (err.name === 'CanceledError' || err.name === 'AbortError' || err.code === 'ERR_CANCELED') {
                      return;
                    }
                    console.error(err);
                    const msg = err.response?.data?.detail || err.message || 'Image screening failed.';
                    setImageError(msg);
                  } finally {
                    if (imageAbortControllerRef.current === abortController) {
                      setImageLoading(false);
                    }
                  }
                }}
                className="space-y-4"
              >
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-start">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-2">
                      Upload {animal.species} Photo (JPG, PNG, WebP — Max 10MB)
                    </label>
                    <label
                      className={`block border-2 border-dashed rounded-2xl p-6 text-center cursor-pointer transition ${
                        imagePreview
                          ? 'border-emerald-500/50 bg-slate-900/60'
                          : 'border-slate-700/80 hover:border-emerald-500/50 bg-slate-950/40'
                      }`}
                    >
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        onChange={(e) => {
                          const file = e.target.files?.[0];
                          if (file) {
                            if (file.size > 10 * 1024 * 1024) {
                              setImageError('File size exceeds the 10 MB limit. Please select a smaller photo.');
                              return;
                            }
                            if (imageAbortControllerRef.current) {
                              imageAbortControllerRef.current.abort();
                            }
                            setImageFile(file);
                            setImagePreview(URL.createObjectURL(file));
                            setImageResult(null);
                            setImageError(null);
                          }
                        }}
                        className="hidden"
                      />

                      {imagePreview ? (
                        <div className="space-y-2">
                          <img
                            src={imagePreview}
                            alt={`${animal.species} preview`}
                            className="max-h-56 w-auto object-contain mx-auto rounded-xl border border-slate-700"
                          />
                          <p className="text-xs text-slate-400 font-mono">
                            {imageFile?.name} ({(imageFile?.size / 1024).toFixed(1)} KB)
                          </p>
                          <p className="text-[11px] text-emerald-400">Click to replace photo</p>
                        </div>
                      ) : (
                        <div className="py-6 space-y-2">
                          <div className="w-10 h-10 mx-auto rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
                            <Upload className="w-5 h-5" />
                          </div>
                          <p className="text-xs font-bold text-white">Click or drop {animal.species.toLowerCase()} photo here</p>
                          <p className="text-[11px] text-slate-400">Muzzle, skin lesion, or mouth picture</p>
                        </div>
                      )}
                    </label>
                  </div>

                  <div className="space-y-4">
                    <div className="p-4 bg-slate-900/60 rounded-xl border border-slate-800 text-xs space-y-2">
                      <span className="font-semibold text-slate-300 block">Animal Profile Associated</span>
                      <div className="grid grid-cols-2 gap-2 text-slate-400 font-mono text-[11px]">
                        <div>Tag: <span className="text-white font-bold">{animal.tag_number}</span></div>
                        <div>Species: <span className="text-cyan-400 font-bold">{animal.species}</span></div>
                        <div>Breed: <span className="text-white">{animal.breed}</span></div>
                        <div>Weight: <span className="text-white">{animal.current_weight} kg</span></div>
                      </div>
                      <p className="text-[10px] text-slate-500 pt-1 border-t border-slate-800/80">
                        *Species is locked by verified database record and sent directly to the classifier.
                      </p>
                    </div>

                    {animal.species?.toLowerCase() === 'cow' && (
                      <div className="p-4 bg-slate-900/60 rounded-xl border border-slate-800 space-y-3">
                        <div className="flex items-center justify-between">
                          <label className="text-[11px] font-semibold text-slate-300">
                            Cow Photo Capture Mode:
                          </label>
                          <span className="text-[10px] font-mono text-slate-400">
                            {cowImageMode === 'whole_animal' ? 'Verification Active' : 'Close-Up Screening'}
                          </span>
                        </div>
                        <div className="grid grid-cols-2 gap-2">
                          <button
                            type="button"
                            onClick={() => {
                              setCowImageMode('whole_animal');
                              setImageResult(null);
                              setImageError(null);
                            }}
                            className={`py-2 px-2.5 rounded-xl text-[11px] font-bold transition flex flex-col items-start gap-0.5 border text-left ${
                              cowImageMode === 'whole_animal'
                                ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/50 shadow-sm'
                                : 'bg-slate-950 text-slate-400 border-slate-800 hover:border-slate-700 hover:text-white'
                            }`}
                          >
                            <span>Whole Animal</span>
                            <span className="text-[9px] font-normal opacity-75">Verifies cow presence via YOLO detector</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setCowImageMode('lesion_closeup');
                              setImageResult(null);
                              setImageError(null);
                            }}
                            className={`py-2 px-2.5 rounded-xl text-[11px] font-bold transition flex flex-col items-start gap-0.5 border text-left ${
                              cowImageMode === 'lesion_closeup'
                                ? 'bg-cyan-500/15 text-cyan-300 border-cyan-500/50 shadow-sm'
                                : 'bg-slate-950 text-slate-400 border-slate-800 hover:border-slate-700 hover:text-white'
                            }`}
                          >
                            <span>Skin / Lesion Close-up</span>
                            <span className="text-[9px] font-normal opacity-75">For suspected FMD/lumpy lesions without full cow</span>
                          </button>
                        </div>
                        {cowImageMode === 'lesion_closeup' && (
                          <p className="text-[10px] text-cyan-300/80 leading-relaxed bg-cyan-950/20 border border-cyan-800/30 rounded-lg p-2">
                            <strong>Close-up Mode Active:</strong> Permits cow disease classification when no full body is visible. Unverified screening disclaimer applies.
                          </p>
                        )}
                      </div>
                    )}

                    {imageError && (
                      <div className="p-3 bg-rose-950/60 border border-rose-500/40 rounded-xl text-rose-300 text-xs flex items-center gap-2">
                        <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
                        <span>{imageError}</span>
                      </div>
                    )}

                    <div className="flex gap-2">
                      <button
                        type="submit"
                        disabled={!imageFile || imageLoading || !navigator.onLine}
                        className="flex-1 py-3 px-4 bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center justify-center gap-2 transition text-xs"
                      >
                        {imageLoading ? (
                          <>
                            <RefreshCw className="w-4 h-4 animate-spin" />
                            <span>Screening with {animal.species} Model...</span>
                          </>
                        ) : (
                          <>
                            <Cpu className="w-4 h-4" />
                            <span>Screen {animal.species} Image</span>
                          </>
                        )}
                      </button>

                      {imageFile && (
                        <button
                          type="button"
                          onClick={() => {
                            if (imageAbortControllerRef.current) {
                              imageAbortControllerRef.current.abort();
                            }
                            setImageFile(null);
                            if (imagePreview) URL.revokeObjectURL(imagePreview);
                            setImagePreview(null);
                            setCowImageMode('whole_animal');
                            setImageResult(null);
                            setImageError(null);
                          }}
                          className="py-3 px-3 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-semibold"
                        >
                          Reset
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              </form>
            )}

            {imageResult && (
              <div className="p-5 rounded-xl bg-slate-900 border border-slate-700 space-y-4">
                {/* Image Rejected / No Detection State */}
                {imageResult.status === 'rejected' ? (
                  <>
                    <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                      <div>
                        <span className="text-[10px] font-mono uppercase text-slate-400 block font-bold">Screening Status</span>
                        <span className="inline-block mt-1 px-3 py-1 rounded-full text-xs font-black uppercase tracking-wider bg-rose-500/20 text-rose-300 border border-rose-500/40">
                          Image Rejected
                        </span>
                      </div>
                      {imageResult.cow_confidence !== undefined && (
                        <div className="text-right">
                          <span className="text-[10px] font-mono text-slate-400 block">Verification Score</span>
                          <span className="text-lg font-bold text-rose-400 font-mono">{imageResult.cow_confidence}%</span>
                        </div>
                      )}
                    </div>

                    <div className="bg-rose-950/60 border border-rose-500/40 rounded-xl p-4 text-xs space-y-2">
                      <div className="flex items-start gap-2.5">
                        <AlertCircle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
                        <div className="space-y-1">
                          <p className="font-bold text-rose-300">Validation Rejection</p>
                          <p className="text-rose-200/90 text-[11px] leading-relaxed">
                            {imageResult.message || 'The uploaded image did not meet validation criteria.'}
                          </p>
                        </div>
                      </div>
                    </div>

                    {imageResult.all_detections && imageResult.all_detections.length > 0 && (
                      <div className="space-y-2">
                        <span className="text-[10px] font-mono uppercase text-slate-400 font-bold">Objects Detected:</span>
                        <div className="flex flex-wrap gap-1.5">
                          {imageResult.all_detections.map((det, idx) => (
                            <span key={idx} className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-slate-800 text-slate-300 border border-slate-700">
                              {det.class_name} ({det.confidence}%)
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </>
                ) : imageResult.status === 'verification_unavailable' ? (
                  /* Verification Unavailable */
                  <div className="bg-amber-950/60 border border-amber-500/40 rounded-xl p-4 text-xs flex items-start gap-2.5">
                    <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                    <div className="space-y-1">
                      <p className="font-bold text-amber-300">Service Temporarily Unavailable</p>
                      <p className="text-amber-200/90 text-[11px] leading-relaxed">
                        {imageResult.message || 'Species verification is temporarily unavailable. Fail-closed protection active.'}
                      </p>
                    </div>
                  </div>
                ) : (
                  /* Successful Disease Classification */
                  <>
                    <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                      <div>
                        <span className="text-[10px] font-mono uppercase text-slate-400 block font-bold">Screening Result</span>
                        <div className="flex items-center gap-2 mt-1">
                          <span className={`inline-block px-3 py-1 rounded-full text-xs font-black uppercase tracking-wider ${
                            String(imageResult.predicted_class || '').toLowerCase() === 'healthy' || String(imageResult.predicted_class || '').toLowerCase() === 'normal-skin'
                              ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40'
                              : 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                          }`}>
                            {String(imageResult.predicted_class || 'Unknown').replace('-', ' ')}
                          </span>
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-mono bg-slate-800 text-slate-300 border border-slate-700">
                            Species: {imageResult.species || animal.species}
                          </span>
                        </div>
                      </div>
                      <div className="text-right space-y-1">
                        <div>
                          <span className="text-[10px] font-mono text-slate-400 block">Disease Confidence</span>
                          <span className="text-lg font-bold text-white font-mono">{imageResult.confidence}%</span>
                        </div>
                        {imageResult.species_verified === true && imageResult.cow_confidence > 0 && (
                          <div className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-950/80 text-emerald-400 border border-emerald-800/60 text-[9px] font-mono">
                            ✓ Cow verified ({imageResult.cow_confidence}%)
                          </div>
                        )}
                      </div>
                    </div>

                    {/* Species Verification Notice */}
                    {imageResult.species_verified === false && (
                      <div className="bg-cyan-950/40 border border-cyan-500/40 rounded-xl p-3 text-xs text-cyan-200 flex items-start gap-2.5">
                        <AlertCircle className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
                        <div className="space-y-0.5">
                          <p className="font-bold text-cyan-300">
                            {imageResult.image_mode === 'lesion_closeup' ? 'Close-Up Image Screening Notice' : 'Species-Conditioned Notice'}
                          </p>
                          <p className="text-[11px] text-cyan-200/90 leading-relaxed">
                            {imageResult.disclaimer || 'The selected species has not been independently verified from the image. This result is a species-conditioned image classification, not a confirmed diagnosis.'}
                          </p>
                        </div>
                      </div>
                    )}

                    {/* Dynamic Score Breakdown for all returned classes */}
                    {imageResult.scores_percentage && Object.keys(imageResult.scores_percentage).length > 0 && (
                      <div className="space-y-2 text-xs">
                        <span className="font-semibold text-slate-300">Model Scores Breakdown:</span>
                        {Object.entries(imageResult.scores_percentage).map(([cName, pct]) => {
                          const numericPct = typeof pct === 'number' ? pct : 0;
                          const isPositive = cName.toLowerCase() === 'healthy' || cName.toLowerCase() === 'normal-skin';
                          return (
                            <div key={cName} className="space-y-1">
                              <div className="flex justify-between font-mono text-[11px] text-slate-300">
                                <span className="capitalize">{cName.replace('-', ' ')}</span>
                                <span className="font-bold">{numericPct.toFixed(2)}%</span>
                              </div>
                              <div className="w-full bg-slate-950 rounded-full h-2 overflow-hidden border border-slate-800">
                                <div
                                  className={`h-full rounded-full transition-all duration-500 ${
                                    isPositive ? 'bg-emerald-500' : 'bg-rose-500'
                                  }`}
                                  style={{ width: `${Math.min(100, Math.max(0, numericPct))}%` }}
                                />
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </>
                )}

                {imageResult.warning && (
                  <div className="bg-amber-950/40 border border-amber-500/40 rounded-xl p-3 text-xs text-amber-200 flex items-start gap-2.5">
                    <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                    <div className="space-y-0.5">
                      <p className="font-bold text-amber-400">Veterinary Notice</p>
                      <p className="text-[11px] text-amber-200/90 leading-relaxed">
                        {imageResult.warning}
                      </p>
                      {imageResult.disclaimer && (
                        <p className="text-[10px] text-amber-300/70 italic mt-1">
                          {imageResult.disclaimer}
                        </p>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default AnimalDetail;
