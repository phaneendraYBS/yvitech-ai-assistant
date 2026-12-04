const { useState, useEffect, useRef } = React;

const API_BASE = "http://127.0.0.1:8000/api";

const INITIAL_PILLS = ["Oracle", "SAP", "AI", "Web", "Cyber Security", "Talk to Sales"];

function formatRichText(text) {
  if (typeof text !== "string" || !text) return "";
  let html = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\*\*(.*?)\*\*/g, "<strong class='font-semibold text-slate-900'>$1</strong>")
    .replace(/([a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+\.[a-zA-Z0-9_-]+)/g, "<a href='mailto:$1' class='text-purple-600 underline hover:text-purple-800'>$1</a>")
    .replace(/(\+\d{2,3}-\d{8,12})/g, "<a href='tel:$1' class='text-purple-600 font-medium hover:underline'>$1</a>");

  const lines = html.split("\n");
  let formatted = "";
  let inList = false;

  lines.forEach((line) => {
    const trimmed = line.trim();
    if (trimmed.startsWith("• ") || trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
      if (!inList) {
        formatted += "<ul class='list-disc pl-4 my-1.5 space-y-1'>";
        inList = true;
      }
      formatted += `<li>${trimmed.substring(2)}</li>`;
    } else {
      if (inList) {
        formatted += "</ul>";
        inList = false;
      }
      if (trimmed === "") {
        formatted += "<div class='h-2'></div>";
      } else {
        formatted += `<p class='leading-relaxed'>${line}</p>`;
      }
    }
  });
  if (inList) formatted += "</ul>";
  return formatted;
}

