import axios from 'axios';
import { db } from './db';
import { syncManager, generateUUID } from './offlineSync';

const API_BASE_URL = 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Inject Authorization Bearer Token on requests if logged in
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Global response interceptor for 401 unauth redirect
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
    }
    return Promise.reject(error);
  }
);

const isNetworkError = (error) => {
  return !error.response && (error.code === 'ERR_NETWORK' || !navigator.onLine);
};

export const authAPI = {
  login: (credentials) => api.post('/auth/login', credentials),
  register: (userData) => api.post('/auth/register', userData),
  getMe: () => api.get('/auth/me'),
};

export const farmsAPI = {
  getFarms: async () => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/farms');
        if (Array.isArray(res.data)) {
          await db.farms.bulkPut(res.data);
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }
    const cached = await db.farms.toArray();
    return { data: cached, _isOffline: true };
  },

  createFarm: async (farmData) => {
    const res = await api.post('/farms', farmData);
    if (res.data) {
      await db.farms.put(res.data);
    }
    return res;
  },

  getFarmById: async (id) => {
    if (navigator.onLine) {
      try {
        const res = await api.get(`/farms/${id}`);
        if (res.data) await db.farms.put(res.data);
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }
    const cached = await db.farms.where('farm_id').equals(Number(id)).first();
    if (cached) return { data: cached, _isOffline: true };
    throw new Error('Farm not found in offline cache');
  },
};

