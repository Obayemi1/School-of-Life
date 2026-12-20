"""Certificate tests. Run: python server/test_certificates.py"""
import base64, http.client, json, os, re, sqlite3, sys, tempfile, threading
os.environ["SOL_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["SOL_DATA_KEY"] = __import__("cryptography.fernet", fromlist=["Fernet"]).Fernet.generate_key().decode()
sys.path.insert(0, os.path.dirname(__file__))
import server as S
S.PRIVATE = __import__("pathlib").Path(tempfile.mkdtemp())
MAIL = []; S.deliver = lambda to, subj, body: MAIL.append((to, subj, body)); S.ASYNC_MAIL = False
srv = S.make_server("127.0.0.1", 8770); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []; DB = os.environ["SOL_DB"]
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 200; PDF = b"%PDF-1.4\n" + b"0" * 200

def call(method, path, body=None, cookie=None, raw=False):
    c = http.client.HTTPConnection("127.0.0.1", 8770, timeout=15)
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


import re
sql = lambda q, *a: (lambda c: (c.execute(q, a), c.commit(), c)[2])(sqlite3.connect(DB))
q1 = lambda q, *a: sqlite3.connect(DB).execute(q, a).fetchone()
TUTOR = dict(first_name="Ngozi", last_name="Okafor", phone="+2348012345678", username="ngozi.okafor")
ck_t, _ = signup("tutor@example.com", "instructor", **TUTOR); ck_l, _ = signup("learner@example.com"); ck_l2, _ = signup("learner2@example.com"); ck_a, _ = signup("admin@example.com")
sql("update users set role='admin' where email='admin@example.com'")
sql("update instructor_profiles set status='approved' where user_id=(select id from users where email='tutor@example.com')")
tid = q1("select id from users where email='tutor@example.com'")[0]
def mkcourse(title, cert=1):
    sql("insert into courses(instructor_id,title,category,level,objectives,duration_minutes,certificate,publication_status,decided_at,created,updated) values(?,?,'Personal Growth','beginner','[]',30,?,'approved',1,0,0)", tid, title, cert)
    cid = q1("select max(id) from courses")[0]; sql("insert into course_sections(course_id,title,position) values(?, 'M1', 1)", cid); sid = q1("select max(id) from course_sections")[0]
    ls = []
    for i in range(2): sql("insert into lessons(section_id,title,kind,content_text,position) values(?,?, 'text','some lesson text here for learners',?)", sid, f"L{i}", i); ls.append(q1("select max(id) from lessons")[0])
    return cid, ls
cid, (l1, l2) = mkcourse("Talking Through Conflict"); nocert, (n1, n2) = mkcourse("No certificate here", 0)
sql("insert into quizzes(course_id,title,pass_mark,created) values(?, 'Check', 70, 0)", cid); qid = q1("select max(id) from quizzes")[0]
sql("insert into quiz_questions(quiz_id,prompt,options,answer_index,position) values(?, 'Q?', '[\"a\",\"b\"]', 1, 0)", qid)
enrol = lambda ck, c=cid: call("POST", f"/api/catalog/{c}/enroll", {}, ck)
done = lambda ck, l, c=cid: call("POST", f"/api/catalog/{c}/lessons/{l}/complete", {}, ck)
grade = lambda ck, a: call("POST", f"/api/catalog/{cid}/quiz/{qid}/grade", {"answers": [a]}, ck)
issue = lambda ck, c=cid, **b: call("POST", f"/api/catalog/{c}/certificate", b, ck)

check("signed-out cannot record progress or issue", done(None, l1)[0] == 401 and issue(None)[0] == 401)
check("not enrolled: no progress, no certificate", done(ck_l, l1)[0] == 403 and issue(ck_l)[0] == 403 and call("GET", f"/api/catalog/{cid}/progress", None, ck_l)[0] == 403)
enrol(ck_l); enrol(ck_l2)
check("tutor and admin cannot earn certificates", issue(ck_t)[0] == 403 and issue(ck_a)[0] == 403 and done(ck_t, l1)[0] == 403)
check("progress starts empty", call("GET", f"/api/catalog/{cid}/progress", None, ck_l)[1] | {} == call("GET", f"/api/catalog/{cid}/progress", None, ck_l)[1] and call("GET", f"/api/catalog/{cid}/progress", None, ck_l)[1]["lessons"] == [])
check("a lesson from another course is rejected", done(ck_l, n1)[0] == 404 and done(ck_l, 99999)[0] == 404)
check("nothing earned yet", issue(ck_l)[0] == 400 and "0 of 2" in issue(ck_l)[1]["error"])

# the browser cannot fake progress: saved data is ignored by the server
call("PUT", "/api/data", {"enrolled": {f"t{cid}": [l1, l2]}, "work": {}}, ck_l)
check("forged saved progress earns nothing", issue(ck_l)[0] == 400)

st, j, _ = done(ck_l, l1); check("lesson recorded", st == 200 and j["lessons"] == [l1] and j["complete"] is False)
check("recording twice is harmless", done(ck_l, l1)[1]["lessons"] == [l1])
done(ck_l, l2)
check("all lessons but quiz not passed: still no certificate", issue(ck_l)[0] == 400 and "0 of 1 passed" in issue(ck_l)[1]["error"])
check("failing the quiz does not count", grade(ck_l, 0)[1]["passed"] is False and issue(ck_l)[0] == 400)
check("passing the quiz is recorded server-side", grade(ck_l, 1)[1]["passed"] is True and call("GET", f"/api/catalog/{cid}/progress", None, ck_l)[1]["complete"] is True)
check("a later failed retry cannot un-pass it", grade(ck_l, 0)[1]["passed"] is False and call("GET", f"/api/catalog/{cid}/progress", None, ck_l)[1]["quizzes_passed"] == 1)
check("attempts counted", q1("select attempts,best_score from quiz_attempts")[0] == 3 and q1("select best_score from quiz_attempts")[0] == 100)

check("bad certificate names rejected", issue(ck_l, name="x")[0] == 400 and issue(ck_l, name="<script>alert(1)</script>")[0] == 400 and issue(ck_l, name="A" * 61)[0] == 400)
st, j, _ = issue(ck_l, name="Ada Lovelace-Okoye"); code = j.get("code", "")
check("certificate issued with a formatted random code", st == 201 and re.fullmatch(r"[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}", code) and j["verify_url"].endswith("/#/cert/" + code))
check("certificate emailed", any(t == "learner@example.com" and code in b for t, s, b in MAIL))
st, j2, _ = issue(ck_l, name="Someone Else")
check("asking again returns the same certificate and cannot change the name", st == 200 and j2["code"] == code and j2["new"] is False and q1("select count(*) from certificates")[0] == 1 and q1("select learner_name from certificates")[0] == "Ada Lovelace-Okoye")
check("learner 2 has not completed: refused", issue(ck_l2)[0] == 400)
check("course without certificates refuses", enrol(ck_l, nocert)[0] == 200 and (done(ck_l, n1, nocert), done(ck_l, n2, nocert)) and issue(ck_l, nocert)[0] == 400 and "does not offer" in issue(ck_l, nocert)[1]["error"])

# ---- public verification ----
st, v, _ = call("GET", f"/api/certificates/{code}")
check("anyone can verify a code", st == 200 and v["valid"] and v["learner_name"] == "Ada Lovelace-Okoye" and v["course_title"] == "Talking Through Conflict" and v["tutor_name"] == "Ngozi Okafor")
check("verification shows no email or user id", "learner@example.com" not in json.dumps(v) and "user" not in json.dumps(v).lower().replace("learner_name", ""))
check("lower-case codes work", call("GET", f"/api/certificates/{code.lower()}")[0] == 200)
check("wrong or malformed codes are 404", call("GET", "/api/certificates/AAAA-BBBB-CCCC")[0] == 404 and call("GET", "/api/certificates/not-a-code")[0] == 404)
check("my certificates", call("GET", "/api/my/certificates", None, ck_l)[1]["certificates"][0]["code"] == code and call("GET", "/api/my/certificates", None, ck_l2)[1]["certificates"] == [])

# ---- course changes after issue ----
sql("update courses set publication_status='rejected' where id=?", cid)
check("unpublishing the course does not void issued certificates", call("GET", f"/api/certificates/{code}")[1]["valid"])
sql("update courses set publication_status='approved' where id=?", cid)
sql("insert into lessons(section_id,title,kind,content_text,position) values((select id from course_sections where course_id=?), 'New lesson','text','a brand new lesson text',9)", cid)
check("a lesson added later does not void it; learner 1 just has more to do", call("GET", f"/api/certificates/{code}")[1]["valid"] and call("GET", f"/api/catalog/{cid}/progress", None, ck_l)[1]["complete"] is False)

# ---- revoking ----
check("learner cannot revoke", call("POST", f"/api/admin/certificates/{code}/revoke", {"note": "I want to be rid of it"}, ck_l)[0] == 403)
check("revoke needs a note", call("POST", f"/api/admin/certificates/{code}/revoke", {"note": "no"}, ck_a)[0] == 400)
check("admin revokes", call("POST", f"/api/admin/certificates/{code}/revoke", {"note": "Issued after a proven cheating case."}, ck_a)[0] == 200)
check("revoked certificate verifies as revoked", call("GET", f"/api/certificates/{code}")[1]["valid"] is False and call("POST", f"/api/admin/certificates/{code}/revoke", {"note": "Issued after a proven cheating case."}, ck_a)[0] == 409)
check("revoking is audited", q1("select count(*) from audit where action='revoke_certificate'")[0] == 1)
check("issuing again after revocation returns the revoked record, not a new one", issue(ck_l)[1]["code"] == code and q1("select count(*) from certificates")[0] == 1)

# ---- enrolment needed and clean-up ----
check("deleting the learner's account removes their certificate", call("DELETE", "/api/account", {"password": "correct-horse-9"}, ck_l)[0] == 200 and call("GET", f"/api/certificates/{code}")[0] == 404 and q1("select count(*) from lesson_progress")[0] == 0)

print(f"{len(fails)} failure(s)"); sys.exit(1 if fails else 0)
