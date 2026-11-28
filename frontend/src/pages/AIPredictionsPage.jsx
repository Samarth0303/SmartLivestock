import React, { useEffect, useState, useRef } from 'react';
import { aiAPI, livestockAPI } from '../services/api';
import DisclaimerBanner from '../components/DisclaimerBanner';
import Badge from '../components/Badge';
import {
  Cpu, Calculator, Activity, AlertTriangle, CheckCircle2,
  Upload, Image as ImageIcon, RefreshCw, ShieldAlert, AlertCircle, X
} from 'lucide-react';

const AIPredictionsPage = () => {
  const [activeTab, setActiveTab] = useState('image'); // 'image' or 'vitals'
  const [predictions, setPredictions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [riskFilter, setRiskFilter] = useState('');

  // Livestock dropdown state
  const [animals, setAnimals] = useState([]);

  // Image Screening state
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [selectedAnimalId, setSelectedAnimalId] = useState('');
  const [selectedSpecies, setSelectedSpecies] = useState('Cow');
  const [cowImageMode, setCowImageMode] = useState('whole_animal'); // 'whole_animal' or 'lesion_closeup'
  const [imageLoading, setImageLoading] = useState(false);
  const [imageResult, setImageResult] = useState(null);
  const [imageError, setImageError] = useState(null);
  const fileInputRef = useRef(null);
  const imageAbortControllerRef = useRef(null);

  // Standalone calculator state
  const [calcInput, setCalcInput] = useState({
    body_temperature: 39.5,
    heart_rate: 85,
    activity_level: 'LOW',
    food_intake: 8.0,
    water_intake: 25.0,
    weight: 450.0,
    animal_id: 1
  });
  const [calcResult, setCalcResult] = useState(null);
  const [calcLoading, setCalcLoading] = useState(false);

  useEffect(() => {
    fetchPredictions();
    fetchAnimals();
    return () => {
      if (imageAbortControllerRef.current) {
        imageAbortControllerRef.current.abort();
      }
    };
  }, [riskFilter]);

  const fetchPredictions = async () => {
    setLoading(true);
    try {
      const params = riskFilter ? { risk: riskFilter } : {};
      const res = await aiAPI.getPredictions(params);
      setPredictions(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const fetchAnimals = async () => {
    try {
      const res = await livestockAPI.getLivestock();
      setAnimals(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.error('Failed to fetch livestock list:', err);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      if (file.size > 10 * 1024 * 1024) {
        setImageError('File size exceeds the 10 MB limit. Please select a smaller photo.');
        return;
      }
      if (imageAbortControllerRef.current) {
        imageAbortControllerRef.current.abort();
      }
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      setImageResult(null);
      setImageError(null);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files?.[0];
    if (file && file.type.startsWith('image/')) {
      if (file.size > 10 * 1024 * 1024) {
        setImageError('File size exceeds the 10 MB limit. Please select a smaller photo.');
        return;
      }
      if (imageAbortControllerRef.current) {
        imageAbortControllerRef.current.abort();
      }
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      setImageResult(null);
      setImageError(null);
    }
  };

  const clearImage = () => {
    if (imageAbortControllerRef.current) {
      imageAbortControllerRef.current.abort();
    }
    setSelectedFile(null);
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    setImageResult(null);
    setImageError(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const handleAnimalSelect = (animalId) => {
    if (imageAbortControllerRef.current) {
      imageAbortControllerRef.current.abort();
    }
    setSelectedAnimalId(animalId);
    setImageResult(null);
    setImageError(null);
    if (animalId) {
      const chosen = animals.find((a) => String(a.animal_id) === String(animalId));
      if (chosen && chosen.species) {
        setSelectedSpecies(chosen.species);
      }
    }
  };

  const handleImageSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setImageError('Please select or drop an image file first.');
      return;
    }

    if (!navigator.onLine) {
      setImageError('Image screening requires an active internet connection to the server.');
      return;
    }

    // Cancel any previous in-flight request
    if (imageAbortControllerRef.current) {
      imageAbortControllerRef.current.abort();
    }
    const abortController = new AbortController();
    imageAbortControllerRef.current = abortController;

    setImageLoading(true);
    setImageError(null);

    const formData = new FormData();
    formData.append('file', selectedFile);
    if (selectedAnimalId) {
      formData.append('animal_id', selectedAnimalId);
    } else {
      formData.append('species', selectedSpecies);
    }
    if (effectiveSpecies.toLowerCase() === 'cow') {
      formData.append('image_mode', cowImageMode);
    }

    try {
      const res = await aiAPI.predictCowImage(formData, { signal: abortController.signal });
      setImageResult(res.data);
    } catch (err) {
      // Ignore cancellations cleanly without treating them as rejection
      if (err.name === 'CanceledError' || err.name === 'AbortError' || err.code === 'ERR_CANCELED') {
        return;
      }
      console.error(err);
      const msg = err.response?.data?.detail || err.message || 'Image screening failed. Ensure the image is valid.';
      setImageError(msg);
    } finally {
      if (imageAbortControllerRef.current === abortController) {
        setImageLoading(false);
      }
    }
  };

  const handleRunStandalone = async (e) => {
    e.preventDefault();
    setCalcLoading(true);
    try {
      const res = await aiAPI.estimateRiskStandalone(calcInput);
      setCalcResult(res.data);
    } catch (err) {
      console.error(err);
      alert('Failed to estimate risk');
    } finally {
      setCalcLoading(false);
    }
  };

  const getClassBadgeTheme = (className) => {
    const norm = (className || '').toLowerCase();
    if (norm === 'healthy' || norm === 'normal-skin') {
      return 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40';
    }
    if (norm === 'foot-and-mouth' || norm === 'coccidiosis' || norm === 'new castle disease' || norm === 'salmonella') {
      return 'bg-rose-500/20 text-rose-300 border-rose-500/40';
    }
    if (norm === 'lumpy' || norm === 'lumpy-skin' || norm === 'unhealthy') {
      return 'bg-amber-500/20 text-amber-300 border-amber-500/40';
    }
    return 'bg-slate-800 text-slate-300 border-slate-700';
  };

  const getBarColor = (className) => {
    const norm = (className || '').toLowerCase();
    if (norm === 'healthy' || norm === 'normal-skin') {
      return 'bg-emerald-500';
    }
    if (norm === 'foot-and-mouth' || norm === 'coccidiosis' || norm === 'new castle disease' || norm === 'salmonella') {
      return 'bg-rose-500';
    }
    if (norm === 'lumpy' || norm === 'lumpy-skin' || norm === 'unhealthy') {
      return 'bg-amber-500';
    }
    return 'bg-cyan-500';
  };

  const selectedAnimal = selectedAnimalId
    ? animals.find((a) => String(a.animal_id) === String(selectedAnimalId))
    : null;
  const effectiveSpecies = selectedAnimal ? selectedAnimal.species : selectedSpecies;
  const isSelectedAnimalUnsupported = selectedAnimal && selectedAnimal.species.toLowerCase() === 'sheep';

  return (
    <div className="space-y-6 pb-12">
      <DisclaimerBanner />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">AI Diagnostic & Screening Analytics</h1>
          <p className="text-xs text-slate-400 font-medium">
            Multi-Species Deep Learning Vision Screening & Tabular Risk Assessment Models
          </p>
        </div>

        {/* Tab Toggle */}
        <div className="flex p-1 bg-slate-900 border border-slate-800 rounded-xl">
          <button
            type="button"
            onClick={() => setActiveTab('image')}
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition ${
              activeTab === 'image'
                ? 'bg-emerald-500 text-slate-950 shadow-sm'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <ImageIcon className="w-3.5 h-3.5" />
            <span>Image Screening (Multi-Species)</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('vitals')}
            className={`flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold transition ${
              activeTab === 'vitals'
                ? 'bg-emerald-500 text-slate-950 shadow-sm'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <Calculator className="w-3.5 h-3.5" />
            <span>Vitals Calculator</span>
          </button>
        </div>
      </div>

      {/* ── IMAGE SCREENING TAB ────────────────────────────────────────── */}
      {activeTab === 'image' && (
        <div className="space-y-6">
          <div className="p-6 rounded-2xl glass-card border border-slate-800 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-2.5 text-emerald-400">
                <div className="p-2 bg-emerald-500/15 rounded-xl border border-emerald-500/30">
                  <ImageIcon className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-white">Livestock Disease Image Screening</h3>
                  <p className="text-[11px] text-slate-400">
                    Species-specific classifiers for <strong className="text-slate-300">Cows</strong>, <strong className="text-slate-300">Buffaloes</strong>, <strong className="text-slate-300">Goats</strong>, and <strong className="text-slate-300">Poultry</strong> screening.
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2 self-start sm:self-auto">
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-[10px] font-mono font-bold bg-cyan-950/80 text-cyan-400 border border-cyan-800/60">
                  Active Species: {effectiveSpecies}
                </span>
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-[10px] font-mono font-bold bg-slate-900 text-slate-300 border border-slate-700">
                  Target: 224×224 RGB
                </span>
              </div>
            </div>

            <form onSubmit={handleImageSubmit} className="space-y-4">
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
                {/* Upload & Drag Drop Area */}
                <div className="lg:col-span-7">
                  <label className="block text-xs font-semibold text-slate-300 mb-2">
                    Upload {effectiveSpecies} Photo (JPG, PNG, WebP — Max 10MB)
                  </label>
                  <div
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={handleDrop}
                    onClick={() => fileInputRef.current?.click()}
                    className={`relative border-2 border-dashed rounded-2xl p-6 text-center cursor-pointer transition-all ${
                      previewUrl
                        ? 'border-emerald-500/50 bg-slate-900/60'
                        : 'border-slate-700/80 hover:border-emerald-500/50 hover:bg-slate-900/40 bg-slate-950/40'
                    }`}
                  >
                    <input
                      ref={fileInputRef}
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      onChange={handleFileChange}
                      className="hidden"
                    />

                    {previewUrl ? (
                      <div className="space-y-3">
                        <div className="relative inline-block max-h-64 rounded-xl overflow-hidden border border-slate-700 shadow-xl">
                          <img
                            src={previewUrl}
                            alt="Selected animal preview"
                            className="max-h-64 w-auto object-contain mx-auto"
                          />
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              clearImage();
                            }}
                            className="absolute top-2 right-2 p-1.5 bg-slate-950/80 hover:bg-rose-600 text-white rounded-lg transition"
                            title="Remove photo"
                          >
                            <X className="w-4 h-4" />
                          </button>
                        </div>
                        <div className="text-xs text-slate-400 font-mono">
                          {selectedFile?.name} ({(selectedFile?.size / 1024).toFixed(1)} KB)
                        </div>
                        <p className="text-[11px] text-emerald-400 font-medium">Click or drag to change image</p>
                      </div>
                    ) : (
                      <div className="py-8 space-y-3">
                        <div className="w-12 h-12 mx-auto rounded-2xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
                          <Upload className="w-6 h-6" />
                        </div>
                        <div>
                          <p className="text-sm font-bold text-white">Click to upload or drag & drop</p>
                          <p className="text-xs text-slate-400 mt-1">High-resolution skin, lesion, mouth, or flock photo</p>
                        </div>
                        <span className="inline-block px-3 py-1 bg-slate-800/80 text-slate-400 rounded-lg text-[10px] font-mono">
                          Input will be auto-processed to 224 × 224 RGB
                        </span>
                      </div>
                    )}
                  </div>
                </div>

                {/* Species Selector, Animal Assignment & Actions */}
                <div className="lg:col-span-5 space-y-4">
                  {/* Animal Selection Dropdown */}
                  <div className="bg-slate-900/60 p-4 rounded-xl border border-slate-800 space-y-3">
                    <label className="block text-xs font-semibold text-slate-300">
                      Associated Animal Record (Optional)
                    </label>
                    <select
                      value={selectedAnimalId}
                      onChange={(e) => handleAnimalSelect(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-xs text-white outline-none focus:border-emerald-500"
                    >
                      <option value="">-- No specific animal (Standalone Screening) --</option>
                      {animals.map((a) => (
                        <option key={a.animal_id} value={a.animal_id}>
                          {a.tag_number} ({a.species} - {a.breed}) [{a.farm_name || `Farm #${a.farm_id}`}]
                        </option>
                      ))}
                    </select>
                    {selectedAnimal ? (
                      <p className="text-[11px] text-cyan-400">
                        Linked to {selectedAnimal.tag_number}. Species is strictly derived from the verified database record (<strong className="font-semibold text-white">{selectedAnimal.species}</strong>).
                      </p>
                    ) : (
                      <p className="text-[11px] text-slate-400">
                        Without an animal record, image screening operates standalone. Use this mode for general assessments and flock/poultry screening.
                      </p>
                    )}
                  </div>

                  {/* Species Selector (Editable only in standalone mode; locked when animal record is linked) */}
                  <div className="bg-slate-900/60 p-4 rounded-xl border border-slate-800 space-y-3">
                    <div className="flex items-center justify-between">
                      <label className="block text-xs font-semibold text-slate-300">
                        Target Livestock Species
                      </label>
                      {selectedAnimal && (
                        <span className="text-[10px] font-mono text-slate-400 uppercase bg-slate-950 px-2 py-0.5 rounded border border-slate-800">
                          Locked by animal record
                        </span>
                      )}
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                      {['Cow', 'Buffalo', 'Goat', 'Poultry'].map((sp) => {
                        const isSelected = effectiveSpecies.toLowerCase() === sp.toLowerCase();
                        const isDisabled = Boolean(selectedAnimal);
                        return (
                          <button
                            key={sp}
                            type="button"
                            disabled={isDisabled}
                            onClick={() => {
                              setSelectedSpecies(sp);
                              setImageResult(null);
                              setImageError(null);
                            }}
                            className={`py-2 px-3 rounded-xl text-xs font-bold transition flex flex-col items-center justify-center gap-1 border ${
                              isSelected
                                ? 'bg-emerald-500 text-slate-950 border-emerald-400 shadow-sm'
                                : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700 hover:text-white'
                            } ${isDisabled && !isSelected ? 'opacity-40 cursor-not-allowed' : ''}`}
                          >
                            <span>{sp}</span>
                          </button>
                        );
                      })}
                    </div>

                    {effectiveSpecies.toLowerCase() === 'cow' && (
                      <div className="pt-2 border-t border-slate-800/80 space-y-2">
                        <div className="flex items-center justify-between">
                          <label className="block text-xs font-semibold text-slate-300">
                            Cow Photo Capture Mode
                          </label>
                          <span className="text-[10px] font-mono text-cyan-400">
                            {cowImageMode === 'whole_animal' ? 'YOLO Verified' : 'Direct Classifier'}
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

                    {effectiveSpecies.toLowerCase() === 'poultry' && (
                      <p className="text-[11px] text-cyan-300/90 leading-relaxed bg-cyan-950/30 border border-cyan-800/40 rounded-lg p-2.5">
                        <strong className="text-cyan-200">Standalone Poultry Mode:</strong> Evaluates for Coccidiosis, Healthy, New Castle Disease, and Salmonella. Poultry is not stored in animal database tables.
                      </p>
                    )}

                    {effectiveSpecies.toLowerCase() === 'goat' && (
                      <p className="text-[11px] text-amber-300/90 leading-relaxed bg-amber-950/30 border border-amber-800/40 rounded-lg p-2.5">
                        <strong className="text-amber-200">Goat Advisory:</strong> Classifier trained on curated benchmark data (61.9% accuracy). Treat results as screening indicators only.
                      </p>
                    )}
                  </div>

                  {isSelectedAnimalUnsupported && (
                    <div className="p-3 bg-rose-950/60 border border-rose-500/40 rounded-xl text-rose-300 text-xs flex items-center gap-2">
                      <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
                      <span>The selected animal is a Sheep. Image disease classification is not currently supported for Sheep.</span>
                    </div>
                  )}

                  {imageError && (
                    <div className="p-3 bg-rose-950/60 border border-rose-500/40 rounded-xl text-rose-300 text-xs flex items-center gap-2">
                      <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
                      <span>{imageError}</span>
                    </div>
                  )}

                  {!navigator.onLine && (
                    <div className="p-3 bg-amber-950/60 border border-amber-500/40 rounded-xl text-amber-300 text-xs flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
                      <span>Image inference requires an active online connection to the server.</span>
                    </div>
                  )}

                  <div className="flex gap-2 pt-2">
                    <button
                      type="submit"
                      disabled={!selectedFile || imageLoading || !navigator.onLine || isSelectedAnimalUnsupported}
                      className="flex-1 py-3 px-4 bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 disabled:cursor-not-allowed text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center justify-center gap-2 transition"
                    >
                      {imageLoading ? (
                        <>
                          <RefreshCw className="w-4 h-4 animate-spin" />
                          <span>Screening with {effectiveSpecies} Model...</span>
                        </>
                      ) : (
                        <>
                          <Cpu className="w-4 h-4" />
                          <span>Run {effectiveSpecies} Disease Screening</span>
                        </>
                      )}
                    </button>

                    {selectedFile && (
                      <button
                        type="button"
                        onClick={clearImage}
                        className="py-3 px-3 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-xs font-semibold transition"
                      >
                        Reset
                      </button>
                    )}
                  </div>
                </div>
              </div>
            </form>

            {/* SCREENING RESULT CARD */}
            {imageResult && (
              <div className="mt-6 p-6 rounded-2xl bg-slate-900/90 border border-slate-700 space-y-5">
                {/* REJECTED / NO ANIMAL DETECTED STATE */}
                {imageResult.status === 'rejected' ? (
                  <div className="space-y-4">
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
                            {imageResult.message || 'The uploaded image did not meet validation criteria for screening.'}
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
                  </div>
                ) : imageResult.status === 'verification_unavailable' ? (
                  /* VERIFICATION UNAVAILABLE STATE */
                  <div className="space-y-4">
                    <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                      <div>
                        <span className="text-[10px] font-mono uppercase text-slate-400 block font-bold">Service Status</span>
                        <span className="inline-block mt-1 px-3 py-1 rounded-full text-xs font-black uppercase tracking-wider bg-amber-500/20 text-amber-300 border border-amber-500/40">
                          Verification Unavailable
                        </span>
                      </div>
                    </div>
                    <div className="bg-amber-950/60 border border-amber-500/40 rounded-xl p-4 text-xs flex items-start gap-2.5">
                      <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                      <div className="space-y-1">
                        <p className="font-bold text-amber-300">Service Temporarily Unavailable</p>
                        <p className="text-amber-200/90 text-[11px] leading-relaxed">
                          {imageResult.message || 'Species verification is temporarily unavailable. The system fails closed to protect clinical integrity.'}
                        </p>
                      </div>
                    </div>
                  </div>
                ) : (
                  /* SUCCESSFUL PREDICTION STATE */
                  <>
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-4">
                      <div>
                        <span className="text-[10px] font-mono uppercase font-bold text-slate-400 tracking-wider">
                          Model Classification Result
                        </span>
                        <div className="flex flex-wrap items-center gap-3 mt-1">
                          <span className={`px-3 py-1 rounded-full text-xs font-black uppercase tracking-wider border ${getClassBadgeTheme(imageResult.predicted_class)}`}>
                            {String(imageResult.predicted_class || 'Unknown').replace('-', ' ')}
                          </span>
                          <span className="text-white font-bold text-sm">
                            Confidence: <strong className="text-emerald-400">{imageResult.confidence}%</strong>
                          </span>
                          <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold bg-cyan-950 text-cyan-300 border border-cyan-800/60">
                            Species: {imageResult.species || effectiveSpecies}
                          </span>
                        </div>
                      </div>

                      <div className="text-left sm:text-right space-y-1">
                        {imageResult.tag_number ? (
                          <div>
                            <span className="text-[10px] font-mono text-slate-400 uppercase">Associated Animal</span>
                            <div className="font-mono font-bold text-cyan-400 text-sm">
                              Tag: {imageResult.tag_number}
                            </div>
                          </div>
                        ) : (
                          <div className="inline-block px-2 py-1 rounded bg-slate-800 text-slate-400 text-[10px] font-mono">
                            Standalone Screening
                          </div>
                        )}
                        <div className="text-[10px] font-mono text-slate-500">
                          Model: {imageResult.model_version || 'Default'}
                        </div>
                      </div>
                    </div>

                    {/* Species Verification Notice */}
                    {imageResult.species_verified === false && (
                      <div className="bg-cyan-950/40 border border-cyan-500/40 rounded-xl p-3 text-xs text-cyan-200 flex items-start gap-2.5">
                        <AlertCircle className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
                        <div className="space-y-0.5">
                          <p className="font-bold text-cyan-300">
                            {imageResult.image_mode === 'lesion_closeup' ? 'Close-Up Image Screening Notice' : 'Species-Conditioned Classification Notice'}
                          </p>
                          <p className="text-[11px] text-cyan-200/90 leading-relaxed">
                            {imageResult.disclaimer || 'The selected species has not been independently verified from the image. This result is a species-conditioned image classification, not a confirmed diagnosis.'}
                          </p>
                        </div>
                      </div>
                    )}

                    {imageResult.species_verified === true && (
                      <div className="bg-emerald-950/40 border border-emerald-500/40 rounded-xl p-3 text-xs text-emerald-200 flex items-center gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                        <span className="text-[11px] text-emerald-300">
                          Species verified as Cow via object detection ({imageResult.cow_confidence}% confidence).
                        </span>
                      </div>
                    )}

                    {/* Score breakdown bars for all model-predicted classes */}
                    {imageResult.scores_percentage && Object.keys(imageResult.scores_percentage).length > 0 && (
                      <div className="space-y-3">
                        <span className="text-xs font-bold text-slate-300">Model Scores Breakdown:</span>
                        <div className="space-y-2 text-xs">
                          {Object.entries(imageResult.scores_percentage).map(([cName, pct]) => {
                            const numericPct = typeof pct === 'number' ? pct : 0;
                            return (
                              <div key={cName} className="space-y-1">
                                <div className="flex justify-between font-mono text-xs text-slate-300">
                                  <span className="capitalize font-semibold">{cName.replace('-', ' ')}</span>
                                  <span className="font-bold">{numericPct.toFixed(2)}%</span>
                                </div>
                                <div className="w-full bg-slate-950 rounded-full h-2.5 overflow-hidden border border-slate-800">
                                  <div
                                    className={`h-full rounded-full transition-all duration-500 ${getBarColor(cName)}`}
                                    style={{ width: `${Math.min(100, Math.max(0, numericPct))}%` }}
                                  />
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    )}

                    {/* Warning and Disclaimer Notice */}
                    {imageResult.warning && (
                      <div className="bg-amber-950/40 border border-amber-500/40 rounded-xl p-3.5 text-xs text-amber-200 flex items-start gap-3">
                        <ShieldAlert className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
                        <div className="space-y-1">
                          <p className="font-bold text-amber-400">Veterinary Screening Notice</p>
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
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* ── VITALS CALCULATOR TAB ─────────────────────────────────────── */}
      {activeTab === 'vitals' && (
        <div className="p-6 rounded-2xl glass-card border border-slate-800 space-y-4">
          <div className="flex items-center gap-2 text-emerald-400">
            <Calculator className="w-5 h-5" />
            <h3 className="text-base font-bold text-white">Interactive AI Risk Estimator Calculator</h3>
          </div>

          <form onSubmit={handleRunStandalone} className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Body Temp (°C)</label>
              <input
                type="number" step="0.1" required value={calcInput.body_temperature}
                onChange={(e) => setCalcInput({...calcInput, body_temperature: parseFloat(e.target.value)})}
                className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Heart Rate (BPM)</label>
              <input
                type="number" required value={calcInput.heart_rate}
                onChange={(e) => setCalcInput({...calcInput, heart_rate: parseInt(e.target.value)})}
                className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
              />
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Activity Level</label>
              <select
                value={calcInput.activity_level}
                onChange={(e) => setCalcInput({...calcInput, activity_level: e.target.value})}
                className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
              >
                <option value="LOW">LOW</option>
                <option value="NORMAL">NORMAL</option>
                <option value="HIGH">HIGH</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Food Intake (kg)</label>
              <input
                type="number" step="0.5" required value={calcInput.food_intake}
                onChange={(e) => setCalcInput({...calcInput, food_intake: parseFloat(e.target.value)})}
                className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
              />
            </div>
            <div className="col-span-2 md:col-span-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pt-2">
              <div>
                <button
                  type="submit" disabled={calcLoading || !navigator.onLine}
                  className="px-5 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed transition"
                >
                  <Cpu className="w-4 h-4" />
                  <span>{calcLoading ? 'Evaluating ML Model...' : 'Calculate AI Disease Risk'}</span>
                </button>
                {!navigator.onLine && (
                  <p className="text-[11px] text-amber-400 font-medium mt-1">
                    * Live standalone ML model calculation requires an internet connection to the server. Historical predictions remain available offline below.
                  </p>
                )}
              </div>

              {calcResult && (
                <div className="flex items-center gap-3 text-xs">
                  <Badge text={calcResult.predicted_risk} />
                  <span className="font-bold text-white">Score: <strong className="text-emerald-400">{calcResult.risk_score}%</strong></span>
                  <span className="text-slate-300 font-semibold">{calcResult.possible_condition}</span>
                </div>
              )}
            </div>
          </form>
        </div>
      )}

      {/* Historical Structured Predictions Table */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-white">Structured Vitals Prediction History</h2>
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-xs text-slate-300 outline-none"
          >
            <option value="">All Risk Levels</option>
            <option value="HIGH">HIGH Risk Only</option>
            <option value="MEDIUM">MEDIUM Risk Only</option>
            <option value="LOW">LOW Risk Only</option>
          </select>
        </div>

        <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
          {loading ? (
            <div className="text-center py-12 text-slate-400 text-sm">Loading AI predictions...</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-900 text-slate-400 uppercase font-mono text-[10px] border-b border-slate-800">
                  <tr>
                    <th className="py-3.5 px-4">Prediction Time</th>
                    <th className="py-3.5 px-4">Animal Tag</th>
                    <th className="py-3.5 px-4">Predicted Risk Level</th>
                    <th className="py-3.5 px-4">Risk Probability Score</th>
                    <th className="py-3.5 px-4">Evaluated Condition</th>
                    <th className="py-3.5 px-4">Model Version</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {predictions.map((p) => (
                    <tr key={p.prediction_id} className="hover:bg-slate-800/40 transition">
                      <td className="py-3.5 px-4 font-mono text-slate-400">{new Date(p.prediction_timestamp).toLocaleString()}</td>
                      <td className="py-3.5 px-4 font-bold text-white font-mono">{p.tag_number}</td>
                      <td className="py-3.5 px-4"><Badge text={p.predicted_risk} /></td>
                      <td className="py-3.5 px-4 font-bold text-emerald-400 font-mono">{p.risk_score}%</td>
                      <td className="py-3.5 px-4 font-semibold text-slate-200">{p.possible_condition}</td>
                      <td className="py-3.5 px-4 font-mono text-slate-500">{p.model_version}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AIPredictionsPage;
