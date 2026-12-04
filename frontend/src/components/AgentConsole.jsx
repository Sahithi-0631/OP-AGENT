import React, { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Bot, Send, Stethoscope, User } from 'lucide-react';
import { api } from '../api/client';

const QUICK_PROMPTS = [
  'Is Dr. Meera Nair available at AIG Hospitals Hyderabad today? Book an OP for Ramesh',
  'Find an orthopedic doctor available in Kurnool right now',
  'Book Cardiology OP at Amrutha Heart Hospital Kurnool',
  'Book Neurology OP at KIMS Hyderabad',
];

function buildWelcomeMessage(city) {
  return `Autonomous OP Concierge active for **${city}**. Ask about any doctor or hospital in **${city}** or across India (Hyderabad, Bengaluru, Chennai). When a doctor is sitting today, I will immediately secure the next OP token without manual time-slot selection.`;
}

const MARKDOWN_COMPONENTS = {
  p: ({ children }) => <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>,
  strong: ({ children }) => <strong className="font-semibold text-slate-950">{children}</strong>,
  ul: ({ children }) => <ul className="mb-2 list-disc space-y-1 pl-4 last:mb-0">{children}</ul>,
  ol: ({ children }) => <ol className="mb-2 list-decimal space-y-1 pl-4 last:mb-0">{children}</ol>,
  li: ({ children }) => <li className="leading-relaxed">{children}</li>,
  code: ({ inline, children }) =>
    inline ? (
      <code className="rounded bg-slate-200/70 px-1 py-0.5 font-mono text-[12px] text-slate-900">
        {children}
      </code>
    ) : (
      <pre className="mt-2 overflow-x-auto rounded-lg border border-slate-200 bg-white p-2.5 font-mono text-[11px] text-slate-700">
        <code>{children}</code>
      </pre>
    ),
};

export default function AgentConsole({
  userCity,
  patientProfile,
  onChangeProfile,
  onBookingCreated,
}) {
  const [messages, setMessages] = useState([
    {
      role: 'model',
      isWelcome: true,
      text: buildWelcomeMessage(userCity),
      bookings: [],
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  // Sync top-bar city selector with chat welcome message immediately
  useEffect(() => {
    setMessages((prev) =>
      prev.map((m, idx) =>
        idx === 0 && m.isWelcome ? { ...m, text: buildWelcomeMessage(userCity) } : m
      )
    );
  }, [userCity]);

  async function sendPrompt(text) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    const history = messages.map((m) => ({ role: m.role, text: m.text }));
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }]);
    setInput('');
    setLoading(true);

    try {
      const res = await api.chatAgent({
        user_message: trimmed,
        current_city: userCity,
        history,
        patient_name: patientProfile.name || '',
        patient_phone: patientProfile.phone || '',
        telegram_chat_id: patientProfile.telegramChatId || undefined,
      });

      setMessages((prev) => [
        ...prev,
        {
          role: 'model',
          text: res.reply,
          bookings: res.bookings_created || [],
        },
      ]);

      // Always refresh My Active OPs immediately after every chat turn (Tier 1 & Tier 2)
      await onBookingCreated();
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'model',
          text: `Unable to reach OP Agent: ${err.message}`,
          bookings: [],
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="flex h-[calc(100vh-145px)] min-h-[620px] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      {/* Pane Header */}
      <div className="flex items-center justify-between border-b border-slate-200 bg-slate-900 px-4 py-3 text-white">
        <div className="flex items-center gap-2">
          <Stethoscope className="h-4 w-4 text-teal-400" />
          <h2 className="text-sm font-semibold tracking-tight">
            Autonomous OP Concierge Chat
          </h2>
        </div>
        <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-teal-300">
          City: {userCity}
        </span>
      </div>

      {/* Patient Registration Strip */}
      <div className="grid grid-cols-1 gap-2 border-b border-slate-200 bg-slate-50 px-4 py-2.5 sm:grid-cols-3">
        <div>
          <label className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            <User className="h-3 w-3" /> Patient Name
          </label>
          <input
            type="text"
            value={patientProfile.name}
            onChange={(e) => onChangeProfile({ ...patientProfile, name: e.target.value })}
            placeholder="e.g., Sai Kiran"
            className="mt-0.5 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-900 focus:border-teal-600 focus:outline-none"
          />
        </div>
        <div>
          <label className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Mobile Number
          </label>
          <input
            type="text"
            value={patientProfile.phone}
            onChange={(e) => onChangeProfile({ ...patientProfile, phone: e.target.value })}
            placeholder="e.g., 9876543210"
            className="mt-0.5 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-900 focus:border-teal-600 focus:outline-none"
          />
        </div>
        <div>
          <label className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Telegram Chat ID (Opt)
          </label>
          <input
            type="text"
            value={patientProfile.telegramChatId}
            onChange={(e) =>
              onChangeProfile({ ...patientProfile, telegramChatId: e.target.value })
            }
            placeholder="Optional chat ID"
            className="mt-0.5 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-900 focus:border-teal-600 focus:outline-none"
          />
        </div>
      </div>

      {/* Chat Transcript */}
      <div className="flex-1 space-y-3.5 overflow-y-auto p-4">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[90%] rounded-xl px-4 py-3 text-sm leading-relaxed ${
                m.role === 'user'
                  ? 'bg-teal-700 text-white'
                  : 'border border-slate-200 bg-slate-50 text-slate-800'
              }`}
            >
              {m.role === 'model' && (
                <div className="mb-1.5 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-teal-800">
                  <Bot className="h-3.5 w-3.5" />
                  Hospital OP Concierge
                </div>
              )}

              {m.role === 'model' ? (
                <div className="text-[13px] text-slate-800">
                  <ReactMarkdown components={MARKDOWN_COMPONENTS}>{m.text}</ReactMarkdown>
                </div>
              ) : (
                <div className="whitespace-pre-wrap text-[13px]">{m.text}</div>
              )}

              {m.bookings &&
                m.bookings.map((bk) => (
                  <div
                    key={bk.id}
                    className="mt-2.5 rounded-lg border border-teal-200 bg-white p-2.5 text-xs shadow-sm"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-slate-900">
                        {bk.hospital_name} • {bk.hospital_city}
                      </span>
                      <span className="rounded bg-teal-700 px-2 py-0.5 font-mono font-bold text-white tabular-nums">
                        TOKEN #{bk.op_token}
                      </span>
                    </div>
                    <p className="mt-1 text-slate-600">
                      {bk.doctor_name} ({bk.specialty}) •{' '}
                      <span className="font-mono font-semibold">{bk.booking_code}</span>
                    </p>
                  </div>
                ))}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-xs text-slate-500">
              Checking doctor availability &amp; securing OP token...
            </div>
          </div>
        )}
      </div>

      {/* Quick-Test Prompt Chips & Input */}
      <div className="border-t border-slate-200 bg-slate-50 p-3">
        <div className="mb-2">
          <div className="mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
            Quick-Test Prompts
          </div>
          <div className="flex flex-wrap gap-1.5">
            {QUICK_PROMPTS.map((qp) => (
              <button
                key={qp}
                type="button"
                onClick={() => sendPrompt(qp)}
                className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-left text-[11px] font-medium text-slate-700 transition hover:border-teal-500 hover:bg-teal-50/40 hover:text-teal-900"
              >
                {qp}
              </button>
            ))}
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendPrompt(input);
          }}
          className="flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={`Ask about doctors or hospitals in ${userCity} or across India...`}
            className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-teal-600 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            Send
          </button>
        </form>
      </div>
    </section>
  );
}
