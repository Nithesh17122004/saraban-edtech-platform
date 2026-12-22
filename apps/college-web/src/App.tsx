const apiBase = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";
export default function App() {
 return <main className="shell"><header><span className="brand-mark">C</span><span>SARABAN <b>EDTECH</b></span></header>
 <section className="hero"><p className="eyebrow">HIGHER EDUCATION PLATFORM</p><h1>Welcome to <span>CampusEngage.</span></h1>
 <p className="intro">A unified academic workspace for colleges and universities to manage courses, assessments and student learning.</p>
 <div className="status"><span className="dot" /> Frontend foundation ready</div><p className="api">Backend endpoint: <code>{apiBase}/health/</code></p></section>
 <section className="tiles"><article><strong>01</strong><h2>Academic structure</h2><p>Departments, programmes, semesters, courses and faculty.</p></article>
 <article><strong>02</strong><h2>Assessment studio</h2><p>Question banks, examinations and question-paper workflows.</p></article>
 <article><strong>03</strong><h2>Academic analytics</h2><p>Outcome mapping, attainment and learning performance insights.</p></article></section>
 <footer>CampusEngage · A Saraban product · Development preview</footer></main>;
}
