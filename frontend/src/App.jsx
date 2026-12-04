import React, { useCallback, useEffect, useState } from 'react';
import { SlidersHorizontal, Ticket } from 'lucide-react';
import { api } from './api/client';
import AgentConsole from './components/AgentConsole';
import LiveAlertBanner from './components/LiveAlertBanner';
import MyBookingsPanel from './components/MyBookingsPanel';
import ReceptionSimulatorPanel from './components/ReceptionSimulatorPanel';
import TopNavBar from './components/TopNavBar';

export default function App() {
  const [rightTab, setRightTab] = useState('active-ops');
  const [userCity, setUserCity] = useState('Kurnool');
  const [locationSource, setLocationSource] = useState('Default');
  const [detectingGps, setDetectingGps] = useState(false);
  const [health, setHealth] = useState(null);
  const [bookings, setBookings] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [refreshTick, setRefreshTick] = useState(0);
  const [patientProfile, setPatientProfile] = useState({
    name: 'Sai Kiran',
    phone: '9876543210',
    telegramChatId: '',
  });

  const refreshAll = useCallback(async () => {
    try {
      // Poll bookings first so serverless backend evaluates queue thresholds before fetching notifications
      const bk = await api.getBookings();
      const notifs = await api.getNotifications();
      setBookings(bk);
      setNotifications(notifs);
      setRefreshTick((t) => t + 1);
    } catch {
      // backend may still be starting
    }
  }, []);

  const detectLocation = useCallback(() => {
    // Check timezone first for Indian regional fallback, then refine with geolocation
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
    if (!navigator.geolocation) {
      setUserCity('Kurnool');
      setLocationSource(tz.includes('Kolkata') ? 'IST Default' : 'Default');
      return;
    }

    setDetectingGps(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const res = await api.resolveLocation(pos.coords.latitude, pos.coords.longitude);
          setUserCity(res.city || 'Kurnool');
          setLocationSource(res.detected ? 'GPS' : 'Default');
        } catch {
          setUserCity('Kurnool');
          setLocationSource('Default');
        } finally {
          setDetectingGps(false);
        }
      },
      async () => {
        try {
          const res = await api.resolveLocation(null, null);
          setUserCity(res.city || 'Kurnool');
          setLocationSource(tz.includes('Kolkata') ? 'IST Fallback' : 'Default');
        } catch {
          setUserCity('Kurnool');
          setLocationSource('Default');
        } finally {
          setDetectingGps(false);
        }
      },
      { timeout: 4000 }
    );
  }, []);

  useEffect(() => {
    api.health().then(setHealth).catch(() => {});
    detectLocation();
    refreshAll();
  }, [detectLocation, refreshAll]);

  // Real-time SSE notification stream (dev) + 5s polling (local & serverless)
  useEffect(() => {
    const es = import.meta.env.DEV
      ? api.subscribeNotificationStream(() => {
          refreshAll();
        })
      : null;
    const timer = setInterval(refreshAll, 5000);
    return () => {
      if (es) es.close();
      clearInterval(timer);
    };
  }, [refreshAll]);

  async function handleAcknowledge(notifId) {
    await api.markNotificationRead(notifId);
    refreshAll();
  }

  return (
    <div className="min-h-screen bg-slate-100/70">
      <TopNavBar
        userCity={userCity}
        locationSource={locationSource}
        onSelectCity={(c) => {
          setUserCity(c);
          setLocationSource('Manual');
        }}
        onDetectGps={detectLocation}
        detectingGps={detectingGps}
        health={health}
        notifications={notifications}
        onAcknowledge={handleAcknowledge}
      />

      <LiveAlertBanner notifications={notifications} onAcknowledge={handleAcknowledge} />

      {/* Split-Pane Institutional Healthcare Layout */}
      <main className="mx-auto grid max-w-7xl gap-5 px-4 py-5 sm:px-6 lg:grid-cols-12">
        {/* Left Pane: Autonomous OP Concierge Chat */}
        <div className="lg:col-span-6">
          <AgentConsole
            userCity={userCity}
            patientProfile={patientProfile}
            onChangeProfile={setPatientProfile}
            onBookingCreated={refreshAll}
          />
        </div>

        {/* Right Pane: Switchable Tabs (My Active OPs & Clinic Reception Simulator) */}
        <section className="flex h-[calc(100vh-145px)] min-h-[620px] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-6">
          <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-3 py-2.5">
            <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
              <button
                type="button"
                onClick={() => setRightTab('active-ops')}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                  rightTab === 'active-ops'
                    ? 'bg-slate-900 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <Ticket className="h-3.5 w-3.5" />
                My Active OPs ({bookings.length})
              </button>
              <button
                type="button"
                onClick={() => setRightTab('simulator')}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                  rightTab === 'simulator'
                    ? 'bg-slate-900 text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                <SlidersHorizontal className="h-3.5 w-3.5" />
                Clinic Reception Simulator
              </button>
            </div>
            <span className="hidden text-[11px] font-medium text-slate-500 sm:inline">
              Live Queue Telemetry
            </span>
          </div>

          <div className="flex-1 overflow-y-auto p-4">
            {rightTab === 'active-ops' ? (
              <MyBookingsPanel bookings={bookings} onUpdated={refreshAll} />
            ) : (
              <ReceptionSimulatorPanel
                refreshTrigger={refreshTick}
                onStateChanged={refreshAll}
              />
            )}
          </div>
        </section>
      </main>
    </div>
  );
}
