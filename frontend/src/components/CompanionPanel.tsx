import React, { useState } from 'react';
import { Feather, Send, Sparkles } from 'lucide-react';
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
      text: 'Request a quiet revision below. I amend your itinerary with surgical add, remove, move, or replace edits — preserving everything you already love.',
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
    <section className="border editorial-rule bg-paper p-6">
      <div className="flex items-center gap-3 border-b editorial-rule pb-4">
        <span className="flex h-8 w-8 items-center justify-center border border-forest/25 bg-ivory text-terracotta">
          <Feather className="h-4 w-4" />
        </span>
        <div>
          <h3 className="font-serif text-xl font-medium text-forest">AI Travel Companion</h3>
          <p className="text-[10px] uppercase tracking-[0.16em] text-stone-muted">
            Editorial patch editor · diff &amp; versions
          </p>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap gap-1.5">
        {QUICK_PROMPTS.map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => setInput(q)}
            className="border border-stone/45 bg-ivory px-2.5 py-1 text-[11px] text-slateink transition hover:border-terracotta hover:text-terracotta-dark"
          >
            {q}
          </button>
        ))}
      </div>

      <div className="mt-4 max-h-72 space-y-2.5 overflow-y-auto pr-1">
        {messages.map((m, i) => (
          <div
            key={i}
            className={`px-4 py-3 text-xs leading-relaxed ${
              m.role === 'user'
                ? 'ml-8 bg-forest text-ivory'
                : 'mr-4 border-l-2 border-terracotta bg-ivory text-slateink'
            }`}
          >
            <p>{m.text}</p>
            {m.fallback && (
              <p className="mt-2 border border-terracotta/40 bg-terracotta/10 px-2.5 py-1.5 text-[11px] text-forest">
                {m.fallback}
              </p>
            )}
            {m.diff && m.diff.length > 0 && (
              <div className="mt-2.5 space-y-1 border-t editorial-rule pt-2">
                <p className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-[0.16em] text-terracotta-dark">
                  <Sparkles className="h-3 w-3" />
                  Applied diff:
                </p>
                {m.diff.map((d, idx) => (
                  <p key={idx} className="font-mono text-[11px] text-forest">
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
        className="mt-4 flex border-b border-forest/40 pb-1"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="e.g., Add a sunset viewpoint on day 1..."
          className="flex-1 bg-transparent px-1 py-2 text-sm text-forest placeholder:text-stone-muted outline-none"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="inline-flex items-center gap-1.5 bg-forest px-4 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-ivory transition hover:bg-terracotta disabled:opacity-50"
        >
          <Send className="h-3 w-3" />
          {sending ? '...' : 'Apply'}
        </button>
      </form>
    </section>
  );
};
