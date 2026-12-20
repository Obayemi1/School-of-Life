"""Paystack payments: checkout, verification, webhook, receipts, tutor earnings ledger and manual payout records.

How money flows (see server/README or the summary in the chat):
  learner pays Paystack -> Paystack settles to the School of Life business account -> each paid order records the tutor's share ->
  an administrator pays tutors by bank transfer and records it here. Automatic Paystack Transfers are NOT used.
"""
import hashlib, hmac, json, re, secrets, time
from urllib.parse import urlparse


def build(S):
    db = lambda: S.db()
    now = lambda: int(time.time())

    # ---------------- ledger ----------------
    def balance(uid):
        with db() as c:
            earned = c.execute("SELECT COALESCE(SUM(tutor_share_kobo),0) s FROM orders WHERE instructor_id=? AND status='paid'", (uid,)).fetchone()["s"]
            paid = c.execute("SELECT COALESCE(SUM(amount_kobo),0) s FROM instructor_payouts WHERE instructor_id=? AND status='paid'", (uid,)).fetchone()["s"]
        return {"earned_kobo": earned, "paid_out_kobo": paid, "available_kobo": earned - paid}

    # ---------------- Paystack ----------------
    def configured(): return bool(S.PAYSTACK_SECRET)

    def fulfil(ref):
        """Ask Paystack what really happened to this reference and settle the order. Safe to call any number of times, from any source."""
        with db() as c: o = c.execute("SELECT * FROM orders WHERE reference=?", (ref,)).fetchone()
        if not o: return "unknown"
        if o["status"] == "paid": return "paid"
        try: r = S.paystack_call("GET", "/transaction/verify/" + ref)
        except Exception: return "error"
        d = (r or {}).get("data") or {}
        if not (r or {}).get("status") or d.get("reference") != ref: return "error"
        if d.get("status") == "success":
            if d.get("amount") != o["amount_kobo"] or str(d.get("currency", "")).upper() != o["currency"]:
                with db() as c: c.execute("UPDATE orders SET status='failed' WHERE id=? AND status='pending'", (o["id"],))
                S.audit(None, "payment_mismatch", o["user_id"], f"order {o['id']} expected {o['amount_kobo']} {o['currency']}, Paystack says {d.get('amount')} {d.get('currency')}")
                return "mismatch"
            with db() as c:
                n = c.execute("UPDATE orders SET status='paid',paid_at=?,gateway_id=? WHERE id=? AND status!='paid'", (now(), str(d.get("id") or ""), o["id"])).rowcount
                if n and o["user_id"] and o["course_id"]: c.execute("INSERT OR IGNORE INTO enrollments(user_id,course_id,enrolled_at) VALUES(?,?,?)", (o["user_id"], o["course_id"], now()))
                u = c.execute("SELECT email,name FROM users WHERE id=?", (o["user_id"],)).fetchone() if o["user_id"] else None
            if n and u:
                S.send_mail(u["email"], f"Receipt: {o['course_title']}", f"Hello {u['name']},\n\nThank you for your payment of ₦{o['amount_kobo'] / 100:,.2f} for “{o['course_title']}”.\n"
                            f"Reference: {ref}\n\nYou can start learning now: {S.PUBLIC_URL}/#/tc/{o['course_id']}\n")
            return "paid"
        if d.get("status") in ("failed", "reversed"):
            with db() as c: c.execute("UPDATE orders SET status='failed' WHERE id=? AND status='pending'", (o["id"],))
            return "failed"
        return "pending"   # abandoned / ongoing: the learner can try again

    def signed_in(h):
        u = h._user()
        if not u: h._json(401, {"error": "Not signed in"}); return None
        return u

    # ---------------- learner endpoints ----------------
    def checkout(h, cid):
        u = signed_in(h)
        if not u: return
        if u["role"] != "student": return h._json(403, {"error": "Only learner accounts can buy courses."})
        if not configured(): return h._json(503, {"error": "Payments are not switched on yet. Please check back soon."})
        if S.limited(("checkout", u["id"]), 10, 3600): return h._json(429, {"error": "Too many attempts. Try again later."})
        S.hit(("checkout", u["id"]))
        with db() as c:
            k = c.execute("SELECT k.* FROM courses k WHERE k.id=? AND k.publication_status='approved' AND EXISTS(SELECT 1 FROM instructor_profiles p WHERE p.user_id=k.instructor_id AND p.status='approved')", (cid,)).fetchone()
            if not k: return h._json(404, {"error": "Course not found."})
            if k["price_kobo"] <= 0: return h._json(400, {"error": "This course is free: enrol from the course page."})
            if c.execute("SELECT 1 FROM enrollments WHERE user_id=? AND course_id=?", (u["id"], cid)).fetchone(): return h._json(409, {"error": "You already own this course."})
            amount = k["price_kobo"]   # always the server's price, never one sent by the browser
            share = amount * S.TUTOR_SHARE_PERCENT // 100
            ref = "sol_" + secrets.token_hex(12)
            c.execute("INSERT INTO orders(reference,user_id,course_id,instructor_id,course_title,amount_kobo,currency,tutor_share_kobo,platform_fee_kobo,status,created) VALUES(?,?,?,?,?,?,?,?,?,'pending',?)",
                      (ref, u["id"], cid, k["instructor_id"], k["title"], amount, k["currency"], share, amount - share, now()))
        try:
            r = S.paystack_call("POST", "/transaction/initialize", {"email": u["email"], "amount": amount, "currency": k["currency"], "reference": ref,
                                                                     "callback_url": f"{S.PUBLIC_URL}/pay-return", "metadata": {"course_id": cid}})
            url = r["data"]["authorization_url"]
            if not (r.get("status") and urlparse(url).scheme == "https" and (urlparse(url).hostname or "").endswith("paystack.com")): raise ValueError("unexpected checkout address")
        except Exception:
            with db() as c: c.execute("UPDATE orders SET status='failed' WHERE reference=?", (ref,))
            return h._json(502, {"error": "We could not start the payment. Please try again."})
        h._json(200, {"authorization_url": url, "reference": ref})

    def verify(h, d):
        u = signed_in(h)
        if not u: return
        ref = str(d.get("reference", ""))[:60]
        with db() as c: o = c.execute("SELECT user_id,course_id FROM orders WHERE reference=?", (ref,)).fetchone()
        if not o or o["user_id"] != u["id"]: return h._json(404, {"error": "We could not find that payment."})
        if S.limited(("payverify", u["id"]), 30, 600): return h._json(429, {"error": "Too many checks. Wait a moment."})
        S.hit(("payverify", u["id"]))
        st = fulfil(ref)
        h._json(200, {"status": st, "course_id": o["course_id"]})

    def mine(h):
        u = signed_in(h)
        if not u: return
        with db() as c:
            orders = [dict(r) for r in c.execute("SELECT reference,course_id,course_title,amount_kobo,currency,status,created,paid_at FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 100", (u["id"],))]
            courses = [dict(r) for r in c.execute("SELECT k.id,k.title,k.category,k.price_kobo,(k.thumb_stored IS NOT NULL) has_thumb,x.name tutor FROM enrollments e JOIN courses k ON k.id=e.course_id JOIN users x ON x.id=k.instructor_id "
                                                  "WHERE e.user_id=? AND k.publication_status='approved' ORDER BY e.enrolled_at DESC", (u["id"],))]
        for k in courses: k["has_thumb"] = bool(k["has_thumb"])
        h._json(200, {"orders": orders, "courses": courses})

    def webhook(h):
        n = int(h.headers.get("Content-Length") or 0)
        raw = h.rfile.read(n) if 0 < n <= 200_000 else b""
        if not configured(): return h._json(503, {"error": "Payments are not configured."})
        sig = h.headers.get("x-paystack-signature", "")
        good = hmac.new(S.PAYSTACK_SECRET.encode(), raw, hashlib.sha512).hexdigest()
        if not raw or not hmac.compare_digest(sig, good): return h._json(401, {"error": "Bad signature."})
        try: ev = json.loads(raw)
        except ValueError: return h._json(400, {"error": "Bad request."})
        if ev.get("event") == "charge.success":
            ref = str(((ev.get("data") or {}).get("reference")) or "")[:60]
            if ref: fulfil(ref)   # re-checked with Paystack, never trusted from the payload alone
        h._json(200, {"ok": True})   # always acknowledge a correctly signed event, otherwise Paystack keeps retrying

    # ---------------- administrator: payouts ----------------
    def admin(h):
        u = signed_in(h)
        if not u: return None
        if u["role"] != "admin": h._json(403, {"error": "Administrators only."}); return None
        return u

    def a_payouts(h):
        if not admin(h): return
        with db() as c:
            ids = [r["instructor_id"] for r in c.execute("SELECT DISTINCT instructor_id FROM orders WHERE status='paid' AND instructor_id IS NOT NULL")]
            rows = []
            for i in ids:
                p = c.execute("SELECT u.name,p.bank_name,p.account_name,p.account_last4,p.pay_currency,p.payout_pref FROM instructor_profiles p JOIN users u ON u.id=p.user_id WHERE p.user_id=?", (i,)).fetchone()
                if p: rows.append({"instructor_id": i, **dict(p), **balance(i)})
            hist = [dict(r) for r in c.execute("SELECT y.id,u.name,y.amount_kobo,y.reference,y.paid_at FROM instructor_payouts y JOIN users u ON u.id=y.instructor_id WHERE y.status='paid' ORDER BY y.id DESC LIMIT 50")]
            tot = c.execute("SELECT COALESCE(SUM(amount_kobo),0) g,COALESCE(SUM(platform_fee_kobo),0) f,COUNT(*) n FROM orders WHERE status='paid'").fetchone()
        h._json(200, {"tutors": rows, "history": hist, "sales": {"gross_kobo": tot["g"], "platform_kobo": tot["f"], "orders": tot["n"]}, "tutor_share_percent": S.TUTOR_SHARE_PERCENT})

    def a_payout(h, d):
        a = admin(h)
        if not a: return
        try:
            iid = int(d.get("instructor_id")); amt = int(d.get("amount_kobo"))
            ref = str(d.get("reference", "")).strip()
            if not 3 <= len(ref) <= 60 or not re.fullmatch(r"[\w .:/-]+", ref): raise ValueError
        except (TypeError, ValueError): return h._json(400, {"error": "Give the tutor, an amount and your bank transfer reference."})
        bal = balance(iid)
        if amt < 1 or amt > bal["available_kobo"]: return h._json(400, {"error": f"The amount must be between 1 kobo and the available balance (₦{bal['available_kobo'] / 100:,.2f})."})
        with db() as c:
            if c.execute("SELECT 1 FROM instructor_payouts WHERE reference=?", (ref,)).fetchone(): return h._json(409, {"error": "That reference was already recorded."})
            u = c.execute("SELECT u.email,u.name,p.pay_currency FROM users u JOIN instructor_profiles p ON p.user_id=u.id WHERE u.id=?", (iid,)).fetchone()
            if not u: return h._json(404, {"error": "Tutor not found."})
            c.execute("INSERT INTO instructor_payouts(instructor_id,amount_kobo,currency,status,reference,created,paid_at) VALUES(?,?,?,'paid',?,?,?)", (iid, amt, u["pay_currency"] or "NGN", ref, now(), now()))
        S.audit(a["id"], "record_payout", iid, f"{amt} kobo, ref {ref}")
        S.send_mail(u["email"], "A payout was sent to you", f"Hello {u['name']},\n\nWe sent you ₦{amt / 100:,.2f} by bank transfer (reference {ref}). It can take a little while to arrive.\n")
        h._json(200, {"ok": True, **balance(iid)})

    R = lambda p: re.compile("^" + p + "$")
    routes = {"GET": [(R(r"/api/my/courses"), lambda h, m: mine(h)), (R(r"/api/admin/payouts"), lambda h, m: a_payouts(h))],
              "POST": [(R(r"/api/catalog/(\d+)/checkout"), lambda h, m, d: checkout(h, int(m[1]))), (R(r"/api/payments/verify"), lambda h, m, d: verify(h, d)),
                       (R(r"/api/admin/payouts"), lambda h, m, d: a_payout(h, d))]}

    def dispatch(h, method):
        path = urlparse(h.path).path
        if method == "POST" and path == "/api/paystack/webhook": webhook(h); return True
        for rx, fn in routes.get(method, []):
            m = rx.match(path)
            if not m: continue
            if method == "GET": fn(h, m); return True
            d = h._body()
            if d is None: h._json(400, {"error": "Bad request"}); return True
            fn(h, m, d); return True
        return False

    dispatch.balance = balance
    return dispatch
