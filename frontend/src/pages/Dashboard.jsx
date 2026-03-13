import React, { useState, useEffect, useRef, useCallback } from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Activity, Clock, TrendingUp, AlertTriangle, Download, RefreshCw } from 'lucide-react';
import axios from 'axios';

const Dashboard = () => {
  const [sessionData, setSessionData] = useState([]);
  const [policeLogs, setPoliceLogs] = useState([]);
  const [liveTimeline, setLiveTimeline] = useState([]);
  const [loading, setLoading] = useState(true);
  const [liveStats, setLiveStats] = useState(null);
  const [lastSync, setLastSync] = useState(null);

  const fetchHistory = useCallback(async () => {
    try {
      const response = await axios.get('/api/history');
      const data = response.data;

      const formattedData = data.map(item => ({
        time: new Date(item.timestamp * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
        timestamp: item.timestamp,
        eyeClosure: parseFloat((item.perclos * 100).toFixed(1)),
        fatigue: parseFloat((item.fatigue_score ?? item.drowsiness_prob * 100).toFixed(1)),
        alert: item.status === 'DROWSY',
        status: item.status ?? 'ALERT',
        faceDetected: item.face_detected ?? true,
        blinkCount: item.blink_count ?? 0,
        blinkBpm: item.blink_bpm ?? 0,
        yawnCount: item.yawn_count ?? 0,
        isYawning: item.is_yawning ?? false,
        ear: item.ear ?? 0,
        headPitch: item.head_pitch_deg ?? 0,
        drowsinessProb: parseFloat(((item.drowsiness_prob ?? 0) * 100).toFixed(1)),
      }));

      setSessionData(formattedData);
      setLastSync(new Date());
    } catch (error) {
      console.error("Error fetching history:", error);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchLiveStats = useCallback(async () => {
    try {
      const response = await axios.get('/stats');
      const stats = response.data;
      setLiveStats(stats);

      // Keep a rolling, real-time timeline for KPI cards.
      setLiveTimeline(prev => {
        const next = [
          ...prev,
          {
            timestamp: Date.now() / 1000,
            status: stats.status ?? 'ALERT',
            fatigueScore: Number(stats.fatigueScore ?? 0),
            drowsinessProb: Number(stats.drowsinessProb ?? 0),
          }
        ];
        return next.slice(-1800); // ~1 hour at 2s polling
      });
    } catch (error) {
      console.error('Error fetching stats:', error);
      setLiveStats(null);
    }
  }, []);

  const fetchPoliceLogs = useCallback(async () => {
    try {
      const response = await axios.get('/api/police-alerts');
      const data = response.data;
      setPoliceLogs(Array.isArray(data) ? data : []);
    } catch (_) {
      setPoliceLogs([]);
    }
  }, []);

  useEffect(() => {
    fetchHistory();
    fetchLiveStats();
    fetchPoliceLogs();
    const histInterval = setInterval(fetchHistory, 5000);
    const statsInterval = setInterval(fetchLiveStats, 2000);
    const policeInterval = setInterval(fetchPoliceLogs, 5000);
    return () => { clearInterval(histInterval); clearInterval(statsInterval); clearInterval(policeInterval); };
  }, [fetchHistory, fetchLiveStats, fetchPoliceLogs]);

  const handleDownload = () => {
    if (!sessionData.length) { alert("No session data to download."); return; }

    const header = [
      "Timestamp", "Time", "Status", "Face Detected",
      "PERCLOS (%)", "EAR", "Fatigue Score (%)", "Drowsiness Prob (%)",
      "Blink Count", "Blinks/Min", "Yawn Count", "Currently Yawning", "Head Pitch (°)", "Alert"
    ].join(',');

    const rows = sessionData.map(d => [
      new Date(d.timestamp * 1000).toISOString(),
      d.time,
      d.status,
      d.faceDetected ? 'Yes' : 'No',
      d.eyeClosure,
      d.ear,
      d.fatigue,
      d.drowsinessProb,
      d.blinkCount,
      d.blinkBpm,
      d.yawnCount,
      d.isYawning ? 'Yes' : 'No',
      d.headPitch,
      d.alert ? 'DROWSY' : 'ALERT'
    ].join(','));

    const csv = [header, ...rows].join('\n');
    const blob = new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `drowsiness_session_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Derive top KPI cards from real-time timeline instead of persisted history.
  const hasLiveTimeline = liveTimeline.length > 0;
  const snapshotCount = hasLiveTimeline ? liveTimeline.length : 0;
  const alertCount = hasLiveTimeline
    ? liveTimeline.filter(d => d.status === 'DROWSY').length
    : 0;
  const avgVigilance = hasLiveTimeline
    ? Math.max(0, 100 - (liveTimeline.reduce((a, d) => a + d.fatigueScore, 0) / liveTimeline.length)).toFixed(0)
    : (liveStats ? Math.max(0, 100 - liveStats.fatigueScore).toFixed(0) : '--');
  const riskProb = liveStats ? liveStats.drowsinessProb.toFixed(2) : '--';
  const safePercent = hasLiveTimeline
    ? Math.round((liveTimeline.filter(d => d.status !== 'DROWSY').length / liveTimeline.length) * 100)
    : (liveStats ? Math.max(0, 100 - Math.round(liveStats.fatigueScore)) : 85);

  const summaryCards = [
    { title: 'Session Snapshots', value: snapshotCount.toString(), subtitle: 'Live records', icon: <Clock /> },
    { title: 'Alerts Triggered', value: alertCount.toString(), subtitle: 'Live drowsy events', icon: <AlertTriangle className="text-red-400" /> },
    { title: 'Avg. Vigilance', value: `${avgVigilance}%`, subtitle: 'Lower means fatigued', icon: <TrendingUp className="text-green-400" /> },
    { title: 'Risk Probability', value: riskProb, subtitle: liveStats ? (liveStats.driverState === 'drowsy' ? '⚠️ Drowsy' : 'Status OK') : 'Offline', icon: <Activity /> },
  ];

  // Blink / yawn status labels derived from live stats
  const blinkStatus = liveStats
    ? (liveStats.blinkCountPerMin > 20 ? 'High' : liveStats.blinkCountPerMin > 10 ? 'Normal' : 'Low')
    : 'N/A';
  const blinkColor = blinkStatus === 'High' ? 'text-red-400 bg-red-400/10' : blinkStatus === 'Low' ? 'text-yellow-400 bg-yellow-400/10' : 'text-primary bg-primary/10';

  const yawnStatus = liveStats
    ? (liveStats.yawnCount > 4 ? 'High' : liveStats.yawnCount > 2 ? 'Moderate' : 'Low')
    : 'N/A';
  const yawnColor = yawnStatus === 'High' ? 'text-red-400 bg-red-400/10' : yawnStatus === 'Moderate' ? 'text-yellow-400 bg-yellow-400/10' : 'text-green-400 bg-green-400/10';

  return (
    <div className="animate-fade-in space-y-8">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold font-display text-white">Analytics Dashboard</h1>
          <p className="text-slate-400 mt-1">
            {lastSync ? `Last synced: ${lastSync.toLocaleTimeString()}` : 'Syncing with backend...'}
            {liveStats ? <span className="ml-2 text-green-400 text-xs font-bold">● LIVE</span> : <span className="ml-2 text-red-400 text-xs font-bold">● OFFLINE</span>}
          </p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={handleDownload}
            className="btn btn-outline py-2.5 px-4 text-sm font-medium hover:bg-white/5 border-white/10 text-slate-300 hover:text-white flex items-center gap-2"
          >
            <Download size={16} /> Download Report
          </button>
          <button
            onClick={() => window.location.reload()}
            className="btn btn-primary py-2.5 px-4 text-sm font-medium shadow-lg shadow-primary/20 flex items-center gap-2"
          >
            <RefreshCw size={16} /> Refresh Page
          </button>
        </div>
      </div>

      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
        {summaryCards.map((card, idx) => (
          <div key={idx} className="glass-card p-6 flex items-start justify-between hover:bg-white/5 transition-colors duration-300 bg-dark-card/50">
            <div className="space-y-2">
              <p className="text-xs font-bold text-slate-400 uppercase tracking-widest">{card.title}</p>
              <h3 className="text-3xl font-bold font-mono text-white tracking-tight">{card.value}</h3>
              <p className="text-xs text-slate-500 font-medium">{card.subtitle}</p>
            </div>
            <div className="p-2.5 bg-white/5 rounded-xl border border-white/5 text-slate-300">
              {card.icon}
            </div>
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-3 gap-8">
        <div className="lg:col-span-2 glass-card p-8 bg-dark-card/50">
          <div className="flex items-center justify-between mb-8">
            <h3 className="text-xl font-bold text-white flex items-center gap-2">
              <TrendingUp size={20} className="text-primary" />
              Fatigue & PERCLOS Trends
            </h3>
            <span className="text-xs text-slate-500">{sessionData.length} data points</span>
          </div>
          <div className="h-87.5 w-full min-h-87.5">
            {loading ? (
              <div className="w-full h-full flex items-center justify-center text-slate-500">Loading history...</div>
            ) : sessionData.length === 0 ? (
              <div className="w-full h-full flex flex-col items-center justify-center text-slate-500 gap-3">
                <Activity size={40} className="opacity-30" />
                <p className="text-sm">No session data yet. Start monitoring to collect data.</p>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={sessionData}>
                  <defs>
                    <linearGradient id="colorFatigue" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="colorPerclos" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                  <XAxis dataKey="time" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} dy={10} minTickGap={30} />
                  <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} dx={-10} domain={[0, 100]} unit="%" />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #1e293b', borderRadius: '12px' }}
                    itemStyle={{ color: '#f1f5f9' }}
                    cursor={{ stroke: '#3b82f6', strokeWidth: 1, strokeDasharray: '4 4' }}
                    formatter={(v) => `${v}%`}
                  />
                  <Area type="monotone" dataKey="fatigue" name="Fatigue Score" stroke="#ef4444" strokeWidth={2} fillOpacity={1} fill="url(#colorFatigue)" />
                  <Area type="monotone" dataKey="eyeClosure" name="PERCLOS" stroke="#3b82f6" strokeWidth={2} fillOpacity={0.5} fill="url(#colorPerclos)" />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="glass-card p-8 flex flex-col bg-dark-card/50">
          <h3 className="text-xl font-bold mb-8 text-white flex items-center gap-2">
            <Activity size={20} className="text-primary" />
            Session Summary
          </h3>
          <div className="grow flex items-center justify-center py-6">
            <div className="relative w-56 h-56 rounded-full border-16 border-slate-800/50 flex items-center justify-center shadow-inner">
              <svg className="absolute inset-0 w-full h-full -rotate-90" viewBox="0 0 100 100">
                <circle cx="50" cy="50" r="40" fill="none" stroke="#1e293b" strokeWidth="10" />
                <circle
                  cx="50" cy="50" r="40" fill="none"
                  stroke="#3b82f6" strokeWidth="10"
                  strokeDasharray={`${(safePercent / 100) * 251.2} 251.2`}
                  strokeLinecap="round"
                  style={{ filter: 'drop-shadow(0 0 6px rgba(59,130,246,0.4))' }}
                />
              </svg>
              <div className="text-center z-10">
                <span className="block text-5xl font-bold text-white tracking-tighter">{safePercent}%</span>
                <span className="text-xs text-slate-400 uppercase font-bold tracking-widest mt-1 block">Safe driving</span>
              </div>
            </div>
          </div>
          <div className="mt-8 space-y-4">
            <div className="flex justify-between items-center bg-white/5 p-4 rounded-xl border border-white/5">
              <span className="text-sm font-medium text-slate-300">Blink Rate</span>
              <span className={`font-bold px-3 py-1 rounded-full text-xs ${blinkColor}`}>
                {liveStats ? `${liveStats.blinkCountPerMin}/min · ${blinkStatus}` : 'N/A'}
              </span>
            </div>
            <div className="flex justify-between items-center bg-white/5 p-4 rounded-xl border border-white/5">
              <span className="text-sm font-medium text-slate-300">Yawn Count</span>
              <span className={`font-bold px-3 py-1 rounded-full text-xs ${yawnColor}`}>
                {liveStats ? `${liveStats.yawnCount} · ${yawnStatus}` : 'N/A'}
              </span>
            </div>
            <div className="flex justify-between items-center bg-white/5 p-4 rounded-xl border border-white/5">
              <span className="text-sm font-medium text-slate-300">Fatigue Score</span>
              <span className={`font-bold px-3 py-1 rounded-full text-xs ${
                liveStats && liveStats.fatigueScore > 60 ? 'text-red-400 bg-red-400/10' :
                liveStats && liveStats.fatigueScore > 30 ? 'text-yellow-400 bg-yellow-400/10' :
                'text-green-400 bg-green-400/10'
              }`}>
                {liveStats ? `${liveStats.fatigueScore.toFixed(1)}%` : 'N/A'}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="glass-card p-8 bg-dark-card/50">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-xl font-bold text-white flex items-center gap-2">
            <AlertTriangle size={20} className="text-red-400" />
            Police Alert Logs
          </h3>
          <span className="text-xs text-slate-500">{policeLogs.length} recent entries</span>
        </div>

        {policeLogs.length === 0 ? (
          <div className="bg-white/5 border border-white/10 rounded-xl p-5 text-sm text-slate-400">
            No police alerts dispatched yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-slate-400 border-b border-white/10">
                  <th className="text-left py-3 pr-3 font-semibold">Time</th>
                  <th className="text-left py-3 pr-3 font-semibold">Station</th>
                  <th className="text-left py-3 pr-3 font-semibold">Location</th>
                  <th className="text-left py-3 font-semibold">Message</th>
                </tr>
              </thead>
              <tbody>
                {policeLogs.map((log, idx) => (
                  <tr key={`${log.timestamp}-${idx}`} className="border-b border-white/5 align-top">
                    <td className="py-3 pr-3 text-slate-300 whitespace-nowrap">
                      {new Date((log.timestamp ?? 0) * 1000).toLocaleString()}
                    </td>
                    <td className="py-3 pr-3 text-slate-200">{log.station || 'Unknown'}</td>
                    <td className="py-3 pr-3">
                      {log.location_link ? (
                        <a
                          href={log.location_link}
                          target="_blank"
                          rel="noreferrer"
                          className="text-blue-400 hover:text-blue-300 underline"
                        >
                          Open Map
                        </a>
                      ) : (
                        <span className="text-slate-500">N/A</span>
                      )}
                    </td>
                    <td className="py-3 text-slate-300 wrap-break-word max-w-xl">{log.message || '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
