"""Course creation, review, catalogue and learner access tests. Run: python server/test_courses.py"""
import base64, http.client, json, os, re, sqlite3, sys, tempfile, threading
os.environ["SOL_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["SOL_DATA_KEY"] = __import__("cryptography.fernet", fromlist=["Fernet"]).Fernet.generate_key().decode()
sys.path.insert(0, os.path.dirname(__file__))
import server as S
S.PRIVATE = __import__("pathlib").Path(tempfile.mkdtemp())
MAIL = []; S.deliver = lambda to, subj, body: MAIL.append((to, subj, body)); S.ASYNC_MAIL = False
srv = S.make_server("127.0.0.1", 8768); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []; DB = os.environ["SOL_DB"]
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 200; PDF = b"%PDF-1.4\n" + b"0" * 200

def call(method, path, body=None, cookie=None, raw=False):
    c = http.client.HTTPConnection("127.0.0.1", 8768, timeout=15)
    h = {"Content-Type": "application/json", "X-Requested-With": "sol"}
    if cookie: h["Cookie"] = cookie
    c.request(method, path, json.dumps(body) if body is not None else None, h)
    r = c.getresponse(); data = r.read()
    if raw: return r.status, data, r
    try: j = json.loads(data)
    except Exception: j = data
    return r.status, j, r
def check(n, ok):
    print(("PASS " if ok else "FAIL ") + n)
    if not ok: fails.append(n)
def capd(body):
    st, j, _ = call("GET", "/api/captcha"); return {**body, "captcha_id": j["id"], "captcha": S.CAPTCHAS[j["id"]][0]}
def link(to, kind):
    for t, _, b in reversed(MAIL):
        if t == to and f"/{kind}?token=" in b: return re.search(r"token=([\w-]+)", b).group(1)
def signup(email, role="student", pw="correct-horse-9", **extra):
    body = {"email": email, "password": pw, "name": "Sam Learner", "role": role, **extra}
    st, j, _ = call("POST", "/api/register", capd(body)); assert st == 201, (st, j)
    st, j, r = call("POST", "/api/verify-email", {"token": link(email, "verify")}); assert st == 200
    return r.getheader("Set-Cookie").split(";")[0], j

import io, zipfile
ids = lambda: [c["id"] for c in call("GET", "/api/catalog")[1]["courses"]]
def zipbytes(member):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z: z.writestr(member, "<x/>"); z.writestr("[Content_Types].xml", "<x/>")
    return b.getvalue()
DOCX, PPTX = zipbytes("word/document.xml"), zipbytes("ppt/presentation.xml")
b64 = lambda b: base64.b64encode(b).decode()
sql = lambda q, *a: (lambda c: (c.execute(q, a), c.commit(), c)[2])(sqlite3.connect(DB))
TUTOR = dict(first_name="Ngozi", last_name="Okafor", phone="+2348012345678", username="ngozi.okafor")

# --- accounts: an approved tutor, a pending tutor, two learners, an admin ---
ck_t, _ = signup("tutor@example.com", "instructor", **TUTOR)
ck_p, _ = signup("pending@example.com", "instructor", **{**TUTOR, "username": "pending.one"})
ck_l, _ = signup("learner@example.com"); ck_l2, _ = signup("learner2@example.com"); ck_a, _ = signup("admin@example.com")
sql("update users set role='admin' where email='admin@example.com'")
sql("update instructor_profiles set status='approved' where user_id=(select id from users where email='tutor@example.com')")
sql("update instructor_profiles set pay_currency='NGN',payout_pref='monthly',account_last4='6789',bank_name='Zenith Bank' where status='approved'")

# --- access control ---
check("signed-out cannot list courses", call("GET", "/api/instructor/courses")[0] == 401)
check("learner cannot use instructor API", call("GET", "/api/instructor/courses", None, ck_l)[0] == 403)
check("pending tutor cannot create courses", call("POST", "/api/instructor/courses", {"title": "Hello world"}, ck_p)[0] == 403)
check("short title rejected", call("POST", "/api/instructor/courses", {"title": "Hi"}, ck_t)[0] == 400)
st, j, _ = call("POST", "/api/instructor/courses", {"title": "Talking Through Conflict"}, ck_t); cid = j["id"]
check("approved tutor creates a draft course", st == 201)
st, j, _ = call("GET", f"/api/instructor/courses/{cid}", None, ck_t)
check("new course is a draft with gaps", j["course"]["status"] == "draft" and "thumbnail" in j["gaps"] and "at least one lesson" in j["gaps"])
check("another tutor cannot open it", call("GET", f"/api/instructor/courses/{cid}", None, ck_p)[0] == 403)
ck_t2, _ = signup("tutor2@example.com", "instructor", **{**TUTOR, "username": "second.tutor"})
sql("update instructor_profiles set status='approved' where user_id=(select id from users where email='tutor2@example.com')")
check("a different approved tutor gets 404 for it", call("GET", f"/api/instructor/courses/{cid}", None, ck_t2)[0] == 404 and call("PUT", f"/api/instructor/courses/{cid}", {"title": "Stolen course"}, ck_t2)[0] == 404)

# --- details ---
good = dict(title="Talking Through Conflict", description="x" * 80, category="Relationships & Social", level="beginner", objectives=["Listen first", "Name the issue"], duration_minutes=90, price_naira=0, certificate=True)
for label, bad in (("bad category", {"category": "Hacking"}), ("bad level", {"level": "guru"}), ("too many objectives", {"objectives": ["abc"] * 11}), ("negative price", {"price_naira": -5}),
                   ("price under N500", {"price_naira": 100}), ("bad duration", {"duration_minutes": 0})):
    check(label + " rejected", call("PUT", f"/api/instructor/courses/{cid}", {**good, **bad}, ck_t)[0] == 400)
check("details saved", call("PUT", f"/api/instructor/courses/{cid}", good, ck_t)[0] == 200)
check("cannot submit an empty course", call("POST", f"/api/instructor/courses/{cid}/submit", {}, ck_t)[0] == 400)

# --- thumbnail ---
b = lambda **k: {"filename": "a.png", **k}
check("fake thumbnail rejected", call("POST", f"/api/instructor/courses/{cid}/thumbnail", b(data=b64(b"not an image")), ck_t)[0] == 400)
check("pdf as thumbnail rejected", call("POST", f"/api/instructor/courses/{cid}/thumbnail", b(data=b64(PDF)), ck_t)[0] == 400)
check("thumbnail accepted", call("POST", f"/api/instructor/courses/{cid}/thumbnail", b(data=b64(PNG)), ck_t)[0] == 200)

# --- curriculum ---
st, j, _ = call("POST", f"/api/instructor/courses/{cid}/sections", {"title": "Module 1: Listening"}, ck_t); sid = j["id"]
check("module added", st == 201)
check("non-youtube video link rejected", call("POST", f"/api/instructor/sections/{sid}/lessons", {"title": "Intro", "kind": "video", "video_url": "https://evil.example/v.mp4"}, ck_t)[0] == 400)
check("javascript: link rejected", call("POST", f"/api/instructor/sections/{sid}/lessons", {"title": "Intro", "kind": "video", "video_url": "javascript:alert(1)"}, ck_t)[0] == 400)
check("text lesson needs text", call("POST", f"/api/instructor/sections/{sid}/lessons", {"title": "Notes", "kind": "text", "content_text": "short"}, ck_t)[0] == 400)
st, j, _ = call("POST", f"/api/instructor/sections/{sid}/lessons", {"title": "Intro", "kind": "video", "video_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=5", "duration_minutes": 8}, ck_t); l1 = j["id"]
check("youtube lesson added", st == 201)
check("vimeo link parsed", call("POST", f"/api/instructor/sections/{sid}/lessons", {"title": "Vimeo intro", "kind": "video", "video_url": "https://vimeo.com/123456789"}, ck_t)[0] == 201)
st, j, _ = call("POST", f"/api/instructor/sections/{sid}/lessons", {"title": "Reading", "kind": "text", "content_text": "Listen without interrupting for two full minutes."}, ck_t); l2 = j["id"]
check("text lesson added", st == 201)
full = call("GET", f"/api/instructor/courses/{cid}", None, ck_t)[1]["course"]
check("video id stored, not the url", full["sections"][0]["lessons"][0]["video_id"] == "dQw4w9WgXcQ" and full["sections"][0]["lessons"][0]["video_provider"] == "youtube")
check("lesson edited", call("PUT", f"/api/instructor/lessons/{l2}", {"title": "Reading 2", "kind": "text", "content_text": "Listen without interrupting for three minutes."}, ck_t)[0] == 200)

# --- resources ---
rr = lambda data, title="Workbook": call("POST", f"/api/instructor/courses/{cid}/resources", {"title": title, "filename": "../w.pdf", "data": b64(data)}, ck_t)
check("pdf resource accepted", rr(PDF)[0] == 201)
check("docx accepted", rr(DOCX, "Notes")[0] == 201); check("pptx accepted", rr(PPTX, "Slides")[0] == 201)
check("random zip rejected", rr(zipbytes("evil.txt"))[0] == 400)
check("exe renamed pdf rejected", rr(b"MZ" + b"0" * 300)[0] == 400)
check("png as resource rejected", rr(PNG)[0] == 400)
check("oversize resource rejected", rr(b"%PDF-" + b"0" * 6_100_000)[0] in (400, 413))
res_id = call("GET", f"/api/instructor/courses/{cid}", None, ck_t)[1]["course"]["resources"][0]["id"]
check("resource filename sanitised", call("GET", f"/api/instructor/courses/{cid}", None, ck_t)[1]["course"]["resources"][0]["name"] == "w.pdf")

# --- quiz + assignment ---
quiz = dict(title="Check", pass_mark=70, questions=[dict(prompt="What first?", options=["Interrupt", "Listen", "Leave"], answer=1, feedback="Listening first calms things."),
                                                      dict(prompt="Then?", options=["Name the issue", "Shout"], answer=0)])
for label, bad in (("no questions", {"questions": []}), ("answer out of range", {"questions": [{**quiz["questions"][0], "answer": 9}]}), ("duplicate options", {"questions": [{"prompt": "Q?", "options": ["a", "a"], "answer": 0}]}),
                   ("bad pass mark", {"pass_mark": 0})):
    check(label + " rejected", call("POST", f"/api/instructor/courses/{cid}/quizzes", {**quiz, **bad}, ck_t)[0] == 400)
st, j, _ = call("POST", f"/api/instructor/courses/{cid}/quizzes", quiz, ck_t); qid = j["id"]
check("quiz added", st == 201)
check("quiz replaced on edit", call("PUT", f"/api/instructor/quizzes/{qid}", {**quiz, "title": "Check 2"}, ck_t)[0] == 200)
st, j, _ = call("POST", f"/api/instructor/courses/{cid}/assignments", {"title": "Practise", "instructions": "Hold one listening conversation this week.", "max_points": 20}, ck_t)
check("assignment added", st == 201); aid = j["id"]
check("short assignment rejected", call("POST", f"/api/instructor/courses/{cid}/assignments", {"title": "X!", "instructions": "no"}, ck_t)[0] == 400)

# --- publication workflow ---
check("learner cannot see an unpublished course", call("GET", f"/api/catalog/{cid}", None, ck_l)[0] == 404 and ids() == [])
st, j, _ = call("POST", f"/api/instructor/courses/{cid}/submit", {}, ck_t)
check("complete course submits for review", st == 200 and j["status"] == "in_review")
check("locked while in review", call("PUT", f"/api/instructor/courses/{cid}", good, ck_t)[0] == 409 and call("POST", f"/api/instructor/courses/{cid}/sections", {"title": "More"}, ck_t)[0] == 409
      and call("DELETE", f"/api/instructor/lessons/{l1}", {}, ck_t)[0] == 409)
check("tutor cannot approve own course", call("POST", f"/api/admin/courses/{cid}/decision", {"decision": "approve"}, ck_t)[0] == 403)
check("admin lists it in review", [c["id"] for c in call("GET", "/api/admin/courses?status=in_review", None, ck_a)[1]["courses"]] == [cid])
d = call("GET", f"/api/admin/courses/{cid}", None, ck_a)[1]
check("admin sees full content incl. answers", d["tutor"] == "Ngozi Okafor" and d["course"]["quizzes"][0]["questions"][0]["answer"] == 1)
check("reject needs a note", call("POST", f"/api/admin/courses/{cid}/decision", {"decision": "reject", "note": "no"}, ck_a)[0] == 400)
check("admin rejects with note", call("POST", f"/api/admin/courses/{cid}/decision", {"decision": "reject", "note": "Please add more detail to lesson 1."}, ck_a)[0] == 200)
check("tutor sees the note and can edit again", call("GET", f"/api/instructor/courses/{cid}", None, ck_t)[1]["course"]["review_note"].startswith("Please add") and call("PUT", f"/api/instructor/courses/{cid}", good, ck_t)[0] == 200)
check("rejection emailed", any(t == "tutor@example.com" and "not approved" in b for t, s, b in MAIL))
check("resubmit", call("POST", f"/api/instructor/courses/{cid}/submit", {}, ck_t)[0] == 200)
check("admin approves", call("POST", f"/api/admin/courses/{cid}/decision", {"decision": "approve"}, ck_a)[0] == 200)
check("cannot approve twice", call("POST", f"/api/admin/courses/{cid}/decision", {"decision": "approve"}, ck_a)[0] == 409)

# --- learners ---
cat = call("GET", "/api/catalog")[1]["courses"]
check("published course is in the public catalogue", [c["id"] for c in cat] == [cid] and cat[0]["tutor"] == "Ngozi Okafor")
st, pg, _ = call("GET", f"/api/catalog/{cid}")
check("outline is public but lessons and answers are not", st == 200 and pg["course"]["sections"][0]["lessons"][0]["video_id"] is None and pg["course"]["enrolled"] is False and pg["course"]["resources"] == []
      and all(q["questions"] == [] for q in pg["course"]["quizzes"]))
check("thumbnail is public for a published course", call("GET", f"/api/catalog/{cid}/thumb", raw=True)[1].startswith(b"\x89PNG"))
check("signed-out cannot enrol", call("POST", f"/api/catalog/{cid}/enroll", {})[0] == 401)
check("tutor cannot enrol", call("POST", f"/api/catalog/{cid}/enroll", {}, ck_t)[0] == 403)
check("resource blocked before enrolling", call("GET", f"/api/catalog/{cid}/resource/{res_id}", None, ck_l, raw=True)[0] == 403)
check("quiz grading blocked before enrolling", call("POST", f"/api/catalog/{cid}/quiz/{qid}/grade", {"answers": [1, 0]}, ck_l)[0] == 403)
check("learner enrols in a free course", call("POST", f"/api/catalog/{cid}/enroll", {}, ck_l)[0] == 200 and call("POST", f"/api/catalog/{cid}/enroll", {}, ck_l)[0] == 200)
pg = call("GET", f"/api/catalog/{cid}", None, ck_l)[1]["course"]
check("enrolled learner gets lessons and questions but no answers", pg["enrolled"] and pg["sections"][0]["lessons"][0]["video_id"] == "dQw4w9WgXcQ" and "answer" not in pg["quizzes"][0]["questions"][0] and len(pg["resources"]) == 3)
st, data, r = call("GET", f"/api/catalog/{cid}/resource/{res_id}", None, ck_l, raw=True)
check("enrolled learner downloads a resource as an attachment", st == 200 and data.startswith(b"%PDF") and "attachment" in r.getheader("Content-Disposition") and r.getheader("X-Content-Type-Options") == "nosniff")
st, j, _ = call("POST", f"/api/catalog/{cid}/quiz/{qid}/grade", {"answers": [0, 0]}, ck_l)
check("quiz graded server-side, wrong answer fails with feedback", st == 200 and j["score"] == 50 and not j["passed"] and j["results"][0]["feedback"])
check("quiz retry can pass", call("POST", f"/api/catalog/{cid}/quiz/{qid}/grade", {"answers": [1, 0]}, ck_l)[1]["passed"])
check("wrong answer count rejected", call("POST", f"/api/catalog/{cid}/quiz/{qid}/grade", {"answers": [1]}, ck_l)[0] == 400)
check("a non-enrolled learner is still blocked", call("GET", f"/api/catalog/{cid}/resource/{res_id}", None, ck_l2, raw=True)[0] == 403)
check("review needs enrolment", call("POST", f"/api/catalog/{cid}/review", {"rating": 5}, ck_l2)[0] == 403)
check("bad rating rejected", call("POST", f"/api/catalog/{cid}/review", {"rating": 9}, ck_l)[0] == 400)
check("review saved and updatable", call("POST", f"/api/catalog/{cid}/review", {"rating": 5, "comment": "Clear and practical."}, ck_l)[0] == 200 and call("POST", f"/api/catalog/{cid}/review", {"rating": 4}, ck_l)[0] == 200)
check("rating shown on the course", call("GET", f"/api/catalog/{cid}")[1]["course"]["rating"] == 4 and call("GET", f"/api/catalog/{cid}")[1]["course"]["reviews"] == 1)

# --- paid course ---
st, j, _ = call("POST", "/api/instructor/courses", {"title": "A paid course"}, ck_t2); pid = j["id"]
check("paid course price saved", call("PUT", f"/api/instructor/courses/{pid}", {**good, "title": "A paid course", "price_naira": 5000}, ck_t2)[0] == 200)
sql("update courses set publication_status='approved' where id=?", pid)
check("paid courses cannot be bought yet", call("POST", f"/api/catalog/{pid}/enroll", {}, ck_l2)[0] == 402)

# --- dashboard ---
sm = call("GET", "/api/instructor/summary", None, ck_t)[1]
check("dashboard summary counts", sm["enrollments"] == 1 and sm["courses_by_status"] == {"approved": 1} and sm["rating"] == 4 and sm["per_course"][0]["enrollments"] == 1)
check("earnings honest: payments off", sm["earnings"]["payments_enabled"] is False and sm["earnings"]["earned_kobo"] == 0)
stu = call("GET", "/api/instructor/students", None, ck_t)[1]["students"]
check("students list shows names, never emails", len(stu) == 1 and stu[0]["name"] == "Sam Learner" and "email" not in stu[0] and "learner@example.com" not in json.dumps(stu))

# --- suspension hides courses; unpublish; withdraw ---
sql("update instructor_profiles set status='suspended' where user_id=(select id from users where email='tutor@example.com')")
check("suspended tutor's courses disappear", cid not in ids() and call("GET", f"/api/catalog/{cid}")[0] == 404 and call("GET", f"/api/catalog/{cid}/resource/{res_id}", None, ck_l, raw=True)[0] == 403)
check("suspended tutor cannot edit", call("PUT", f"/api/instructor/courses/{cid}", good, ck_t)[0] == 403)
sql("update instructor_profiles set status='approved' where user_id=(select id from users where email='tutor@example.com')")
check("reinstated tutor's course is back", cid in ids())
check("unpublish needs a note", call("POST", f"/api/admin/courses/{cid}/decision", {"decision": "unpublish"}, ck_a)[0] == 400)
check("admin unpublishes", call("POST", f"/api/admin/courses/{cid}/decision", {"decision": "unpublish", "note": "Policy issue in lesson 2."}, ck_a)[0] == 200 and cid not in ids())
check("enrolled learner loses access when unpublished", call("GET", f"/api/catalog/{cid}", None, ck_l)[0] == 404)
check("tutor can still preview own unpublished course", call("GET", f"/api/catalog/{cid}", None, ck_t)[1]["course"]["owner_preview"])
call("POST", f"/api/instructor/courses/{cid}/submit", {}, ck_t); call("POST", f"/api/admin/courses/{cid}/decision", {"decision": "approve"}, ck_a)
check("withdraw returns a live course to draft", call("POST", f"/api/instructor/courses/{cid}/withdraw", {}, ck_t)[1]["status"] == "draft" and cid not in ids())
check("audit trail has course decisions", sqlite3.connect(DB).execute("select count(*) from audit where action like 'course_%'").fetchone()[0] >= 4)

# --- deleting things and accounts removes files ---
files_before = len(os.listdir(S.PRIVATE))
check("resource deleted", call("DELETE", f"/api/instructor/resources/{res_id}", {}, ck_t)[0] == 200 and len(os.listdir(S.PRIVATE)) == files_before - 1)
check("quiz, assignment, lesson, module deleted", all(call("DELETE", u, {}, ck_t)[0] == 200 for u in (f"/api/instructor/quizzes/{qid}", f"/api/instructor/assignments/{aid}", f"/api/instructor/lessons/{l1}", f"/api/instructor/sections/{sid}")))
check("deleting a module removes its lessons", sqlite3.connect(DB).execute("select count(*) from lessons").fetchone()[0] == 0)
check("draft course deleted with its files", call("DELETE", f"/api/instructor/courses/{cid}", {}, ck_t)[0] == 200 and len(os.listdir(S.PRIVATE)) == 0)
st, j, _ = call("POST", "/api/instructor/courses", {"title": "Another one"}, ck_t); c2 = j["id"]
call("POST", f"/api/instructor/courses/{c2}/thumbnail", {"filename": "t.png", "data": b64(PNG)}, ck_t); call("POST", f"/api/instructor/courses/{c2}/resources", {"title": "Doc", "filename": "d.pdf", "data": b64(PDF)}, ck_t)
check("files exist before account deletion", len(os.listdir(S.PRIVATE)) == 2)
check("deleting the account removes course files", call("DELETE", "/api/account", {"password": "correct-horse-9"}, ck_t)[0] == 200 and len(os.listdir(S.PRIVATE)) == 0)
check("course rows cascade", sqlite3.connect(DB).execute("select count(*) from courses where title='Another one'").fetchone()[0] == 0)

print(f"{len(fails)} failure(s)"); sys.exit(1 if fails else 0)