export const livestockAPI = {
  getLivestock: async (params = {}) => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/livestock', { params });
        if (Array.isArray(res.data)) {
          // Cache server records in Dexie
          for (const item of res.data) {
            await db.livestock.put({
              ...item,
              local_id: item.local_id || String(item.animal_id),
              _syncStatus: 'synced'
            });
          }
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    // Read from Dexie with local filtering
    let collection = db.livestock;
    let list = await collection.toArray();

    if (params.search) {
      const q = params.search.toLowerCase();
      list = list.filter(
        (a) => (a.tag_number && a.tag_number.toLowerCase().includes(q)) ||
               (a.breed && a.breed.toLowerCase().includes(q))
      );
    }
    if (params.species) {
      list = list.filter((a) => a.species === params.species);
    }
    if (params.status) {
      list = list.filter((a) => a.status === params.status);
    }
    if (params.farm_id) {
      list = list.filter((a) => a.farm_id === Number(params.farm_id));
    }

    return { data: list, _isOffline: true };
  },

  createLivestock: async (data) => {
    if (navigator.onLine) {
      try {
        const res = await api.post('/livestock', data);
        if (res.data) {
          await db.livestock.put({
            ...res.data,
            local_id: String(res.data.animal_id),
            _syncStatus: 'synced'
          });
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    // Offline registration — validate farm_id before queuing
    const farmId = Number(data.farm_id);
    if (!farmId) {
      throw new Error('farm_id is required to register livestock. Please select a farm.');
    }

    const tempId = `local_${generateUUID()}`;
    const farm = await db.farms.where('farm_id').equals(farmId).first();

    const localRecord = {
      local_id: tempId,
      animal_id: tempId,
      farm_id: farmId,
      farm_name: farm?.farm_name || 'My Farm',
      tag_number: data.tag_number,
      species: data.species,
      breed: data.breed,
      gender: data.gender,
      date_of_birth: data.date_of_birth,
      current_weight: Number(data.current_weight),
      status: data.status || 'Healthy',
      acquisition_date: data.acquisition_date,
      created_at: new Date().toISOString(),
      _syncStatus: 'pending'
    };

    await db.livestock.put(localRecord);
    // Always include numeric farm_id in the sync payload so the backend validator passes
    await syncManager.queueMutation({
      entity_type: 'livestock',
      action: 'create',
      payload: { ...data, farm_id: farmId },
      client_uuid: tempId,
      farm_id: farmId
    });

    return { data: localRecord, _isOffline: true };
  },

  getLivestockById: async (id) => {
    if (navigator.onLine) {
      try {
        const res = await api.get(`/livestock/${id}`);
        if (res.data) {
          await db.livestock.put({
            ...res.data,
            local_id: String(res.data.animal_id),
            _syncStatus: 'synced'
          });
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    const cached = await db.livestock
      .filter((a) => String(a.animal_id) === String(id) || a.local_id === String(id))
      .first();

    if (cached) return { data: cached, _isOffline: true };
    throw new Error('Animal not found in offline cache');
  },

  updateLivestock: async (id, data) => {
    if (navigator.onLine) {
      try {
        const res = await api.put(`/livestock/${id}`, data);
        if (res.data) {
          await db.livestock.put({
            ...res.data,
            local_id: String(res.data.animal_id),
            _syncStatus: 'synced'
          });
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    // Offline update
    const existing = await db.livestock
      .filter((a) => String(a.animal_id) === String(id))
      .first();

    if (!existing) throw new Error('Animal not found to update offline');

    const updated = {
      ...existing,
      ...data,
      _syncStatus: 'pending'
    };
    await db.livestock.put(updated);
    await syncManager.queueMutation({
      entity_type: 'livestock',
      action: 'update',
      payload: { animal_id: id, ...data },
      client_uuid: String(id)
    });

    return { data: updated, _isOffline: true };
  },

  deleteLivestock: (id) => api.delete(`/livestock/${id}`),
};

export const healthRecordsAPI = {
  getHealthRecords: async (params = {}) => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/health-records', { params });
        if (Array.isArray(res.data)) {
          for (const item of res.data) {
            await db.healthRecords.put({
              ...item,
              local_id: String(item.health_record_id),
              _syncStatus: 'synced'
            });
          }
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    let list = await db.healthRecords.toArray();
    if (params.animal_id) {
      list = list.filter((r) => String(r.animal_id) === String(params.animal_id));
    }
    list.sort((a, b) => new Date(b.recorded_at) - new Date(a.recorded_at));
    return { data: list, _isOffline: true };
  },

  createHealthRecord: async (data) => {
    if (navigator.onLine) {
      try {
        const res = await api.post('/health-records', data);
        if (res.data?.health_record) {
          await db.healthRecords.put({
            ...res.data.health_record,
            local_id: String(res.data.health_record.health_record_id),
            _syncStatus: 'synced'
          });
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    // Offline creation — store the animal_id as-is (may be a temp local_ ID)
    const tempId = `local_hr_${generateUUID()}`;
    const animal = await db.livestock
      .filter((a) => String(a.animal_id) === String(data.animal_id))
      .first();

    const localRecord = {
      local_id: tempId,
      health_record_id: tempId,
      animal_id: data.animal_id,
      tag_number: animal?.tag_number || 'Unknown',
      recorded_at: new Date().toISOString(),
      body_temperature: Number(data.body_temperature),
      heart_rate: Number(data.heart_rate),
      activity_level: data.activity_level,
      food_intake: Number(data.food_intake),
      water_intake: Number(data.water_intake),
      weight: Number(data.weight),
      symptoms: data.symptoms || '',
      notes: data.notes || '',
      _syncStatus: 'pending'
    };

    await db.healthRecords.put(localRecord);

    if (animal) {
      await db.livestock.update(animal.local_id, { current_weight: Number(data.weight) });
    }

    // Preserve the animal_id exactly as given — the sync engine will resolve
    // local_ temp IDs to real server IDs via id_mappings before sending child records
    await syncManager.queueMutation({
      entity_type: 'health_record',
      action: 'create',
      payload: { ...data, animal_id: String(data.animal_id) },
      client_uuid: tempId
    });

    return {
      data: {
        health_record: localRecord,
        ai_prediction: {
          prediction_id: 'pending',
          predicted_risk: 'PENDING_SYNC',
          risk_score: 0.0,
          possible_condition: 'Risk estimation will run when synchronized',
          disclaimer: 'AI disease risk estimation will evaluate vitals once connected to server.'
        },
        alert_created: false
      },
      _isOffline: true
    };
  },
};

export const feedingAPI = {
  getFeedingRecords: async (params = {}) => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/feeding-records', { params });
        if (Array.isArray(res.data)) {
          for (const item of res.data) {
            await db.feedingRecords.put({
              ...item,
              local_id: String(item.feeding_id),
              _syncStatus: 'synced'
            });
          }
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    let list = await db.feedingRecords.toArray();
    if (params.animal_id) {
      list = list.filter((r) => String(r.animal_id) === String(params.animal_id));
    }
    list.sort((a, b) => new Date(b.feeding_time) - new Date(a.feeding_time));
    return { data: list, _isOffline: true };
  },

  createFeedingRecord: async (data) => {
    if (navigator.onLine) {
      try {
        const res = await api.post('/feeding-records', data);
        if (res.data) {
          await db.feedingRecords.put({
            ...res.data,
            local_id: String(res.data.feeding_id),
            _syncStatus: 'synced'
          });
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    const tempId = `local_feed_${generateUUID()}`;
    const animal = await db.livestock
      .filter((a) => String(a.animal_id) === String(data.animal_id))
      .first();

    const localRecord = {
      local_id: tempId,
      feeding_id: tempId,
      animal_id: data.animal_id,
      tag_number: animal?.tag_number || 'Unknown',
      feeding_time: new Date().toISOString(),
      feed_type: data.feed_type,
      quantity: Number(data.quantity),
      water_quantity: Number(data.water_quantity || 0),
      notes: data.notes || '',
      _syncStatus: 'pending'
    };

    await db.feedingRecords.put(localRecord);
    // Preserve the animal_id exactly — sync engine resolves local_ IDs via id_mappings
    await syncManager.queueMutation({
      entity_type: 'feeding_record',
      action: 'create',
      payload: { ...data, animal_id: String(data.animal_id) },
      client_uuid: tempId
    });

    return { data: localRecord, _isOffline: true };
  },
};

export const diseasesAPI = {
  getDiseases: async () => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/diseases');
        if (Array.isArray(res.data)) {
          await db.diseases.bulkPut(res.data);
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }
    const cached = await db.diseases.toArray();
    return { data: cached, _isOffline: true };
  },

  getDiseaseHistory: async (params = {}) => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/disease-history', { params });
        if (Array.isArray(res.data)) {
          for (const item of res.data) {
            await db.diseaseHistory.put({
              ...item,
              local_id: String(item.history_id),
              _syncStatus: 'synced'
            });
          }
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    let list = await db.diseaseHistory.toArray();
    if (params.animal_id) {
      list = list.filter((r) => String(r.animal_id) === String(params.animal_id));
    }
    list.sort((a, b) => new Date(b.diagnosis_date) - new Date(a.diagnosis_date));
    return { data: list, _isOffline: true };
  },

  createDiseaseHistory: async (data) => {
    if (navigator.onLine) {
      try {
        const res = await api.post('/disease-history', data);
        if (res.data) {
          await db.diseaseHistory.put({
            ...res.data,
            local_id: String(res.data.history_id),
            _syncStatus: 'synced'
          });
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    const tempId = `local_dh_${generateUUID()}`;
    const disease = await db.diseases.where('disease_id').equals(Number(data.disease_id)).first();
    const animal = await db.livestock
      .filter((a) => String(a.animal_id) === String(data.animal_id))
      .first();

    const localRecord = {
      local_id: tempId,
      history_id: tempId,
      animal_id: data.animal_id,
      tag_number: animal?.tag_number || 'Unknown',
      disease_id: Number(data.disease_id),
      disease_name: disease?.disease_name || 'Recorded Disease',
      diagnosis_date: data.diagnosis_date,
      symptoms: data.symptoms || '',
      diagnosis_notes: data.diagnosis_notes || '',
      recovery_date: data.recovery_date || null,
      status: data.status || 'Active',
      _syncStatus: 'pending'
    };

    await db.diseaseHistory.put(localRecord);
    await syncManager.queueMutation({
      entity_type: 'disease_history',
      action: 'create',
      payload: data,
      client_uuid: tempId
    });

    return { data: localRecord, _isOffline: true };
  },
};

export const vaccinesAPI = {
  getVaccines: async () => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/vaccines');
        if (Array.isArray(res.data)) {
          await db.vaccines.bulkPut(res.data);
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }
    const cached = await db.vaccines.toArray();
    return { data: cached, _isOffline: true };
  },

  getVaccinations: async (params = {}) => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/vaccinations', { params });
        if (Array.isArray(res.data)) {
          for (const item of res.data) {
            await db.vaccinations.put({
              ...item,
              local_id: String(item.vaccination_id),
              _syncStatus: 'synced'
            });
          }
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    let list = await db.vaccinations.toArray();
    if (params.animal_id) {
      list = list.filter((r) => String(r.animal_id) === String(params.animal_id));
    }
    list.sort((a, b) => new Date(a.next_due_date) - new Date(b.next_due_date));
    return { data: list, _isOffline: true };
  },

  createVaccination: async (data) => {
    if (navigator.onLine) {
      try {
        const res = await api.post('/vaccinations', data);
        if (res.data) {
          await db.vaccinations.put({
            ...res.data,
            local_id: String(res.data.vaccination_id),
            _syncStatus: 'synced'
          });
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    const tempId = `local_vax_${generateUUID()}`;
    const vaccine = await db.vaccines.where('vaccine_id').equals(Number(data.vaccine_id)).first();
    const animal = await db.livestock
      .filter((a) => String(a.animal_id) === String(data.animal_id))
      .first();

    const localRecord = {
      local_id: tempId,
      vaccination_id: tempId,
      animal_id: data.animal_id,
      tag_number: animal?.tag_number || 'Unknown',
      vaccine_id: Number(data.vaccine_id),
      vaccine_name: vaccine?.vaccine_name || 'Vaccine',
      administered_by_name: 'You (Offline)',
      vaccination_date: data.vaccination_date,
      next_due_date: data.next_due_date,
      notes: data.notes || '',
      _syncStatus: 'pending'
    };

    await db.vaccinations.put(localRecord);
    await syncManager.queueMutation({
      entity_type: 'vaccination',
      action: 'create',
      payload: data,
      client_uuid: tempId
    });

    return { data: localRecord, _isOffline: true };
  },
};

export const treatmentsAPI = {
  getMedicines: async () => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/medicines');
        if (Array.isArray(res.data)) {
          await db.medicines.bulkPut(res.data);
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }
    const cached = await db.medicines.toArray();
    return { data: cached, _isOffline: true };
  },

  getTreatments: async (params = {}) => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/treatments', { params });
        if (Array.isArray(res.data)) {
          for (const item of res.data) {
            await db.treatments.put({
              ...item,
              local_id: String(item.treatment_id),
              _syncStatus: 'synced'
            });
          }
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    let list = await db.treatments.toArray();
    if (params.animal_id) {
      list = list.filter((r) => String(r.animal_id) === String(params.animal_id));
    }
    list.sort((a, b) => new Date(b.treatment_date) - new Date(a.treatment_date));
    return { data: list, _isOffline: true };
  },

  createTreatment: async (data) => {
    if (navigator.onLine) {
      try {
        const res = await api.post('/treatments', data);
        if (res.data) {
          await db.treatments.put({
            ...res.data,
            local_id: String(res.data.treatment_id),
            _syncStatus: 'synced'
          });
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    const tempId = `local_treat_${generateUUID()}`;
    const animal = await db.livestock
      .filter((a) => String(a.animal_id) === String(data.animal_id))
      .first();

    const localRecord = {
      local_id: tempId,
      treatment_id: tempId,
      animal_id: data.animal_id,
      tag_number: animal?.tag_number || 'Unknown',
      treatment_date: data.treatment_date,
      treatment_description: data.treatment_description,
      dosage: data.dosage || '',
      duration: data.duration || '',
      status: data.status || 'Ongoing',
      notes: data.notes || '',
      _syncStatus: 'pending'
    };

    await db.treatments.put(localRecord);
    await syncManager.queueMutation({
      entity_type: 'treatment',
      action: 'create',
      payload: data,
      client_uuid: tempId
    });

    return { data: localRecord, _isOffline: true };
  },
};

export const aiAPI = {
  getPredictions: async (params = {}) => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/predictions', { params });
        if (Array.isArray(res.data)) {
          for (const item of res.data) {
            await db.aiPredictions.put({
              ...item,
              local_id: String(item.prediction_id)
            });
          }
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }
    let list = await db.aiPredictions.toArray();
    if (params.animal_id) {
      list = list.filter((p) => String(p.animal_id) === String(params.animal_id));
    }
    return { data: list, _isOffline: true };
  },

  estimateRiskStandalone: (data) => api.post('/predictions/estimate-risk', data),

  predictCowImage: async (formData, config = {}) => {
    if (!navigator.onLine) {
      throw new Error('Image screening requires an active internet connection to the server.');
    }
    return api.post('/predictions/cow-disease-image', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        ...(config.headers || {}),
      },
      ...config,
    });
  },

  classifyLivestockImage: async (formData, config = {}) => {
    if (!navigator.onLine) {
      throw new Error('Image screening requires an active internet connection to the server.');
    }
    return api.post('/predictions/cow-disease-image', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
        ...(config.headers || {}),
      },
      ...config,
    });
  },
};

export const alertsAPI = {
  getAlerts: async (params = {}) => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/alerts', { params });
        if (Array.isArray(res.data)) {
          for (const item of res.data) {
            await db.healthAlerts.put({
              ...item,
              local_id: String(item.alert_id)
            });
          }
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }
    let list = await db.healthAlerts.toArray();
    if (params.status) {
      list = list.filter((a) => a.status === params.status);
    }
    list.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
    return { data: list, _isOffline: true };
  },

  updateAlertStatus: (id, status) => api.put(`/alerts/${id}`, { status }),
};

export const dashboardAPI = {
  getStats: async () => {
    if (navigator.onLine) {
      try {
        const res = await api.get('/dashboard/stats');
        if (res.data) {
          const user = syncManager.getCurrentUser();
          await db.dashboardStats.put({
            user_id: user?.user_id || 0,
            stats: res.data,
            updated_at: new Date().toISOString()
          });
        }
        return res;
      } catch (err) {
        if (!isNetworkError(err)) throw err;
      }
    }

    const user = syncManager.getCurrentUser();
    const cached = await db.dashboardStats.where('user_id').equals(user?.user_id || 0).first();
    if (cached?.stats) {
      return { data: cached.stats, _isOffline: true };
    }

    // Build synthesized stats from local Dexie records if offline
    const animals = await db.livestock.toArray();
    const alerts = await db.healthAlerts.toArray();
    const healthy = animals.filter((a) => a.status === 'Healthy').length;
    const observation = animals.filter((a) => a.status === 'Under Observation').length;
    const sick = animals.filter((a) => a.status === 'Sick').length;
    const recovered = animals.filter((a) => a.status === 'Recovered').length;

    return {
      data: {
        total_animals: animals.length,
        healthy_count: healthy,
        observation_count: observation,
        sick_count: sick,
        recovered_count: recovered,
        high_risk_count: alerts.filter((a) => a.severity === 'HIGH').length,
        open_alerts_count: alerts.filter((a) => a.status === 'OPEN').length,
        vaccinations_due_count: 0,
        active_treatments_count: 0,
        species_distribution: [],
        risk_distribution: [],
        recent_alerts: alerts.slice(0, 5)
      },
      _isOffline: true
    };
  },
};

export const reportsAPI = {
  exportCSV: () => `${API_BASE_URL}/reports/export-csv`,
};

export const usersAPI = {
  getUsers: () => api.get('/users'),
};

export default api;
