import React from 'react';
import { Link } from 'react-router-dom';
import { Camera, LayoutDashboard, ShieldCheck, Eye, Zap, AlertTriangle } from 'lucide-react';
import { motion } from 'framer-motion';

const Home = () => {
  const features = [
    {
      title: 'Precision Face Tracking',
      desc: 'Advanced facial landmark detection for high-accuracy results.',
      icon: <Eye className="text-blue-400" />
    },
    {
      title: 'Real-time Analysis',
      desc: 'Instant processing with minimal latency for mission-critical monitoring.',
      icon: <Zap className="text-yellow-400" />
    },
    {
      title: 'Smart Alert System',
      desc: 'Immediate audio and visual cues when drowsiness is detected.',
      icon: <AlertTriangle className="text-red-400" />
    }
  ];

  return (
    <div className="animate-fade-in space-y-20 pt-10">
      <section className="text-center space-y-8 max-w-4xl mx-auto px-4">
        <motion.div
           initial={{ opacity: 0, scale: 0.95 }}
           animate={{ opacity: 1, scale: 1 }}
           transition={{ duration: 0.6, ease: "easeOut" }}
           className="space-y-6"
        >
          <span className="inline-block px-4 py-1.5 rounded-full bg-primary/10 text-primary text-sm font-bold tracking-wider uppercase mb-4 border border-primary/20 shadow-[0_0_15px_rgba(59,130,246,0.2)]">
            Safety First Technology
          </span>
          <h1 className="text-5xl md:text-7xl font-extrabold leading-tight tracking-tight text-white drop-shadow-xl">
            Advanced Driver <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-blue-400 italic">Guard</span>
          </h1>
          <p className="text-xl text-slate-400 leading-relaxed max-w-2xl mx-auto">
            Enhancing road safety through AI-powered real-time drowsiness detection and intelligent monitoring.
          </p>
        </motion.div>

        <div className="flex flex-wrap justify-center gap-6 pt-8">
          <Link to="/monitor" className="btn btn-primary text-lg px-8 py-4 gap-3 shadow-lg shadow-primary/20">
            <Camera size={22} />
            Start Monitoring
          </Link>
          <Link to="/about" className="btn btn-outline text-lg px-8 py-4 bg-white/5 backdrop-blur-sm hover:bg-white/10 border-white/10">
            Learn More
          </Link>
        </div>
      </section>

      <div className="grid md:grid-cols-3 gap-8 px-4">
        {features.map((f, idx) => (
          <div key={idx} className="glass-card p-8 space-y-5 hover:border-primary/50 transition-all duration-300 group hover:-translate-y-2">
            <div className="p-4 bg-white/5 rounded-2xl w-fit group-hover:scale-110 transition-transform duration-300 ring-1 ring-white/10 shadow-lg">
              {f.icon}
            </div>
            <h3 className="text-2xl font-bold text-slate-100">{f.title}</h3>
            <p className="text-slate-400 leading-relaxed">{f.desc}</p>
          </div>
        ))}
      </div>

      <section className="glass-card p-12 relative overflow-hidden mx-4 group">
        <div className="absolute inset-0 bg-gradient-to-r from-primary/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
        <div className="relative z-10 flex flex-col md:flex-row items-center justify-between gap-10">
          <div className="space-y-6 max-w-xl">
            <h2 className="text-4xl font-bold text-white">Ready to enhance fleet safety?</h2>
            <p className="text-slate-300 text-lg leading-relaxed">
              Get detailed insights into driver fatigue patterns and prevent accidents before they happen.
            </p>
            <Link to="/dashboard" className="btn btn-primary gap-2 mt-4 inline-flex shadow-lg shadow-primary/20">
              <LayoutDashboard size={20} />
              View Dashboard
            </Link>
          </div>
          <div className="flex-shrink-0 transform group-hover:scale-105 transition-transform duration-500">
             <ShieldCheck size={200} className="text-primary/20 drop-shadow-2xl" />
          </div>
        </div>
      </section>
    </div>
  );
};

export default Home;
