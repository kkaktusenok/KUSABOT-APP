'use client';
import { useRef, useState, type ReactNode } from 'react';
import { Check, Copy, Hash } from 'lucide-react';

export default function CodeBlock({ children }: { children?: ReactNode }) {
  const [copied, setCopied] = useState(false);
  const pre = useRef<HTMLPreElement>(null);

  const copy = () => {
    // Highlighted code is a tree of spans, so read the text from the DOM
    navigator.clipboard.writeText((pre.current?.textContent ?? '').replace(/\n$/, ''));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="my-4 rounded-lg overflow-hidden border border-zinc-800 bg-black/40 font-bold">
      <div className="flex items-center justify-between bg-zinc-900/80 px-4 py-2 text-[10px] border-b border-zinc-800 text-zinc-400 font-mono uppercase tracking-widest">
        <span className="flex items-center gap-2"><Hash size={12} /> CODE_SNIPPET</span>
        <button onClick={copy} className="hover:text-green-500 flex items-center gap-1 transition-colors uppercase">
          {copied ? <Check size={12} /> : <Copy size={12} />} {copied ? 'DONE' : 'COPY'}
        </button>
      </div>
      <pre ref={pre} className="p-4 overflow-x-auto text-sm text-zinc-300 font-mono font-bold">{children}</pre>
    </div>
  );
}
