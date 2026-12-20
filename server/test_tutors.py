"""Tutor registration + admin approval tests. Run: python server/test_tutors.py"""
import base64, http.client, json, os, re, sqlite3, sys, tempfile, threading
os.environ["SOL_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["SOL_DATA_KEY"] = __import__("cryptography.fernet", fromlist=["Fernet"]).Fernet.generate_key().decode()
sys.path.insert(0, os.path.dirname(__file__))
import server as S
S.PRIVATE = __import__("pathlib").Path(tempfile.mkdtemp())
MAIL = []; S.deliver = lambda to, subj, body: MAIL.append((to, subj, body)); S.ASYNC_MAIL = False
srv = S.make_server("127.0.0.1", 8767); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []; DB = os.environ["SOL_DB"]
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 200; PDF = b"%PDF-1.4\n" + b"0" * 200

def call(method, path, body=None, cookie=None, raw=False):
    c = http.client.HTTPConnection("127.0.0.1", 8767, timeout=15)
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
ALL = {k: True for k in ("terms", "instructor_agreement", "content_policy", "revenue_share")}
TUTOR = dict(first_name="Ngozi", last_name="Okafor", phone="+234 801 234 5678", username="ngozi.okafor")

# --- registration roles ---
ck_s, j = signup("learner@example.com")
check("learner registers with role student", j["user"]["role"] == "student" and "tutor_status" not in j["user"])
check("cannot self-register as admin", call("POST", "/api/register", capd({"email": "x@example.com", "password": "correct-horse-9", "name": "X", "role": "admin"}))[0] == 400)
check("tutor needs first+last name", call("POST", "/api/register", capd({"email": "t0@example.com", "password": "correct-horse-9", "role": "instructor", "phone": "+2348012345678"}))[0] == 400)
check("tutor needs a valid username", call("POST", "/api/register", capd({"email": "t0@example.com", "password": "correct-horse-9", "role": "instructor", "first_name": "A", "last_name": "B", "phone": "+2348012345678", "username": "a b"}))[0] == 400)
check("tutor needs a valid phone", call("POST", "/api/register", capd({"email": "t0@example.com", "password": "correct-horse-9", "role": "instructor", "first_name": "A", "last_name": "B", "phone": "abc"}))[0] == 400)
ck_t, j = signup("tutor@example.com", "instructor", **TUTOR)
check("tutor registers, status draft", j["user"]["role"] == "instructor" and j["user"]["tutor_status"] == "draft" and j["user"]["name"] == "Ngozi Okafor")

# --- access control ---
check("learner cannot open tutor area", call("GET", "/api/tutor/application", cookie=ck_s)[0] == 403)
check("signed-out cannot open tutor area", call("GET", "/api/tutor/application")[0] == 401)
check("tutor cannot open admin area", call("GET", "/api/admin/tutors", cookie=ck_t)[0] == 403)
check("learner cannot open admin area", call("GET", "/api/admin/tutors", cookie=ck_s)[0] == 403)

# --- cannot submit incomplete ---
st, j, _ = call("POST", "/api/tutor/submit", {"consents": ALL}, ck_t)
check("incomplete application cannot be submitted", st == 400 and "professional profile" in j["error"])
check("agreement required", call("POST", "/api/tutor/submit", {"consents": {**ALL, "revenue_share": False}}, ck_t)[0] == 400)

# --- step 2 profile ---
prof = dict(country="Nigeria", state_city="Lagos", dob="1985-04-12", gender="female", title="Senior Communication Coach", occupation="Counsellor", expertise=["Relationships & Social"],
            experience_years=8, bio="x" * 80, qualification_level="master", institution="University of Ibadan", study_course="Counselling Psychology",
            linkedin="https://www.linkedin.com/in/example", website="https://example.com", experience_text="Eight years running workshops for teams and families.",
            subjects=["Relationships & Social"], course_title="Talking Through Conflict", course_description="A short practical course on resolving disagreements at home and at work.",
            course_objectives="Listen first. Name the issue. Agree a next step.", audience="Couples and colleagues", skill_level="beginner", language="English",
            methodology="Short stories, a decision, then guided practice.", formats=["video", "text"], sample_video_url="https://example.com/sample")
for label, bad in (("unknown country", {"country": "Atlantis"}), ("bad dob", {"dob": "2015-01-01"}), ("non-https website", {"website": "javascript:alert(1)"}),
                   ("linkedin on another site", {"linkedin": "https://evil.example/in/x"}), ("no delivery format", {"formats": []}), ("bad level", {"skill_level": "expert"}),
                   ("too many subjects", {"subjects": ["Personal Growth", "Money & Career", "Creativity", "Health & Mind", "Relationships & Social", "Home & Pets"]})):
    check(label + " rejected", call("PUT", "/api/tutor/profile", {**prof, **bad}, ck_t)[0] == 400)
check("optional fields can be left empty", call("PUT", "/api/tutor/profile", {**prof, "dob": "", "gender": "", "institution": "", "study_course": "", "linkedin": "", "website": "", "sample_video_url": ""}, ck_t)[0] == 200)
check("short bio rejected", call("PUT", "/api/tutor/profile", {**prof, "bio": "short"}, ck_t)[0] == 400)
check("bad years rejected", call("PUT", "/api/tutor/profile", {**prof, "experience_years": "many"}, ck_t)[0] == 400)
check("profile saved", call("PUT", "/api/tutor/profile", prof, ck_t)[0] == 200)

# --- step 3 documents ---
up = lambda kind, data, name="f.png": call("POST", "/api/tutor/upload", {"kind": kind, "filename": name, "data": base64.b64encode(data).decode()}, ck_t)
check("fake image (wrong bytes) rejected", up("photo", b"not an image at all")[0] == 400)
check("pdf not allowed as photo", up("photo", PDF)[0] == 400)
check("executable renamed .png rejected", up("id_document", b"MZ\x90\x00" + b"0" * 100, "evil.png")[0] == 400)
check("oversize rejected (413)", up("id_document", PNG + b"0" * 3_100_000)[0] == 413)
check("unknown kind rejected", up("passport", PNG)[0] == 400)
st, j, _ = up("id_document", PNG, "../../etc/passwd.png")
check("id document accepted, path stripped from filename", st == 201 and j["name"] == "passwd.png")
check("photo accepted", up("photo", PNG, "me.png")[0] == 201)
id1 = up("credentials", PDF, "degree.pdf")[1]["id"]
check("credentials accepted", id1 > 0)
check("max 3 credential files", up("credentials", PDF)[0] == 201 and up("credentials", PDF)[0] == 201 and up("credentials", PDF)[0] == 400)
check("remove a credential file", call("DELETE", "/api/tutor/file", {"id": id1}, ck_t)[0] == 200)
stored = os.listdir(S.PRIVATE)
check("files are stored with random names, not originals", all(re.fullmatch(r"[0-9a-f]{48}", n) for n in stored))
st, j, _ = call("GET", "/me.png"); check("uploaded files are not served statically", st == 404)

# --- step 4 payout (encrypted) ---
bank = dict(pay_method="bank_transfer", pay_country="Nigeria", pay_currency="NGN", tax_info="", bank_name="Zenith Bank", account_name="Ngozi Okafor", account_number="0123456789", payout_pref="monthly")
check("bad account number rejected", call("PUT", "/api/tutor/payout", {**bank, "account_number": "12ab"}, ck_t)[0] == 400)
check("bad payout preference rejected", call("PUT", "/api/tutor/payout", {**bank, "payout_pref": "daily"}, ck_t)[0] == 400)
check("payout saved", call("PUT", "/api/tutor/payout", bank, ck_t)[0] == 200)
raw = sqlite3.connect(DB).execute("select account_enc, account_last4 from instructor_profiles").fetchone()
check("account number encrypted at rest", "0123456789" not in raw[0] and raw[1] == "6789")
st, j, _ = call("GET", "/api/tutor/application", cookie=ck_t)
check("API never returns the full account number", "0123456789" not in json.dumps(j) and j["payout"]["account_last4"] == "6789" and j["gaps"] == [])

# --- step 5 submit ---
st, j, _ = call("POST", "/api/tutor/submit", {"consents": ALL}, ck_t)
check("submitted -> pending", st == 200 and j["status"] == "pending")
check("received email sent", any(m[0] == "tutor@example.com" and "received" in m[1] for m in MAIL))
check("application locked while pending", call("PUT", "/api/tutor/profile", prof, ck_t)[0] == 409 and up("photo", PNG)[0] == 409)

# --- admin ---
cka, _ = signup("admin@example.com")
sqlite3.connect(DB).execute("update users set role='admin' where email='admin@example.com'").connection.commit()
tid = sqlite3.connect(DB).execute("select id from users where email='tutor@example.com'").fetchone()[0]
st, j, _ = call("GET", "/api/admin/tutors?status=pending", cookie=cka)
check("admin sees pending list", st == 200 and [t["email"] for t in j["tutors"]] == ["tutor@example.com"])
st, d, _ = call("GET", f"/api/admin/tutors/{tid}", cookie=cka)
check("admin detail has documents, no full account number", st == 200 and len(d["files"]) >= 3 and "0123456789" not in json.dumps(d) and d["profile"]["phone"] == "+2348012345678" and d["username"] == "ngozi.okafor" and d["consents"]["revenue_share"])
fid = d["files"][0]["id"]
st, data, r = call("GET", f"/api/admin/file?id={fid}", cookie=cka, raw=True)
check("admin downloads a document as attachment", st == 200 and "attachment" in r.getheader("Content-Disposition") and r.getheader("X-Content-Type-Options") == "nosniff")
check("tutor cannot download documents via admin route", call("GET", f"/api/admin/file?id={fid}", cookie=ck_t, raw=True)[0] == 403)
check("learner cannot download documents", call("GET", f"/api/admin/file?id={fid}", cookie=ck_s, raw=True)[0] == 403)
st, j, _ = call("POST", f"/api/admin/tutors/{tid}/reveal", {}, cka)
check("admin can reveal account number (audited)", j.get("account_number") == "0123456789"
      and sqlite3.connect(DB).execute("select count(*) from audit where action='reveal_account_number'").fetchone()[0] == 1)

dec = lambda action, note="": call("POST", f"/api/admin/tutors/{tid}/decision", {"decision": action, "note": note}, cka)
check("cannot suspend a pending application", dec("suspend", "long enough note here")[0] == 409)
check("cannot reinstate a non-suspended one", dec("reinstate")[0] == 409)
check("start review -> under_review", dec("start_review")[1]["status"] == "under_review" and call("GET", "/api/admin/tutors?status=under_review", cookie=cka)[1]["tutors"][0]["email"] == "tutor@example.com")
check("reject needs a reason", dec("reject", "no")[0] == 400)
check("reject with reason", dec("reject", "Please upload a clearer ID photo.")[1]["status"] == "rejected")
check("rejection email has the note", any("clearer ID photo" in m[2] for m in MAIL if m[0] == "tutor@example.com"))
st, j, _ = call("GET", "/api/tutor/application", cookie=ck_t)
check("tutor sees rejection note and can edit", j["status"] == "rejected" and "clearer ID" in j["decision_note"] and call("PUT", "/api/tutor/profile", prof, ck_t)[0] == 200)
check("resubmit after rejection", call("POST", "/api/tutor/submit", {"consents": ALL}, ck_t)[1]["status"] == "pending")
check("approve", dec("approve")[1]["status"] == "approved")
check("/api/me shows approved", call("GET", "/api/me", cookie=ck_t)[1]["user"]["tutor_status"] == "approved")
check("approved application is locked", call("PUT", "/api/tutor/profile", prof, ck_t)[0] == 409)
check("suspend needs reason", dec("suspend", "x")[0] == 400)
check("suspend", dec("suspend", "Complaints under investigation.")[1]["status"] == "suspended" and call("GET", "/api/me", cookie=ck_t)[1]["user"]["tutor_status"] == "suspended")
check("reinstate", dec("reinstate")[1]["status"] == "approved")
check("all five statuses reachable", {r[0] for r in sqlite3.connect(DB).execute("select action from audit")} >= {"start_review", "reject", "approve", "suspend", "reinstate"})

# --- deleting the account removes files from disk ---
before = len(os.listdir(S.PRIVATE))
check("delete account removes uploaded documents", call("DELETE", "/api/account", {"password": "correct-horse-9"}, ck_t)[0] == 200 and len(os.listdir(S.PRIVATE)) == 0 and before > 0)
import subprocess
env = {**os.environ}
cli = lambda who: subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "server.py"), "make-admin", who], capture_output=True, text=True, env=env)
signup("promo@example.com")
sqlite3.connect(DB).execute("insert into users(email,name,pw,created,verified) values('unconfirmed@example.com','U','x',0,0)").connection.commit()
check("make-admin promotes a confirmed account", "now an administrator" in cli("promo@example.com").stderr + cli("promo@example.com").stdout
      and sqlite3.connect(DB).execute("select role from users where email='promo@example.com'").fetchone()[0] == "admin")
check("make-admin refuses unconfirmed or unknown accounts", "No confirmed account" in (cli("unconfirmed@example.com").stderr) and "No confirmed account" in (cli("nobody@example.com").stderr))
print(f"\n{len(fails)} failure(s)"); sys.exit(1 if fails else 0)
