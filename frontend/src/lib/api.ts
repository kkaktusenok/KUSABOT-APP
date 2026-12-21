export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8001';

export interface Message {
  role: 'user' | 'bot';
  text: string;
  error?: boolean;
}

export interface Chat {
  id: string;
  title: string;
  messages: Message[];
}

export interface Stats {
  time: string;
  cpu: number;
  ram_pct: number;
  ram_gb: string;
  app_cpu: number;
  app_ram: string;
}

/** Sends the whole conversation and calls onToken for each piece of the reply. */
export async function streamReply(
  messages: Message[],
  model: string,
  onToken: (token: string) => void,
): Promise<void> {
  const res = await fetch(`${API_URL}/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      model: model || null,
      messages: messages
        .filter(m => !m.error && m.text)
        .map(m => ({ role: m.role === 'bot' ? 'assistant' : 'user', content: m.text })),
    }),
  });
  if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);

  const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += value;
    const lines = buffer.split('\n');
    buffer = lines.pop() ?? ''; // the last line may be incomplete
    for (const line of lines) {
      if (!line) continue;
      const event = JSON.parse(line);
      if (event.error) throw new Error(event.error);
      if (event.token) onToken(event.token);
      if (event.done) return;
    }
  }
  throw new Error('Connection closed before the reply was complete');
}
