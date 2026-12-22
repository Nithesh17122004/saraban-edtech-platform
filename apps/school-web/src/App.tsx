const apiBase = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

export default function App() {
  return <main className="shell">
    <header><span className="brand-mark">S</span><span>SARABAN <b>EDTECH</b></span></header>
    <section className="hero"><p className="eyebrow">SCHOOL LEARNING PLATFORM</p><h1>Welcome to <span>SchoolEngage.</span></h1>
      <p className="intro">A connected learning and academic workspace for schools, teachers, students and families.</p>
      <div className="status"><span className="dot" /> Frontend foundation ready</div>
      <p className="api">Backend endpoint: <code>{apiBase}/health/</code></p>
    </section>
    <section className="tiles">
      <article><strong>01</strong><h2>Academic workspace</h2><p>Classes, sections, subjects and syllabus management.</p></article>
      <article><strong>02</strong><h2>Assessments</h2><p>Question banks, quizzes, assignments and examinations.</p></article>
      <article><strong>03</strong><h2>Learning insights</h2><p>Progress views for educators, learners and families.</p></article>
    </section>
    <footer>SchoolEngage · A Saraban product · Development preview</footer>
  </main>;
}
