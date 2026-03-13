import React, { useState } from 'react';
import { Mail, Lock, User, ArrowRight, Shield, Github } from 'lucide-react';
import { motion } from 'framer-motion';

const Auth = () => {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const [name, setName] = useState('');

  const handleAuth = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    const endpoint = isLogin ? '/api/login' : '/api/signup';
    const payload = isLogin ? { email, password } : { email, password, name };

    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      const data = await response.json();

      if (response.ok) {
        if (isLogin) {
            localStorage.setItem('token', data.token);
            localStorage.setItem('user', JSON.stringify(data.user));
            window.location.href = '/monitor'; 
        } else {
            // Signup success -> switch to login or auto-login
            setIsLogin(true);
            setError('Account created! Please log in.');
            setLoading(false);
            return;
        }
      } else {
        setError(data.message || 'Authentication failed');
      }
    } catch (err) {
      setError('An error occurred. Please try again.');
    } finally {
      if (isLogin) setLoading(false);
      // If signup success, we already halted loading in the else block above logic? 
      // Actually simpler to just always setLoading(false) here unless we redirect
      if (!response.ok || !isLogin) setLoading(false); 
    }
  };

  return (
    <div className="animate-fade-in flex items-center justify-center pt-16 pb-12">
      <motion.div 
        layout
        className="glass-card p-10 w-full max-w-md space-y-8 relative overflow-hidden ring-1 ring-white/10 shadow-2xl"
      >
        <div className="absolute top-0 inset-x-0 h-1 bg-gradient-to-r from-transparent via-primary to-transparent opacity-50" />
        
        <div className="text-center space-y-3">
          <div className="w-16 h-16 bg-gradient-to-br from-primary/20 to-blue-600/10 text-primary rounded-2xl flex items-center justify-center mx-auto mb-6 border border-primary/20 shadow-[0_0_15px_rgba(59,130,246,0.15)]">
            <Shield size={32} />
          </div>
          <h2 className="text-3xl font-bold font-display text-white">{isLogin ? 'Welcome Back' : 'Create Account'}</h2>
          <p className="text-slate-400 text-sm px-6">
            {isLogin ? 'Enter your credentials to access your dashboard' : 'Join the safety network and protect your fleet'}
          </p>
        </div>

        <form className="space-y-5" onSubmit={handleAuth}>
          {error && <div className="text-red-500 text-sm text-center bg-red-500/10 p-2 rounded-lg border border-red-500/20">{error}</div>}
          
          {!isLogin && (
            <div className="space-y-2">
              <label className="text-xs font-bold text-slate-500 uppercase tracking-wider ml-1">Full Name</label>
              <div className="relative group">
                <User className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-primary transition-colors duration-300" size={18} />
                <input 
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="John Doe"
                  className="w-full bg-slate-900/50 border border-slate-700/50 rounded-xl py-3.5 pl-12 pr-4 focus:ring-2 ring-primary/50 focus:border-primary outline-none transition-all duration-300 text-slate-200 placeholder:text-slate-600 hover:border-slate-600"
                />
              </div>
            </div>
          )}
          
          <div className="space-y-2">
            <label className="text-xs font-bold text-slate-500 uppercase tracking-wider ml-1">Email Address</label>
            <div className="relative group">
              <Mail className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-primary transition-colors duration-300" size={18} />
              <input 
                type="email" 
                placeholder="driver@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-slate-900/50 border border-slate-700/50 rounded-xl py-3.5 pl-12 pr-4 focus:ring-2 ring-primary/50 focus:border-primary outline-none transition-all duration-300 text-slate-200 placeholder:text-slate-600 hover:border-slate-600"
              />
            </div>
          </div>

          <div className="space-y-2">
            <div className="flex justify-between items-center">
                <label className="text-xs font-bold text-slate-500 uppercase tracking-wider ml-1">Password</label>
                {isLogin && <a href="#" className="text-xs text-primary hover:text-primary-hover font-medium transition-colors">Forgot Password?</a>}
            </div>
            <div className="relative group">
              <Lock className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 group-focus-within:text-primary transition-colors duration-300" size={18} />
              <input 
                type="password" 
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-slate-900/50 border border-slate-700/50 rounded-xl py-3.5 pl-12 pr-4 focus:ring-2 ring-primary/50 focus:border-primary outline-none transition-all duration-300 text-slate-200 placeholder:text-slate-600 hover:border-slate-600"
              />
            </div>
          </div>

          <button disabled={loading} className="btn btn-primary w-full py-4 text-lg gap-2 mt-6 shadow-lg shadow-primary/20 font-bold tracking-wide disabled:opacity-50 disabled:cursor-not-allowed">
            {loading ? 'Processing...' : (isLogin ? 'Sign In' : 'Get Started')}
            {!loading && <ArrowRight size={20} />}
          </button>
        </form>

        <div className="relative py-2">
            <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-slate-800"></div></div>
        </div>

        <p className="text-center text-sm text-slate-400">
          {isLogin ? "Don't have an account?" : "Already have an account?"}
          <button 
            className="ml-2 text-primary font-bold hover:text-primary-hover hover:underline transition-all"
            onClick={() => setIsLogin(!isLogin)}
          >
            {isLogin ? 'Sign Up' : 'Log In'}
          </button>
        </p>
      </motion.div>
    </div>
  );
};

export default Auth;
