import Dexie from 'dexie';

/**
 * SmartLivestock Offline-First IndexedDB using Dexie.js
 * Isolates local records by user_id and farm_id.
 */
class SmartLivestockDatabase extends Dexie {
  constructor() {
    super('SmartLivestockDB');

    this.version(1).stores({
      farms: 'farm_id, farmer_id, farm_name, updated_at',
      livestock: 'local_id, animal_id, farm_id, tag_number, species, status, _syncStatus, updated_at',
      healthRecords: 'local_id, health_record_id, animal_id, recorded_at, _syncStatus',
      feedingRecords: 'local_id, feeding_id, animal_id, feeding_time, _syncStatus',
      vaccines: 'vaccine_id, vaccine_name',
      vaccinations: 'local_id, vaccination_id, animal_id, vaccine_id, next_due_date, _syncStatus',
      medicines: 'medicine_id, medicine_name',
      treatments: 'local_id, treatment_id, animal_id, treatment_date, status, _syncStatus',
      diseases: 'disease_id, disease_name',
      diseaseHistory: 'local_id, history_id, animal_id, disease_id, diagnosis_date, _syncStatus',
      aiPredictions: 'local_id, prediction_id, animal_id, health_record_id',
      healthAlerts: 'local_id, alert_id, animal_id, status, severity',
      dashboardStats: 'user_id, updated_at',
      syncQueue: '++id, mutation_id, idempotency_key, user_id, farm_id, entity_type, action, status, retry_count, created_at'
    });
  }
}

export const db = new SmartLivestockDatabase();

/**
 * Clear cached data on logout or account switch to maintain security & isolation.
 * If preservePendingSync is true, pending mutations are kept so user doesn't lose work.
 */
export const clearUserCache = async (preservePendingSync = false) => {
  try {
    await db.transaction('rw', [
      db.farms,
      db.livestock,
      db.healthRecords,
      db.feedingRecords,
      db.vaccines,
      db.vaccinations,
      db.medicines,
      db.treatments,
      db.diseases,
      db.diseaseHistory,
      db.aiPredictions,
      db.healthAlerts,
      db.dashboardStats,
      db.syncQueue
    ], async () => {
      await db.farms.clear();
      await db.livestock.clear();
      await db.healthRecords.clear();
      await db.feedingRecords.clear();
      await db.vaccines.clear();
      await db.vaccinations.clear();
      await db.medicines.clear();
      await db.treatments.clear();
      await db.diseases.clear();
      await db.diseaseHistory.clear();
      await db.aiPredictions.clear();
      await db.healthAlerts.clear();
      await db.dashboardStats.clear();

      if (!preservePendingSync) {
        await db.syncQueue.clear();
      }
    });
  } catch (err) {
    console.error('[Dexie] Error clearing user cache:', err);
  }
};

export default db;
