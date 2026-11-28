import React, { useEffect, useState } from 'react';
import { farmsAPI } from '../services/api';
import { Building2, Plus, MapPin, Binary, User, Calendar, CheckCircle2 } from 'lucide-react';

const FarmsPage = () => {
  const [farms, setFarms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [newFarm, setNewFarm] = useState({
    farm_name: '',
    location: '',
    city: '',
    state: '',
    total_area: 20.0
  });

  useEffect(() => {
    fetchFarms();
  }, []);

  const fetchFarms = async () => {
    try {
      const res = await farmsAPI.getFarms();
      setFarms(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateFarm = async (e) => {
    e.preventDefault();
    try {
      await farmsAPI.createFarm(newFarm);
      setShowModal(false);
      setNewFarm({ farm_name: '', location: '', city: '', state: '', total_area: 20.0 });
      fetchFarms();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to create farm');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Farm Directory</h1>
          <p className="text-xs text-slate-400 font-medium">Registered Agricultural Properties & Facilities</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center gap-2 text-sm transition"
        >
          <Plus className="w-4 h-4" />
          <span>Register New Farm</span>
        </button>
      </div>

      {loading ? (
        <div className="text-center py-12 text-slate-400 text-sm">Loading farms data...</div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {farms.map((f) => (
            <div key={f.farm_id} className="p-6 rounded-2xl glass-card border border-slate-800 space-y-4">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-lg font-bold text-white">{f.farm_name}</h3>
                  <div className="text-xs text-slate-400 flex items-center gap-1 mt-1">
                    <MapPin className="w-3.5 h-3.5 text-emerald-400" />
                    <span>{f.city}, {f.state}</span>
                  </div>
                </div>
                <div className="p-2.5 bg-emerald-500/10 rounded-xl text-emerald-400">
                  <Building2 className="w-5 h-5" />
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 grid grid-cols-2 gap-3 text-xs">
                <div>
                  <span className="text-slate-500 block uppercase font-mono text-[10px]">Owner</span>
                  <span className="font-semibold text-slate-200">{f.farmer_name}</span>
                </div>
                <div>
                  <span className="text-slate-500 block uppercase font-mono text-[10px]">Total Area</span>
                  <span className="font-semibold text-slate-200">{f.total_area} Acres</span>
                </div>
                <div>
                  <span className="text-slate-500 block uppercase font-mono text-[10px]">Registered Livestock</span>
                  <span className="font-bold text-emerald-400 text-sm">{f.livestock_count} Animals</span>
                </div>
                <div>
                  <span className="text-slate-500 block uppercase font-mono text-[10px]">Location</span>
                  <span className="font-semibold text-slate-300 truncate block">{f.location}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 max-w-md w-full space-y-4">
            <h3 className="text-lg font-bold text-white">Register New Farm</h3>
            <form onSubmit={handleCreateFarm} className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Farm Name</label>
                <input
                  type="text" required value={newFarm.farm_name}
                  onChange={(e) => setNewFarm({...newFarm, farm_name: e.target.value})}
                  placeholder="Green Valley Farm"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                />
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Street Address / Landmark</label>
                <input
                  type="text" required value={newFarm.location}
                  onChange={(e) => setNewFarm({...newFarm, location: e.target.value})}
                  placeholder="NH-48 Sector 12"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">City</label>
                  <input
                    type="text" required value={newFarm.city}
                    onChange={(e) => setNewFarm({...newFarm, city: e.target.value})}
                    placeholder="Anand"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">State</label>
                  <input
                    type="text" required value={newFarm.state}
                    onChange={(e) => setNewFarm({...newFarm, state: e.target.value})}
                    placeholder="Gujarat"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
              </div>
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Total Area (Acres)</label>
                <input
                  type="number" step="0.1" required value={newFarm.total_area}
                  onChange={(e) => setNewFarm({...newFarm, total_area: parseFloat(e.target.value)})}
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
                  Create Farm
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default FarmsPage;
