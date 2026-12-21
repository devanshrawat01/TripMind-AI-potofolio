import React, { useState } from 'react';
import { MessageSquarePlus, Send, Sparkles } from 'lucide-react';
import type { DiffItem } from '../types/api';

interface ChatMessage {
  role: 'user' | 'assistant';
  text: string;
  diff?: DiffItem[];
  fallback?: string | null;
}

interface CompanionPanelProps {
  onSendInstruction: (instruction: string) => Promise<{
    assistant_message: string;
    diff: DiffItem[];
    fallback_message?: string | null;
  }>;
  sending: boolean;
}

const QUICK_PROMPTS = [
  'Add a street food cafe on day 1',
  'Remove the last stop on day 2',
  'Replace last stop on day 1 with an indoor museum',
  'Move last stop from day 1 to day 2',
];

export const CompanionPanel: React.FC<CompanionPanelProps> = ({
  onSendInstruction,
  sending,
}) => {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      text: 'Tell me what to tweak — I apply minimal add/remove/move/replace patches without regenerating your whole trip.',
    },
  ]);

  const submit = async (text: string) => {
    const cleaned = text.trim();
    if (!cleaned || sending) return;
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', text: cleaned }]);
    try {
      const res = await onSendInstruction(cleaned);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.assistant_message,
          diff: res.diff,
          fallback: res.fallback_message,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: err instanceof Error ? err.message : 'Could not apply that change.',
        },
      ]);
    }
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card">
      <div className="flex items-center gap-2">
        <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
          <MessageSquarePlus className="h-4 w-4" />
        </span>
        <div>
          <h3 className="text-sm font-semibold text-slate-900">AI Travel Companion</h3>
          <p className="text-[11px] text-slate-500">Patch-based editor with diff & version history</p>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-1.5">
        {QUICK_PROMPTS.map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => setInput(q)}
            className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] text-slate-600 transition hover:border-brand-500 hover:text-brand-700"
          >
            {q}
          </button>
        ))}
      </div>

      <div className="mt-3 max-h-72 space-y-2.5 overflow-y-auto pr-1">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`rounded-xl px-3.5 py-2.5 text-xs ${
              m.role === 'user'
                ? 'ml-8 bg-slate-900 text-white'
                : 'mr-4 border border-slate-200/80 bg-slate-50 text-slate-800'
            }`}
          >
            <p className="leading-relaxed">{m.text}</p>
            {m.fallback && (
              <p className="mt-1.5 rounded bg-amber-100 px-2 py-1 text-[11px] text-amber-900">
                {m.fallback}
              </p>
            )}
            {m.diff && m.diff.length > 0 && (
              <div className="mt-2 space-y-1 border-t border-slate-200 pt-2">
                <p className="flex items-center gap-1 font-semibold text-brand-700">
                  <Sparkles className="h-3 w-3" />
                  Applied diff:
                </p>
                {m.diff.map((d, idx) => (
                  <p key={idx} className="font-mono text-[11px] text-slate-700">
                    [{d.op.toUpperCase()}] {d.summary}
                  </p>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void submit(input);
        }}
        className="mt-3 flex gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="e.g., Add a sunset viewpoint on day 1..."
          className="flex-1 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="inline-flex items-center gap-1.5 rounded-xl bg-brand-500 px-3.5 py-2 text-sm font-medium text-white transition hover:bg-brand-600 disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
          {sending ? '...' : 'Apply'}
        </button>
      </form>
    </section>
  );
};
