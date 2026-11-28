import { db } from './db';
import api from './api';

// Simple stable UUIDv4 generator
export const generateUUID = () => {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    const v = c === 'x' ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
};

// Sync State Tracker & Event Subscribers
class SyncManager {
  constructor() {
    this.isOnline = typeof navigator !== 'undefined' ? navigator.onLine : true;
    this.isSyncing = false;
    this.lastSyncTime = null;
    this.listeners = new Set();

    if (typeof window !== 'undefined') {
      window.addEventListener('online', () => {
        this.isOnline = true;
        this.notify();
        this.syncNow();
      });

      window.addEventListener('offline', () => {
        this.isOnline = false;
        this.notify();
      });
    }
  }

  subscribe(listener) {
    this.listeners.add(listener);
    // Initial call
    this.getStatus().then((status) => listener(status));
    return () => this.listeners.delete(listener);
  }

  async getStatus() {
    const pendingItems = await db.syncQueue
      .filter((item) => item.status === 'queued' || item.status === 'syncing')
      .toArray();

    const failedItems = await db.syncQueue
      .filter((item) => item.status === 'failed')
      .toArray();

    return {
      isOnline: this.isOnline,
      isSyncing: this.isSyncing,
      pendingCount: pendingItems.length,
      failedCount: failedItems.length,
      lastSyncTime: this.lastSyncTime,
      failedItems
    };
  }

  async notify() {
    const status = await this.getStatus();
    this.listeners.forEach((listener) => {
      try {
        listener(status);
      } catch (e) {
        console.error('[SyncManager] Listener error:', e);
      }
    });
  }

  getCurrentUser() {
    try {
      const saved = localStorage.getItem('user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  }

  /**
   * Queue a mutation for background synchronization
   */
  async queueMutation({ entity_type, action = 'create', payload, client_uuid = null, farm_id = null }) {
    const user = this.getCurrentUser();
    if (!user) {
      throw new Error('User must be authenticated to perform mutations');
    }

    const mutation_id = generateUUID();
    const idempotency_key = generateUUID();
    const client_timestamp = new Date().toISOString();

    const queueItem = {
      mutation_id,
      idempotency_key,
      user_id: user.user_id,
      farm_id,
      entity_type,
      action,
      payload,
      client_uuid,
      client_timestamp,
      status: 'queued',
      retry_count: 0,
      error_message: null,
      error_type: null,
      created_at: client_timestamp
    };

    await db.syncQueue.add(queueItem);
    await this.notify();

    // If online, trigger background sync
    if (this.isOnline) {
      setTimeout(() => this.syncNow(), 200);
    }

    return queueItem;
  }

  /**
   * Main sync engine: pushes queued offline mutations to backend
   */
  async syncNow() {
    if (this.isSyncing || !this.isOnline) {
      return await this.getStatus();
    }

    const user = this.getCurrentUser();
    if (!user) {
      return await this.getStatus();
    }

    const token = localStorage.getItem('token');
    if (!token) {
      return await this.getStatus();
    }

    this.isSyncing = true;
    await this.notify();

    try {
      // Fetch all queued and retryable failed mutations for this user
      const queueItems = await db.syncQueue
        .filter((item) => (item.status === 'queued' || item.status === 'failed') && item.user_id === user.user_id)
        .toArray();

      if (queueItems.length === 0) {
        this.isSyncing = false;
        this.lastSyncTime = new Date().toISOString();
        await this.notify();
        return await this.getStatus();
      }

      // Mark as syncing
      await db.syncQueue
        .where('id')
        .anyOf(queueItems.map((q) => q.id))
        .modify({ status: 'syncing' });
      await this.notify();

      // Format payload for /api/sync/push
      const pushPayload = {
        mutations: queueItems.map((item) => ({
          mutation_id: item.mutation_id,
          idempotency_key: item.idempotency_key,
          entity_type: item.entity_type,
          action: item.action,
          payload: item.payload,
          client_timestamp: item.client_timestamp,
          client_uuid: item.client_uuid
        }))
      };

      const response = await api.post('/sync/push', pushPayload);
      const { results, id_mappings: _id_mappings } = response.data;


      // Process results
      for (const res of results) {
        const item = queueItems.find((q) => q.mutation_id === res.mutation_id);
        if (!item) continue;

        if (res.status === 'synced') {
          // If this created a livestock animal with temporary client_uuid,
          // remap any remaining queued items that referenced the temporary ID
          if (res.entity_type === 'livestock' && res.client_uuid && res.server_id) {
            const tempId = res.client_uuid;
            const realId = res.server_id;

            // Update remaining queued items in Dexie
            await db.syncQueue
              .filter((q) => q.payload && (q.payload.animal_id === tempId || q.payload.animal_id === String(tempId)))
              .modify((q) => {
                q.payload.animal_id = realId;
              });

            // Update cached livestock entry
            const localAnimal = await db.livestock.where('animal_id').equals(tempId).first();
            if (localAnimal) {
              await db.livestock.delete(localAnimal.local_id);
              await db.livestock.put({
                ...localAnimal,
                animal_id: realId,
                _syncStatus: 'synced',
                updated_at: new Date().toISOString()
              });
            }
          }

          // Delete confirmed mutation from syncQueue
          await db.syncQueue.delete(item.id);
        } else {
          // Mark as failed
          await db.syncQueue.update(item.id, {
            status: 'failed',
            error_message: res.error || 'Server rejected mutation',
            error_type: res.error && res.error.includes('403') ? 'forbidden' : 'validation',
            retry_count: item.retry_count + 1
          });
        }
      }

      this.lastSyncTime = new Date().toISOString();
    } catch (err) {
      console.error('[SyncManager] Error executing sync:', err);
      // Network failure: reset syncing items back to queued
      const user = this.getCurrentUser();
      if (user) {
        await db.syncQueue
          .filter((q) => q.status === 'syncing' && q.user_id === user.user_id)
          .modify({ status: 'queued' });
      }
    } finally {
      this.isSyncing = false;
      await this.notify();
    }

    return await this.getStatus();
  }

  /**
   * Retry failed synchronization items
   */
  async retryFailed() {
    const user = this.getCurrentUser();
    if (!user) return;

    await db.syncQueue
      .filter((q) => q.status === 'failed' && q.user_id === user.user_id)
      .modify({ status: 'queued', error_message: null });

    return await this.syncNow();
  }

  /**
   * Dismiss/discard a failed mutation that cannot be resolved
   */
  async dismissFailed(id) {
    await db.syncQueue.delete(id);
    await this.notify();
  }
}

export const syncManager = new SyncManager();
export default syncManager;
