import { useEffect, useMemo, useRef, useState } from "react";
import { WsClient } from "./services/wsClient";

const wsUrl = "ws://127.0.0.1:8000/ws/realtime";

function App() {
  const [connected, setConnected] = useState(false);
  const [botState, setBotState] = useState<'idle' | 'listening' | 'processing' | 'executed'>('idle');
  const botStateTimeout = useRef<NodeJS.Timeout | null>(null);

  const wsClient = useMemo(() => new WsClient(), []);
  const bootedRef = useRef(false);
  const greetedRef = useRef(false);
  const pollTimerRef = useRef<number | null>(null);

  const speak = (text: string) => {
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "es-ES";
    utterance.rate = 1;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  };

  const getGreetingByTime = () => {
    const hour = new Date().getHours();
    if (hour < 12) return "Hola, muy buenos dias ingeniero Joseph.";
    if (hour < 19) return "Hola, muy buenas tardes ingeniero Joseph.";
    return "Hola, muy buenas noches ingeniero Joseph.";
  };

  const connect = () => {
    if (connected) {
      return;
    }
    wsClient.connect(wsUrl, (msg) => {
      try {
        const event = JSON.parse(msg);
        if (event.type === 'listening') {
          setBotState('listening');
          if (botStateTimeout.current) clearTimeout(botStateTimeout.current);
          botStateTimeout.current = setTimeout(() => setBotState('idle'), 1200);
        } else if (event.type === 'processing') {
          setBotState('processing');
          if (botStateTimeout.current) clearTimeout(botStateTimeout.current);
          botStateTimeout.current = setTimeout(() => setBotState('idle'), 1800);
        } else if (event.type === 'executed') {
          setBotState('executed');
          if (botStateTimeout.current) clearTimeout(botStateTimeout.current);
          botStateTimeout.current = setTimeout(() => setBotState('idle'), 2000);
        }
      } catch {
        // ignore non-JSON (echo) messages
      }
    });
  };

  const refreshVoiceStatus = async () => {
    try {
      const response = await fetch("http://127.0.0.1:8000/api/v1/voice/status");
      await response.json();
      setConnected(true);
    } catch {
      setConnected(false);
    }
  };

  useEffect(() => {
    if (bootedRef.current) {
      return;
    }
    bootedRef.current = true;
    connect();
    void refreshVoiceStatus();
    // Poll more frequently (every 1 second) to show real-time feedback
    pollTimerRef.current = window.setInterval(() => {
      void refreshVoiceStatus();
    }, 1000);

    if (!greetedRef.current) {
      const greeting = getGreetingByTime();
      speak(greeting);
      greetedRef.current = true;
    }
  }, []);

  useEffect(() => {
    return () => {
      if (pollTimerRef.current) {
        window.clearInterval(pollTimerRef.current);
      }
    };
  }, []);

  return (
    <div className="flor-shell min-h-screen p-4 text-slate-900">
      <div className="mx-auto max-w-4xl">
        <section className="flor-card flor-hero overflow-hidden rounded-3xl p-5">
          <div className="pointer-events-none absolute -right-24 -top-24 h-56 w-56 rounded-full bg-cyan-200/60 blur-3xl" />
          <div className="pointer-events-none absolute -left-24 bottom-0 h-52 w-52 rounded-full bg-amber-200/50 blur-3xl" />

          <div className="relative z-10 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-cyan-900/80">Asistente en vivo</p>
              <h1 className="mt-1 text-3xl font-black tracking-tight text-slate-900 sm:text-4xl">Flor de Maria AI</h1>
              <p className="mt-1 text-sm text-slate-700">Modo voz libre activo. Dime cualquier comando directamente.</p>
            </div>
            <div className="flor-status-pill">
              <span className={`flor-led ${connected ? "is-on" : ""}`} />
              <span>{connected ? "Backend activo" : "Sin backend"}</span>
            </div>
          </div>

          <div className="flor-bot-wrap relative z-10 mt-5">
            <div className={`flor-wave-shadow ${botState !== 'idle' ? 'flor-bot-glow' : ''}`} />
            <div className={`flor-bot ${botState}`}
                 aria-label="Robot asistente animado" role="img">
              <svg viewBox="0 0 280 280" className="h-52 w-52">
                <defs>
                  <linearGradient id="botHead" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stopColor="#123f5f" />
                    <stop offset="100%" stopColor="#0f1f3d" />
                  </linearGradient>
                </defs>
                <ellipse cx="140" cy="203" rx="63" ry="53" fill="#d7dde2" />
                <rect x="70" y="48" width="140" height="110" rx="45" fill="#e7ecef" />
                <rect x="80" y="58" width="120" height="82" rx="35" fill="url(#botHead)" />
                <ellipse cx="116" cy="98" rx="16" ry="11" className={`flor-eye ${botState}`}/>
                <ellipse cx="164" cy="98" rx="16" ry="11" className={`flor-eye ${botState}`}/>
                <ellipse cx="140" cy="122" rx="11" ry="8" className={`flor-eye ${botState}`}/>
                <path d="M176 49c7-14 29-17 40-4" stroke="#445f7b" strokeWidth="6" fill="none" strokeLinecap="round" className="flor-wave-arm" />
              </svg>
            </div>
            <div className="flor-greet-bubble">Hola Joseph, estoy flotando y lista para ayudarte.</div>
          </div>
        </section>
      </div>
    </div>
  );
}

export default App;
