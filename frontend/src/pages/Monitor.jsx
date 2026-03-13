import React, { useState, useEffect, useRef } from 'react';
import { Play, Square, RotateCcw, Activity, Eye, AlertCircle, UserCheck, Volume2, VolumeX, Camera, Send, X } from 'lucide-react';
import axios from 'axios';

const Monitor = () => {
  const [isMonitoring, setIsMonitoring] = useState(false);
  const [stats, setStats] = useState({
    status: 'ALERT',
    blinkCountPerMin: 0,
    yawnCount: 0,
    drowsinessProb: 0.0,
    faceDetected: false,
    driverState: 'normal',
    fatigueScore: 0.0
  });
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const voiceEnabledRef = useRef(true);  // ref so fetchStats closure sees live value
  const [telegramToast, setTelegramToast] = useState({ visible: false, message: '', level: 'WARNING' });
  const toastTimer = useRef(null);
  const lastAlertTime = useRef(0);
  const lastPopupTime = useRef(0);
  const lastStatus = useRef('ALERT');
  const lastPolicePopupAt = useRef(0);

  const pollInterval = useRef(null);
  const locationWatchId = useRef(null);
  const lastLocationSync = useRef(0);

  const [backendStatus, setBackendStatus] = useState('unknown');

  const showAlertToast = (message, explicitLevel = null) => {
    const level = explicitLevel || (
      message.includes('CRITICAL') ? 'CRITICAL'
      : message.includes('Warning') ? 'WARNING'
      : 'CAUTION'
    );
    setTelegramToast({ visible: true, message, level });
    if (toastTimer.current) clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => {
      setTelegramToast(t => ({ ...t, visible: false }));
    }, 5000);
  };

  const updateLocation = async (lat, lng) => {
    try {
      await axios.post('/api/location', { lat, lng });
    } catch (error) {
      console.error('Error updating location:', error);
    }
  };

  const setupGeolocation = () => {
    if (!navigator.geolocation) {
      console.warn('Geolocation not supported');
      return;
    }

    locationWatchId.current = navigator.geolocation.watchPosition(
      (position) => {
        const { latitude, longitude } = position.coords;
        const now = Date.now();
        // Throttling: only sync every 30 seconds to save bandwidth
        if (now - lastLocationSync.current > 30000) {
          updateLocation(latitude, longitude);
          lastLocationSync.current = now;
        }
      },
      (error) => {
        console.error('Geolocation error:', error);
      },
      { enableHighAccuracy: true, maximumAge: 60000, timeout: 27000 }
    );
  };

  const fetchStats = async () => {
    try {
      const response = await axios.get('/stats');
      const newStats = response.data;
      setStats(newStats);
      setBackendStatus('online');
      if (typeof newStats.monitoring === 'boolean') {
        setIsMonitoring(newStats.monitoring);
      }

      // Show popup if Telegram alert was just sent
      if (newStats.telegramAlert && newStats.telegramAlert.sent) {
        showAlertToast(newStats.telegramAlert.message);
        const now = Date.now();
        if (now - lastPolicePopupAt.current > 3000) {
          window.alert('Dummy Popup: Alert sent to the police station.');
          lastPolicePopupAt.current = now;
        }
      } else {
        const now = Date.now();
        const enteredDrowsy = lastStatus.current !== 'DROWSY' && newStats.status === 'DROWSY';
        const periodicDrowsy = newStats.status === 'DROWSY' && (now - lastPopupTime.current > 10000);
        if (newStats.monitoring && (enteredDrowsy || periodicDrowsy)) {
          const level = Number(newStats.fatigueScore || 0) >= 85 ? 'CRITICAL' : 'WARNING';
          showAlertToast(
            `Driver drowsiness detected. Fatigue score ${Math.round(Number(newStats.fatigueScore || 0))}/100.`,
            level
          );
          lastPopupTime.current = now;
        }
      }
      lastStatus.current = newStats.status;

      // Voice Alert Logic — use ref so the closure always sees latest value
      if (voiceEnabledRef.current && newStats.status === 'DROWSY') {
        const now = Date.now();
        if (now - lastAlertTime.current > 8000) {  // 8s cooldown to reduce noise
          speakAlert();
          lastAlertTime.current = now;
        }
      }
    } catch (error) {
      console.error('Error fetching stats:', error);
      setBackendStatus('offline');
      if (isMonitoring && error.code === 'ERR_NETWORK') {
         setIsMonitoring(false);
      }
    }
  };

  const speakAlert = () => {
    if (!voiceEnabledRef.current) return;  // guard: check live ref
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();  // cancel any in-progress utterance first
      const msg = new SpeechSynthesisUtterance();
      msg.text = "Attention! Drowsiness detected. Please stay alert.";
      msg.rate = 1.0;
      msg.pitch = 1.0;
      window.speechSynthesis.speak(msg);
    }
  };

  // When the user toggles voice OFF, immediately cancel any playing speech
  const toggleVoice = () => {
    const newValue = !voiceEnabled;
    setVoiceEnabled(newValue);
    voiceEnabledRef.current = newValue;
    if (!newValue && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
  };

  const startMonitoring = async () => {
    try {
      await axios.get('/start-monitoring');
      setIsMonitoring(true);
      await fetchStats();
    } catch (error) {
      console.error('Error starting monitoring:', error);
      alert("Failed to start monitoring. Is the backend running?");
    }
  };

  const stopMonitoring = async () => {
    // Optimistic update: ensure UI reflects stopped state immediately
    setIsMonitoring(false);
    
    try {
      await axios.get('/stop-monitoring');
      if (toastTimer.current) clearTimeout(toastTimer.current);
      setTelegramToast({ visible: false, message: '', level: 'WARNING' });
      setStats(prev => ({
        ...prev,
        status: 'ALERT',
        blinkCount: 0,
        blinkCountPerMin: 0,
        yawnCount: 0,
        drowsinessProb: 0,
        fatigueScore: 0,
        faceDetected: false,
        isYawning: false,
      }));
    } catch (error) {
      console.error('Error stopping monitoring:', error);
      // Optional: revert if request strictly failed, but usually better to let user retry start
    }
  };

  const resetStats = async () => {
    try {
      await axios.get('/reset');
      fetchStats();
    } catch (error) {
      console.error('Error resetting stats:', error);
    }
  };

  useEffect(() => {
    // Check backend status on mount
    fetchStats();
    setupGeolocation();

    return () => {
      if (pollInterval.current) clearInterval(pollInterval.current);
      if (locationWatchId.current) navigator.geolocation.clearWatch(locationWatchId.current);
      // Attempt to stop on unmount (best effort)
      if (isMonitoring) {
          axios.get('/stop-monitoring').catch(() => {});
      }
    };
  }, []);

  useEffect(() => {
    if (isMonitoring) {
      if (!pollInterval.current) {
        pollInterval.current = setInterval(fetchStats, 400);
      }
    } else if (pollInterval.current) {
      clearInterval(pollInterval.current);
      pollInterval.current = null;
    }

    return () => {
      if (pollInterval.current) {
        clearInterval(pollInterval.current);
        pollInterval.current = null;
      }
    };
  }, [isMonitoring]);

  const getStatusColor = () => {
    if (!stats.faceDetected) return 'text-slate-500';
    if (stats.status === 'DROWSY') return 'text-red-500';
    return 'text-green-500';
  };

  const derivedRiskPercent = Math.round(
    Math.max(
      Number(stats.drowsinessProb || 0) * 100,
      stats.status === 'DROWSY' ? 60 : 0
    )
  );

  // ── Telegram Toast Popup ─────────────────────────────────────────────────
  const toastColors = {
    CRITICAL: 'bg-red-600/95 border-red-400 shadow-red-500/40',
    WARNING:  'bg-yellow-600/95 border-yellow-400 shadow-yellow-500/30',
    CAUTION:  'bg-blue-600/95 border-blue-400 shadow-blue-500/30',
  };
  const toastIcons = {
    CRITICAL: '🚨',
    WARNING:  '⚠️',
    CAUTION:  '📢',
  };

  const TelegramToast = () => (
    <div
      style={{
        position: 'fixed',
        top: '80px',
        right: '24px',
        zIndex: 9999,
        minWidth: '320px',
        maxWidth: '420px',
        transform: telegramToast.visible ? 'translateX(0)' : 'translateX(calc(100% + 32px))',
        transition: 'transform 0.4s cubic-bezier(0.34,1.56,0.64,1), opacity 0.3s ease',
        opacity: telegramToast.visible ? 1 : 0,
        pointerEvents: telegramToast.visible ? 'all' : 'none',
      }}
    >
      <div className={`rounded-xl border backdrop-blur-xl shadow-2xl px-4 py-3 flex gap-3 items-start ${toastColors[telegramToast.level] || toastColors.WARNING}`}>
        {/* Telegram icon */}
        <div className="shrink-0 mt-0.5 flex flex-col items-center gap-1">
          <span className="text-xl">{toastIcons[telegramToast.level]}</span>
          <Send size={13} className="text-white/70" />
        </div>
        {/* Content */}
        <div className="flex-1 min-w-0">
          <p className="text-white font-bold text-sm tracking-wide mb-0.5">Telegram Alert Sent</p>
          <p className="text-white/85 text-xs leading-relaxed wrap-break-word">{telegramToast.message}</p>
        </div>
        {/* Dismiss */}
        <button
          onClick={() => { clearTimeout(toastTimer.current); setTelegramToast(t => ({ ...t, visible: false })); }}
          className="shrink-0 text-white/60 hover:text-white transition-colors mt-0.5"
          aria-label="Dismiss"
        >
          <X size={16} />
        </button>
      </div>
      {/* Progress bar — drains to zero over 5s */}
      {telegramToast.visible && (
        <div className="mx-3 h-0.5 bg-white/20 rounded-full overflow-hidden">
          <div
            className="h-full bg-white/60 rounded-full"
            style={{ animation: 'drainBar 5s linear forwards' }}
          />
        </div>
      )}
    </div>
  );

  return (
    <div className="animate-fade-in grid lg:grid-cols-3 gap-8">
      <TelegramToast />
      <div className="lg:col-span-2 space-y-6">
        <div className="glass-card overflow-hidden relative group rounded-2xl border-white/10 bg-slate-900/50">
          <div className="absolute top-4 left-4 z-10 flex items-center gap-2 bg-black/60 backdrop-blur-md px-3 py-1.5 rounded-full border border-white/10 shadow-lg">
            <div className={`w-2 h-2 rounded-full animate-pulse ${isMonitoring ? 'bg-red-500 shadow-[0_0_10px_rgba(239,68,68,0.5)]' : 'bg-slate-400'}`} />
            <span className="text-xs font-bold uppercase tracking-wider text-white">{isMonitoring ? 'Live Feed' : 'Standby'}</span>
          </div>
          
          {/* Backend Status Indicator */}
          <div className={`absolute top-4 right-4 z-10 flex items-center gap-2 px-3 py-1.5 rounded-full border shadow-lg backdrop-blur-md ${
             backendStatus === 'online' ? 'bg-green-500/10 border-green-500/20 text-green-400' : 
             backendStatus === 'offline' ? 'bg-red-500/10 border-red-500/20 text-red-400' : 'bg-slate-500/10 border-slate-500/20 text-slate-400'
          }`}>
             <div className={`w-1.5 h-1.5 rounded-full ${backendStatus === 'online' ? 'bg-green-500' : backendStatus === 'offline' ? 'bg-red-500' : 'bg-slate-500'}`} />
             <span className="text-[10px] font-bold uppercase tracking-wider">
               {backendStatus === 'online' ? 'System Online' : backendStatus === 'offline' ? 'Backend Offline' : 'Checking...'}
             </span>
          </div>
          
          <div className="aspect-video bg-slate-950 flex items-center justify-center text-slate-700 relative">
            {isMonitoring ? (
              <img 
                key={isMonitoring ? 'live' : 'stopped'} // Force remount on toggle
                src={`/video_feed?t=${Date.now()}`} // Cache buster
                alt="Live Stream" 
                className="w-full h-full object-cover"
                onError={(e) => {
                  e.target.style.display = 'none';
                  setBackendStatus('offline'); // Updates status if stream fails
                }}
                onLoad={() => {
                   setBackendStatus('online'); // Confirms stream is working
                }}
              />
            ) : (
                <div className="flex flex-col items-center gap-4">
                  <div className="w-16 h-16 rounded-full bg-slate-900 flex items-center justify-center border border-slate-800 shadow-inner">
                    <div className="w-2 h-2 rounded-full bg-slate-600" />
                  </div>
                  <p className="text-sm font-medium tracking-wide">CAMERA OFFLINE</p>
                  <button onClick={startMonitoring} className="btn btn-primary gap-2 shadow-lg shadow-primary/20">
                     <Camera size={18} fill="currentColor" /> Enable Camera
                  </button>
                </div>
            )}
            
            {/* Grid overlay for tech feel */}
            <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.03)_1px,transparent_1px)] bg-size-[40px_40px] pointer-events-none" />
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatMiniCard label="Face Detected" value={stats.faceDetected ? 'Yes' : 'No'} icon={<UserCheck size={18} />} active={stats.faceDetected} />
          <StatMiniCard label="Blink Count" value={stats.blinkCount ?? 0} icon={<Eye size={18} />} />
          <StatMiniCard label="Yawn Count" value={stats.yawnCount} icon={<RotateCcw size={18} />} />
          <StatMiniCard label="Risk Level" value={`${derivedRiskPercent}%`} icon={<Activity size={18} />} danger={derivedRiskPercent >= 60} />
        </div>
      </div>

      <div className="space-y-6">
        <div className="glass-card p-6 space-y-6">
          <h3 className="text-xl font-bold flex items-center gap-3 text-white">
            <div className="p-2 bg-primary/10 rounded-lg">
              <Activity className="text-primary" size={20} />
            </div>
            System Control
          </h3>
          
          <div className="space-y-3">
            {!isMonitoring ? (
              <button onClick={startMonitoring} className="btn btn-primary w-full py-4 gap-3 text-lg font-bold shadow-lg shadow-primary/25">
                <Play size={22} fill="currentColor" /> Start Monitoring
              </button>
            ) : (
              <button onClick={stopMonitoring} className="btn bg-red-500 hover:bg-red-600 text-white w-full py-4 gap-3 text-lg font-bold shadow-lg shadow-red-500/25 transition-all hover:scale-[1.02]">
                <Square size={22} fill="currentColor" /> Stop Monitoring
              </button>
            )}
            <button onClick={resetStats} className="btn btn-outline w-full gap-2 hover:bg-white/5 border-white/10 text-slate-300 hover:text-white">
              <RotateCcw size={18} /> Reset Session Data
            </button>
          </div>

          <div className="pt-6 border-t border-white/10 space-y-5">
            <div className="flex items-center justify-between bg-black/20 p-4 rounded-xl border border-white/5">
              <div className="flex items-center gap-3">
                <div className={`p-2 rounded-lg ${voiceEnabled ? 'bg-primary/10 text-primary' : 'bg-slate-800 text-slate-500'}`}>
                  {voiceEnabled ? <Volume2 size={20} /> : <VolumeX size={20} />}
                </div>
                <div>
                  <span className="block text-sm font-bold text-slate-200">Voice Alerts</span>
                  <span className="text-xs text-slate-500">{voiceEnabled ? 'Enabled' : 'Muted'}</span>
                </div>
              </div>
              <button 
                onClick={toggleVoice}
                className={`w-12 h-6 rounded-full transition-colors relative ${voiceEnabled ? 'bg-primary' : 'bg-slate-700'}`}
              >
                <div className={`absolute top-1 w-4 h-4 bg-white rounded-full transition-all shadow-sm ${voiceEnabled ? 'right-1' : 'left-1'}`} />
              </button>
            </div>

            <div className="space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-slate-400 text-sm font-medium">Fatigue Score</span>
                <span className={`font-bold px-3 py-1 rounded-full text-xs bg-opacity-10 ${
                  stats.fatigueScore > 75 ? 'bg-red-500 text-red-400' : 
                  stats.fatigueScore > 50 ? 'bg-orange-500 text-orange-400' : 'bg-green-500 text-green-400'
                }`}>
                  {Math.round(stats.fatigueScore)}/100
                </span>
              </div>
              <div className="h-4 bg-slate-800 rounded-full overflow-hidden border border-white/5 relative">
                  <div 
                    className={`h-full transition-all duration-500 ease-out shadow-[0_0_15px_currentColor] ${
                        stats.fatigueScore > 80 ? 'bg-red-600' : 
                        stats.fatigueScore > 50 ? 'bg-orange-500' : 'bg-green-500'
                    }`} 
                    style={{ width: `${stats.fatigueScore}%` }} 
                  />
              </div>

              <div className="mt-4 flex justify-between items-center">
                <span className="text-slate-400 text-sm font-medium">Model Probability</span>
                <span className="text-xs text-slate-500">{Math.round(stats.drowsinessProb * 100)}%</span>
              </div>
              <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden border border-white/5">
                 <div 
                   className="h-full bg-blue-500 transition-all duration-500 ease-out"
                   style={{ width: `${stats.drowsinessProb * 100}%` }} 
                 />
              </div>
              <div className="flex justify-between text-xs text-slate-500 font-mono">
                <span>Safe</span>
                <span>Critical</span>
              </div>
            </div>
          </div>
        </div>

        <div className="glass-card p-6 bg-primary/5 border-primary/20 relative overflow-hidden">
          <div className="absolute top-0 right-0 p-4 opacity-10">
            <AlertCircle size={80} />
          </div>
          <div className="flex gap-4 relative z-10">
            <AlertCircle className="text-primary shrink-0 mt-1" />
            <div className="space-y-1">
              <h4 className="font-bold text-white">System Calibration</h4>
              <p className="text-sm text-slate-400 leading-relaxed">
                Ensure proper lighting and face the camera directly. The AI monitors PERCLOS and EAR metrics in real-time.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

const StatMiniCard = ({ label, value, icon, active, danger }) => (
  <div className={`glass-card p-4 space-y-3 transition-all duration-300 hover:bg-white/5 ${
    active ? 'border-green-500/30 bg-green-500/5' : danger ? 'border-red-500/30 bg-red-500/5' : 'border-white/10'
  }`}>
    <div className="text-slate-400 flex items-center gap-2">
      {icon}
      <span className="text-[10px] font-bold uppercase tracking-wider">{label}</span>
    </div>
    <div className={`text-2xl font-bold font-mono ${
      active ? 'text-green-400' : danger ? 'text-red-400' : 'text-white'
    }`}>
      {value}
    </div>
  </div>
);

export default Monitor;
