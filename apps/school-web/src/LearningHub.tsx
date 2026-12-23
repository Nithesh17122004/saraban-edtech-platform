import { useEffect, useState } from "react";
import type { FormEvent } from "react";

type Role = "admin" | "teacher" | "faculty" | "student";
type Row = Record<string, any>;
const API = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api").replace(new RegExp("/$"), "");
const arr = (value: any): Row[] => Array.isArray(value) ? value : value?.results || [];

export default function LearningHub({ role, scope }: { role: Role; scope: "school" | "campus" }) {
  const [token, setToken] = useState(() => localStorage.getItem("saraban_token") || "");
  const [slug, setSlug] = useState(() => localStorage.getItem("saraban_institution_slug") || "");
  const [tab, setTab] = useState<"assignments" | "resources">("assignments");
  const [assignments, setAssignments] = useState<Row[]>([]);
  const [resources, setResources] = useState<Row[]>([]);
  const [syllabi, setSyllabi] = useState<Row[]>([]);
  const [sections, setSections] = useState<Row[]>([]);
  const [classes, setClasses] = useState<Row[]>([]);
  const [subjects, setSubjects] = useState<Row[]>([]);
  const [classSubjects, setClassSubjects] = useState<Row[]>([]);
  const [offerings, setOfferings] = useState<Row[]>([]);
  const [message, setMessage] = useState("Connect to your institution to load coursework and learning materials.");
  const [busy, setBusy] = useState(false);
  const [title, setTitle] = useState("");
  const [instructions, setInstructions] = useState("");
  const [syllabusId, setSyllabusId] = useState("");
  const [unit, setUnit] = useState("");
  const [topic, setTopic] = useState("");
  const [sectionId, setSectionId] = useState("");
  const [classSubjectId, setClassSubjectId] = useState("");
  const [offeringId, setOfferingId] = useState("");
  const [dueAt, setDueAt] = useState("");
  const [maxMarks, setMaxMarks] = useState("100");
  const [allowLate, setAllowLate] = useState(false);
  const [assignmentFile, setAssignmentFile] = useState<File | null>(null);
  const [resourceTitle, setResourceTitle] = useState("");
  const [resourceDescription, setResourceDescription] = useState("");
  const [resourceType, setResourceType] = useState<"file" | "link">("file");
  const [resourceUrl, setResourceUrl] = useState("");
  const [resourceFile, setResourceFile] = useState<File | null>(null);
  const [resourceSyllabusId, setResourceSyllabusId] = useState("");
  const [resourceUnit, setResourceUnit] = useState("");
  const [resourceTopic, setResourceTopic] = useState("");
  const staff = role !== "student";

  async function request(path: string, init: RequestInit = {}) {
    const headers = new Headers(init.headers || {});
    headers.set("Authorization", "Bearer " + token.trim());
    headers.set("X-Institution-Slug", slug.trim());
    if (!(init.body instanceof FormData) && init.body !== undefined) headers.set("Content-Type", "application/json");
    const response = await fetch(API + path, { ...init, headers });
    const data = response.status === 204 ? null : await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data?.detail || JSON.stringify(data) || "Request failed");
    return data;
  }

  async function load() {
    if (!token.trim() || !slug.trim()) { setMessage("Enter your bearer token and institution slug to connect."); return; }
    setBusy(true);
    try {
      localStorage.setItem("saraban_token", token.trim());
      localStorage.setItem("saraban_institution_slug", slug.trim());
      const [a, r, sy] = await Promise.all([
        request("/coursework/assignments/"), request("/learning-resources/"), request("/syllabi/documents/")
      ]);
      setAssignments(arr(a)); setResources(arr(r)); setSyllabi(arr(sy));
      if (staff && scope === "school") {
        const [s, cs, cl, su] = await Promise.all([request("/school/sections/"), request("/school/class-subjects/"), request("/school/classes/"), request("/school/subjects/")]);
        setSections(arr(s)); setClassSubjects(arr(cs)); setClasses(arr(cl)); setSubjects(arr(su));
      }
      if (staff && scope === "campus") setOfferings(arr(await request("/campus/course-offerings/")));
      setMessage("Connected. Your institution's coursework and learning resources are loaded.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not connect."); }
    finally { setBusy(false); }
  }

  useEffect(() => { if (token && slug) void load(); }, []);

  async function createAssignment(event: FormEvent) {
    event.preventDefault(); setBusy(true);
    try {
      const body = new FormData();
      const fields: Record<string, string> = {
        scope, title, instructions, syllabus_document: syllabusId, syllabus_unit: unit, syllabus_topic: topic,
        due_at: new Date(dueAt).toISOString(), max_marks: maxMarks, allow_late_submissions: String(allowLate),
        is_published: "true",
      };
      if (scope === "school") { fields.section = sectionId; fields.class_subject = classSubjectId; }
      else fields.course_offering = offeringId;
      Object.entries(fields).forEach(([key, value]) => body.append(key, value));
      if (assignmentFile) body.append("attachment", assignmentFile);
      await request("/coursework/assignments/", { method: "POST", body });
      setTitle(""); setInstructions(""); setAssignmentFile(null);
      setMessage("Coursework assignment published.");
      await load();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not publish assignment."); }
    finally { setBusy(false); }
  }

  async function submitWork(event: FormEvent, id: string) {
    event.preventDefault();
    const form = event.currentTarget as HTMLFormElement;
    const input = form.elements.namedItem("submission") as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) { setMessage("Choose your completed coursework file."); return; }
    const body = new FormData(); body.append("file", file);
    setBusy(true);
    try { await request("/coursework/assignments/" + id + "/submit/", { method: "POST", body }); setMessage("Your coursework was submitted."); await load(); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Submission failed."); }
    finally { setBusy(false); }
  }

  async function grade(event: FormEvent, id: string) {
    event.preventDefault();
    const form = event.currentTarget as HTMLFormElement;
    const data = new FormData(form);
    setBusy(true);
    try {
      await request("/coursework/submissions/" + id + "/grade/", { method: "POST", body: JSON.stringify({ marks_awarded: data.get("marks"), feedback: data.get("feedback") }) });
      setMessage("Submission graded and feedback saved."); await load();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not save grade."); }
    finally { setBusy(false); }
  }

  async function createResource(event: FormEvent) {
    event.preventDefault(); setBusy(true);
    try {
      const body = new FormData();
      const fields: Record<string, string> = {
        scope, title: resourceTitle, description: resourceDescription, resource_type: resourceType,
        syllabus_unit: resourceUnit, syllabus_topic: resourceTopic, is_published: "true",
      };
      if (scope === "school") { fields.section = sectionId; fields.class_subject = classSubjectId; }
      else fields.course_offering = offeringId;
      if (resourceSyllabusId) fields.syllabus_document = resourceSyllabusId;
      if (resourceType === "link") fields.external_url = resourceUrl;
      Object.entries(fields).forEach(([key, value]) => body.append(key, value));
      if (resourceFile && resourceType === "file") body.append("file", resourceFile);
      await request("/learning-resources/", { method: "POST", body });
      setResourceTitle(""); setResourceDescription(""); setResourceUrl(""); setResourceFile(null);
      setMessage("Learning resource published."); await load();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not publish resource."); }
    finally { setBusy(false); }
  }

  async function download(path: string, filename: string) {
    try {
      const response = await fetch(API + path, { headers: { Authorization: "Bearer " + token.trim(), "X-Institution-Slug": slug.trim() } });
      if (!response.ok) throw new Error("Download failed (" + response.status + ").");
      const blob = await response.blob(); const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a"); anchor.href = url; anchor.download = filename; anchor.click(); URL.revokeObjectURL(url);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Download failed."); }
  }

  return <section className="learning-hub">
    <div className="learning-head"><div><span className="eyebrow">ACADEMIC CONTENT</span><h2>Coursework & Learning Resources</h2><p>Assignments, syllabus-linked study materials and faculty resources.</p></div><button className="primary-button" disabled={busy} onClick={load}>{busy ? "Loading…" : "Refresh"}</button></div>
    <div className="learning-notice" role="status">{message}</div>
    <div className="learning-connect"><label>Bearer token<input type="password" value={token} onChange={e => setToken(e.target.value)} placeholder="Saraban login token" autoComplete="off"/></label><label>Institution slug<input value={slug} onChange={e => setSlug(e.target.value)} placeholder="e.g. institution-slug"/></label><button className="primary-button" onClick={load} disabled={busy || !token.trim() || !slug.trim()}>Connect</button></div>
    <div className="learning-tabs"><button className={tab === "assignments" ? "learning-tab active" : "learning-tab"} onClick={() => setTab("assignments")}>Coursework assignments ({assignments.length})</button><button className={tab === "resources" ? "learning-tab active" : "learning-tab"} onClick={() => setTab("resources")}>Learning materials ({resources.length})</button></div>
    {staff && <div className="learning-create-grid">
      {tab === "assignments" ? <form className="learning-card" onSubmit={createAssignment}><h3>Create coursework assignment</h3><p>Publish work for your assigned class or course with an exact deadline.</p>
        <label>Assignment title<input required value={title} onChange={e => setTitle(e.target.value)} /></label>
        <label>Instructions<textarea required rows={3} value={instructions} onChange={e => setInstructions(e.target.value)} /></label>
        <label>Syllabus document<select required value={syllabusId} onChange={e => setSyllabusId(e.target.value)}><option value="">Choose syllabus</option>{syllabi.filter(s => s.target_type === scope).map(s => <option key={s.id} value={s.id}>{s.title}</option>)}</select></label>
        <div className="learning-two"><label>Syllabus unit<input required value={unit} onChange={e => setUnit(e.target.value)} placeholder="Unit I"/></label><label>Topic<input required value={topic} onChange={e => setTopic(e.target.value)} placeholder="Topic name"/></label></div>
        {scope === "school" ? <><label>Section<select required value={sectionId} onChange={e => setSectionId(e.target.value)}><option value="">Choose section</option>{sections.map(x => <option key={x.id} value={x.id}>{x.class_name || classes.find(c => c.id === x.school_class)?.name || "Class"} · {x.name}</option>)}</select></label><label>Class subject<select required value={classSubjectId} onChange={e => setClassSubjectId(e.target.value)}><option value="">Choose subject</option>{classSubjects.map(x => <option key={x.id} value={x.id}>{subjects.find(s => s.id === x.subject)?.name || "Subject"} · {classes.find(c => c.id === x.school_class)?.name || "Class"}</option>)}</select></label></> : <label>Course offering<select required value={offeringId} onChange={e => setOfferingId(e.target.value)}><option value="">Choose course</option>{offerings.map(x => <option key={x.id} value={x.id}>{x.course_code} · {x.course_title} · {x.semester_label}</option>)}</select></label>}
        <label>Submission deadline<input required type="datetime-local" value={dueAt} onChange={e => setDueAt(e.target.value)} /></label>
        <div className="learning-two"><label>Maximum marks<input type="number" min="0.01" step="0.01" required value={maxMarks} onChange={e => setMaxMarks(e.target.value)} /></label><label className="learning-check"><input type="checkbox" checked={allowLate} onChange={e => setAllowLate(e.target.checked)}/> Allow late submissions</label></div>
        <label>Reference attachment (optional)<input type="file" onChange={e => setAssignmentFile(e.target.files?.[0] || null)}/></label>
        <button className="primary-button" disabled={busy}>Publish assignment</button>
      </form> : <form className="learning-card" onSubmit={createResource}><h3>Publish learning material</h3><p>Share a file or trusted external learning link with your class or course.</p>
        <label>Resource title<input required value={resourceTitle} onChange={e => setResourceTitle(e.target.value)} /></label>
        <label>Description<textarea rows={3} value={resourceDescription} onChange={e => setResourceDescription(e.target.value)} /></label>
        <label>Resource type<select value={resourceType} onChange={e => setResourceType(e.target.value as "file" | "link")}><option value="file">Upload file</option><option value="link">External link</option></select></label>
        {resourceType === "file" ? <label>Resource file<input required type="file" onChange={e => setResourceFile(e.target.files?.[0] || null)}/></label> : <label>Learning URL<input required type="url" value={resourceUrl} onChange={e => setResourceUrl(e.target.value)} placeholder="https://"/></label>}
        <label>Syllabus document (optional)<select value={resourceSyllabusId} onChange={e => setResourceSyllabusId(e.target.value)}><option value="">No syllabus mapping</option>{syllabi.filter(s => s.target_type === scope).map(s => <option key={s.id} value={s.id}>{s.title}</option>)}</select></label>
        <div className="learning-two"><label>Unit (optional)<input value={resourceUnit} onChange={e => setResourceUnit(e.target.value)}/></label><label>Topic (optional)<input value={resourceTopic} onChange={e => setResourceTopic(e.target.value)}/></label></div>
        <button className="primary-button" disabled={busy}>Publish learning material</button>
      </form>}
    </div>}
    {tab === "assignments" ? <div className="learning-list">{assignments.length ? assignments.map(a => <article className="learning-card" key={a.id}><div className="learning-item-head"><div><span className="learning-kicker">COURSEWORK</span><h3>{a.title}</h3><p>{a.target_name} · {a.syllabus_unit} · {a.syllabus_topic}</p></div><span className="learning-pill">{a.is_published ? "Published" : "Draft"}</span></div><p>{a.instructions}</p><div className="learning-meta"><span>Due: {new Date(a.due_at).toLocaleString()}</span><span>Maximum: {a.max_marks} marks</span>{staff && <span>{a.submission_count || 0} submissions</span>}</div>{a.attachment_url && <button className="secondary-button" onClick={() => download(a.attachment_url, a.attachment_name || "assignment-reference")}>Download reference</button>}
      {!staff && <form className="learning-submit" onSubmit={e => submitWork(e, a.id)}><label>Submit your completed work<input type="file" name="submission" required/></label><button className="primary-button" disabled={busy || a.my_submission?.status === "graded"}>{a.my_submission ? "Replace submission" : "Submit coursework"}</button>{a.my_submission && <small>Submitted {new Date(a.my_submission.submitted_at).toLocaleString()} · {a.my_submission.status}{a.my_submission.marks_awarded !== null ? " · Marks: " + a.my_submission.marks_awarded : ""}</small>}</form>}
      {staff && (a.submissions || []).map((s: Row) => <form className="learning-grade" key={s.id} onSubmit={e => grade(e, s.id)}><div><b>{s.student_name || s.student_email}</b><small>{s.original_filename} · {new Date(s.submitted_at).toLocaleString()}</small></div><button type="button" className="secondary-button" onClick={() => download(s.file_url, s.original_filename)}>Download work</button><label>Marks<input name="marks" type="number" min="0" max={a.max_marks} step="0.01" defaultValue={s.marks_awarded ?? ""} required/></label><label>Feedback<input name="feedback" defaultValue={s.feedback || ""}/></label><button className="secondary-button" disabled={busy}>Save grade</button></form>)}
      </article>) : <div className="learning-empty">No coursework assignments are available yet.</div>}</div> : <div className="learning-list">{resources.length ? resources.map(r => <article className="learning-card learning-resource" key={r.id}><div className="learning-item-head"><div><span className="learning-kicker">LEARNING MATERIAL</span><h3>{r.title}</h3><p>{r.target_name} {r.syllabus_unit ? "· " + r.syllabus_unit : ""} {r.syllabus_topic ? "· " + r.syllabus_topic : ""}</p></div><span className="learning-pill">{r.resource_type === "link" ? "External link" : "File"}</span></div>{r.description && <p>{r.description}</p>}{r.resource_type === "link" ? <a href={r.external_url} target="_blank" rel="noreferrer">Open learning resource ↗</a> : <button className="secondary-button" onClick={() => download(r.download_url, r.file_name || r.title)}>Download {r.file_name || "resource"}</button>}</article>) : <div className="learning-empty">No learning materials have been published yet.</div>}</div>}
  </section>;
}
