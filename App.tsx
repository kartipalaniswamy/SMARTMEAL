import { Routes, Route, Navigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { Navbar } from "@/components/layout/Navbar";

import LandingPage from "@/pages/LandingPage";
import LoginPage from "@/pages/LoginPage";
import RegisterPage from "@/pages/RegisterPage";
import CustomerDashboard from "@/pages/CustomerDashboard";
import WeeklyPlannerPage from "@/pages/WeeklyPlannerPage";
import RestaurantDashboard from "@/pages/RestaurantDashboard";
import MenuManagementPage from "@/pages/MenuManagementPage";
import ProfilePage from "@/pages/ProfilePage";

export default function App() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <Routes>
        {/* Public routes */}
        <Route path="/" element={<LandingPage />} />
        <Route
          path="/login"
          element={
            user
              ? <Navigate to={user.role === "restaurant_admin" ? "/restaurant/dashboard" : "/dashboard"} replace />
              : <LoginPage />
          }
        />
        <Route
          path="/register"
          element={
            user
              ? <Navigate to={user.role === "restaurant_admin" ? "/restaurant/dashboard" : "/dashboard"} replace />
              : <RegisterPage />
          }
        />

        {/* Customer routes */}
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute requiredRole="customer">
              <CustomerDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/planner"
          element={
            <ProtectedRoute requiredRole="customer">
              <WeeklyPlannerPage />
            </ProtectedRoute>
          }
        />

        {/* Restaurant Admin routes */}
        <Route
          path="/restaurant/dashboard"
          element={
            <ProtectedRoute requiredRole="restaurant_admin">
              <RestaurantDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/restaurant/menu"
          element={
            <ProtectedRoute requiredRole="restaurant_admin">
              <MenuManagementPage />
            </ProtectedRoute>
          }
        />

        {/* Shared */}
        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <ProfilePage />
            </ProtectedRoute>
          }
        />

        {/* Catch-all */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}
