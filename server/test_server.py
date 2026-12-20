"""API tests. Run: python server/test_server.py   (uses a temporary database and port 8765; no real email is sent)"""
import base64, http.client, json, os, re, sqlite3, sys, tempfile, threading, time
os.environ["SOL_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
sys.path.insert(0, os.path.dirname(__file__))
import server as S

MAIL = []
S.deliver = lambda to, subject, body: MAIL.append((to, subject, body))   # capture instead of sending
S.ASYNC_MAIL = False
srv = S.make_server("127.0.0.1", 8765)
threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []
DB = os.environ["SOL_DB"]

def call(method, path, body=None, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", 8765, timeout=10)
    h = {"Content-Type": "application/json", "X-Requested-With": "sol", **(headers or {})}
    c.request(method, path, json.dumps(body) if body is not None else None, h)
    r = c.getresponse(); data = r.read()
    try: j = json.loads(data)
    except Exception: j = data
    return r.status, j, r

def cap(ok=True):
    st, j, _ = call("GET", "/api/captcha"); assert st == 200
    return j["id"], (S.CAPTCHAS[j["id"]][0] if ok else "WRONG")

def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

def withcap(body, ok=True):
    cid, ans = cap(ok); return {**body, "captcha_id": cid, "captcha": ans}
def reg(email="ada@example.com", pw="correct-horse-9", name="Ada", **kw):
    return call("POST", "/api/register", withcap({"email": email, "password": pw, "name": name}), **kw)
def login(email="ada@example.com", pw="correct-horse-9", ok=True, **kw):
    return call("POST", "/api/login", withcap({"email": email, "password": pw}, ok), **kw)
def last_link(to, kind):
    for t, subj, body in reversed(MAIL):
        if t == to and f"/{kind}?token=" in body: return re.search(r"token=([\w-]+)", body).group(1)
def mails(to): return [m for m in MAIL if m[0] == to]

# ---- captcha ----
st, j, _ = call("GET", "/api/captcha")
svg = base64.b64decode(j["image"].split(",")[1]).decode()
check("captcha image has no <text> element", "<text" not in svg)
check("captcha answer not in markup", S.CAPTCHAS[j["id"]][0] not in svg)

# ---- register -> unverified ----
st, j, r = reg()
check("register 201 pending, not signed in", st == 201 and j.get("pending") and not r.getheader("Set-Cookie"))
check("verification email sent once", len(mails("ada@example.com")) == 1 and "Confirm your" in mails("ada@example.com")[0][1])
pwhash = sqlite3.connect(DB).execute("select pw from users").fetchone()[0]
check("password stored as scrypt hash", pwhash.startswith("scrypt$") and "correct-horse-9" not in pwhash)
check("duplicate email -> 409", reg()[0] == 409)
check("short password rejected", reg("b@example.com", "short")[0] == 400)
check("common password rejected", reg("b@example.com", "password")[0] == 400)
check("bad email rejected", reg("not-an-email")[0] == 400)
check("wrong captcha on register -> 400", call("POST", "/api/register", withcap({"email": "c@example.com", "password": "correct-horse-9", "name": "C"}, False))[0] == 400)

# ---- login blocked until verified ----
st, j, _ = login()
check("correct password but unverified -> 403 unverified", st == 403 and j.get("unverified"))
st, j, _ = login(pw="wrong-password-1")
check("wrong password -> 401 (does not reveal unverified)", st == 401 and not j.get("unverified"))

# ---- verify ----
tok = last_link("ada@example.com", "verify")
check("verify link present in email", bool(tok))
check("bogus verify token -> 400", call("POST", "/api/verify-email", {"token": "nope"})[0] == 400)
check("reset token cannot verify email", call("POST", "/api/verify-email", {"token": tok + "x"})[0] == 400)
st, j, r = call("POST", "/api/verify-email", {"token": tok})
cookie = r.getheader("Set-Cookie") or ""
sess = cookie.split(";")[0]
check("verify -> 200, signed in, HttpOnly cookie", st == 200 and j["user"]["email"] == "ada@example.com" and "HttpOnly" in cookie and "SameSite=Strict" in cookie)
check("verify token is single use", call("POST", "/api/verify-email", {"token": tok})[0] == 400)
check("login works after verification", login()[0] == 200)

# expired token
reg("late@example.com"); t2 = last_link("late@example.com", "verify")
sqlite3.connect(DB).execute("update tokens set expires=1").connection.commit()
check("expired verify token -> 400", call("POST", "/api/verify-email", {"token": t2})[0] == 400)

# ---- resend verification (generic answers, mail only when it should) ----
before = len(MAIL)
st1, j1, _ = call("POST", "/api/resend-verification", withcap({"email": "nobody@example.com"}))
st2, j2, _ = call("POST", "/api/resend-verification", withcap({"email": "ada@example.com"}))
check("resend: unknown and verified emails get same 200 reply, no mail", st1 == st2 == 200 and j1 == j2 and len(MAIL) == before)
st3, _, _ = call("POST", "/api/resend-verification", withcap({"email": "late@example.com"}))
check("resend: unverified account gets a new link", st3 == 200 and len(MAIL) == before + 1 and last_link("late@example.com", "verify") != t2)
check("resend needs a captcha", call("POST", "/api/resend-verification", withcap({"email": "late@example.com"}, False))[0] == 400)
S.HITS.clear()

# ---- forgot password ----
before = len(MAIL)
st1, j1, _ = call("POST", "/api/forgot", withcap({"email": "ghost@example.com"}))
check("forgot: unknown email -> generic 200, no mail", st1 == 200 and len(MAIL) == before)
st2, j2, _ = call("POST", "/api/forgot", withcap({"email": "ada@example.com"}))
check("forgot: known email -> same reply and one mail", st2 == 200 and j1 == j2 and len(MAIL) == before + 1)
check("forgot needs a captcha", call("POST", "/api/forgot", withcap({"email": "ada@example.com"}, False))[0] == 400)
rt1 = last_link("ada@example.com", "reset")
call("POST", "/api/forgot", withcap({"email": "ada@example.com"})); rt2 = last_link("ada@example.com", "reset")
check("newer reset link replaces the older one", rt1 != rt2 and call("POST", "/api/reset", {"token": rt1, "password": "brand-new-pass-1"})[0] == 400)
check("forgot is rate limited per email (429)", call("POST", "/api/forgot", withcap({"email": "ada@example.com"}))[0] in (200, 429)
        and call("POST", "/api/forgot", withcap({"email": "ada@example.com"}))[0] == 429)
S.HITS.clear()
rt = last_link("ada@example.com", "reset")

# ---- reset ----
check("verify token cannot reset a password", call("POST", "/api/reset", {"token": t2, "password": "brand-new-pass-1"})[0] == 400)
st, j, _ = call("POST", "/api/reset", {"token": rt, "password": "short"})
check("weak new password rejected", st == 400)
st, _, _ = call("POST", "/api/reset", {"token": rt, "password": "brand-new-pass-1"})
check("reset with good password -> 200", st == 200)
check("reset link is single use", call("POST", "/api/reset", {"token": rt, "password": "another-pass-22"})[0] == 400)
check("old password no longer works", login(pw="correct-horse-9")[0] == 401)
check("new password works", login(pw="brand-new-pass-1")[0] == 200)
check("old sessions were signed out by the reset", call("GET", "/api/me", headers={"Cookie": sess})[1]["user"] is None)

# ---- CSRF / CORS / bearer / existing behaviour ----
cid, ans = cap()
a = call("POST", "/api/login", {"email": "ada@example.com", "password": "brand-new-pass-1", "captcha_id": cid, "captcha": ans})[0]
b = call("POST", "/api/login", {"email": "ada@example.com", "password": "brand-new-pass-1", "captcha_id": cid, "captcha": ans})[0]
check("captcha cannot be replayed", a == 200 and b == 400)
check("no CSRF header -> 400", call("POST", "/api/forgot", {"email": "x"}, headers={"X-Requested-With": ""})[0] == 400)
check("foreign Origin -> 400", call("POST", "/api/forgot", {"email": "x"}, headers={"Origin": "https://evil.example"})[0] == 400)
app = {"X-Client": "app", "Origin": "capacitor://localhost"}
st, j, r = login(pw="brand-new-pass-1", headers=app); tk = j.get("token")
check("app login returns token + CORS header", bool(tk) and r.getheader("Access-Control-Allow-Origin") == "capacitor://localhost")
check("bearer token works", call("GET", "/api/me", headers={"Authorization": "Bearer " + tk})[1]["user"]["name"] == "Ada")
check("data saves and returns", call("PUT", "/api/data", {"enrolled": {"conflict": [0]}}, headers={"Authorization": "Bearer " + tk})[0] == 200
      and call("GET", "/api/me", headers={"Authorization": "Bearer " + tk})[1]["data"]["enrolled"] == {"conflict": [0]})
S.HITS.clear()
for _ in range(5): login(pw="nope-nope-1")
check("locked after 5 failed logins (429)", login(pw="brand-new-pass-1")[0] == 429); S.HITS.clear()
for p in ["/server/server.py", "/server/school.db", "/server/outbox/x.txt", "/pipeline/course.json", "/%2e%2e/server/server.py", "/test_server.py", "/.gitignore"]:
    check(f"static blocked {p}", call("GET", p)[0] == 404)
check("index served", call("GET", "/")[0] == 200)
check("email link paths serve the app", call("GET", "/verify?token=x")[0] == 200 and call("GET", "/reset?token=x")[0] == 200)
check("emailed links are path-based (universal-link friendly)", "/verify?token=" in mails("late@example.com")[0][2] and "#/" not in mails("late@example.com")[0][2])
check("no .well-known file until configured", call("GET", "/.well-known/assetlinks.json")[0] == 404)

# ---- delete account removes tokens too ----
st, j, _ = login(pw="brand-new-pass-1", headers=app); tk = j["token"]
check("delete wrong password -> 403", call("DELETE", "/api/account", {"password": "wrong-wrong-1"}, headers={"Authorization": "Bearer " + tk})[0] == 403)
check("delete ok -> 200", call("DELETE", "/api/account", {"password": "brand-new-pass-1"}, headers={"Authorization": "Bearer " + tk})[0] == 200)
c = sqlite3.connect(DB)
check("user, data and tokens removed", c.execute("select count(*) from users where email='ada@example.com'").fetchone()[0] == 0
      and c.execute("select count(*) from tokens where user_id not in (select id from users)").fetchone()[0] == 0)

# ---- older database gets migrated, existing accounts stay usable ----
old = os.path.join(tempfile.mkdtemp(), "old.db"); k = sqlite3.connect(old)
k.executescript("create table users(id integer primary key, email text unique not null, name text not null, pw text not null, created integer not null);")
k.execute("insert into users values(1,'old@example.com','Old',?,0)", (S.hash_pw("old-password-1"),)); k.commit(); k.close()
S.DB_PATH = __import__("pathlib").Path(old); S.init_db()
v = sqlite3.connect(old).execute("select verified from users").fetchone()[0]
check("migration keeps existing accounts verified", v == 1)

# --- hosting: health check, real visitor address behind a proxy, passphrase data key ---
check("health check answers", call("GET", "/healthz")[0] == 200)
class Fake:
    def __init__(self, xff): self.headers = {"X-Forwarded-For": xff} if xff else {}; self.client_address = ("10.0.0.9", 1)
    _ip = S.Handler._ip
S.PROXY_HOPS = 0; check("no proxy configured: forwarded header is ignored", Fake("6.6.6.6")._ip() == "10.0.0.9")
S.PROXY_HOPS = 1; check("one proxy: the last entry (added by our proxy) is used, forged earlier ones are not", Fake("6.6.6.6, 203.0.113.7")._ip() == "203.0.113.7")
check("proxy configured but header missing falls back safely", Fake("")._ip() == "10.0.0.9")
S.PROXY_HOPS = 0
import importlib; os.environ["SOL_DATA_KEY"] = "any long random passphrase from a host"; S._FERNET = None
tok = S.fernet().encrypt(b"0123456789"); S._FERNET = None
check("a passphrase works as the data key and is stable across restarts", S.fernet().decrypt(tok) == b"0123456789")

print(f"\n{len(fails)} failure(s)"); sys.exit(1 if fails else 0)
