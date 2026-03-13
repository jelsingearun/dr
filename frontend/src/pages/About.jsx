import React from 'react';
import { Shield, Target, Cpu, Users, ChevronRight } from 'lucide-react';

const About = () => {
  const stats = [
    { label: 'Detection Accuracy', value: '98.5%' },
    { label: 'Processing Latency', value: '< 20ms' },
    { label: 'Model Parameters', value: '1.2M' },
    { label: 'Supported Frames', value: '60 FPS' },
  ];

  const technologies = [
    { name: 'React 18', type: 'Frontend Framework', color: 'bg-blue-500' },
    { name: 'Python Flask', type: 'Backend API', color: 'bg-green-500' },
    { name: 'TensorFlow', type: 'Deep Learning', color: 'bg-orange-500' },
    { name: 'OpenCV', type: 'Computer Vision', color: 'bg-red-500' },
  ];

  return (
    <div className="animate-fade-in space-y-16 py-10">
      <section className="flex flex-col lg:flex-row gap-12 items-center">
        <div className="lg:w-1/2 space-y-8">
          <div className="space-y-4">
            <h1 className="text-4xl md:text-5xl font-bold font-display leading-tight text-white">
              Revolutionizing <span className="text-transparent bg-clip-text bg-gradient-to-r from-primary to-purple-400 italic">Road Safety</span> with AI
            </h1>
            <p className="text-slate-400 text-lg leading-relaxed border-l-2 border-primary/50 pl-6">
              DriverGuard AI is a cutting-edge computer vision system designed to combat the global issue of drowsy driving. 
              By leveraging advanced neural networks and real-time facial analysis, we provide a proactive safety layer for drivers worldwide.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-4">
            {stats.map((s, idx) => (
              <div key={idx} className="glass-card p-5 border border-white/5 hover:border-primary/30 transition-colors duration-300">
                <span className="block text-3xl font-bold text-primary mb-1">{s.value}</span>
                <span className="text-[10px] text-slate-500 uppercase font-bold tracking-widest">{s.label}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="lg:w-1/2 relative">
          <div className="absolute -inset-10 bg-gradient-to-tr from-primary/20 via-purple-500/10 to-transparent blur-3xl rounded-full" />
          <div className="glass-card aspect-square flex items-center justify-center relative p-12 overflow-hidden bg-dark-card/30 border-white/10 ring-1 ring-white/5 shadow-2xl">
             <Cpu size={200} className="text-white/5 absolute -bottom-10 -right-10 rotate-12" />
             <div className="relative z-10 p-8 rounded-full bg-primary/10 border border-primary/20 shadow-[0_0_50px_rgba(59,130,246,0.2)]">
               <Shield size={180} className="text-primary" />
             </div>
             
             {/* Simple scanning animation overlay */}
             <div className="absolute inset-0 z-20 flex items-center justify-center">
                <div className="w-full h-[2px] bg-blue-400/50 absolute top-1/2 animate-[ping_3s_ease-in-out_infinite]" />
             </div>
             
             <div className="absolute inset-0 flex items-center justify-center z-30">
                <Target size={60} className="text-white animate-pulse" />
             </div>
          </div>
        </div>
      </section>

      <section className="space-y-10">
        <h2 className="text-3xl font-bold text-center text-white"><span className="text-primary">Core</span> Mission</h2>
        <div className="grid md:grid-cols-3 gap-8">
          <MissionCard 
            title="Real-time Prevention"
            desc="Identifying fatigue symptoms within milliseconds to provide life-saving alerts before accidents occur."
          />
          <MissionCard 
            title="Data-Driven Insights"
            desc="Empowering fleet managers with detailed analytics to improve operational safety and driver well-being."
          />
          <MissionCard 
            title="Accessible Tech"
            desc="Building hardware-agnostic software that can run on consumer-grade devices and professional dashcams."
          />
        </div>
      </section>

      <section className="glass-card p-10 space-y-8 bg-gradient-to-b from-white/5 to-transparent">
        <div className="flex items-center justify-between border-b border-white/5 pb-4">
           <h2 className="text-2xl font-bold text-white">Technology Stack</h2>
           <span className="text-slate-500 text-sm font-medium bg-white/5 px-3 py-1 rounded-full">Powered by modern foundations</span>
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-6">
          {technologies.map((tech, idx) => (
            <div key={idx} className="flex flex-col gap-3 p-4 rounded-xl hover:bg-white/5 transition-colors">
              <div className={`h-1.5 w-12 rounded-full ${tech.color} opacity-80`} />
              <div>
                <span className="block font-bold text-lg text-white">{tech.name}</span>
                <span className="text-slate-500 text-sm">{tech.type}</span>
              </div>
            </div>
          ))}
        </div>
      </section>

      <div className="text-center space-y-6 pt-10 pb-6">
         <div className="w-20 h-20 bg-primary/10 rounded-full flex items-center justify-center mx-auto mb-6 ring-1 ring-primary/30">
            <Users className="text-primary" size={40} />
         </div>
         <h2 className="text-4xl font-bold text-white tracking-tight">Join the Movement</h2>
         <p className="text-slate-400 max-w-xl mx-auto text-lg">
            We are constantly looking for partners and contributors to enhance the safety algorithms and save lives.
         </p>
         <a href="/auth" className="btn btn-primary gap-2 mt-4 px-8 py-4 text-lg shadow-xl shadow-primary/25 hover:shadow-primary/40 inline-flex items-center">
            Get Started Now <ChevronRight size={20} />
         </a>
      </div>
    </div>
  );
};

const MissionCard = ({ title, desc }) => (
  <div className="glass-card p-8 border-l-4 border-l-primary hover:bg-white/5 transition-colors group">
    <h3 className="text-xl font-bold mb-3 text-white group-hover:text-primary transition-colors">{title}</h3>
    <p className="text-slate-400 leading-relaxed text-sm">{desc}</p>
  </div>
);

export default About;
