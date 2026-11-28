import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';

import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import DashboardPage from './pages/DashboardPage';
import FarmsPage from './pages/FarmsPage';
import LivestockPage from './pages/LivestockPage';
import AnimalDetail from './pages/AnimalDetail';
import HealthRecordsPage from './pages/HealthRecordsPage';
import FeedingPage from './pages/FeedingPage';
import VaccinationsPage from './pages/VaccinationsPage';
import DiseaseHistoryPage from './pages/DiseaseHistoryPage';
import TreatmentsPage from './pages/TreatmentsPage';
import AIPredictionsPage from './pages/AIPredictionsPage';
import AlertsPage from './pages/AlertsPage';
import ReportsPage from './pages/ReportsPage';
import UsersPage from './pages/UsersPage';

const ProtectedLayout = () => {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Routes>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/farms" element={<FarmsPage />} />
            <Route path="/livestock" element={<LivestockPage />} />
            <Route path="/livestock/:id" element={<AnimalDetail />} />
            <Route path="/health-records" element={<HealthRecordsPage />} />
            <Route path="/feeding" element={<FeedingPage />} />
            <Route path="/vaccinations" element={<VaccinationsPage />} />
            <Route path="/disease-history" element={<DiseaseHistoryPage />} />
            <Route path="/treatments" element={<TreatmentsPage />} />
            <Route path="/ai-predictions" element={<AIPredictionsPage />} />
            <Route path="/alerts" element={<AlertsPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/users" element={<UsersPage />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
};

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/*" element={<ProtectedLayout />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
