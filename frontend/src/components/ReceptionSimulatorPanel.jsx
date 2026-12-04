import React, { useEffect, useState } from 'react';
import { CheckCircle2, Clock, FastForward, RotateCcw, UserCheck } from 'lucide-react';
import { api } from '../api/client';

export default function ReceptionSimulatorPanel({ refreshTrigger, onStateChanged }) {
  const [doctors, setDoctors] = useState([]);
  const [cityFilter, setCityFilter] = useState('ALL');
  const [busyId, setBusyId] = useState(null);
  const [lastEvent, setLastEvent] = useState(null);

  async function loadDoctors() {
    const rows = await api.getDoctors({});
    setDoctors(rows);
  }

  useEffect(() => {
    loadDoctors();
  }, [refreshTrigger]);

  async function handleMarkArrived(doc, arrived) {
    setBusyId(doc.id);
    try {
      const res = await api.updateReceptionStatus({
        doctor_id: doc.id,
        doctor_arrived: arrived,
      });
      setLastEvent(
        `${doc.full_name} marked ${arrived ? 'ARRIVED' : 'WAITING'} — ${res.alerts_triggered} alert(s) fired.`
      );
      await loadDoctors();
      onStateChanged();
    } finally {
      setBusyId(null);
    }
  }

  async function handleNextToken(doc) {
    setBusyId(doc.id);
    try {
      const res = await api.updateReceptionStatus({
        doctor_id: doc.id,
        doctor_arrived: doc.doctor_arrived,
        increment_serving_by: 1,
      });
      setLastEvent(
        `${doc.full_name} serving Token #${res.doctor.current_serving_token} — ${res.alerts_triggered} alert(s) fired.`
      );
      await loadDoctors();
      onStateChanged();
    } finally {
      setBusyId(null);
    }
  }

  const cities = ['ALL', ...Array.from(new Set(doctors.map((d) => d.hospital_city)))];
  const visibleDoctors = doctors.filter(
    (d) => cityFilter === 'ALL' || d.hospital_city === cityFilter
  );

  return (
    <div className="space-y-3">
      {/* Filter + Live Simulator Status */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
        <div className="flex flex-wrap gap-1">
          {cities.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setCityFilter(c)}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                cityFilter === c
                  ? 'bg-slate-900 text-white'
                  : 'bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-100'
              }`}
            >
              {c}
            </button>
          ))}
        </div>
        <span className="text-[11px] font-medium text-slate-500">
          Updates <code className="font-mono text-slate-700">/api/reception/update-status</code>
        </span>
      </div>

      {lastEvent && (
        <div className="rounded-lg border border-teal-200 bg-teal-50 px-3 py-2 text-xs font-medium text-teal-900">
          {lastEvent}
        </div>
      )}

      {/* Doctor Control Cards */}
      <div className="space-y-2.5">
        {visibleDoctors.map((doc) => (
          <div
            key={doc.id}
            className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs"
          >
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-bold text-teal-800">
                    {doc.hospital_name} ({doc.hospital_branch}) • {doc.hospital_city}
                  </span>
                  {doc.doctor_arrived ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
                      <CheckCircle2 className="h-3 w-3" /> Arrived
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                      <Clock className="h-3 w-3" /> Waiting
                    </span>
                  )}
                </div>
                <div className="mt-0.5 text-sm font-bold text-slate-900">{doc.full_name}</div>
                <div className="text-xs text-slate-500">
                  {doc.specialty} • {doc.qualification}
                </div>
              </div>

              <div className="flex gap-2 font-mono text-xs tabular-nums">
                <div className="rounded-md bg-slate-100 px-2.5 py-1 text-center">
                  <div className="text-[10px] text-slate-500">Serving</div>
                  <div className="font-bold text-slate-900">#{doc.current_serving_token}</div>
                </div>
                <div className="rounded-md bg-slate-100 px-2.5 py-1 text-center">
                  <div className="text-[10px] text-slate-500">Issued</div>
                  <div className="font-bold text-teal-800">#{doc.last_issued_token}</div>
                </div>
              </div>
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              {!doc.doctor_arrived ? (
                <button
                  type="button"
                  disabled={busyId === doc.id || !doc.is_available_today}
                  onClick={() => handleMarkArrived(doc, true)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                >
                  <UserCheck className="h-3.5 w-3.5" />
                  Mark Doctor Arrived
                </button>
              ) : (
                <button
                  type="button"
                  disabled={busyId === doc.id}
                  onClick={() => handleMarkArrived(doc, false)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Reset to Waiting
                </button>
              )}

              <button
                type="button"
                disabled={busyId === doc.id || !doc.is_available_today}
                onClick={() => handleNextToken(doc)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-teal-300 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-900 hover:bg-teal-100 disabled:opacity-50"
              >
                <FastForward className="h-3.5 w-3.5" />
                + Next Patient Token
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
