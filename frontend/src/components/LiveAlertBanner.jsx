import React from 'react';
import { BellRing, Check, PhoneCall, Plane, Siren } from 'lucide-react';

const STYLE_MAP = {
  leave_home_now: {
    container: 'border-emerald-400 bg-emerald-50 text-emerald-950',
    badge: 'bg-emerald-600 text-white',
    icon: Siren,
    label: 'LEAVE HOME NOW',
  },
  op_confirmed_intercity: {
    container: 'border-teal-300 bg-teal-50 text-teal-950',
    badge: 'bg-teal-700 text-white',
    icon: Plane,
    label: 'INTERCITY CONFIRMED',
  },
  doctor_arrived_intercity: {
    container: 'border-emerald-300 bg-emerald-50 text-emerald-950',
    badge: 'bg-emerald-700 text-white',
    icon: BellRing,
    label: 'DOCTOR ARRIVED',
  },
  tier2_call_verified: {
    container: 'border-sky-300 bg-sky-50 text-sky-950',
    badge: 'bg-sky-700 text-white',
    icon: PhoneCall,
    label: 'AI RECEPTION CALL VERIFIED',
  },
};

export default function LiveAlertBanner({ notifications, onAcknowledge }) {
  const unread = notifications.filter((n) => !n.is_read);
  if (unread.length === 0) return null;

  return (
    <div className="border-b border-slate-200 bg-white">
      <div className="mx-auto max-w-7xl space-y-2 px-4 py-2 sm:px-6">
        {unread.slice(0, 2).map((notif) => {
          const style = STYLE_MAP[notif.notification_type] || STYLE_MAP.op_confirmed_intercity;
          const Icon = style.icon;
          return (
            <div
              key={notif.id}
              className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border px-3.5 py-2 shadow-sm ${style.container}`}
            >
              <div className="flex items-start gap-2.5">
                <span
                  className={`mt-0.5 inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${style.badge}`}
                >
                  <Icon className="h-3 w-3" />
                  {style.label}
                </span>
                <div>
                  <p className="text-xs font-bold">{notif.title}</p>
                  <p className="text-xs opacity-90">{notif.message}</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => onAcknowledge(notif.id)}
                className="inline-flex items-center gap-1 rounded-md bg-white px-2.5 py-1 text-xs font-semibold text-slate-800 ring-1 ring-slate-300 hover:bg-slate-100"
              >
                <Check className="h-3.5 w-3.5 text-emerald-700" />
                Acknowledge
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
