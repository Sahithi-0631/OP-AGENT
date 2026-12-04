import React, { useState } from 'react';
import {
  Activity,
  Bell,
  Check,
  Crosshair,
  MapPin,
  PhoneCall,
  Plane,
  Siren,
} from 'lucide-react';

const MANUAL_CITIES = ['Kurnool', 'Hyderabad', 'Bengaluru', 'Chennai'];

const ALERT_BADGE = {
  leave_home_now: {
    pill: 'bg-emerald-600 text-white',
    label: 'LEAVE NOW',
    icon: Siren,
  },
  op_confirmed_intercity: {
    pill: 'bg-teal-700 text-white',
    label: 'INTERCITY OP',
    icon: Plane,
  },
  doctor_arrived_intercity: {
    pill: 'bg-emerald-700 text-white',
    label: 'DOCTOR ARRIVED',
    icon: Bell,
  },
  tier2_call_verified: {
    pill: 'bg-sky-700 text-white',
    label: 'CALL VERIFIED',
    icon: PhoneCall,
  },
};

export default function TopNavBar({
  userCity,
  locationSource,
  onSelectCity,
  onDetectGps,
  detectingGps,
  health,
  notifications,
  onAcknowledge,
}) {
  const [bellOpen, setBellOpen] = useState(false);
  const unreadCount = notifications.filter((n) => !n.is_read).length;

  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white shadow-sm">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        {/* Institutional Brand */}
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-900 text-teal-400">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold tracking-tight text-slate-900 sm:text-lg">
                MedQueue India
              </h1>
              <span className="rounded bg-teal-50 px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-teal-800 ring-1 ring-teal-200">
                Zero-Wait OP Network
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Pan-India Outpatient Availability &amp; Autonomous Queue Dispatch
            </p>
          </div>
        </div>

        {/* Controls: City Selector + Live Watcher Status + Notification Bell */}
        <div className="flex flex-wrap items-center gap-3">
          {/* City Selector */}
          <div className="flex items-center gap-2 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5">
            <MapPin className="h-4 w-4 text-teal-700" />
            <div className="flex flex-col">
              <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                Current City ({locationSource})
              </span>
              <select
                aria-label="Current City"
                value={userCity}
                onChange={(e) => onSelectCity(e.target.value)}
                className="bg-transparent text-xs font-bold text-slate-900 focus:outline-none"
              >
                {MANUAL_CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <button
              type="button"
              onClick={onDetectGps}
              disabled={detectingGps}
              title="Auto-detect city via browser geolocation/timezone"
              className="ml-1 inline-flex items-center gap-1 rounded-md border border-slate-300 bg-white px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
            >
              <Crosshair className="h-3 w-3 text-teal-700" />
              {detectingGps ? 'Detecting...' : 'Auto-Detect'}
            </button>
          </div>

          {/* Backend Watcher Indicator */}
          <div className="hidden items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs text-slate-600 md:flex">
            <span
              className={`h-2 w-2 rounded-full ${
                health?.worker_running ? 'bg-emerald-500 animate-pulse' : 'bg-amber-500'
              }`}
            />
            <span className="font-medium">
              Watcher: {health?.worker_running ? '5s Live' : 'Starting'}
            </span>
          </div>

          {/* Live Notification Bell */}
          <div className="relative">
            <button
              type="button"
              aria-label="Live Notifications"
              onClick={() => setBellOpen((prev) => !prev)}
              className={`relative inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                unreadCount > 0
                  ? 'border-emerald-400 bg-emerald-50 text-emerald-950 shadow-sm'
                  : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
              }`}
            >
              <Bell className={`h-4 w-4 ${unreadCount > 0 ? 'text-emerald-700' : 'text-slate-600'}`} />
              <span>Alerts</span>
              {unreadCount > 0 && (
                <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-emerald-600 px-1.5 font-mono text-[11px] font-bold text-white tabular-nums">
                  {unreadCount}
                </span>
              )}
            </button>

            {bellOpen && (
              <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-xl border border-slate-200 bg-white shadow-xl z-50">
                <div className="flex items-center justify-between border-b border-slate-200 px-4 py-2.5">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-700">
                    Real-Time Queue &amp; Arrival Alerts
                  </span>
                  <span className="font-mono text-[11px] text-slate-500">
                    {unreadCount} unread
                  </span>
                </div>
                <div className="max-h-96 divide-y divide-slate-100 overflow-y-auto">
                  {notifications.length === 0 ? (
                    <div className="p-6 text-center text-xs text-slate-500">
                      No queue alerts triggered yet. Book an OP and simulate doctor arrival to test.
                    </div>
                  ) : (
                    notifications.map((notif) => {
                      const badge = ALERT_BADGE[notif.notification_type] || ALERT_BADGE.op_confirmed_intercity;
                      const Icon = badge.icon;
                      return (
                        <div
                          key={notif.id}
                          className={`p-3.5 text-xs ${
                            notif.is_read ? 'bg-white opacity-75' : 'bg-emerald-50/40'
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span
                              className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${badge.pill}`}
                            >
                              <Icon className="h-3 w-3" />
                              {badge.label}
                            </span>
                            {!notif.is_read && (
                              <button
                                type="button"
                                onClick={() => onAcknowledge(notif.id)}
                                className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
                              >
                                <Check className="h-3 w-3 text-emerald-700" />
                                Mark Read
                              </button>
                            )}
                          </div>
                          <p className="mt-1.5 font-semibold text-slate-900">{notif.title}</p>
                          <p className="mt-0.5 text-slate-600">{notif.message}</p>
                        </div>
                      );
                    })
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
