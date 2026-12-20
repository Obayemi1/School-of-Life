#!/usr/bin/env python3
"""School of Life server: static files + accounts API. Standard library only.

Run:   python server/server.py            (serves http://127.0.0.1:8000)
Env:   PORT, HOST, SOL_DB (sqlite path), SOL_SECURE_COOKIES=1 (set when served over HTTPS)
       SOL_PUBLIC_URL   address people use, put in email links (default http://localhost:PORT)
       SOL_SMTP_HOST, SOL_SMTP_PORT (587), SOL_SMTP_USER, SOL_SMTP_PASS, SOL_MAIL_FROM   real email
       SOL_PAYSTACK_SECRET   Paystack secret key (sk_test_… to try, sk_live_… to charge real cards). Payments are off while empty.
       SOL_TUTOR_SHARE_PERCENT   tutor's share of each sale, default 70 (placeholder until the Revenue Sharing Agreement is final)
       SOL_DATA_DIR   folder for the database and private uploads (a persistent disk when hosted); SOL_PROXY_HOPS=1 behind one reverse proxy
       SOL_ENV=production   refuses to start without SMTP (no dev outbox in production)

Email: with no SMTP host, messages are written to server/outbox/ and the link is printed in the log (development only).

Security notes
- Passwords are hashed with scrypt (per-user random salt); plaintext is never stored or logged.
- Sessions are random 256-bit tokens in an HttpOnly, SameSite=Strict cookie; only a SHA-256 of the token is stored.
- State-changing requests need JSON + an X-Requested-With header and a same-origin Origin (CSRF defence).
- Login and register both require a captcha, which is single-use and expires after 5 minutes.
- Failed logins are rate limited per email+IP and registrations per IP.
- Only .html/.js/.css files in the project root are served: server code, the database and pipeline/ are not.
"""
import base64, datetime, hashlib, hmac, json, os, random, re, secrets, smtplib, sqlite3, ssl, sys, threading, time
from email.message import EmailMessage
from cryptography.fernet import Fernet, InvalidToken
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("SOL_DATA_DIR", Path(__file__).resolve().parent))   # on Render this is the persistent disk (e.g. /var/data)
DB_PATH = Path(os.environ.get("SOL_DB", DATA_DIR / "school.db"))
HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))
SECURE = os.environ.get("SOL_SECURE_COOKIES") == "1"
PROXY_HOPS = int(os.environ.get("SOL_PROXY_HOPS", "0"))   # how many reverse proxies sit in front (Render: 1) so rate limits see the real visitor address
# Origins allowed to call the API from a wrapped mobile app (Capacitor/Cordova WebViews) or another web origin.
ALLOWED = {o.strip() for o in os.environ.get("SOL_ALLOWED_ORIGINS", "capacitor://localhost,https://localhost,http://localhost").split(",") if o.strip()}
SESSION_SECONDS = 14 * 24 * 3600
VERIFY_SECONDS = 24 * 3600
RESET_SECONDS = 3600
PUBLIC_URL = os.environ.get("SOL_PUBLIC_URL", f"http://localhost:{PORT}").rstrip("/")
SMTP_HOST = os.environ.get("SOL_SMTP_HOST", ""); SMTP_PORT = int(os.environ.get("SOL_SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SOL_SMTP_USER", ""); SMTP_PASS = os.environ.get("SOL_SMTP_PASS", "")
MAIL_FROM = os.environ.get("SOL_MAIL_FROM", "School of Life <no-reply@localhost>")
OUTBOX = Path(__file__).resolve().parent / "outbox"
WELLKNOWN = Path(__file__).resolve().parent / "wellknown"
ASYNC_MAIL = True
PRIVATE = DATA_DIR / "private"        # uploaded identity documents: never served as static files
KEY_FILE = Path(__file__).resolve().parent / ".datakey"      # development encryption key (production uses SOL_DATA_KEY)
MAX_UPLOAD = 4_300_000   # JSON body for one base64 upload
MAX_FILE = 3_000_000     # decoded file size
AGREEMENT_VERSION = "draft-1"
COUNTRIES = ["Nigeria","Ghana","Kenya","South Africa","Uganda","Tanzania","Cameroon","Senegal","Côte d'Ivoire","Rwanda","Egypt","Ethiopia","United Kingdom","United States","Canada","Ireland","Germany","France","Netherlands","United Arab Emirates","India","Australia","Other"]
EXPERTISE = ["Personal Growth","Money & Career","Creativity","Health & Mind","Relationships & Social","Home & Pets","Spirituality & Faith"]
QUALS = {"secondary":"Secondary school","diploma":"Diploma / OND","hnd":"HND","bachelor":"Bachelor's degree","pgd":"Postgraduate diploma","master":"Master's degree","doctorate":"Doctorate","professional":"Professional certification","other":"Other"}
LEVELS = {"beginner":"Beginner","intermediate":"Intermediate","advanced":"Advanced"}
LANGS = ["English","Yoruba","Igbo","Hausa","Nigerian Pidgin","French","Other"]
FORMATS = {"video":"Video","audio":"Audio","text":"Text","live":"Live classes"}
GENDERS = {"female":"Female","male":"Male","other":"Other","undisclosed":"Prefer not to say"}
BANKS = ["Access Bank","Citibank Nigeria","Ecobank","Fidelity Bank","First Bank of Nigeria","First City Monument Bank (FCMB)","Globus Bank","Guaranty Trust Bank (GTBank)","Heritage Bank","Keystone Bank","Kuda Bank","Moniepoint","OPay","PalmPay","Polaris Bank","Providus Bank","Stanbic IBTC","Standard Chartered","Sterling Bank","SunTrust Bank","Titan Trust Bank","Union Bank","United Bank for Africa (UBA)","Unity Bank","Wema Bank","Zenith Bank","Other bank"]
PAY_METHODS = {"bank_transfer":"Bank transfer"}
CURRENCIES = ["NGN","USD","GBP","EUR"]
CONSENTS = ("terms","instructor_agreement","content_policy","revenue_share")
DOC_LIMITS = {"id_document":1,"photo":1,"cv":1,"credentials":3,"experience_proof":2}
PAYSTACK_SECRET = os.environ.get("SOL_PAYSTACK_SECRET", "")    # sk_test_… or sk_live_…; payments are off while this is empty
TUTOR_SHARE_PERCENT = int(os.environ.get("SOL_TUTOR_SHARE_PERCENT", "70"))   # PLACEHOLDER until the Revenue Sharing Agreement fixes the real split
PAYOUT_PREFS = {"monthly": "Once a month", "twice_monthly": "Twice a month", "on_request": "When I request it"}
CAPTCHA_SECONDS = 300
MAX_BODY = 300_000
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}
CSP = ("default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; "
       "frame-src 'self' https://www.youtube-nocookie.com https://player.vimeo.com; connect-src 'self'; base-uri 'none'; form-action 'self'")
EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")
COMMON = {"password", "12345678", "123456789", "qwertyui", "11111111", "password1", "iloveyou", "abc12345"}

