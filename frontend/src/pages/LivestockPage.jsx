import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { livestockAPI, farmsAPI } from '../services/api';
import Badge from '../components/Badge';
import { Binary, Plus, Search, Filter, ChevronRight, Eye } from 'lucide-react';

const LivestockPage = () => {
  const [livestock, setLivestock] = useState([]);
  const [farms, setFarms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [speciesFilter, setSpeciesFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [showModal, setShowModal] = useState(false);

  const [newAnimal, setNewAnimal] = useState({
    farm_id: '',
    tag_number: '',
    species: 'Cow',
    breed: '',
    gender: 'Female',
    date_of_birth: '2022-01-01',
    current_weight: 450.0,
    status: 'Healthy',
    acquisition_date: '2022-02-01'
  });

  useEffect(() => {
    fetchFarms();
    fetchLivestock();
  }, [search, speciesFilter, statusFilter]);

  const fetchFarms = async () => {
    try {
      const res = await farmsAPI.getFarms();
      setFarms(res.data);
      if (res.data.length > 0 && !newAnimal.farm_id) {
        setNewAnimal((prev) => ({ ...prev, farm_id: res.data[0].farm_id }));
      }
    } catch (err) {
      console.error(err);
    }
  };

  const fetchLivestock = async () => {
    setLoading(true);
    try {
      const params = {};
      if (search) params.search = search;
      if (speciesFilter) params.species = speciesFilter;
      if (statusFilter) params.status = statusFilter;
      const res = await livestockAPI.getLivestock(params);
      setLivestock(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateAnimal = async (e) => {
    e.preventDefault();
    try {
      await livestockAPI.createLivestock(newAnimal);
      setShowModal(false);
      setNewAnimal({
        farm_id: farms[0]?.farm_id || '',
        tag_number: '',
        species: 'Cow',
        breed: '',
        gender: 'Female',
        date_of_birth: '2022-01-01',
        current_weight: 450.0,
        status: 'Healthy',
        acquisition_date: '2022-02-01'
      });
      fetchLivestock();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to register animal');
    }
  };

  return (
    <div className="space-y-6 pb-12">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white tracking-tight">Livestock Registry</h1>
          <p className="text-xs text-slate-400 font-medium">Master Animal Health & Bio-ID Catalog</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl shadow-glow-emerald flex items-center gap-2 text-sm transition"
        >
          <Plus className="w-4 h-4" />
          <span>Register New Animal</span>
        </button>
      </div>

      {/* Filter Bar */}
      <div className="p-4 rounded-2xl glass-card border border-slate-800 flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Ear Tag Number or Breed..."
            className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 pl-10 pr-4 text-sm text-white placeholder-slate-500 outline-none"
          />
        </div>

        <div className="flex gap-3">
          <select
            value={speciesFilter}
            onChange={(e) => setSpeciesFilter(e.target.value)}
            className="bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-xs text-slate-300 outline-none"
          >
            <option value="">All Species</option>
            <option value="Cow">Cow</option>
            <option value="Buffalo">Buffalo</option>
            <option value="Goat">Goat</option>
            <option value="Sheep">Sheep</option>
            <option value="Poultry">Poultry</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-xs text-slate-300 outline-none"
          >
            <option value="">All Health Statuses</option>
            <option value="Healthy">Healthy</option>
            <option value="Under Observation">Under Observation</option>
            <option value="Sick">Sick</option>
            <option value="Recovered">Recovered</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="rounded-2xl glass-panel border border-slate-800 overflow-hidden">
        {loading ? (
          <div className="text-center py-12 text-slate-400 text-sm">Loading animals...</div>
        ) : livestock.length === 0 ? (
          <div className="text-center py-12 text-slate-500 text-sm">No animals found matching criteria.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-900/90 text-slate-400 uppercase font-mono text-[10px] border-b border-slate-800">
                <tr>
                  <th className="py-3.5 px-4">Tag Number</th>
                  <th className="py-3.5 px-4">Species</th>
                  <th className="py-3.5 px-4">Breed</th>
                  <th className="py-3.5 px-4">Gender</th>
                  <th className="py-3.5 px-4">Farm</th>
                  <th className="py-3.5 px-4">Weight (kg)</th>
                  <th className="py-3.5 px-4">Health Status</th>
                  <th className="py-3.5 px-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {livestock.map((animal) => (
                  <tr key={animal.animal_id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3.5 px-4 font-bold text-white font-mono">{animal.tag_number}</td>
                    <td className="py-3.5 px-4">{animal.species}</td>
                    <td className="py-3.5 px-4">{animal.breed}</td>
                    <td className="py-3.5 px-4">{animal.gender}</td>
                    <td className="py-3.5 px-4 text-slate-400">{animal.farm_name}</td>
                    <td className="py-3.5 px-4 font-semibold text-slate-200">{animal.current_weight} kg</td>
                    <td className="py-3.5 px-4">
                      <Badge text={animal.status} />
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      <Link
                        to={`/livestock/${animal.animal_id}`}
                        className="inline-flex items-center gap-1 text-emerald-400 hover:text-emerald-300 font-semibold text-xs"
                      >
                        <Eye className="w-3.5 h-3.5" /> View Details
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 max-w-lg w-full space-y-4 max-h-[90vh] overflow-y-auto">
            <h3 className="text-lg font-bold text-white">Register New Livestock Animal</h3>
            <form onSubmit={handleCreateAnimal} className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Tag Number (Unique UK)</label>
                  <input
                    type="text" required value={newAnimal.tag_number}
                    onChange={(e) => setNewAnimal({...newAnimal, tag_number: e.target.value})}
                    placeholder="COW-401"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none font-mono"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Farm</label>
                  <select
                    value={newAnimal.farm_id}
                    onChange={(e) => setNewAnimal({...newAnimal, farm_id: parseInt(e.target.value)})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  >
                    {farms.map((f) => (
                      <option key={f.farm_id} value={f.farm_id}>{f.farm_name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Species</label>
                  <select
                    value={newAnimal.species}
                    onChange={(e) => setNewAnimal({...newAnimal, species: e.target.value})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  >
                    <option value="Cow">Cow</option>
                    <option value="Buffalo">Buffalo</option>
                    <option value="Goat">Goat</option>
                    <option value="Sheep">Sheep</option>
                    <option value="Poultry">Poultry</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Breed</label>
                  <input
                    type="text" required value={newAnimal.breed}
                    onChange={(e) => setNewAnimal({...newAnimal, breed: e.target.value})}
                    placeholder="Holstein Friesian"
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Gender</label>
                  <select
                    value={newAnimal.gender}
                    onChange={(e) => setNewAnimal({...newAnimal, gender: e.target.value})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  >
                    <option value="Female">Female</option>
                    <option value="Male">Male</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Current Weight (kg)</label>
                  <input
                    type="number" step="0.5" required value={newAnimal.current_weight}
                    onChange={(e) => setNewAnimal({...newAnimal, current_weight: parseFloat(e.target.value)})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Date of Birth</label>
                  <input
                    type="date" required value={newAnimal.date_of_birth}
                    onChange={(e) => setNewAnimal({...newAnimal, date_of_birth: e.target.value})}
                    className="w-full bg-slate-950 border border-slate-700 rounded-xl py-2 px-3 text-white outline-none"
                  />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Acquisition Date</label>
                  <input
                    type="date" required value={newAnimal.acquisition_date}
                    onChange={(e) => setNewAnimal({...newAnimal, acquisition_date: e.target.value})}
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
                  Register Animal
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default LivestockPage;
