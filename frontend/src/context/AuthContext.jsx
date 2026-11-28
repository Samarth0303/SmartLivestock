import React, { createContext, useContext, useState, useEffect } from 'react';
import { authAPI } from '../services/api';
import { db, clearUserCache } from '../services/db';
import { syncManager } from '../services/offlineSync';

const AuthContext = createContext();

// Helper to check JWT expiry timestamp
const isTokenExpired = (token) => {
  if (!token) return true;
  try {
    const payloadBase64 = token.split('.')[1];
    if (!payloadBase64) return true;
    const decoded = JSON.parse(atob(payloadBase64));
    if (!decoded.exp) return false;
    return Date.now() >= decoded.exp * 1000;
  } catch {
    return true;
  }
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('user');
    return saved ? JSON.parse(saved) : null;
  });
  const [token, setToken] = useState(() => localStorage.getItem('token') || null);
  const [loading, setLoading] = useState(false);
  const [sessionExpired, setSessionExpired] = useState(false);

  useEffect(() => {
    if (token && isTokenExpired(token)) {
      if (navigator.onLine) {
        logout({ discardPending: false });
      } else {
        setSessionExpired(true);
      }
    }
  }, [token]);

  const getPendingMutationCount = async () => {
    if (!user) return 0;
    try {
      const count = await db.syncQueue
        .filter((q) => (q.status === 'queued' || q.status === 'syncing' || q.status === 'failed') && q.user_id === user.user_id)
        .count();
      return count;
    } catch {
      return 0;
    }
  };

  const login = async (email, password) => {
    setLoading(true);
    try {
      const res = await authAPI.login({ email, password });
      const { access_token, ...userData } = res.data;

      // When switching users, clear cached view tables so user B never sees user A's livestock
      const previousUser = localStorage.getItem('user');
      if (previousUser) {
        try {
          const parsedPrev = JSON.parse(previousUser);
          if (parsedPrev.user_id !== userData.user_id) {
            await clearUserCache(true); // Preserve pending sync queues!
          }
        } catch {
          await clearUserCache(true);
        }
      }

      setToken(access_token);
      setUser(userData);
      setSessionExpired(false);

      localStorage.setItem('token', access_token);
      localStorage.setItem('user', JSON.stringify(userData));

      // Trigger sync for this user's pending queue if any
      setTimeout(() => syncManager.syncNow(), 500);

      return { success: true };
    } catch (err) {
      const message = err.response?.data?.detail || 'Invalid email or password';
      return { success: false, error: message };
    } finally {
      setLoading(false);
    }
  };

  const register = async (userData) => {
    setLoading(true);
    try {
      await authAPI.register(userData);
      return await login(userData.email, userData.password);
    } catch (err) {
      const message = err.response?.data?.detail || 'Registration failed';
      return { success: false, error: message };
    } finally {
      setLoading(false);
    }
  };

  const logout = async (options = { discardPending: false }) => {
    const currentUserId = user?.user_id;

    if (options.discardPending && currentUserId) {
      // User explicitly requested to discard their unsaved offline mutations
      await db.syncQueue.filter((q) => q.user_id === currentUserId).delete();
    }

    setToken(null);
    setUser(null);
    localStorage.removeItem('token');
    localStorage.removeItem('user');

    // Clear cached view tables so shared browser sessions do not expose data
    await clearUserCache(true); // Always preserve remaining sync queues
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        login,
        register,
        logout,
        getPendingMutationCount,
        isAuthenticated: !!token,
        sessionExpired
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
