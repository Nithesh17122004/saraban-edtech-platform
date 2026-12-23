import { useState } from "react";
import LiveQuiz from "./LiveQuiz";
import LearningHub from "./LearningHub";

type Role = "admin" | "teacher" | "student";
type Page = "Overview" | "Classes" | "People" | "Subjects" | "Assessments" | "Calendar" | "Live Quiz" | "Coursework & Resources";

const roleCopy: Record<Role, { label: string; title: string; description: string }> = {
  admin: { label: "School administrator", title: "Good morning, Admin", description: "Here is your school's academic overview for today." },
  teacher: { label: "Teacher", title: "Good morning, Teacher", description: "Your classes, lessons and student progress at a glance." },
  student: { label: "Student", title: "Good morning, Student", description: "Pick up where you left off and stay on track today." },
};

const navItems: Page[] = ["Overview", "Classes", "People", "Subjects", "Assessments", "Live Quiz", "Coursework & Resources", "Calendar"];

export default function App() {
  const [role, setRole] = useState<Role>("admin");
  const [page, setPage] = useState<Page>("Overview");
  const [menuOpen, setMenuOpen] = useState(false);
  const copy = roleCopy[role];

  return (
    <div className="app-shell">
      <aside className={`sidebar ${menuOpen ? "sidebar-open" : ""}`}>
        <a className="brand" href="#" aria-label="SchoolEngage home" onClick={() => { setPage("Overview"); setMenuOpen(false); }}>
          <span className="brand-icon">S</span><span><b>School</b>Engage<small>BY SARABAN</small></span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          {navItems.map((item, index) => (
            <button key={item} className={page === item ? "nav-item active" : "nav-item"} onClick={() => { setPage(item); setMenuOpen(false); }}>
              <span className="nav-symbol">{["⌂", "▦", "♙", "▤", "✓", "▣"][index]}</span>{item}
              {item === "Assessments" && <span className="nav-count">3</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom"><div className="help-card"><b>Need a hand?</b><p>Find help using SchoolEngage.</p><button onClick={() => setPage("Overview")}>Help centre ↗</button></div><div className="sidebar-foot">Secure school workspace</div></div>
      </aside>

      {menuOpen && <button className="mobile-scrim" aria-label="Close navigation" onClick={() => setMenuOpen(false)} />}
      <main className="main-area">
        <header className="topbar">
          <button className="menu-toggle" aria-label="Toggle navigation" aria-expanded={menuOpen} onClick={() => setMenuOpen(!menuOpen)}>☰</button>
          <div className="breadcrumb">School workspace <span>/</span> <b>{page}</b></div>
          <div className="top-actions">
            <span className="today-label">MON, 22 DEC 2026</span>
            <button className="icon-button" aria-label="Notifications">♧<i /></button>
            <label className="role-picker"><span>Preview as</span><select value={role} onChange={e => setRole(e.target.value as Role)} aria-label="Preview dashboard role"><option value="admin">Administrator</option><option value="teacher">Teacher</option><option value="student">Student</option></select></label>
            <div className="avatar">{role === "admin" ? "AD" : role === "teacher" ? "TR" : "ST"}</div>
          </div>
        </header>

        <div className="page-content">
          <section className="welcome-row"><div><div className="eyebrow">SCHOOL OVERVIEW</div><h1>{page === "Overview" ? copy.title : page}</h1><p>{page === "Overview" ? copy.description : `Manage and explore your school's ${page.toLowerCase()} workspace.`}</p></div><button className="primary-button" onClick={() => setPage(role === "student" ? "Assessments" : role === "teacher" ? "Classes" : "People")}>{role === "student" ? "View my work" : role === "teacher" ? "My classes" : "+ Add people"}</button></section>

          {page === "Live Quiz" ? <LiveQuiz role={role} /> : page === "Coursework & Resources" ? <LearningHub role={role} scope="school" /> : page === "Overview" ? <>
            <section className="metric-grid" aria-label="School summary">
              {(role === "admin" ? [["Students","1,248","+4.8% this term","♙"],["Teachers","68","Across 12 departments","♧"],["Classes","42","6 sections need review","▦"],["Assessments","18","5 due this week","✓"]] : role === "teacher" ? [["My classes","5","Across 3 grades","▦"],["My students","146","Across all sections","♙"],["Pending reviews","12","Assignments to grade","✓"],["Next class","10:30 AM","Grade 8 · Mathematics","◷"]] : [["My subjects","6","This academic year","▤"],["Assignments","3","Due this week","✓"],["Upcoming tests","2","Prepare ahead","◷"],["Attendance","96%","Your current average","♙"]]).map(([label,value,note,icon]) => <article className="metric-card" key={label}><div className="metric-top"><span>{label}</span><span className="metric-icon">{icon}</span></div><strong>{value}</strong><small>{note}</small></article>)}
            </section>
            <section className="content-grid">
              <article className="panel schedule-panel"><div className="panel-heading"><div><h2>{role === "student" ? "Today's learning" : role === "teacher" ? "Today's timetable" : "School activity"}</h2><p>Monday, 22 December</p></div><button className="text-button" onClick={() => setPage("Calendar")}>View calendar ↗</button></div>
                <div className="schedule-list">{(role === "student" ? [["09:00","Mathematics","Room 204 · Mr. Kumar"],["10:30","Science","Lab 02 · Ms. Priya"],["13:00","English","Room 108 · Mrs. Devi"]] : role === "teacher" ? [["09:00","Grade 8 · Mathematics","Room 204 · 32 students"],["10:30","Grade 9 · Mathematics","Room 206 · 28 students"],["13:00","Planning period","Staff room"]] : [["08:45","Morning assembly","Main auditorium"],["10:00","Teacher coordination","Conference room"],["14:00","Term review meeting","Admin block"]]).map(([time,title,meta]) => <div className="schedule-item" key={time}><time>{time}</time><span className="timeline-dot" /><div><b>{title}</b><small>{meta}</small></div></div>)}</div>
              </article>
              <article className="panel task-panel"><div className="panel-heading"><div><h2>{role === "student" ? "Your to-do list" : "Needs your attention"}</h2><p>A few things to keep moving</p></div><span className="soft-pill">This week</span></div>
                {(role === "student" ? [["Submit science worksheet","Due today"],["Revise chapter 6","Mathematics"],["Prepare English speech","Due Friday"]] : role === "teacher" ? [["Review submitted assignments","12 waiting"],["Publish next week's lesson","Due tomorrow"],["Update attendance","Grade 8 · Today"]] : [["Review new admissions","8 applications"],["Approve class sections","2 pending"],["Check teacher attendance","Today"]]).map(([title,meta]) => <div className="task-row" key={title}><span className="task-check">✓</span><div><b>{title}</b><small>{meta}</small></div><span className="task-arrow">›</span></div>)}
              </article>
            </section>
            <section className="panel quick-panel"><div className="panel-heading"><div><h2>Quick access</h2><p>Commonly used tools for your role</p></div></div><div className="quick-grid">{(role === "student" ? [["▤","Learning materials","Open your study resources","Subjects"],["✓","My assessments","Tests and assignments","Assessments"],["◷","My timetable","Your weekly schedule","Calendar"]] : role === "teacher" ? [["▦","Class register","View your class lists","Classes"],["✓","Question bank","Create and review questions","Assessments"],["▤","Subject resources","Manage lesson materials","Subjects"]] : [["♙","Manage people","Students and teachers","People"],["▦","Classes & sections","Organise school classes","Classes"],["▤","Subject catalogue","Manage school subjects","Subjects"]]).map(([icon,title,desc,target]) => <button className="quick-link" key={title} onClick={() => setPage(target as Page)}><span>{icon}</span><div><b>{title}</b><small>{desc}</small></div><i>↗</i></button>)}</div></section>
          </> : <section className="panel empty-workspace"><div className="empty-icon">▦</div><h2>{page} workspace</h2><p>This area is ready for the {page.toLowerCase()} workflows. Your access level is <b>{copy.label}</b>.</p><button className="primary-button" onClick={() => setPage("Overview")}>Back to overview</button></section>}
          <footer className="app-footer"><span>© 2026 Saraban · SchoolEngage</span><span>Built for better learning <b>•</b> Help & support</span></footer>
        </div>
      </main>
    </div>
  );
}