function App() {
  const [isOpen, setIsOpen] = useState(true);
  const [isExpanded, setIsExpanded] = useState(false);
  const [messages, setMessages] = useState([]);
  const [quickReplies, setQuickReplies] = useState(INITIAL_PILLS);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(() => {
    const existing = sessionStorage.getItem("yvi_session_id");
    if (existing) return existing;
    const fresh = "yvi_" + Math.random().toString(36).substring(2, 11);
    sessionStorage.setItem("yvi_session_id", fresh);
    return fresh;
  });

  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  useEffect(() => {
    loadWelcome();
  }, []);

  async function loadWelcome() {
    setIsLoading(true);
    try {
      const res = await fetch(`${API_BASE}/welcome`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setMessages([
        {
          id: Date.now(),
          sender: "bot",
          text: data.reply || "Hello! Welcome to YVI Technologies. How can I help you today?",
          time: getTime(),
        },
      ]);
      setQuickReplies(INITIAL_PILLS);
    } catch {
      setMessages([
        {
          id: Date.now(),
          sender: "bot",
          text: "Backend offline. Start FastAPI on port 8000 and refresh.",
          time: getTime(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  function getTime() {
    return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function resetChat() {
    const fresh = "yvi_" + Math.random().toString(36).substring(2, 11);
    sessionStorage.setItem("yvi_session_id", fresh);
    setSessionId(fresh);
    setMessages([]);
    loadWelcome();
  }

  async function handleSend(overrideText) {
    const text = (overrideText ?? input).trim();
    if (!text || isLoading) return;

    const queryMap = {
      Oracle: "What Oracle ERP, HCM, and SCM solutions does YVI Technologies offer?",
      SAP: "What SAP enterprise solutions does YVI Technologies provide?",
      AI: "Can you explain YVI Technologies' Data, AI, and RPA automation solutions?",
      Web: "What web and digital development services does YVI Technologies offer?",
    };
    const actualPrompt = queryMap[text] || text;

    if (!isOpen) setIsOpen(true);
    setInput("");
    setMessages((prev) => [...prev, { id: Date.now(), sender: "user", text: actualPrompt, time: getTime() }]);
    setIsLoading(true);

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, message: actualPrompt }),
      });
      if (!res.ok) throw new Error("Server error");
      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { id: Date.now() + 1, sender: "bot", text: data.reply, time: getTime() },
      ]);
      if (data.quick_replies && data.quick_replies.length > 0) {
        setQuickReplies(data.quick_replies);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          sender: "bot",
          text: "Unable to connect to YVI Tech Assistant right now. Please contact **info@yvitech.com** or call **+91-9014986761**.",
          time: getTime(),
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 font-sans">
      <header className="bg-white border-b border-slate-200 sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-6 h-20 flex items-center justify-between">
          <button
            onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
            className="flex items-center gap-2 text-left"
          >
            <div className="px-3 py-1.5 rounded-2xl border-2 border-sky-400 bg-sky-50/60 flex flex-col items-center leading-none">
              <span className="text-xl font-extrabold tracking-tight text-blue-700">YVi</span>
              <span className="text-[9px] font-bold tracking-widest text-sky-600 uppercase">TECH</span>
            </div>
          </button>

          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600">
            <button
              onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
              className="text-purple-600 font-semibold"
            >
              Home
            </button>
            <button onClick={() => handleSend("What is the company overview and mission of YVI Technologies?")} className="hover:text-slate-900">
              About us
            </button>
            <button onClick={() => handleSend("What services does YVI Technologies offer?")} className="hover:text-slate-900">
              Explore Services &#9662;
            </button>
            <button onClick={() => handleSend("Tell me about YVI Technologies products and platforms.")} className="hover:text-slate-900">
              Products
            </button>
            <button onClick={() => handleSend("What skill development and training programs does YVITECH offer?")} className="hover:text-slate-900">
              Skill Development
            </button>
          </nav>

          <button
            onClick={() => handleSend("I would like to talk to sales")}
            className="bg-gradient-to-r from-indigo-500 to-purple-500 hover:from-indigo-600 hover:to-purple-600 text-white text-sm font-semibold px-6 py-2.5 rounded-full shadow-md transition"
          >
            Contact Us
          </button>
        </div>
      </header>

      <main
        className="flex-1 relative flex items-center justify-center text-center px-6 py-20 overflow-hidden"
        style={{
          backgroundImage:
            "radial-gradient(circle at 25% 35%, rgba(56, 189, 248, 0.16), transparent 45%), radial-gradient(circle at 75% 65%, rgba(168, 85, 247, 0.22), transparent 50%), linear-gradient(135deg, #050816 0%, #0b132b 55%, #111827 100%)",
        }}
      >
        <div
          className="absolute inset-0 opacity-20 pointer-events-none"
          style={{
            backgroundImage:
              "linear-gradient(to right, rgba(99, 102, 241, 0.25) 1px, transparent 1px), linear-gradient(to bottom, rgba(99, 102, 241, 0.25) 1px, transparent 1px)",
            backgroundSize: "48px 48px",
          }}
        />

        <div className="relative z-10 max-w-4xl mx-auto">
          <h1 className="text-4xl sm:text-6xl font-bold tracking-tight text-white leading-[1.12]">
            We turn investments into{" "}
            <span className="block mt-1 text-transparent bg-clip-text bg-gradient-to-r from-indigo-400 via-purple-400 to-fuchsia-400">
              AI-driven, autonomous
            </span>{" "}
            operations.
          </h1>
          <p className="mt-6 text-slate-300 text-base sm:text-xl max-w-3xl mx-auto leading-relaxed font-normal">
            From enterprise platforms and cloud to data, AI, and cybersecurity &mdash; we partner
            with Fortune 1000 organizations to turn technology into sustained competitive
            advantage.
          </p>

          <div className="mt-10 flex flex-wrap items-center justify-center gap-3">
            {["Enterprise Solutions", "Cyber Security", "Data & AI Solutions", "Hyderabad & Dubai Offices"].map(
              (topic) => (
                <button
                  key={topic}
                  onClick={() => handleSend(`Tell me about YVI Technologies ${topic}`)}
                  className="px-4 py-2 rounded-full text-xs font-medium bg-white/10 hover:bg-purple-600/80 text-slate-200 hover:text-white border border-white/15 transition"
                >
                  {topic}
                </button>
              )
            )}
          </div>
        </div>
      </main>

      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          aria-label="Open YVI Tech Assistant"
          className="fixed bottom-5 right-5 z-50 w-14 h-14 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 text-white shadow-2xl flex items-center justify-center font-extrabold text-sm hover:scale-105 transition"
        >
          YVi
        </button>
      )}

      {isOpen && (
        <div
          className={`fixed z-50 bg-white text-slate-800 shadow-2xl border border-slate-200 flex flex-col overflow-hidden transition-all duration-200 ${isExpanded
              ? "bottom-6 right-6 w-[460px] max-w-[calc(100vw-24px)] h-[650px] rounded-2xl"
              : "bottom-6 right-6 w-[380px] max-w-[calc(100vw-24px)] h-[540px] max-h-[calc(100vh-48px)] rounded-2xl"
            }`}
        >
          <div className="bg-gradient-to-r from-indigo-500 via-purple-500 to-fuchsia-500 text-white px-5 py-3.5 flex items-center justify-between shrink-0">
            <span className="font-semibold text-[15px] tracking-tight">YVI Tech Assistant</span>
            <div className="flex items-center gap-3 text-white/90 text-sm">
              <button
                onClick={resetChat}
                title="Reset chat"
                className="hover:text-white transition font-bold"
              >
                &#8635;
              </button>
              <button
                onClick={() => setIsExpanded(!isExpanded)}
                title={isExpanded ? "Compact size" : "Expand size"}
                className="hover:text-white transition font-bold text-base leading-none"
              >
                {isExpanded ? "-" : "+"}
              </button>
              <button
                onClick={() => setIsOpen(false)}
                title="Close"
                className="hover:text-white transition text-lg leading-none"
              >
                &times;
              </button>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-3.5 bg-white chat-scroll">
            {messages.map((m) => (
              <div
                key={m.id}
                className={`flex flex-col ${m.sender === "user" ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-[82%] rounded-2xl px-4 py-3 text-[13.5px] ${m.sender === "user"
                      ? "bg-gradient-to-r from-indigo-500 to-purple-500 text-white rounded-br-sm shadow-sm"
                      : "bg-slate-100 text-slate-800 rounded-bl-sm"
                    }`}
                >
                  {m.sender === "user" ? (
                    <p className="whitespace-pre-wrap leading-relaxed">{m.text}</p>
                  ) : (
                    <div
                      className="space-y-1"
                      dangerouslySetInnerHTML={{ __html: formatRichText(m.text) }}
                    />
                  )}
                  <div
                    className={`text-[10px] mt-1.5 text-right ${m.sender === "user" ? "text-purple-100" : "text-slate-400"
                      }`}
                  >
                    {m.time}
                  </div>
                </div>
              </div>
            ))}

            {isLoading && (
              <div className="flex items-start">
                <div className="bg-slate-100 rounded-2xl rounded-bl-sm px-4 py-3 flex items-center gap-1.5">
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {quickReplies.length > 0 && (
            <div className="px-4 py-2 bg-white flex gap-2 overflow-x-auto no-scrollbar shrink-0">
              {quickReplies.map((qr) => (
                <button
                  key={qr}
                  onClick={() => handleSend(qr)}
                  disabled={isLoading}
                  className="shrink-0 text-xs font-medium px-3.5 py-1.5 rounded-full bg-white text-slate-700 border border-slate-200 hover:border-purple-400 hover:text-purple-700 transition shadow-sm disabled:opacity-50"
                >
                  {qr}
                </button>
              ))}
            </div>
          )}

          <div className="p-3.5 bg-white border-t border-slate-100 shrink-0">
            <div className="flex items-center gap-2 bg-white rounded-full px-4 py-2 border border-slate-200 focus-within:border-purple-400 shadow-sm transition">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask me anything about YVI Tech"
                className="flex-1 bg-transparent text-xs sm:text-sm text-slate-800 placeholder-slate-400 outline-none"
              />
              <button
                onClick={() => handleSend()}
                disabled={!input.trim() || isLoading}
                className="w-8 h-8 rounded-full bg-purple-100 hover:bg-purple-600 text-purple-600 hover:text-white disabled:opacity-40 flex items-center justify-center transition shrink-0"
                aria-label="Send message"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth="2.2" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" />
                </svg>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