# ---------------- database ----------------
def db():
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
            pw TEXT NOT NULL, created INTEGER NOT NULL, verified INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS tokens(token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind TEXT NOT NULL, expires INTEGER NOT NULL, used INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS data(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, json TEXT NOT NULL, updated INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS instructor_profiles(user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            status TEXT NOT NULL DEFAULT 'draft', first_name TEXT NOT NULL DEFAULT '', last_name TEXT NOT NULL DEFAULT '', phone TEXT,
            title TEXT, bio TEXT, expertise TEXT, qualifications TEXT, experience_years INTEGER, experience_text TEXT,
            bank_name TEXT, account_name TEXT, account_enc TEXT, account_last4 TEXT, payout_pref TEXT,
            agreement_version TEXT, agreed_at INTEGER, submitted_at INTEGER, decided_at INTEGER, decided_by INTEGER, decision_note TEXT,
            created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS instructor_documents(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            kind TEXT NOT NULL, stored_name TEXT NOT NULL, mime TEXT NOT NULL, size INTEGER NOT NULL, original_name TEXT NOT NULL, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS courses(id INTEGER PRIMARY KEY, instructor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            title TEXT NOT NULL, category TEXT, description TEXT, objectives TEXT NOT NULL DEFAULT '[]', duration_minutes INTEGER,
            level TEXT, price_kobo INTEGER NOT NULL DEFAULT 0, currency TEXT NOT NULL DEFAULT 'NGN', certificate INTEGER NOT NULL DEFAULT 0,
            thumb_stored TEXT, thumb_mime TEXT,
            publication_status TEXT NOT NULL DEFAULT 'draft', review_note TEXT, submitted_at INTEGER, decided_at INTEGER, decided_by INTEGER,
            created INTEGER NOT NULL, updated INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS course_sections(id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            title TEXT NOT NULL, position INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY, section_id INTEGER NOT NULL REFERENCES course_sections(id) ON DELETE CASCADE,
            title TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'video', video_provider TEXT, video_id TEXT, content_text TEXT,
            duration_minutes INTEGER, position INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS course_resources(id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            lesson_id INTEGER REFERENCES lessons(id) ON DELETE SET NULL, title TEXT NOT NULL, stored_name TEXT NOT NULL, mime TEXT NOT NULL,
            size INTEGER NOT NULL, original_name TEXT NOT NULL, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS quizzes(id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            section_id INTEGER REFERENCES course_sections(id) ON DELETE SET NULL, title TEXT NOT NULL, pass_mark INTEGER NOT NULL DEFAULT 70, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS quiz_questions(id INTEGER PRIMARY KEY, quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
            prompt TEXT NOT NULL, options TEXT NOT NULL, answer_index INTEGER NOT NULL, feedback TEXT, position INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS assignments(id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            section_id INTEGER REFERENCES course_sections(id) ON DELETE SET NULL, title TEXT NOT NULL, instructions TEXT NOT NULL,
            max_points INTEGER NOT NULL DEFAULT 100, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS enrollments(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE, enrolled_at INTEGER NOT NULL, completed_at INTEGER, UNIQUE(user_id, course_id));
        CREATE TABLE IF NOT EXISTS course_reviews(id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, rating INTEGER NOT NULL, comment TEXT, created INTEGER NOT NULL, UNIQUE(course_id, user_id));
        CREATE TABLE IF NOT EXISTS instructor_payouts(id INTEGER PRIMARY KEY, instructor_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL, amount_kobo INTEGER NOT NULL, currency TEXT NOT NULL DEFAULT 'NGN',
            status TEXT NOT NULL DEFAULT 'pending', reference TEXT, period_start INTEGER, period_end INTEGER, created INTEGER NOT NULL, paid_at INTEGER);
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, reference TEXT UNIQUE NOT NULL, user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL, instructor_id INTEGER REFERENCES users(id) ON DELETE SET NULL, course_title TEXT NOT NULL,
            amount_kobo INTEGER NOT NULL, currency TEXT NOT NULL DEFAULT 'NGN', tutor_share_kobo INTEGER NOT NULL, platform_fee_kobo INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', created INTEGER NOT NULL, paid_at INTEGER, gateway_id TEXT);
        CREATE TABLE IF NOT EXISTS lesson_progress(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE, completed_at INTEGER NOT NULL, PRIMARY KEY(user_id, lesson_id));
        CREATE TABLE IF NOT EXISTS quiz_attempts(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE, best_score INTEGER NOT NULL, passed INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 1,
            updated INTEGER NOT NULL, PRIMARY KEY(user_id, quiz_id));
        CREATE TABLE IF NOT EXISTS certificates(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            course_id INTEGER REFERENCES courses(id) ON DELETE SET NULL, learner_name TEXT NOT NULL, course_title TEXT NOT NULL, tutor_name TEXT NOT NULL,
            issued_at INTEGER NOT NULL, revoked_at INTEGER, revoke_note TEXT, UNIQUE(user_id, course_id));
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, at INTEGER NOT NULL, admin_id INTEGER, action TEXT NOT NULL, target_user INTEGER, detail TEXT);
        """)
        have = [r["name"] for r in c.execute("PRAGMA table_info(instructor_profiles)")]
        for col in ("country","state_city","dob","gender","occupation","qualification_level","institution","study_course","linkedin","website",
                    "teaching","pay_method","pay_country","pay_currency","tax_info","consents"):
            if col not in have: c.execute(f"ALTER TABLE instructor_profiles ADD COLUMN {col} TEXT")
        if "username" not in [r["name"] for r in c.execute("PRAGMA table_info(users)")]:
            c.execute("ALTER TABLE users ADD COLUMN username TEXT")
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_username ON users(username) WHERE username IS NOT NULL")
        if "role" not in [r["name"] for r in c.execute("PRAGMA table_info(users)")]:
            c.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'student'")
        if "verified" not in [r["name"] for r in c.execute("PRAGMA table_info(users)")]:   # older database: accounts that already exist stay usable
            c.execute("ALTER TABLE users ADD COLUMN verified INTEGER NOT NULL DEFAULT 1")

# ---------------- passwords ----------------
def hash_pw(pw: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${h.hex()}"

def check_pw(pw: str, stored: str) -> bool:
    try:
        _, salt, h = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(got.hex(), h)
    except Exception:
        return False

DUMMY = hash_pw("dummy-password-for-timing")  # verified on unknown emails so timing does not reveal them

# ---------------- captcha (self-hosted, drawn as shapes, not text) ----------------
GLYPHS = {
 "A":"01110,10001,10001,11111,10001,10001,10001","B":"11110,10001,10001,11110,10001,10001,11110","C":"01110,10001,10000,10000,10000,10001,01110",
 "D":"11110,10001,10001,10001,10001,10001,11110","E":"11111,10000,10000,11110,10000,10000,11111","F":"11111,10000,10000,11110,10000,10000,10000",
 "G":"01110,10001,10000,10111,10001,10001,01111","H":"10001,10001,10001,11111,10001,10001,10001","J":"00111,00010,00010,00010,00010,10010,01100",
 "K":"10001,10010,10100,11000,10100,10010,10001","L":"10000,10000,10000,10000,10000,10000,11111","M":"10001,11011,10101,10101,10001,10001,10001",
 "N":"10001,11001,10101,10011,10001,10001,10001","P":"11110,10001,10001,11110,10000,10000,10000","Q":"01110,10001,10001,10001,10101,10010,01101",
 "R":"11110,10001,10001,11110,10100,10010,10001","S":"01111,10000,10000,01110,00001,00001,11110","T":"11111,00100,00100,00100,00100,00100,00100",
 "U":"10001,10001,10001,10001,10001,10001,01110","V":"10001,10001,10001,10001,10001,01010,00100","W":"10001,10001,10001,10101,10101,11011,10001",
 "X":"10001,10001,01010,00100,01010,10001,10001","Y":"10001,10001,01010,00100,00100,00100,00100","Z":"11111,00001,00010,00100,01000,10000,11111",
 "2":"01110,10001,00001,00010,00100,01000,11111","3":"11110,00001,00001,01110,00001,00001,11110","4":"00010,00110,01010,10010,11111,00010,00010",
 "5":"11111,10000,11110,00001,00001,10001,01110","6":"00110,01000,10000,11110,10001,10001,01110","7":"11111,00001,00010,00100,01000,01000,01000",
 "8":"01110,10001,10001,01110,10001,10001,01110","9":"01110,10001,10001,01111,00001,00010,01100"}
CAPTCHAS: dict = {}
CAP_LOCK = threading.Lock()
rnd = random.SystemRandom()

def make_captcha():
    text = "".join(rnd.choice(list(GLYPHS)) for _ in range(5))
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="180" height="60" viewBox="0 0 180 60"><rect width="180" height="60" fill="#faf7f0"/>']
    cols = ["#1d2b24", "#15533a", "#7a3b00", "#27418f", "#8a2b50"]
    for _ in range(7):  # noise lines
        parts.append(f'<path d="M{rnd.randint(0,180)} {rnd.randint(0,60)} Q{rnd.randint(0,180)} {rnd.randint(0,60)} {rnd.randint(0,180)} {rnd.randint(0,60)}" '
                     f'stroke="{rnd.choice(cols)}" stroke-opacity=".45" stroke-width="{rnd.uniform(1,2):.1f}" fill="none"/>')
    cells = []
    for i, ch in enumerate(text):
        s = rnd.uniform(0.85, 1.15); rot = rnd.uniform(-18, 18)
        x = 12 + i * 31 + rnd.uniform(-2, 2); y = 12 + rnd.uniform(-4, 6); col = rnd.choice(cols)
        rects = []
        for r, row in enumerate(GLYPHS[ch].split(",")):
            for k, bit in enumerate(row):
                if bit == "1":
                    rects.append(f'<rect x="{k*5+rnd.uniform(-.6,.6):.1f}" y="{r*5+rnd.uniform(-.6,.6):.1f}" width="5.4" height="5.4" fill="{col}"/>')
        cells.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot:.1f} 12 17) scale({s:.2f})">{"".join(rects)}</g>')
    parts += cells
    for _ in range(40):  # noise dots
        parts.append(f'<circle cx="{rnd.randint(0,180)}" cy="{rnd.randint(0,60)}" r="{rnd.uniform(.6,1.6):.1f}" fill="{rnd.choice(cols)}" fill-opacity=".5"/>')
    parts.append("</svg>")
    cid = secrets.token_urlsafe(16)
    now = time.time()
    with CAP_LOCK:
        for k in [k for k, v in CAPTCHAS.items() if v[1] < now]: del CAPTCHAS[k]
        if len(CAPTCHAS) > 5000: return None
        CAPTCHAS[cid] = (text, now + CAPTCHA_SECONDS)
    uri = "data:image/svg+xml;base64," + base64.b64encode("".join(parts).encode()).decode()
    return {"id": cid, "image": uri}

def check_captcha(cid, answer) -> bool:
    with CAP_LOCK:
        item = CAPTCHAS.pop(str(cid), None)  # single use, even when wrong
    if not item or item[1] < time.time(): return False
    return hmac.compare_digest(item[0], str(answer).strip().upper())

# ---------------- rate limiting ----------------
HITS: dict = {}
HIT_LOCK = threading.Lock()

def limited(key, limit, window) -> bool:
    now = time.time()
    with HIT_LOCK:
        h = [t for t in HITS.get(key, []) if t > now - window]
        HITS[key] = h
        return len(h) >= limit

def hit(key):
    with HIT_LOCK: HITS.setdefault(key, []).append(time.time())

def clear_hits(key):
    with HIT_LOCK: HITS.pop(key, None)

# ---------------- encryption for bank account numbers ----------------
_FERNET = None
def fernet():
    global _FERNET
    if _FERNET: return _FERNET
    key = os.environ.get("SOL_DATA_KEY")
    if not key:
        if os.environ.get("SOL_ENV") == "production": raise RuntimeError("SOL_DATA_KEY is required in production")
        if not KEY_FILE.exists():
            KEY_FILE.write_bytes(Fernet.generate_key())
            try: os.chmod(KEY_FILE, 0o600)
            except OSError: pass
        key = KEY_FILE.read_bytes()
    try: _FERNET = Fernet(key)
    except ValueError:   # not a Fernet key: treat it as a passphrase (lets a host generate a random secret for us)
        import base64 as _b64
        _FERNET = Fernet(_b64.urlsafe_b64encode(hashlib.sha256(key.encode() if isinstance(key, str) else key).digest()))
    return _FERNET

def user_payload(uid):
    with db() as c:
        u = c.execute("SELECT email,name,role FROM users WHERE id=?", (uid,)).fetchone()
        t = c.execute("SELECT status FROM instructor_profiles WHERE user_id=?", (uid,)).fetchone() if u["role"] == "instructor" else None
    out = {"email": u["email"], "name": u["name"], "role": u["role"]}
    if t: out["tutor_status"] = t["status"]
    return out

def audit(admin_id, action, target, detail=""):
    with db() as c: c.execute("INSERT INTO audit(at,admin_id,action,target_user,detail) VALUES(?,?,?,?,?)", (int(time.time()), admin_id, action, target, detail))

def sniff(b: bytes):
    if b.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
    if b.startswith(b"\xff\xd8\xff"): return "image/jpeg"
    if b.startswith(b"%PDF-"): return "application/pdf"
    return None

def delete_user_files(uid):
    with db() as c:
        names = [r["stored_name"] for r in c.execute("SELECT stored_name FROM instructor_documents WHERE user_id=?", (uid,))]
        names += [r["stored_name"] for r in c.execute("SELECT r.stored_name FROM course_resources r JOIN courses k ON k.id=r.course_id WHERE k.instructor_id=?", (uid,))]
        names += [r["thumb_stored"] for r in c.execute("SELECT thumb_stored FROM courses WHERE instructor_id=? AND thumb_stored IS NOT NULL", (uid,))]
    for n in names:
        try: (PRIVATE / n).unlink()
        except OSError: pass

def options_payload():
    return {"countries": COUNTRIES, "expertise": EXPERTISE, "qualifications": QUALS, "levels": LEVELS, "languages": LANGS, "formats": FORMATS,
            "genders": GENDERS, "banks": BANKS, "pay_methods": PAY_METHODS, "currencies": CURRENCIES, "payout_prefs": PAYOUT_PREFS, "consents": list(CONSENTS)}

def profile_view(t):
    out = {k: t[k] for k in ("first_name", "last_name", "phone", "country", "state_city", "dob", "gender", "title", "occupation", "qualification_level",
                             "institution", "study_course", "linkedin", "website", "bio", "experience_years", "experience_text")}
    out["expertise"] = json.loads(t["expertise"]) if t["expertise"] and t["expertise"].startswith("[") else []
    out["teaching"] = json.loads(t["teaching"]) if t["teaching"] else {}
    return out

def application_gaps(uid):
    with db() as c:
        t = c.execute("SELECT * FROM instructor_profiles WHERE user_id=?", (uid,)).fetchone()
        kinds = [r["kind"] for r in c.execute("SELECT kind FROM instructor_documents WHERE user_id=?", (uid,))]
    gaps = []
    need = ("country","state_city","title","occupation","expertise","bio","qualification_level","teaching","experience_text")
    if not all(t[k] not in (None, "") for k in need) or t["experience_years"] is None: gaps.append("professional profile")
    for k, label in (("id_document", "identity document"), ("photo", "profile photograph")):
        if k not in kinds: gaps.append(label)
    if not ({"credentials", "cv", "experience_proof"} & set(kinds)): gaps.append("a certificate, CV or proof of experience")
    if not (t["bank_name"] and t["account_name"] and t["account_enc"] and t["payout_pref"] and t["pay_method"] and t["pay_country"] and t["pay_currency"]): gaps.append("payment details")
    return gaps

def clean_profile(d):
    """Validate the personal, professional and teaching sections; returns column values or raises ValueError with a message for the user."""
    def txt(k, lo, hi, label, opt=False):
        v = str(d.get(k) or "").strip()
        if opt and not v: return None
        if not (lo <= len(v) <= hi): raise ValueError(f"{label}: {lo} to {hi} characters." if lo > 0 else f"{label}: up to {hi} characters.")
        return v
    def pick(k, allowed, label, opt=False):
        v = d.get(k)
        if opt and v in (None, ""): return None
        if v not in allowed: raise ValueError(f"Choose a valid option for {label}.")
        return v
    def many(k, allowed, label, mx):
        v = d.get(k)
        if not isinstance(v, list) or not 1 <= len(v) <= mx or any(x not in allowed for x in v) or len(set(v)) != len(v):
            raise ValueError(f"{label}: choose 1 to {mx} from the list.")
        return list(v)
    def url(k, label, host=None):
        v = str(d.get(k) or "").strip()
        if not v: return None
        if len(v) > 300 or not re.fullmatch(r"https://[^\s/]+\.[^\s/]+(/\S*)?", v) or (host and host not in v.split("/")[2].lower()):
            raise ValueError(f"{label}: enter a full link starting with https://" + (f" on {host}" if host else "") + ".")
        return v
    out = {}
    out["country"] = pick("country", COUNTRIES, "country of residence")
    out["state_city"] = txt("state_city", 2, 80, "State / city")
    dob = str(d.get("dob") or "").strip()
    if dob:
        try: born = datetime.date.fromisoformat(dob)
        except ValueError: raise ValueError("Enter your date of birth as a valid date.")
        age = (datetime.date.today() - born).days / 365.25
        if not 18 <= age <= 100: raise ValueError("You must be at least 18 to teach.")
    out["dob"] = dob or None
    out["gender"] = pick("gender", GENDERS, "gender", True)
    out["title"] = txt("title", 2, 100, "Professional title")
    out["occupation"] = txt("occupation", 2, 100, "Current occupation")
    out["expertise"] = json.dumps(many("expertise", EXPERTISE, "Area of expertise", 5))
    try: years = int(d.get("experience_years"))
    except (TypeError, ValueError): raise ValueError("Choose your years of experience.")
    if not 0 <= years <= 60: raise ValueError("Years of experience: 0 to 60.")
    out["experience_years"] = years
    out["bio"] = txt("bio", 50, 1500, "Professional biography")
    out["qualification_level"] = pick("qualification_level", QUALS, "highest qualification")
    out["institution"] = txt("institution", 0, 100, "Institution attended", True)
    out["study_course"] = txt("study_course", 0, 100, "Course of study", True)
    out["linkedin"] = url("linkedin", "LinkedIn profile", "linkedin.com")
    out["website"] = url("website", "Personal website")
    out["experience_text"] = txt("experience_text", 10, 1000, "Teaching experience")
    teaching = {"subjects": many("subjects", EXPERTISE, "Subjects you want to teach", 5),
        "course_title": txt("course_title", 5, 100, "Course title"), "course_description": txt("course_description", 30, 1500, "Course description"),
        "course_objectives": txt("course_objectives", 20, 1000, "Course objectives"), "audience": txt("audience", 5, 300, "Target audience"),
        "skill_level": pick("skill_level", LEVELS, "student skill level"), "language": pick("language", LANGS, "teaching language"),
        "methodology": txt("methodology", 20, 1000, "Teaching methodology"), "formats": many("formats", FORMATS, "Delivery formats", 4),
        "sample_video_url": url("sample_video_url", "Sample teaching video")}
    out["teaching"] = json.dumps(teaching)
    return out

# ---------------- sessions ----------------
def new_session(uid):
    tok = secrets.token_urlsafe(32)
    with db() as c:
        c.execute("DELETE FROM sessions WHERE expires<?", (int(time.time()),))
        c.execute("INSERT INTO sessions VALUES(?,?,?)", (hashlib.sha256(tok.encode()).hexdigest(), uid, int(time.time()) + SESSION_SECONDS))
    return tok

def session_user(token):
    if not token: return None
    with db() as c:
        return c.execute("SELECT u.id,u.email,u.name,u.role FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires>?",
                         (hashlib.sha256(token.encode()).hexdigest(), int(time.time()))).fetchone()

# ---------------- one-time tokens (email verification, password reset) ----------------
def new_token(uid, kind, ttl):
    tok = secrets.token_urlsafe(32)
    with db() as c:
        c.execute("DELETE FROM tokens WHERE expires<? OR used=1", (int(time.time()),))
        c.execute("UPDATE tokens SET used=1 WHERE user_id=? AND kind=?", (uid, kind))   # a newer link replaces older ones
        c.execute("INSERT INTO tokens VALUES(?,?,?,?,0)", (hashlib.sha256(tok.encode()).hexdigest(), uid, kind, int(time.time()) + ttl))
    return tok

def peek_token(tok, kind):
    with db() as c:
        return c.execute("SELECT u.id,u.email FROM tokens t JOIN users u ON u.id=t.user_id WHERE t.token_hash=? AND t.kind=? AND t.used=0 AND t.expires>?",
                         (hashlib.sha256(str(tok).encode()).hexdigest(), kind, int(time.time()))).fetchone()

def consume_token(tok, kind):
    """Atomically burn a token; returns the user id, or None if it was invalid, expired or already used."""
    h = hashlib.sha256(str(tok).encode()).hexdigest()
    with db() as c:
        cur = c.execute("UPDATE tokens SET used=1 WHERE token_hash=? AND kind=? AND used=0 AND expires>?", (h, kind, int(time.time())))
        if cur.rowcount != 1: return None
        return c.execute("SELECT user_id FROM tokens WHERE token_hash=?", (h,)).fetchone()["user_id"]

def pw_error(pw, email):
    if not (8 <= len(pw) <= 128): return "Password must be 8 to 128 characters."
    if pw.lower() in COMMON or pw.lower() == email or len(set(pw)) < 4: return "That password is too easy to guess."
    return None

# ---------------- email ----------------
def deliver(to, subject, body):
    try:
        if SMTP_HOST:
            m = EmailMessage(); m["From"] = MAIL_FROM; m["To"] = to; m["Subject"] = subject; m.set_content(body)
            ctx = ssl.create_default_context()
            if SMTP_PORT == 465:
                with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ctx, timeout=15) as s:
                    if SMTP_USER: s.login(SMTP_USER, SMTP_PASS)
                    s.send_message(m)
            else:
                with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as s:
                    s.starttls(context=ctx)
                    if SMTP_USER: s.login(SMTP_USER, SMTP_PASS)
                    s.send_message(m)
        else:   # development: no mail server, so keep the message where a developer can open it
            OUTBOX.mkdir(exist_ok=True)
            safe = re.sub(r"[^A-Za-z0-9@._-]", "_", to)
            (OUTBOX / f"{int(time.time()*1000)}-{safe}.txt").write_text(f"To: {to}\nSubject: {subject}\n\n{body}\n", encoding="utf8")
            link = re.search(r"https?://\S+", body)
            sys.stderr.write(f"[dev mail] to={to} subject={subject!r} link={link.group(0) if link else ''}\n")
    except Exception as e:   # never reveal delivery problems to the requester
        sys.stderr.write(f"[mail error] {type(e).__name__}: {e}\n")

def send_mail(to, subject, body):
    if ASYNC_MAIL: threading.Thread(target=deliver, args=(to, subject, body), daemon=True).start()
    else: deliver(to, subject, body)

def send_verification(email, name, uid):
    link = f"{PUBLIC_URL}/verify?token={new_token(uid, 'verify', VERIFY_SECONDS)}"
    send_mail(email, "Confirm your School of Life email",
              f"Hello {name},\n\nWelcome to School of Life. Please confirm that this is your email address by opening the link below. It works for 24 hours.\n\n{link}\n\n"
              "If you did not create an account, you can ignore this message.\n")

def send_reset(email, name, uid):
    link = f"{PUBLIC_URL}/reset?token={new_token(uid, 'reset', RESET_SECONDS)}"
    send_mail(email, "Reset your School of Life password",
              f"Hello {name},\n\nSomeone asked to reset the password for this account. To choose a new password, open the link below. It works for 1 hour and only once.\n\n{link}\n\n"
              "If you did not ask for this, ignore this message: your password has not changed.\n")

# ---------------- HTTP ----------------
def paystack_call(method, path, body=None):
    """One HTTPS call to the Paystack API. Tests replace this function, so no test ever reaches the network."""
    import urllib.request
    req = urllib.request.Request("https://api.paystack.co" + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + PAYSTACK_SECRET, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r: return json.loads(r.read())

import courses, payments, certificates
COURSE_API = courses.build(sys.modules[__name__])
PAY_API = payments.build(sys.modules[__name__])
CERT_API = certificates.build(sys.modules[__name__])

class Handler(BaseHTTPRequestHandler):
    server_version = "SchoolOfLife"
    sys_version = ""

    def log_request(self, code="-", size="-"):   # log the path only: query strings carry one-time email tokens
        sys.stderr.write("%s %s %s -> %s\n" % (self.address_string(), self.command, urlparse(self.path).path, code))

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args if args else fmt))

    def _headers(self, code, ctype, length, cookie=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN"); self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Content-Security-Policy", CSP)
        origin = self.headers.get("Origin")
        if origin in ALLOWED:  # mobile app WebViews call the API cross-origin and authenticate with a bearer token
            self.send_header("Access-Control-Allow-Origin", origin); self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Requested-With, X-Client, Authorization")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        if cookie: self.send_header("Set-Cookie", cookie)
        self.end_headers()

    def _json(self, code, obj, cookie=None):
        body = json.dumps(obj).encode()
        self._headers(code, "application/json", len(body), cookie); self.wfile.write(body)

    def _cookie(self, value, max_age):
        c = f"sol_session={value}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}"
        return c + ("; Secure" if SECURE else "")

    def _token(self):
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "): return auth[7:].strip()
        jar = SimpleCookie(self.headers.get("Cookie", ""))
        return jar["sol_session"].value if "sol_session" in jar else None

    def _user(self):
        return session_user(self._token())

    def _ip(self):
        """The visitor's address. Behind N trusted proxies the real one is the Nth entry from the right of X-Forwarded-For (anything further left can be forged)."""
        if PROXY_HOPS > 0:
            parts = [p.strip() for p in self.headers.get("X-Forwarded-For", "").split(",") if p.strip()]
            if len(parts) >= PROXY_HOPS: return parts[-PROXY_HOPS]
        return self.client_address[0]

    def _is_app(self):
        return self.headers.get("X-Client") == "app"

    def _signed_in(self, code, row_email, row_name, data, uid):
        tok = new_session(uid)
        out = {"user": user_payload(uid), "data": data}
        if self._is_app(): out["token"] = tok   # apps keep this in secure storage; browsers use the HttpOnly cookie
        self._json(code, out, self._cookie(tok, SESSION_SECONDS))

    def do_OPTIONS(self):
        self._headers(204, "text/plain", 0)

    def _body(self, limit=MAX_BODY):
        n = int(self.headers.get("Content-Length") or 0)
        self.too_big = n > limit
        if self.too_big:   # drain (up to a cap) so the error reaches the client instead of a reset connection
            left = min(n, 12_000_000)
            while left > 0:
                chunk = self.rfile.read(min(65536, left))
                if not chunk: break
                left -= len(chunk)
            return None
        raw = self.rfile.read(n) if n > 0 else b""
        if self.headers.get("X-Requested-With") != "sol": return None
        if not (self.headers.get("Content-Type", "").split(";")[0].strip() == "application/json"): return None
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc != self.headers.get("Host") and origin not in ALLOWED: return None
        if not raw: return None
        try:
            d = json.loads(raw)
            return d if isinstance(d, dict) else None
        except Exception:
            return None

    # --- routes ---
    def do_GET(self):
        if urlparse(self.path).path == "/healthz": return self._json(200, {"ok": True})   # for the host's health check
        if PAY_API(self, "GET") or CERT_API(self, "GET") or COURSE_API(self, "GET"): return
        path = urlparse(self.path).path
        if path == "/api/captcha":
            c = make_captcha()
            return self._json(200, c) if c else self._json(503, {"error": "Busy. Try again shortly."})
        if path == "/api/me":
            u = self._user()
            if not u: return self._json(200, {"user": None})
            with db() as c:
                row = c.execute("SELECT json FROM data WHERE user_id=?", (u["id"],)).fetchone()
            return self._json(200, {"user": user_payload(u["id"]), "data": json.loads(row["json"]) if row else {}})
        if path == "/api/tutor/application": return self._tutor_get()
        if path == "/api/admin/tutors": return self._admin_list(urlparse(self.path).query)
        if path == "/api/admin/file": return self._admin_file(urlparse(self.path).query)
        m = re.match(r"^/api/admin/tutors/(\d+)$", path)
        if m: return self._admin_detail(int(m.group(1)))
        if path.startswith("/api/"): return self._json(404, {"error": "Not found"})
        self._static(path)

    def _static(self, path):
        if path in ("/.well-known/assetlinks.json", "/.well-known/apple-app-site-association"):   # app-link verification, see mobile/README.md
            f = WELLKNOWN / path.rsplit("/", 1)[1]
            if not f.is_file(): return self._json(404, {"error": "Not found"})
            data = f.read_bytes(); self._headers(200, "application/json", len(data)); return self.wfile.write(data)
        name = "index.html" if path in ("/", "", "/verify", "/reset", "/pay-return") else path.lstrip("/")
        f = (ROOT / name)
        if "/" in name or "\\" in name or f.suffix not in TYPES or not f.is_file() or name.startswith("_"):
            return self._json(404, {"error": "Not found"})
        data = f.read_bytes(); self._headers(200, TYPES[f.suffix], len(data)); self.wfile.write(data)

    def do_POST(self):
        if PAY_API(self, "POST") or CERT_API(self, "POST") or COURSE_API(self, "POST"): return
        path = urlparse(self.path).path
        if path == "/api/logout":
            tok = self._token()
            if tok and self._body() is not None:
                with db() as c: c.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(tok.encode()).hexdigest(),))
            return self._json(200, {"ok": True}, self._cookie("", 0))
        d = self._body(MAX_UPLOAD if path == "/api/tutor/upload" else MAX_BODY)
        if d is None: return self._json(413 if self.too_big else 400, {"error": "That file is too large." if self.too_big else "Bad request"})
        ip = self._ip()
        if path == "/api/tutor/upload": return self._tutor_upload(d)
        if path == "/api/tutor/submit": return self._tutor_submit(d)
        m = re.match(r"^/api/admin/tutors/(\d+)/(decision|reveal)$", path)
        if m: return (self._admin_decision if m.group(2) == "decision" else self._admin_reveal)(int(m.group(1)), d)
        if path == "/api/register": return self._register(d, ip)
        if path == "/api/verify-email": return self._verify(d)
        if path == "/api/resend-verification": return self._resend(d, ip)
        if path == "/api/forgot": return self._forgot(d, ip)
        if path == "/api/reset": return self._reset(d, ip)
        if path == "/api/login": return self._login(d, ip)
        self._json(404, {"error": "Not found"})

    def do_PUT(self):
        if PAY_API(self, "PUT") or COURSE_API(self, "PUT"): return
        path = urlparse(self.path).path
        if path in ("/api/tutor/profile", "/api/tutor/payout"):
            d = self._body()
            if d is None: return self._json(400, {"error": "Bad request"})
            return self._tutor_profile(d) if path.endswith("profile") else self._tutor_payout(d)
        if path != "/api/data": return self._json(404, {"error": "Not found"})
        u = self._user(); d = self._body()
        if not u: return self._json(401, {"error": "Not signed in"})
        if d is None: return self._json(400, {"error": "Bad request"})
        clean = {k: d[k] for k in ("enrolled", "work") if isinstance(d.get(k), dict)}
        blob = json.dumps(clean)
        if len(blob) > 200_000: return self._json(413, {"error": "Too much data"})
        with db() as c:
            c.execute("INSERT INTO data VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET json=excluded.json, updated=excluded.updated",
                      (u["id"], blob, int(time.time())))
        self._json(200, {"ok": True})

    def do_DELETE(self):
        """Account deletion (required by Apple App Store review for apps with account creation)."""
        if PAY_API(self, "DELETE") or COURSE_API(self, "DELETE"): return
        path = urlparse(self.path).path
        if path == "/api/tutor/file":
            d = self._body()
            if d is None: return self._json(400, {"error": "Bad request"})
            return self._tutor_file_delete(d)
        if path != "/api/account": return self._json(404, {"error": "Not found"})
        u = self._user(); d = self._body()
        if not u: return self._json(401, {"error": "Not signed in"})
        if d is None: return self._json(400, {"error": "Bad request"})
        key = ("del", u["id"])
        if limited(key, 5, 600): return self._json(429, {"error": "Too many attempts. Try again later."})
        with db() as c:
            row = c.execute("SELECT pw FROM users WHERE id=?", (u["id"],)).fetchone()
            if not check_pw(str(d.get("password", ""))[:128], row["pw"]):
                hit(key); return self._json(403, {"error": "Password is incorrect."})
            delete_user_files(u["id"])
            c.execute("DELETE FROM users WHERE id=?", (u["id"],))   # sessions, saved data and the tutor application cascade
        self._json(200, {"ok": True}, self._cookie("", 0))

    def _register(self, d, ip):
        if limited(("reg", ip), 10, 3600): return self._json(429, {"error": "Too many sign-ups from this address. Try later."})
        hit(("reg", ip))
        if not check_captcha(d.get("captcha_id"), d.get("captcha", "")): return self._json(400, {"error": "Captcha was wrong or expired.", "captcha": True})
        email = str(d.get("email", "")).strip().lower(); name = str(d.get("name", "")).strip(); pw = str(d.get("password", ""))
        role = str(d.get("role", "student"))
        if role not in ("student", "instructor"): return self._json(400, {"error": "Choose learner or tutor."})   # administrators are never self-registered
        first = last = phone = ""; username = None
        if role == "instructor":
            first = str(d.get("first_name", "")).strip(); last = str(d.get("last_name", "")).strip()
            if not (1 <= len(first) <= 40 and 1 <= len(last) <= 40): return self._json(400, {"error": "Enter your first and last name."})
            phone = re.sub(r"[ ()-]", "", str(d.get("phone", "")))
            if not re.fullmatch(r"\+?\d{7,15}", phone): return self._json(400, {"error": "Enter a phone number with 7 to 15 digits (you can start with +)."})
            name = f"{first} {last}"
            username = str(d.get("username", "")).strip().lower()
            if not re.fullmatch(r"[a-z0-9_.]{3,30}", username): return self._json(400, {"error": "Choose a username of 3 to 30 letters, numbers, dots or underscores."})
        if len(email) > 254 or not EMAIL_RE.match(email): return self._json(400, {"error": "Enter a valid email address."})
        if not (1 <= len(name) <= 60): return self._json(400, {"error": "Enter your name (up to 60 characters)."})
        err = pw_error(pw, email)
        if err: return self._json(400, {"error": err})
        try:
            with db() as c:
                cur = c.execute("INSERT INTO users(email,name,pw,created,verified,role,username) VALUES(?,?,?,?,0,?,?)", (email, name, hash_pw(pw), int(time.time()), role, username))
                uid = cur.lastrowid
                if role == "instructor":
                    c.execute("INSERT INTO instructor_profiles(user_id,status,first_name,last_name,phone,created) VALUES(?,?,?,?,?,?)", (uid, "draft", first, last, phone, int(time.time())))
        except sqlite3.IntegrityError:
            return self._json(409, {"error": "That email or username is already in use. Sign in instead, or choose another username."})
        send_verification(email, name, uid)
        self._json(201, {"pending": True, "email": email})   # not signed in until the email is confirmed

    # ---------- tutor application ----------
    def _tutor_user(self):
        u = self._user()
        if not u: self._json(401, {"error": "Not signed in"}); return None
        if u["role"] != "instructor": self._json(403, {"error": "This is for tutor accounts."}); return None
        return u

    def _editable(self, uid):
        with db() as c: st = c.execute("SELECT status FROM instructor_profiles WHERE user_id=?", (uid,)).fetchone()["status"]
        if st in ("draft", "rejected"): return True
        self._json(409, {"error": "Your application is locked while it is under review or after approval."}); return False

    def _tutor_get(self):
        u = self._tutor_user()
        if not u: return
        with db() as c:
            t = c.execute("SELECT * FROM instructor_profiles WHERE user_id=?", (u["id"],)).fetchone()
            files = [dict(id=r["id"], kind=r["kind"], name=r["original_name"], size=r["size"]) for r in c.execute("SELECT * FROM instructor_documents WHERE user_id=? ORDER BY id", (u["id"],))]
            t_username = c.execute("SELECT username FROM users WHERE id=?", (u["id"],)).fetchone()["username"]
        self._json(200, {"status": t["status"], "decision_note": t["decision_note"], "username": t_username, "profile": profile_view(t), "files": files,
            "payout": {k: t[k] for k in ("bank_name", "account_name", "account_last4", "payout_pref", "pay_method", "pay_country", "pay_currency", "tax_info")},
            "gaps": application_gaps(u["id"]), "options": options_payload(), "agreement_version": AGREEMENT_VERSION})

    def _tutor_profile(self, d):
        u = self._tutor_user()
        if not u or not self._editable(u["id"]): return
        try: v = clean_profile(d)
        except ValueError as e: return self._json(400, {"error": str(e)})
        cols = list(v)
        with db() as c:
            c.execute("UPDATE instructor_profiles SET " + ",".join(f"{k}=?" for k in cols) + " WHERE user_id=?", (*[v[k] for k in cols], u["id"]))
        self._json(200, {"ok": True})

    def _tutor_upload(self, d):
        u = self._tutor_user()
        if not u or not self._editable(u["id"]): return
        kind = d.get("kind")
        if kind not in DOC_LIMITS: return self._json(400, {"error": "Unknown file type."})
        if limited(("upload", u["id"]), 20, 3600): return self._json(429, {"error": "Too many uploads. Try again later."})
        hit(("upload", u["id"]))
        try: raw = base64.b64decode(str(d.get("data", "")), validate=True)
        except Exception: return self._json(400, {"error": "The file could not be read."})
        if not raw or len(raw) > MAX_FILE: return self._json(413, {"error": "Files must be under 3 MB."})
        mime = sniff(raw)    # trust the content, never the filename or the browser's claim
        if not mime or (kind == "photo" and mime == "application/pdf"): return self._json(400, {"error": "Use a JPG or PNG image" + (" or a PDF." if kind != "photo" else ".")})
        name = re.sub(r"[^\w .-]", "_", os.path.basename(str(d.get("filename", "file"))))[:80] or "file"
        with db() as c:
            existing = c.execute("SELECT id,stored_name FROM instructor_documents WHERE user_id=? AND kind=?", (u["id"], kind)).fetchall()
            if DOC_LIMITS[kind] == 1:   # one identity document, photo or CV: a new upload replaces the old one
                for r in existing:
                    c.execute("DELETE FROM instructor_documents WHERE id=?", (r["id"],))
                    try: (PRIVATE / r["stored_name"]).unlink()
                    except OSError: pass
            elif len(existing) >= DOC_LIMITS[kind]: return self._json(400, {"error": f"You can upload up to {DOC_LIMITS[kind]} files of this kind. Remove one first."})
            PRIVATE.mkdir(exist_ok=True)
            stored = secrets.token_hex(24)
            (PRIVATE / stored).write_bytes(raw)
            cur = c.execute("INSERT INTO instructor_documents(user_id,kind,stored_name,mime,size,original_name,created) VALUES(?,?,?,?,?,?,?)", (u["id"], kind, stored, mime, len(raw), name, int(time.time())))
        self._json(201, {"id": cur.lastrowid, "kind": kind, "name": name, "size": len(raw)})

    def _tutor_file_delete(self, d):
        u = self._tutor_user()
        if not u or not self._editable(u["id"]): return
        with db() as c:
            r = c.execute("SELECT id,stored_name FROM instructor_documents WHERE id=? AND user_id=?", (d.get("id"), u["id"])).fetchone()
            if not r: return self._json(404, {"error": "File not found."})
            c.execute("DELETE FROM instructor_documents WHERE id=?", (r["id"],))
        try: (PRIVATE / r["stored_name"]).unlink()
        except OSError: pass
        self._json(200, {"ok": True})

    def _tutor_payout(self, d):
        u = self._tutor_user()
        if not u or not self._editable(u["id"]): return
        bank = str(d.get("bank_name", "")).strip(); holder = str(d.get("account_name", "")).strip()
        number = re.sub(r"[ -]", "", str(d.get("account_number", ""))); pref = d.get("payout_pref")
        tax = str(d.get("tax_info") or "").strip()
        if bank not in BANKS: return self._json(400, {"error": "Choose your bank from the list."})
        if not (2 <= len(holder) <= 80): return self._json(400, {"error": "Enter the account holder's name."})
        if not (number.isdigit() and 6 <= len(number) <= 20): return self._json(400, {"error": "Account number must be 6 to 20 digits."})
        if pref not in PAYOUT_PREFS: return self._json(400, {"error": "Choose when you want to be paid."})
        if d.get("pay_method") not in PAY_METHODS: return self._json(400, {"error": "Choose a payment method."})
        if d.get("pay_country") not in COUNTRIES: return self._json(400, {"error": "Choose the country of the account."})
        if d.get("pay_currency") not in CURRENCIES: return self._json(400, {"error": "Choose a payout currency."})
        if len(tax) > 60: return self._json(400, {"error": "Tax information: up to 60 characters."})
        with db() as c:
            c.execute("UPDATE instructor_profiles SET bank_name=?,account_name=?,account_enc=?,account_last4=?,payout_pref=?,pay_method=?,pay_country=?,pay_currency=?,tax_info=? WHERE user_id=?",
                      (bank, holder, fernet().encrypt(number.encode()).decode(), number[-4:], pref, d["pay_method"], d["pay_country"], d["pay_currency"], tax or None, u["id"]))
        self._json(200, {"ok": True})

    def _tutor_submit(self, d):
        u = self._tutor_user()
        if not u or not self._editable(u["id"]): return
        cons = d.get("consents")
        if not isinstance(cons, dict) or any(cons.get(k) is not True for k in CONSENTS):
            return self._json(400, {"error": "Please accept the Terms and Conditions, Instructor Agreement, Course Content Policy and Revenue Sharing Agreement."})
        gaps = application_gaps(u["id"])
        if gaps: return self._json(400, {"error": "Still needed: " + ", ".join(gaps) + "."})
        with db() as c:
            c.execute("UPDATE instructor_profiles SET status='pending',agreement_version=?,agreed_at=?,submitted_at=?,decision_note=NULL,consents=? WHERE user_id=?",
                      (AGREEMENT_VERSION, int(time.time()), int(time.time()), json.dumps({k: True for k in CONSENTS}), u["id"]))
        send_mail(u["email"], "We received your tutor application",
                  f"Hello {u['name']},\n\nThank you for applying to teach on School of Life. An administrator will review your profile, documents and credentials. "
                  "We will email you when there is a decision.\n")
        self._json(200, {"ok": True, "status": "pending"})

    # ---------- administrator ----------
    def _admin_user(self):
        u = self._user()
        if not u: self._json(401, {"error": "Not signed in"}); return None
        if u["role"] != "admin": self._json(403, {"error": "Administrators only."}); return None
        return u

    def _admin_list(self, query):
        u = self._admin_user()
        if not u: return
        status = (parse_qs(query).get("status") or ["pending"])[0]
        if status not in ("pending", "under_review", "approved", "rejected", "suspended", "draft", "all"): return self._json(400, {"error": "Bad status."})
        sql = "SELECT t.user_id,u.name,u.email,t.title,t.status,t.submitted_at FROM instructor_profiles t JOIN users u ON u.id=t.user_id"
        with db() as c:
            rows = c.execute(sql + ("" if status == "all" else " WHERE t.status=?") + " ORDER BY t.submitted_at IS NULL, t.submitted_at", () if status == "all" else (status,)).fetchall()
        self._json(200, {"tutors": [dict(r) for r in rows]})

    def _admin_detail(self, uid):
        a = self._admin_user()
        if not a: return
        with db() as c:
            t = c.execute("SELECT t.*,u.email,u.name FROM instructor_profiles t JOIN users u ON u.id=t.user_id WHERE t.user_id=?", (uid,)).fetchone()
            if not t: return self._json(404, {"error": "Not found"})
            files = [dict(id=r["id"], kind=r["kind"], name=r["original_name"], size=r["size"], mime=r["mime"]) for r in c.execute("SELECT * FROM instructor_documents WHERE user_id=? ORDER BY id", (uid,))]
        out = {k: t[k] for k in ("user_id", "name", "email", "status", "bank_name", "account_name", "account_last4", "payout_pref", "pay_method", "pay_country",
                                 "pay_currency", "tax_info", "agreement_version", "agreed_at", "submitted_at", "decided_at", "decision_note")}
        with db() as c: out["username"] = c.execute("SELECT username FROM users WHERE id=?", (uid,)).fetchone()["username"]
        out["profile"] = profile_view(t)
        out["consents"] = json.loads(t["consents"]) if t["consents"] else {}
        out["files"] = files
        self._json(200, out)

    def _admin_file(self, query):
        a = self._admin_user()
        if not a: return
        try: fid = int((parse_qs(query).get("id") or [""])[0])
        except ValueError: return self._json(400, {"error": "Bad id."})
        with db() as c: r = c.execute("SELECT * FROM instructor_documents WHERE id=?", (fid,)).fetchone()
        if not r or not (PRIVATE / r["stored_name"]).is_file(): return self._json(404, {"error": "Not found"})
        audit(a["id"], "download_file", r["user_id"], f"file {fid} ({r['kind']})")
        data = (PRIVATE / r["stored_name"]).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", r["mime"]); self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition", 'attachment; filename="' + re.sub(r"[^\w.-]", "_", r["original_name"]) + '"')   # always a download, never rendered on our origin
        self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff")
        origin = self.headers.get("Origin")
        if origin in ALLOWED: self.send_header("Access-Control-Allow-Origin", origin); self.send_header("Vary", "Origin")
        self.end_headers(); self.wfile.write(data)

    def _admin_reveal(self, uid, d):
        a = self._admin_user()
        if not a: return
        with db() as c: t = c.execute("SELECT account_enc FROM instructor_profiles WHERE user_id=?", (uid,)).fetchone()
        if not t or not t["account_enc"]: return self._json(404, {"error": "No account number on file."})
        try: number = fernet().decrypt(t["account_enc"].encode()).decode()
        except InvalidToken: return self._json(500, {"error": "Could not decrypt (wrong data key?)."})
        audit(a["id"], "reveal_account_number", uid)
        self._json(200, {"account_number": number})

    # allowed moves: pending -> under_review | approved | rejected;  under_review -> approved | rejected;  approved -> suspended;  suspended -> approved
    ACTIONS = {"start_review": ({"pending"}, "under_review"), "approve": ({"pending", "under_review"}, "approved"),
               "reject": ({"pending", "under_review"}, "rejected"), "suspend": ({"approved"}, "suspended"), "reinstate": ({"suspended"}, "approved")}

    def _admin_decision(self, uid, d):
        a = self._admin_user()
        if not a: return
        action = d.get("decision"); note = str(d.get("note", "")).strip()[:1000]
        if action not in self.ACTIONS: return self._json(400, {"error": "Unknown action."})
        if action in ("reject", "suspend") and len(note) < 10: return self._json(400, {"error": "Explain why (at least 10 characters). The tutor will see this."})
        allowed, new = self.ACTIONS[action]
        with db() as c:
            row = c.execute("SELECT u.email,u.name,t.status FROM instructor_profiles t JOIN users u ON u.id=t.user_id WHERE t.user_id=?", (uid,)).fetchone()
            if not row: return self._json(404, {"error": "Not found"})
            if row["status"] not in allowed: return self._json(409, {"error": f"Cannot {action.replace('_', ' ')} an application that is {row['status'].replace('_', ' ')}."})
            c.execute("UPDATE instructor_profiles SET status=?,decided_at=?,decided_by=?,decision_note=? WHERE user_id=?", (new, int(time.time()), a["id"], note or None, uid))
        audit(a["id"], action, uid, note)
        who = f"Hello {row['name']},\n\n"
        msgs = {"under_review": ("Your tutor application is under review", who + "An administrator has started reviewing your documents. We will email you with a decision.\n"),
                "approved": ("Your tutor account is active", who + "Your tutor account on School of Life is approved. Sign in to get started.\n"),
                "rejected": ("About your tutor application", who + f"We could not approve your application yet.\n\nReviewer's note: {note}\n\nYou can sign in, update your application and submit it again.\n"),
                "suspended": ("Your tutor access is suspended", who + f"Your tutor access has been temporarily restricted.\n\nReason: {note}\n\nContact support if you think this is a mistake.\n")}
        subj, body = msgs[new]
        if action == "reinstate": subj, body = "Your tutor access is restored", who + "Your tutor access has been restored.\n"
        send_mail(row["email"], subj, body)
        self._json(200, {"ok": True, "status": new})

    def _verify(self, d):
        uid = consume_token(d.get("token", ""), "verify")
        if not uid: return self._json(400, {"error": "This link is invalid or has expired. Request a new one from the sign-in screen."})
        with db() as c:
            c.execute("UPDATE users SET verified=1 WHERE id=?", (uid,))
            row = c.execute("SELECT email,name FROM users WHERE id=?", (uid,)).fetchone()
            data = c.execute("SELECT json FROM data WHERE user_id=?", (uid,)).fetchone()
        self._signed_in(200, row["email"], row["name"], json.loads(data["json"]) if data else {}, uid)

    def _mail_request(self, d, ip, kind):
        """Shared by 'resend verification' and 'forgot password'. Always answers the same, so it cannot be used to find accounts."""
        email = str(d.get("email", "")).strip().lower()
        if limited((kind, ip), 5, 3600) or limited((kind, email), 3, 3600):
            self._json(429, {"error": "Too many requests. Try again in an hour."}); return None
        hit((kind, ip)); hit((kind, email))
        if not check_captcha(d.get("captcha_id"), d.get("captcha", "")):
            self._json(400, {"error": "Captcha was wrong or expired.", "captcha": True}); return None
        with db() as c:
            return c.execute("SELECT id,email,name,verified FROM users WHERE email=?", (email,)).fetchone() or False

    def _resend(self, d, ip):
        row = self._mail_request(d, ip, "resend")
        if row is None: return
        if row and not row["verified"]: send_verification(row["email"], row["name"], row["id"])
        self._json(200, {"ok": True, "message": "If that email has an unconfirmed account, we sent a new link."})

    def _forgot(self, d, ip):
        row = self._mail_request(d, ip, "forgot")
        if row is None: return
        if row: send_reset(row["email"], row["name"], row["id"])
        self._json(200, {"ok": True, "message": "If an account exists for that email, we sent a reset link."})

    def _reset(self, d, ip):
        if limited(("reset", ip), 10, 3600): return self._json(429, {"error": "Too many attempts. Try again later."})
        hit(("reset", ip))
        tok = d.get("token", ""); pw = str(d.get("password", ""))
        who = peek_token(tok, "reset")
        if not who: return self._json(400, {"error": "This link is invalid or has expired. Ask for a new one."})
        err = pw_error(pw, who["email"])
        if err: return self._json(400, {"error": err})      # link stays valid so they can try another password
        uid = consume_token(tok, "reset")
        if not uid: return self._json(400, {"error": "This link is invalid or has expired. Ask for a new one."})
        with db() as c:
            c.execute("UPDATE users SET pw=?, verified=1 WHERE id=?", (hash_pw(pw), uid))   # a reset link proves the person owns the inbox
            c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))                       # sign out every device
        self._json(200, {"ok": True})

    def _login(self, d, ip):
        email = str(d.get("email", "")).strip().lower(); key = ("login", ip, email)
        if limited(key, 5, 600): return self._json(429, {"error": "Too many failed attempts. Try again in 10 minutes."})
        if not check_captcha(d.get("captcha_id"), d.get("captcha", "")): return self._json(400, {"error": "Captcha was wrong or expired.", "captcha": True})
        with db() as c:
            row = c.execute("SELECT id,email,name,pw,verified FROM users WHERE email=?", (email,)).fetchone()
            ok = check_pw(str(d.get("password", ""))[:128], row["pw"] if row else DUMMY) and row is not None
            if not ok:
                hit(key); return self._json(401, {"error": "Invalid email or password."})
            data = c.execute("SELECT json FROM data WHERE user_id=?", (row["id"],)).fetchone()
        clear_hits(key)
        if not row["verified"]:   # only said after the password was right, so this does not reveal who has an account
            return self._json(403, {"error": "Please confirm your email first. Check your inbox for the link.", "unverified": True})
        self._signed_in(200, row["email"], row["name"], json.loads(data["json"]) if data else {}, row["id"])

def make_server(host=HOST, port=PORT):
    init_db()
    return ThreadingHTTPServer((host, port), Handler)

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "make-admin":   # python server/server.py make-admin you@example.com
        init_db()
        with db() as c:
            cur = c.execute("UPDATE users SET role='admin' WHERE email=? AND verified=1", (sys.argv[2].strip().lower(),))
        sys.exit("Done: that account is now an administrator." if cur.rowcount else "No confirmed account with that email. Register and confirm it first.")
    if os.environ.get("SOL_ENV") == "production" and not os.environ.get("SOL_DATA_KEY"):
        sys.exit("Refusing to start: SOL_ENV=production needs SOL_DATA_KEY (a Fernet key) to encrypt bank details.")
    if os.environ.get("SOL_ENV") == "production" and not SMTP_HOST:
        sys.exit("Refusing to start: SOL_ENV=production needs SOL_SMTP_HOST (the dev outbox must not be used in production).")
    if os.environ.get("SOL_ENV") == "production" and not PUBLIC_URL.startswith("https://"):
        sys.exit("Refusing to start: SOL_ENV=production needs SOL_PUBLIC_URL=https://your-domain (it goes into email and payment links).")
    if os.environ.get("SOL_ENV") == "production" and not SECURE:
        sys.exit("Refusing to start: SOL_ENV=production needs SOL_SECURE_COOKIES=1.")
    srv = make_server()
    print(f"School of Life on http://{HOST}:{PORT}  (db: {DB_PATH})")
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
