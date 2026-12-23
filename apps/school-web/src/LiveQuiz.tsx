import { useEffect, useRef, useState } from "react";

type Role = "admin" | "teacher" | "faculty" | "student";
type Assessment = { id: string; title: string; is_published: boolean };
type Session = { id: string; assessment_id: string; assessment_title: string; join_code: string; status: string; participant_count: number };
type Question = { id: string; prompt: string; question_type: string; marks: string; options: { id: string; text: string; position: number }[] };
type BoardRow = { rank: number; participant: string; score: string };
const API = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api").replace(/\/$/, "");

export default function LiveQuiz({ role }: { role: Role }) {
  const [token, setToken] = useState(() => localStorage.getItem("saraban_token") || "");
  const [assessments, setAssessments] = useState<Assessment[]>([]);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [assessmentId, setAssessmentId] = useState("");
  const [joinCode, setJoinCode] = useState("");
  const [session, setSession] = useState<Session | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<Record<string, string[]>>({});
  const [board, setBoard] = useState<BoardRow[]>([]);
  const [message, setMessage] = useState("Connect with your institution account to load live quizzes.");
  const [busy, setBusy] = useState(false);
  const socket = useRef<WebSocket | null>(null);
  const staff = role === "admin" || role === "teacher" || role === "faculty";

  async function request(path: string, init: RequestInit = {}) {
    const response = await fetch(API + path, {
      ...init,
      headers: { "Content-Type": "application/json", Authorization: "Token " + token, ...(init.headers || {}) },
    });
    const data = response.status === 204 ? null : await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data?.detail || JSON.stringify(data) || "Request failed");
    return data;
  }

  async function load() {
    if (!token.trim()) { setMessage("Enter your API token to connect."); return; }
    setBusy(true);
    try {
      localStorage.setItem("saraban_token", token.trim());
      if (staff) {
        const [a, s] = await Promise.all([request("/assessments/"), request("/live-sessions/")]);
        setAssessments((a.results || a).filter((x: Assessment) => x.is_published));
        setSessions(s.results || s);
      } else {
        const s = await request("/live-sessions/");
        setSessions(s.results || s);
      }
      setMessage("Connected to your institution workspace.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not connect."); }
    finally { setBusy(false); }
  }

  async function createSession() {
    setBusy(true);
    try {
      const data = await request("/live-sessions/", { method: "POST", body: JSON.stringify({ assessment_id: assessmentId }) });
      setSession(data); setSessions(old => [data, ...old]); setMessage("Session created. Share code " + data.join_code + " with students.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not create session."); }
    finally { setBusy(false); }
  }

  async function control(action: "start" | "pause" | "resume" | "end") {
    if (!session) return;
    try {
      const data = await request("/live-sessions/" + session.id + "/" + action + "/", { method: "POST", body: "{}" });
      setSession(data); setMessage("Quiz " + action + " successful.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Action failed."); }
  }

  async function join() {
    setBusy(true);
    try {
      const data = await request("/live-sessions/join/", { method: "POST", body: JSON.stringify({ join_code: joinCode }) });
      setSession(data.session); setQuestions(data.questions || []); setAnswers({});
      const wsUrl = (window.location.protocol === "https:" ? "wss://" : "ws://") + window.location.host + data.websocket_path;
      const ws = new WebSocket(wsUrl);
      socket.current = ws;
      ws.onmessage = event => {
        try {
          const payload = JSON.parse(event.data);
          if (payload.type === "leaderboard_updated") setBoard(payload.leaderboard || []);
          if (payload.type === "quiz_ended") setMessage("This live quiz has ended.");
          if (payload.type === "quiz_paused") setMessage("The teacher paused the quiz.");
          if (payload.type === "quiz_resumed") setMessage("The quiz has resumed.");
          if (payload.type === "quiz_started") setMessage("The quiz has started. Submit your answers.");
        } catch { /* Ignore malformed realtime messages. */ }
      };
      setMessage("Joined session " + data.session.join_code + ". Waiting for the teacher.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not join quiz."); }
    finally { setBusy(false); }
  }

  async function submitAnswer(questionId: string) {
    if (!session) return;
    try {
      await request("/live-sessions/" + session.id + "/answer/", {
        method: "POST", body: JSON.stringify({ question_id: questionId, selected_option_ids: answers[questionId] || [] }),
      });
      setMessage("Answer submitted.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Answer was not accepted."); }
  }

  async function refreshBoard() {
    if (!session) return;
    try { setBoard(await request("/live-sessions/" + session.id + "/leaderboard/")); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Could not load leaderboard."); }
  }

  useEffect(() => () => socket.current?.close(), []);
  useEffect(() => { if (token && !session) load(); }, []);

  return <section className="live-quiz">
    <div className="live-quiz-head"><div><span className="eyebrow">REAL-TIME ASSESSMENTS</span><h2>Live Quiz Studio</h2><p>Host interactive quizzes or join a session using its access code.</p></div><span className="live-status">{session?.status || "Ready"}</span></div>
    <div className="live-notice" role="status">{message}</div>
    <div className="live-card"><label>Institution API token<input type="password" value={token} onChange={e => setToken(e.target.value)} placeholder="Paste your login token" autoComplete="off"/></label><button className="primary-button" disabled={busy || !token.trim()} onClick={load}>{busy ? "Connecting…" : "Connect / refresh"}</button><small>Use the token returned by the Saraban login API. It is stored only in this browser's local storage.</small></div>
    {staff ? <div className="live-card"><h3>Create a live session</h3><label>Published assessment<select value={assessmentId} onChange={e => setAssessmentId(e.target.value)}><option value="">Select an assessment</option>{assessments.map(a => <option key={a.id} value={a.id}>{a.title}</option>)}</select></label><button className="primary-button" disabled={!assessmentId || busy} onClick={createSession}>Create session</button></div> : <div className="live-card"><h3>Join a quiz</h3><label>Join code<input value={joinCode} onChange={e => setJoinCode(e.target.value.toUpperCase())} maxLength={8} placeholder="Enter teacher's code"/></label><button className="primary-button" disabled={!joinCode.trim() || busy} onClick={join}>Join live quiz</button></div>}
    {session && <div className="live-card"><div className="live-session-top"><div><h3>{session.assessment_title}</h3><p>Join code <strong className="join-code">{session.join_code}</strong> · {session.participant_count} participants</p></div><span className="live-status">{session.status}</span></div>
      {staff ? <div className="live-controls"><button className="primary-button" onClick={() => control("start")}>Start</button><button className="secondary-button" onClick={() => control("pause")}>Pause</button><button className="secondary-button" onClick={() => control("resume")}>Resume</button><button className="secondary-button" onClick={() => control("end")}>End quiz</button><button className="secondary-button" onClick={refreshBoard}>Refresh leaderboard</button></div> : <div className="live-questions">{questions.map((q, i) => <article className="live-question" key={q.id}><h4>{i + 1}. {q.prompt}</h4>{q.options.map(o => <label className="live-option" key={o.id}><input type={q.question_type === "multiple_choice" ? "checkbox" : "radio"} name={q.id} checked={(answers[q.id] || []).includes(o.id)} onChange={e => setAnswers(old => ({ ...old, [q.id]: q.question_type === "multiple_choice" ? (e.target.checked ? [...(old[q.id] || []), o.id] : (old[q.id] || []).filter(id => id !== o.id)) : [o.id] }))}/>{o.text}</label>)}<button className="secondary-button" onClick={() => submitAnswer(q.id)}>Submit answer</button></article>)}</div>}
      <div className="live-board"><div className="live-session-top"><h3>Leaderboard</h3><button className="secondary-button" onClick={refreshBoard}>Refresh</button></div>{board.length ? board.map(row => <div className="live-board-row" key={row.rank}><b>#{row.rank}</b><span>{row.participant}</span><strong>{row.score}</strong></div>) : <p>Leaderboard updates appear after students submit answers.</p>}</div>
    </div>}
    {sessions.length > 0 && <div className="live-card"><h3>Available sessions</h3>{sessions.map(s => <button className="live-session-row" key={s.id} onClick={() => { setSession(s); setMessage("Selected session " + s.join_code); }}><span><b>{s.assessment_title}</b><small>Code: {s.join_code} · {s.participant_count} participants</small></span><span className="live-status">{s.status}</span></button>)}</div>}
  </section>;
}
