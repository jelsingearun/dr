import React, { useState, useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Shield, LayoutDashboard, Camera, Info, LogIn, LogOut } from 'lucide-react';

const Header = () => {
  const location = useLocation();
  const [user, setUser] = useState(null);

  useEffect(() => {
    const storedUser = localStorage.getItem('user');
    if (storedUser) {
      setUser(JSON.parse(storedUser));
    }
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setUser(null);
    window.location.href = '/auth';
  };

  const navItems = [
    { path: '/', label: 'Home', icon: <Shield size={20} /> },
    { path: '/monitor', label: 'Live Detection', icon: <Camera size={20} /> },
    { path: '/dashboard', label: 'Dashboard', icon: <LayoutDashboard size={20} /> },
    { path: '/about', label: 'About', icon: <Info size={20} /> },
  ];

  return (
    <header className="sticky top-0 z-50 mx-4 mt-4 px-6 py-4 flex items-center justify-between rounded-2xl bg-dark-card/80 backdrop-blur-xl border border-white/10 shadow-lg ring-1 ring-white/5">
      <Link to="/" className="flex items-center gap-3 group">
        <div className="p-2.5 bg-gradient-to-br from-primary to-blue-600 rounded-xl group-hover:scale-105 transition-all duration-300 shadow-lg shadow-primary/25">
          <Shield className="text-white" size={24} />
        </div>
        <span className="text-xl font-bold tracking-tight font-display text-white">DriverGuard <span className="text-primary">AI</span></span>
      </Link>

      <nav className="hidden md:flex items-center gap-1 bg-white/5 p-1 rounded-xl border border-white/5">
        {navItems.map((item) => (
          <Link
            key={item.path}
            to={item.path}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-300 ${
              location.pathname === item.path 
                ? 'bg-primary text-white shadow-md' 
                : 'text-slate-300 hover:text-white hover:bg-white/5'
            }`}
          >
            {item.icon}
            {item.label}
          </Link>
        ))}
      </nav>

      {user ? (
        <div className="flex items-center gap-4">
          <span className="hidden md:block text-sm text-slate-300">Hi, <span className="text-white font-bold">{user.name}</span></span>
          <button 
            onClick={handleLogout}
            className="flex items-center gap-2 px-5 py-2.5 bg-red-500/10 hover:bg-red-500/20 text-red-500 rounded-xl font-bold transition-all duration-300 border border-red-500/20 shadow-[0_0_15px_rgba(239,68,68,0.1)] hover:shadow-[0_0_20px_rgba(239,68,68,0.2)] cursor-pointer"
          >
            <LogOut size={18} />
            <span className="hidden sm:inline">Logout</span>
          </button>
        </div>
      ) : (
        <Link 
          to="/auth" 
          className="btn btn-primary gap-2 text-sm px-5 py-2.5"
        >
          <LogIn size={18} />
          Login
        </Link>
      )}
    </header>
  );
};

export default Header;
