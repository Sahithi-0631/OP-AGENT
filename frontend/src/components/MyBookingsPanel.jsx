import React from 'react';
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  Clock,
  PhoneCall,
  Plane,
  Siren,
  Trash2,
} from 'lucide-react';
import { api } from '../api/client';

export default function MyBookingsPanel({ bookings, onUpdated }) {
  async function handleCancel(id) {
    await api.cancelBooking(id);
    onUpdated();
  }

  if (bookings.length === 0) {
    return (
      <div className="flex h-full min-h-[380px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50/60 p-8 text-center">
        <Building2 className="h-8 w-8 text-slate-400" />
        <p className="mt-3 text-sm font-semibold text-slate-700">No Active OP Tokens</p>
        <p className="mt-1 max-w-sm text-xs text-slate-500">
          Use a quick-test prompt or type in the OP Concierge Chat on the left to book a Tier 1 or
          external Tier 2 OP token immediately.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3.5">
      {bookings.map((bk) => {
        const leaveNowTriggered =
          Boolean(bk.leave_home_alert_sent) ||
          Boolean(bk.alert_statuses?.leave_home_alert_sent) ||
          (bk.is_local_city && bk.doctor_arrived && bk.tokens_ahead <= 2);

        const intercityArrived =
          !bk.is_local_city &&
          (bk.doctor_arrived || Boolean(bk.doctor_arrival_alert_sent));

        return (
          <article
            key={bk.id}
            className={`overflow-hidden rounded-xl border bg-white shadow-sm transition ${
              leaveNowTriggered
                ? 'border-emerald-500 ring-2 ring-emerald-200'
                : 'border-slate-200'
            }`}
          >
            {/* Prominent Green LEAVE NOW Banner when triggered */}
            {leaveNowTriggered && (
              <div className="flex items-center justify-between gap-2 bg-emerald-600 px-4 py-2 text-white">
                <div className="flex items-center gap-2 text-xs font-bold tracking-wide uppercase">
                  <Siren className="h-4 w-4 animate-pulse" />
                  LEAVE NOW — 0 MIN WAIT
                </div>
                <span className="font-mono text-[11px] font-semibold">
                  Doctor Arrived • {bk.tokens_ahead} token(s) ahead
                </span>
              </div>
            )}

            {/* Intercity Doctor Arrived Banner */}
            {!leaveNowTriggered && intercityArrived && (
              <div className="flex items-center justify-between gap-2 bg-teal-700 px-4 py-2 text-white">
                <div className="flex items-center gap-2 text-xs font-bold tracking-wide uppercase">
                  <Plane className="h-4 w-4" />
                  INTERCITY DOCTOR CHECKED IN ({bk.hospital_city})
                </div>
                <span className="font-mono text-[11px]">
                  Serving #{bk.current_serving_token}
                </span>
              </div>
            )}

            <div className="p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-slate-500">
                      {bk.booking_code}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        bk.is_local_city
                          ? 'bg-slate-100 text-slate-700'
                          : 'bg-teal-50 text-teal-800 ring-1 ring-teal-200'
                      }`}
                    >
                      {bk.patient_city} <ArrowRight className="inline h-3 w-3" />{' '}
                      {bk.hospital_city} ({bk.is_local_city ? 'Local' : 'Intercity'})
                    </span>
                    {bk.doctor_arrived ? (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-800">
                        <CheckCircle2 className="h-3 w-3" />
                        Arrived
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-bold text-amber-800">
                        <Clock className="h-3 w-3" />
                        Waiting
                      </span>
                    )}
                  </div>

                  <h3 className="mt-1.5 text-sm font-bold text-slate-900">
                    {bk.hospital_name}{' '}
                    <span className="font-medium text-slate-500">• {bk.hospital_city}</span>
                  </h3>
                  <p className="text-xs text-slate-700">
                    <span className="font-semibold">{bk.doctor_name}</span> ({bk.specialty}) •
                    Patient: <span className="font-medium">{bk.patient_name}</span>
                  </p>
                </div>

                {/* Token Display */}
                <div className="flex gap-2">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-center">
                    <div className="text-[10px] font-semibold uppercase text-slate-500">
                      Serving
                    </div>
                    <div className="font-mono text-base font-bold text-slate-900 tabular-nums">
                      #{bk.current_serving_token}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-900 px-3 py-1.5 text-center text-white">
                    <div className="text-[10px] font-semibold uppercase text-slate-300">
                      Your OP
                    </div>
                    <div className="font-mono text-base font-bold text-teal-300 tabular-nums">
                      #{bk.op_token}
                    </div>
                  </div>
                </div>
              </div>

              {/* Footer Telemetry & Actions */}
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5 text-xs">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-[11px] font-medium text-slate-600 tabular-nums">
                    Queue Delta: {bk.tokens_ahead} token(s)
                  </span>
                  {bk.alert_statuses?.intercity_confirm_sent && (
                    <span className="rounded bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-800 ring-1 ring-teal-200">
                      Pre-Travel Confirmed
                    </span>
                  )}
                  {bk.booking_tier === 'tier2_external' ? (
                    <span className="rounded bg-sky-50 px-2 py-0.5 text-[11px] font-semibold text-sky-800 ring-1 ring-sky-200">
                      {bk.tier || 'Tier-2 Call'}
                    </span>
                  ) : (
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                      {bk.tier || 'Tier-1 Live'}
                    </span>
                  )}
                </div>

                <button
                  type="button"
                  onClick={() => handleCancel(bk.id)}
                  className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-400 hover:text-rose-600"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Cancel OP
                </button>
              </div>

              {bk.external_call_transcript && (
                <details className="mt-2.5 rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs">
                  <summary className="flex cursor-pointer items-center gap-1.5 font-semibold text-slate-700">
                    <PhoneCall className="h-3.5 w-3.5 text-sky-700" />
                    Outbound AI Reception Transcript ({bk.external_call_sid})
                  </summary>
                  <pre className="mt-2 whitespace-pre-wrap font-mono text-[11px] text-slate-600">
                    {bk.external_call_transcript}
                  </pre>
                </details>
              )}
            </div>
          </article>
        );
      })}
    </div>
  );
}
