"""Certificates of completion for tutor courses.

A certificate is a credential other people may rely on, so it is issued only from progress the SERVER recorded:
every lesson marked complete through the API and every quiz passed through server-side grading. The browser's saved
progress is never trusted. Each certificate has a random code and a public verification page.
"""
import re, secrets, time
from urllib.parse import urlparse

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # no 0/O/1/I/L to avoid misreading a printed code
CODE = r"[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}-[A-HJKMNP-Z2-9]{4}"


def build(S):
    db = lambda: S.db()
    now = lambda: int(time.time())

    def enrolled(uid, cid):
        with db() as c: return bool(c.execute("SELECT 1 FROM enrollments WHERE user_id=? AND course_id=?", (uid, cid)).fetchone())

    def live(cid):
        with db() as c:
            return c.execute("SELECT k.*,u.name tutor FROM courses k JOIN users u ON u.id=k.instructor_id WHERE k.id=? AND k.publication_status='approved' "
                             "AND EXISTS(SELECT 1 FROM instructor_profiles p WHERE p.user_id=k.instructor_id AND p.status='approved')", (cid,)).fetchone()

    def progress(uid, cid):
        with db() as c:
            lessons = [r["id"] for r in c.execute("SELECT l.id FROM lessons l JOIN course_sections s ON s.id=l.section_id WHERE s.course_id=?", (cid,))]
            quizzes = [r["id"] for r in c.execute("SELECT id FROM quizzes WHERE course_id=?", (cid,))]
            done = {r["lesson_id"] for r in c.execute("SELECT lesson_id FROM lesson_progress WHERE user_id=?", (uid,))} & set(lessons)
            qs = {r["quiz_id"]: {"best": r["best_score"], "passed": bool(r["passed"]), "attempts": r["attempts"]} for r in c.execute("SELECT * FROM quiz_attempts WHERE user_id=?", (uid,)) if r["quiz_id"] in quizzes}
            cert = c.execute("SELECT code FROM certificates WHERE user_id=? AND course_id=?", (uid, cid)).fetchone()
        passed = sum(1 for q in qs.values() if q["passed"])
        return {"lessons": sorted(done), "total_lessons": len(lessons), "quizzes": qs, "total_quizzes": len(quizzes), "quizzes_passed": passed,
                "complete": bool(lessons) and len(done) == len(lessons) and passed == len(quizzes), "certificate": cert["code"] if cert else None}

    def student(h):
        u = h._user()
        if not u: h._json(401, {"error": "Not signed in"}); return None
        if u["role"] != "student": h._json(403, {"error": "Only learner accounts earn certificates."}); return None
        return u

    def get_progress(h, cid):
        u = student(h)
        if not u: return
        if not enrolled(u["id"], cid): return h._json(403, {"error": "Enrol in this course first."})
        h._json(200, progress(u["id"], cid))

    def complete(h, cid, lid):
        u = student(h)
        if not u: return
        if not live(cid) or not enrolled(u["id"], cid): return h._json(403, {"error": "Enrol in this course first."})
        with db() as c:
            if not c.execute("SELECT 1 FROM lessons l JOIN course_sections s ON s.id=l.section_id WHERE l.id=? AND s.course_id=?", (lid, cid)).fetchone(): return h._json(404, {"error": "Lesson not found."})
            c.execute("INSERT OR IGNORE INTO lesson_progress(user_id,lesson_id,completed_at) VALUES(?,?,?)", (u["id"], lid, now()))
        h._json(200, progress(u["id"], cid))

    def verify_url(code): return f"{S.PUBLIC_URL}/#/cert/{code}"

    def issue(h, cid, d):
        u = student(h)
        if not u: return
        k = live(cid)
        if not k or not enrolled(u["id"], cid): return h._json(403, {"error": "Enrol in this course first."})
        if not k["certificate"]: return h._json(400, {"error": "This course does not offer a certificate."})
        with db() as c: have = c.execute("SELECT * FROM certificates WHERE user_id=? AND course_id=?", (u["id"], cid)).fetchone()
        if have: return h._json(200, {"code": have["code"], "verify_url": verify_url(have["code"]), "new": False})
        pr = progress(u["id"], cid)
        if not pr["complete"]:
            return h._json(400, {"error": f"Finish every lesson ({len(pr['lessons'])} of {pr['total_lessons']} done) and pass every quiz ({pr['quizzes_passed']} of {pr['total_quizzes']} passed) first."})
        name = str(d.get("name") or u["name"]).strip()
        if not 2 <= len(name) <= 60 or re.search(r"[<>\n\r]", name): return h._json(400, {"error": "Enter the name for the certificate (2 to 60 characters)."})
        for _ in range(5):
            code = "-".join("".join(secrets.choice(ALPHABET) for _ in range(4)) for _ in range(3))
            try:
                with db() as c: c.execute("INSERT INTO certificates(code,user_id,course_id,learner_name,course_title,tutor_name,issued_at) VALUES(?,?,?,?,?,?,?)", (code, u["id"], cid, name, k["title"], k["tutor"], now()))
                break
            except Exception:
                if enrolled(u["id"], cid) and progress(u["id"], cid)["certificate"]:   # a double click raced us: hand back the one that exists
                    return h._json(200, {"code": progress(u["id"], cid)["certificate"], "new": False})
        else: return h._json(500, {"error": "Could not issue the certificate. Try again."})
        S.send_mail(u["email"], f"Your certificate: {k['title']}", f"Congratulations {name}!\n\nYou completed “{k['title']}”. Your certificate: {verify_url(code)}\nCertificate code: {code}\n")
        h._json(201, {"code": code, "verify_url": verify_url(code), "new": True})

    def mine(h):
        u = h._user()
        if not u: return h._json(401, {"error": "Not signed in"})
        with db() as c: rows = [dict(r) for r in c.execute("SELECT code,course_title,issued_at,revoked_at FROM certificates WHERE user_id=? ORDER BY id DESC", (u["id"],))]
        h._json(200, {"certificates": rows})

    def public(h, code):
        if S.limited(("certv", h._ip()), 60, 600): return h._json(429, {"error": "Too many lookups. Try again in a few minutes."})
        S.hit(("certv", h._ip()))
        with db() as c: r = c.execute("SELECT * FROM certificates WHERE code=?", (code,)).fetchone()
        if not r: return h._json(404, {"error": "No certificate has this code."})
        h._json(200, {"code": r["code"], "valid": r["revoked_at"] is None, "revoked_at": r["revoked_at"], "learner_name": r["learner_name"], "course_title": r["course_title"],
                      "tutor_name": r["tutor_name"], "issued_at": r["issued_at"], "verify_url": verify_url(r["code"])})   # name, course and date only: no email, no progress

    def revoke(h, code, d):
        a = h._user()
        if not a: return h._json(401, {"error": "Not signed in"})
        if a["role"] != "admin": return h._json(403, {"error": "Administrators only."})
        note = str(d.get("note", "")).strip()[:500]
        if len(note) < 10: return h._json(400, {"error": "Explain why (at least 10 characters)."})
        with db() as c:
            r = c.execute("SELECT user_id,revoked_at FROM certificates WHERE code=?", (code,)).fetchone()
            if not r: return h._json(404, {"error": "No certificate has this code."})
            if r["revoked_at"]: return h._json(409, {"error": "Already revoked."})
            c.execute("UPDATE certificates SET revoked_at=?,revoke_note=? WHERE code=?", (now(), note, code))
        S.audit(a["id"], "revoke_certificate", r["user_id"], f"{code}: {note}")
        h._json(200, {"ok": True})

    R = lambda p: re.compile("^" + p + "$", re.I)
    routes = {"GET": [(R(r"/api/catalog/(\d+)/progress"), lambda h, m: get_progress(h, int(m[1]))), (R(r"/api/my/certificates"), lambda h, m: mine(h)),
                      (R(r"/api/certificates/(" + CODE + ")"), lambda h, m: public(h, m[1].upper()))],
              "POST": [(R(r"/api/catalog/(\d+)/lessons/(\d+)/complete"), lambda h, m, d: complete(h, int(m[1]), int(m[2]))), (R(r"/api/catalog/(\d+)/certificate"), lambda h, m, d: issue(h, int(m[1]), d)),
                       (R(r"/api/admin/certificates/(" + CODE + ")/revoke"), lambda h, m, d: revoke(h, m[1].upper(), d))]}

    def dispatch(h, method):
        path = urlparse(h.path).path
        for rx, fn in routes.get(method, []):
            m = rx.match(path)
            if not m: continue
            if method == "GET": fn(h, m); return True
            d = h._body()
            if d is None: h._json(400, {"error": "Bad request"}); return True
            fn(h, m, d); return True
        return False

    dispatch.progress = progress
    return dispatch
