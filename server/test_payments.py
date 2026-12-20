"""Paystack payment tests (Paystack is faked: nothing leaves this machine). Run: python server/test_payments.py"""
import base64, http.client, json, os, re, sqlite3, sys, tempfile, threading
os.environ["SOL_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["SOL_DATA_KEY"] = __import__("cryptography.fernet", fromlist=["Fernet"]).Fernet.generate_key().decode()
sys.path.insert(0, os.path.dirname(__file__))
import server as S
S.PRIVATE = __import__("pathlib").Path(tempfile.mkdtemp())
MAIL = []; S.deliver = lambda to, subj, body: MAIL.append((to, subj, body)); S.ASYNC_MAIL = False
srv = S.make_server("127.0.0.1", 8769); threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = []; DB = os.environ["SOL_DB"]
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 200; PDF = b"%PDF-1.4\n" + b"0" * 200

def call(method, path, body=None, cookie=None, raw=False):
    c = http.client.HTTPConnection("127.0.0.1", 8769, timeout=15)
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

import hashlib, hmac
b64 = lambda b: base64.b64encode(b).decode()
sql = lambda q, *a: (lambda c: (c.execute(q, a), c.commit(), c)[2])(sqlite3.connect(DB))
TUTOR = dict(first_name="Ngozi", last_name="Okafor", phone="+2348012345678", username="ngozi.okafor")

# ---- fake Paystack ----
SECRET = "sk_test_fake"; TX = {}; CALLS = []; FAIL = {"init": False, "verify": False}
def fake(method, path, body=None):
    CALLS.append((method, path, body))
    if path == "/transaction/initialize":
        if FAIL["init"]: raise OSError("down")
        TX[body["reference"]] = {"status": "pending", "amount": body["amount"], "currency": body["currency"], "id": 4242}
        return {"status": True, "data": {"authorization_url": "https://checkout.paystack.com/abc123", "reference": body["reference"]}}
    if path.startswith("/transaction/verify/"):
        if FAIL["verify"]: raise OSError("down")
        ref = path.rsplit("/", 1)[1]; t = TX.get(ref)
        if not t: return {"status": False, "message": "not found"}
        return {"status": True, "data": {"reference": ref, **t}}
S.paystack_call = fake

# ---- accounts + a published paid course ----
ck_t, _ = signup("tutor@example.com", "instructor", **TUTOR); ck_l, _ = signup("learner@example.com"); ck_l2, _ = signup("learner2@example.com"); ck_a, _ = signup("admin@example.com")
sql("update users set role='admin' where email='admin@example.com'")
sql("update instructor_profiles set status='approved',bank_name='Zenith Bank',account_last4='6789',pay_currency='NGN',payout_pref='monthly' where user_id=(select id from users where email='tutor@example.com')")
tid = sqlite3.connect(DB).execute("select id from users where email='tutor@example.com'").fetchone()[0]
def mk(title, price, status="approved"):
    return sql("insert into courses(instructor_id,title,price_kobo,publication_status,created,updated) values(?,?,?,?,0,0)", tid, title, price, status).execute("select max(id) from courses").fetchone()[0]
paid, free, draft = mk("Paid course", 500_000), mk("Free course", 0), mk("Unpublished", 500_000, "draft")

# ---- payments off until a key is set ----
S.PAYSTACK_SECRET = ""
check("checkout is refused while payments are not configured", call("POST", f"/api/catalog/{paid}/checkout", {}, ck_l)[0] == 503 and not CALLS)
S.PAYSTACK_SECRET = SECRET; S.TUTOR_SHARE_PERCENT = 70

# ---- checkout rules ----
check("signed-out cannot check out", call("POST", f"/api/catalog/{paid}/checkout", {})[0] == 401)
check("tutor cannot buy", call("POST", f"/api/catalog/{paid}/checkout", {}, ck_t)[0] == 403)
check("free course has no checkout", call("POST", f"/api/catalog/{free}/checkout", {}, ck_l)[0] == 400)
check("unpublished course cannot be bought", call("POST", f"/api/catalog/{draft}/checkout", {}, ck_l)[0] == 404)
st, j, _ = call("POST", f"/api/catalog/{paid}/checkout", {"amount": 1, "amount_kobo": 1, "price_kobo": 1}, ck_l); ref = j.get("reference")
check("checkout returns a Paystack address and ignores any client price", st == 200 and j["authorization_url"].startswith("https://checkout.paystack.com/") and CALLS[-1][2]["amount"] == 500_000)
init = CALLS[-1][2]
check("Paystack is told the learner's email, the NGN amount, our reference and callback", init["email"] == "learner@example.com" and init["currency"] == "NGN" and init["reference"] == ref and init["callback_url"].endswith("/pay-return"))
o = sqlite3.connect(DB).execute("select status,amount_kobo,tutor_share_kobo,platform_fee_kobo from orders where reference=?", (ref,)).fetchone()
check("order stored pending with a 70/30 split", o == ("pending", 500_000, 350_000, 150_000))
check("not enrolled until paid", call("GET", f"/api/catalog/{paid}", None, ck_l)[1]["course"]["enrolled"] is False)
check("verify while unpaid stays pending", call("POST", "/api/payments/verify", {"reference": ref}, ck_l)[1]["status"] == "pending")
check("another learner cannot verify my order", call("POST", "/api/payments/verify", {"reference": ref}, ck_l2)[0] == 404)
check("unknown reference", call("POST", "/api/payments/verify", {"reference": "sol_nope"}, ck_l)[0] == 404)

# ---- paying ----
TX[ref]["status"] = "success"
st, j, _ = call("POST", "/api/payments/verify", {"reference": ref}, ck_l)
check("verify after payment settles the order and enrols", st == 200 and j["status"] == "paid" and call("GET", f"/api/catalog/{paid}", None, ck_l)[1]["course"]["enrolled"] is True)
check("receipt emailed", any(t == "learner@example.com" and "Receipt" in s and ref in b for t, s, b in MAIL))
mails = len(MAIL); calls = len(CALLS)
check("verifying again is harmless and sends no second receipt", call("POST", "/api/payments/verify", {"reference": ref}, ck_l)[1]["status"] == "paid" and len(MAIL) == mails and len(CALLS) == calls)
check("buying a course you own is refused", call("POST", f"/api/catalog/{paid}/checkout", {}, ck_l)[0] == 409)
check("enrollment row exists once", sqlite3.connect(DB).execute("select count(*) from enrollments where course_id=?", (paid,)).fetchone()[0] == 1)
mine = call("GET", "/api/my/courses", None, ck_l)[1]
check("my purchases and my courses", mine["orders"][0]["status"] == "paid" and mine["courses"][0]["id"] == paid)

# ---- tampering ----
st, j, _ = call("POST", f"/api/catalog/{paid}/checkout", {}, ck_l2); ref2 = j["reference"]
TX[ref2].update(status="success", amount=100)   # attacker paid ₦1 against the order
check("amount mismatch is rejected, not enrolled", call("POST", "/api/payments/verify", {"reference": ref2}, ck_l2)[1]["status"] == "mismatch" and call("GET", f"/api/catalog/{paid}", None, ck_l2)[1]["course"]["enrolled"] is False)
check("mismatch is audited", sqlite3.connect(DB).execute("select count(*) from audit where action='payment_mismatch'").fetchone()[0] == 1)
st, j, _ = call("POST", f"/api/catalog/{paid}/checkout", {}, ck_l2); ref3 = j["reference"]
TX[ref3].update(status="success", currency="USD")
check("currency mismatch rejected", call("POST", "/api/payments/verify", {"reference": ref3}, ck_l2)[1]["status"] == "mismatch")
st, j, _ = call("POST", f"/api/catalog/{paid}/checkout", {}, ck_l2); ref4 = j["reference"]
TX[ref4]["status"] = "failed"
check("failed payment marked failed", call("POST", "/api/payments/verify", {"reference": ref4}, ck_l2)[1]["status"] == "failed")
FAIL["init"] = True
check("Paystack outage on checkout gives a clean error and a failed order", call("POST", f"/api/catalog/{paid}/checkout", {}, ck_l2)[0] == 502 and sqlite3.connect(DB).execute("select status from orders order by id desc limit 1").fetchone()[0] == "failed")
FAIL["init"] = False
st, j, _ = call("POST", f"/api/catalog/{paid}/checkout", {}, ck_l2); ref5 = j["reference"]; TX[ref5]["status"] = "success"; FAIL["verify"] = True
check("Paystack outage on verify says 'error', not paid", call("POST", "/api/payments/verify", {"reference": ref5}, ck_l2)[1]["status"] == "error" and call("GET", f"/api/catalog/{paid}", None, ck_l2)[1]["course"]["enrolled"] is False)
FAIL["verify"] = False

# ---- webhook ----
def hook(body, key=SECRET, sig=None):
    raw = json.dumps(body).encode(); s = sig if sig is not None else hmac.new(key.encode(), raw, hashlib.sha512).hexdigest()
    c = http.client.HTTPConnection("127.0.0.1", 8769, timeout=15); c.request("POST", "/api/paystack/webhook", raw, {"Content-Type": "application/json", "x-paystack-signature": s})
    r = c.getresponse(); r.read(); return r.status
ev = {"event": "charge.success", "data": {"reference": ref5}}
check("webhook with a bad signature is rejected", hook(ev, sig="deadbeef") == 401 and hook(ev, key="sk_test_other") == 401)
check("rejected webhook enrolled nobody", call("GET", f"/api/catalog/{paid}", None, ck_l2)[1]["course"]["enrolled"] is False)
check("signed webhook settles the order (no browser needed)", hook(ev) == 200 and call("GET", f"/api/catalog/{paid}", None, ck_l2)[1]["course"]["enrolled"] is True)
check("webhook replay is harmless", hook(ev) == 200 and sqlite3.connect(DB).execute("select count(*) from enrollments where course_id=?", (paid,)).fetchone()[0] == 2)
check("webhook for an unknown reference is acknowledged", hook({"event": "charge.success", "data": {"reference": "other_shop_1"}}) == 200)
check("other events are acknowledged and ignored", hook({"event": "transfer.success", "data": {}}) == 200)
TX["fake_paid"] = {"status": "success", "amount": 500_000, "currency": "NGN"}
check("a signed 'success' for an order that Paystack never saw is not trusted", hook({"event": "charge.success", "data": {"reference": ref4}}) == 200 and sqlite3.connect(DB).execute("select status from orders where reference=?", (ref4,)).fetchone()[0] == "failed")

# ---- ledger ----
bal = S.PAY_API.balance(tid)
check("tutor earned 70% of two sales", bal == {"earned_kobo": 700_000, "paid_out_kobo": 0, "available_kobo": 700_000})
sm = call("GET", "/api/instructor/summary", None, ck_t)[1]["earnings"]
check("tutor earnings view", sm["payments_enabled"] and sm["available_kobo"] == 700_000 and len(sm["sales"]) == 2 and sm["share_percent"] == 70 and sm["sales"][0]["buyer"].startswith("Sam"))
check("learner cannot see payouts", call("GET", "/api/admin/payouts", None, ck_l)[0] == 403 and call("POST", "/api/admin/payouts", {}, ck_l)[0] == 403)
ad = call("GET", "/api/admin/payouts", None, ck_a)[1]
check("admin sees tutor balances and sales", ad["tutors"][0]["available_kobo"] == 700_000 and ad["sales"]["gross_kobo"] == 1_000_000 and ad["sales"]["platform_kobo"] == 300_000)
pay = lambda **k: call("POST", "/api/admin/payouts", {"instructor_id": tid, "amount_kobo": 300_000, "reference": "TRF-001", **k}, ck_a)
check("cannot pay out more than is available", pay(amount_kobo=700_001)[0] == 400 and pay(amount_kobo=0)[0] == 400)
check("payout needs a reference", pay(reference="x")[0] == 400)
st, j, _ = pay(); check("payout recorded and balance drops", st == 200 and j["available_kobo"] == 400_000 and j["paid_out_kobo"] == 300_000)
check("same reference cannot be recorded twice", pay()[0] == 409)
check("payout emailed and audited", any(t == "tutor@example.com" and "payout" in s.lower() for t, s, b in MAIL) and sqlite3.connect(DB).execute("select count(*) from audit where action='record_payout'").fetchone()[0] == 1)
sm = call("GET", "/api/instructor/summary", None, ck_t)[1]["earnings"]
check("tutor sees the payout", sm["available_kobo"] == 400_000 and sm["payouts"][0]["reference"] == "TRF-001")

# ---- a changed price never changes an old order ----
sql("update courses set price_kobo=900000 where id=?", paid)
check("old order keeps its original amount", sqlite3.connect(DB).execute("select amount_kobo from orders where reference=?", (ref,)).fetchone()[0] == 500_000)
# ---- refunds/deleting the learner keeps the books ----
call("DELETE", "/api/account", {"password": "correct-horse-9"}, ck_l)
check("deleting a learner keeps the sale in the tutor's earnings", S.PAY_API.balance(tid)["earned_kobo"] == 700_000 and sqlite3.connect(DB).execute("select user_id from orders where reference=?", (ref,)).fetchone()[0] is None)
check("Paystack key never appears in any response", SECRET not in json.dumps(call("GET", "/api/instructor/summary", None, ck_t)[1]))

print(f"{len(fails)} failure(s)"); sys.exit(1 if fails else 0)
