import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Header from './components/Header';
import Home from './pages/Home';
import Monitor from './pages/Monitor';
import Dashboard from './pages/Dashboard';
import Auth from './pages/Auth';
import About from './pages/About';

function App() {
  return (
    <Router>
      <div className="min-h-screen flex flex-col bg-dark-bg text-slate-50 font-sans selection:bg-primary selection:text-white">
        <Header />
        <main className="flex-grow container py-8">
          <Routes>
            <Route path="/" element={<About />} />
            <Route path="/about" element={<About />} />
            <Route path="/auth" element={<Auth />} />
            
            {/* Protected Routes */}
            <Route path="/monitor" element={
              <ProtectedRoute>
                <Monitor />
              </ProtectedRoute>
            } />
            <Route path="/dashboard" element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            } />
          </Routes>
        </main>
        <footer className="py-8 text-center text-slate-400 border-t border-white/5 backdrop-blur-sm">
          <p className="text-sm font-medium">&copy; 2026 DriverGuard AI. All rights reserved.</p>
        </footer>
      </div>
    </Router>
  );
}

// Simple Protected Route Component
const ProtectedRoute = ({ children }) => {
  const token = localStorage.getItem('token');
  if (!token) {
    return <Navigate to="/auth" replace />;
  }
  return children;
};

export default App;
