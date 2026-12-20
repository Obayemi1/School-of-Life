"""Course creation, instructor dashboard data, admin course review, and the learner-facing catalogue.

Loaded by server.py (build(S) receives the server module, so there is only one copy of the database helpers).
All routes need a signed-in user; instructor routes need an *approved* tutor account.
"""
import base64, io, json, re, secrets, time, zipfile
from urllib.parse import parse_qs, urlparse

MAX_RESOURCE = 6_000_000          # decoded bytes of one learning resource
MAX_RESOURCE_BODY = 8_500_000     # its base64 JSON body
COURSE_STATUSES = ("draft", "in_review", "approved", "rejected")
LESSON_KINDS = ("video", "text")
SPLIT = re.compile(r"^/api/(instructor|catalog|admin/courses)(/.*)?$")


def build(S):
    db = lambda: S.db()

    # ---------------- small helpers ----------------
    def now(): return int(time.time())

    def text(d, k, lo, hi, label, opt=False):
        v = str(d.get(k) if d.get(k) is not None else "").strip()
        if opt and not v: return None
        if not lo <= len(v) <= hi: raise ValueError(f"{label}: {lo} to {hi} characters." if lo else f"{label}: up to {hi} characters.")
        return v

    def parse_video(url):
        u = str(url or "").strip()
        m = re.fullmatch(r"https://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?(?:[^#\s]*&)?v=|embed/|shorts/)|youtu\.be/)([A-Za-z0-9_-]{11})(?:[&?#/][^\s]*)?", u)
        if m: return "youtube", m.group(1)
        m = re.fullmatch(r"https://(?:www\.)?vimeo\.com/(?:video/)?(\d{6,12})(?:[/?#][^\s]*)?", u)
        if m: return "vimeo", m.group(1)
        raise ValueError("Paste a YouTube or Vimeo link (for example https://www.youtube.com/watch?v=…). Large video files are hosted there, not on School of Life.")

    def store(raw):
        S.PRIVATE.mkdir(exist_ok=True)
        name = secrets.token_hex(24); (S.PRIVATE / name).write_bytes(raw); return name

    def unlink(name):
        try: (S.PRIVATE / name).unlink()
        except (OSError, TypeError): pass

    def decode_upload(d, limit):
        try: raw = base64.b64decode(str(d.get("data", "")), validate=True)
        except Exception: raise ValueError("The file could not be read.")
        if not raw or len(raw) > limit: raise ValueError(f"Files must be under {limit // 1_000_000} MB.")
        return raw

    def clean_name(d): return re.sub(r"[^\w .-]", "_", __import__("os").path.basename(str(d.get("filename", "file"))))[:80] or "file"

    def sniff_document(raw):
        """PDF, DOCX or PPTX only, judged by content. Office files are zips: they must contain the matching part and not be a zip bomb."""
        if raw.startswith(b"%PDF-"): return "application/pdf"
        if raw.startswith(b"PK\x03\x04"):
            try:
                with zipfile.ZipFile(io.BytesIO(raw)) as z:
                    infos = z.infolist()
                    if len(infos) > 3000 or sum(i.file_size for i in infos) > 80_000_000: return None
                    names = set(z.namelist())
            except zipfile.BadZipFile: return None
            if "word/document.xml" in names: return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            if "ppt/presentation.xml" in names: return "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        return None

    def send_file(h, raw, mime, name=None, inline=False):
        h.send_response(200); h.send_header("Content-Type", mime); h.send_header("Content-Length", str(len(raw)))
        if not inline: h.send_header("Content-Disposition", 'attachment; filename="' + re.sub(r"[^\w.-]", "_", name or "file") + '"')
        h.send_header("Cache-Control", "private, no-cache"); h.send_header("X-Content-Type-Options", "nosniff")
        h.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
        origin = h.headers.get("Origin")
        if origin in S.ALLOWED: h.send_header("Access-Control-Allow-Origin", origin); h.send_header("Vary", "Origin")
        h.end_headers(); h.wfile.write(raw)

    # ---------------- access ----------------
    def signed_in(h):
        u = h._user()
        if not u: h._json(401, {"error": "Not signed in"}); return None
        return u

    def instructor(h):
        u = signed_in(h)
        if not u: return None
        if u["role"] != "instructor": h._json(403, {"error": "This is for tutor accounts."}); return None
        with db() as c: st = c.execute("SELECT status FROM instructor_profiles WHERE user_id=?", (u["id"],)).fetchone()
        if not st or st["status"] != "approved": h._json(403, {"error": "Your tutor account must be approved before you can create courses."}); return None
        return u

    def admin(h):
        u = signed_in(h)
        if not u: return None
        if u["role"] != "admin": h._json(403, {"error": "Administrators only."}); return None
        return u

    def own_course(h, u, cid, edit=False):
        with db() as c: row = c.execute("SELECT * FROM courses WHERE id=? AND instructor_id=?", (cid, u["id"])).fetchone()
        if not row: h._json(404, {"error": "Course not found."}); return None
        if edit and row["publication_status"] not in ("draft", "rejected"):
            h._json(409, {"error": "This course is locked while it is in review or published. Withdraw it first to edit."}); return None
        return row

    def course_of(table, rid):
        q = {"sections": "SELECT c.* FROM courses c JOIN course_sections s ON s.course_id=c.id WHERE s.id=?",
             "lessons": "SELECT c.* FROM courses c JOIN course_sections s ON s.course_id=c.id JOIN lessons l ON l.section_id=s.id WHERE l.id=?",
             "resources": "SELECT c.* FROM courses c JOIN course_resources r ON r.course_id=c.id WHERE r.id=?",
             "quizzes": "SELECT c.* FROM courses c JOIN quizzes z ON z.course_id=c.id WHERE z.id=?",
             "assignments": "SELECT c.* FROM courses c JOIN assignments a ON a.course_id=c.id WHERE a.id=?"}[table]
        with db() as c: return c.execute(q, (rid,)).fetchone()

    def own_child(h, u, table, rid, edit=True):
        c = course_of(table, rid)
        if not c or c["instructor_id"] != u["id"]: h._json(404, {"error": "Not found."}); return None
        if edit and c["publication_status"] not in ("draft", "rejected"):
            h._json(409, {"error": "This course is locked while it is in review or published. Withdraw it first to edit."}); return None
        return c

    def touch(cid):
        with db() as c: c.execute("UPDATE courses SET updated=? WHERE id=?", (now(), cid))

    # ---------------- serialising ----------------
    def course_view(c, full=False, answers=False):
        out = {"id": c["id"], "title": c["title"], "category": c["category"], "description": c["description"], "objectives": json.loads(c["objectives"] or "[]"),
               "duration_minutes": c["duration_minutes"], "level": c["level"], "price_kobo": c["price_kobo"], "currency": c["currency"], "certificate": bool(c["certificate"]),
               "has_thumb": bool(c["thumb_stored"]), "status": c["publication_status"], "review_note": c["review_note"], "updated": c["updated"]}
        if not full: return out
        with db() as k:
            secs = []
            for s in k.execute("SELECT * FROM course_sections WHERE course_id=? ORDER BY position,id", (c["id"],)):
                lessons = [{"id": l["id"], "title": l["title"], "kind": l["kind"], "video_provider": l["video_provider"], "video_id": l["video_id"],
                            "content_text": l["content_text"], "duration_minutes": l["duration_minutes"]}
                           for l in k.execute("SELECT * FROM lessons WHERE section_id=? ORDER BY position,id", (s["id"],))]
                secs.append({"id": s["id"], "title": s["title"], "lessons": lessons})
            res = [{"id": r["id"], "title": r["title"], "name": r["original_name"], "size": r["size"], "lesson_id": r["lesson_id"]}
                   for r in k.execute("SELECT * FROM course_resources WHERE course_id=? ORDER BY id", (c["id"],))]
            quizzes = []
            for z in k.execute("SELECT * FROM quizzes WHERE course_id=? ORDER BY id", (c["id"],)):
                qs = []
                for q in k.execute("SELECT * FROM quiz_questions WHERE quiz_id=? ORDER BY position,id", (z["id"],)):
                    item = {"prompt": q["prompt"], "options": json.loads(q["options"])}
                    if answers: item.update(answer=q["answer_index"], feedback=q["feedback"])
                    qs.append(item)
                quizzes.append({"id": z["id"], "title": z["title"], "pass_mark": z["pass_mark"], "section_id": z["section_id"], "questions": qs})
            asg = [{"id": a["id"], "title": a["title"], "instructions": a["instructions"], "max_points": a["max_points"]}
                   for a in k.execute("SELECT * FROM assignments WHERE course_id=? ORDER BY id", (c["id"],))]
        out.update(sections=secs, resources=res, quizzes=quizzes, assignments=asg)
        return out

    def gaps(c):
        v = course_view(c, True); g = []
        if not v["title"]: g.append("title")
        if v["category"] not in S.EXPERTISE: g.append("category")
        if len(v["description"] or "") < 50: g.append("description (at least 50 characters)")
        if not v["objectives"]: g.append("learning objectives")
        if v["level"] not in S.LEVELS: g.append("difficulty")
        if not v["duration_minutes"]: g.append("duration")
        if not v["has_thumb"]: g.append("thumbnail")
        lessons = [l for s in v["sections"] for l in s["lessons"]]
        if not lessons: g.append("at least one lesson")
        if any(l["kind"] == "video" and not l["video_id"] for l in lessons): g.append("a video link on every video lesson")
        if any(l["kind"] == "text" and len(l["content_text"] or "") < 20 for l in lessons): g.append("text for every text lesson")
        return g

    # ---------------- instructor: courses ----------------
    PAY_BAL = lambda uid: S.PAY_API.balance(uid)

    def i_summary(h):
        u = instructor(h)
        if not u: return
        with db() as c:
            by = {r["publication_status"]: r["n"] for r in c.execute("SELECT publication_status,COUNT(*) n FROM courses WHERE instructor_id=? GROUP BY 1", (u["id"],))}
            enr = c.execute("SELECT COUNT(*) n FROM enrollments e JOIN courses k ON k.id=e.course_id WHERE k.instructor_id=?", (u["id"],)).fetchone()["n"]
            rev = c.execute("SELECT AVG(rating) a, COUNT(*) n FROM course_reviews r JOIN courses k ON k.id=r.course_id WHERE k.instructor_id=?", (u["id"],)).fetchone()
            sales = [dict(r) for r in c.execute("SELECT o.course_title,o.amount_kobo,o.tutor_share_kobo,o.paid_at,x.name buyer FROM orders o LEFT JOIN users x ON x.id=o.user_id WHERE o.instructor_id=? AND o.status='paid' ORDER BY o.paid_at DESC LIMIT 100", (u["id"],))]
            payouts = [dict(r) for r in c.execute("SELECT amount_kobo,reference,paid_at FROM instructor_payouts WHERE instructor_id=? AND status='paid' ORDER BY id DESC LIMIT 50", (u["id"],))]
            prof = c.execute("SELECT * FROM instructor_profiles WHERE user_id=?", (u["id"],)).fetchone()
            per = [dict(id=r["id"], title=r["title"], status=r["publication_status"], enrollments=r["n"], rating=r["a"], reviews=r["rn"]) for r in c.execute(
                "SELECT k.id,k.title,k.publication_status,(SELECT COUNT(*) FROM enrollments WHERE course_id=k.id) n,"
                "(SELECT AVG(rating) FROM course_reviews WHERE course_id=k.id) a,(SELECT COUNT(*) FROM course_reviews WHERE course_id=k.id) rn "
                "FROM courses k WHERE k.instructor_id=? ORDER BY k.id", (u["id"],))]
        h._json(200, {"courses_by_status": by, "enrollments": enr, "rating": rev["a"], "reviews": rev["n"], "per_course": per,
                      "earnings": {"payments_enabled": bool(S.PAYSTACK_SECRET), **PAY_BAL(u["id"]), "currency": prof["pay_currency"] or "NGN", "share_percent": S.TUTOR_SHARE_PERCENT,
                                   "payout_pref": prof["payout_pref"], "account_last4": prof["account_last4"], "bank_name": prof["bank_name"], "sales": sales, "payouts": payouts},
                      "settings": {"name": u["name"], "email": u["email"], "username": None, "title": prof["title"], "country": prof["country"]}})

    def i_students(h):
        u = instructor(h)
        if not u: return
        with db() as c:
            rows = c.execute("SELECT us.name,k.title course,k.id course_id,e.enrolled_at,e.completed_at FROM enrollments e JOIN courses k ON k.id=e.course_id "
                             "JOIN users us ON us.id=e.user_id WHERE k.instructor_id=? ORDER BY e.enrolled_at DESC LIMIT 500", (u["id"],)).fetchall()
        h._json(200, {"students": [dict(r) for r in rows]})   # names only: learners' email addresses are not shared with tutors

    def i_list(h):
        u = instructor(h)
        if not u: return
        with db() as c: rows = c.execute("SELECT * FROM courses WHERE instructor_id=? ORDER BY updated DESC", (u["id"],)).fetchall()
        h._json(200, {"courses": [course_view(r) for r in rows]})

    def i_create(h, d):
        u = instructor(h)
        if not u: return
        try: title = text(d, "title", 5, 100, "Course title")
        except ValueError as e: return h._json(400, {"error": str(e)})
        with db() as c:
            if c.execute("SELECT COUNT(*) n FROM courses WHERE instructor_id=?", (u["id"],)).fetchone()["n"] >= 50: return h._json(400, {"error": "You have reached the limit of 50 courses."})
            cur = c.execute("INSERT INTO courses(instructor_id,title,created,updated) VALUES(?,?,?,?)", (u["id"], title, now(), now()))
        h._json(201, {"id": cur.lastrowid})

    def i_get(h, cid):
        u = instructor(h)
        if not u: return
        c = own_course(h, u, cid)
        if c: h._json(200, {"course": course_view(c, True, answers=True), "gaps": gaps(c), "options": {"categories": S.EXPERTISE, "levels": S.LEVELS}})

    def i_update(h, cid, d):
        u = instructor(h)
        if not u: return
        c = own_course(h, u, cid, True)
        if not c: return
        try:
            title = text(d, "title", 5, 100, "Course title"); desc = text(d, "description", 0, 3000, "Description")
            cat = d.get("category") or None
            if cat is not None and cat not in S.EXPERTISE: raise ValueError("Choose a category from the list.")
            level = d.get("level") or None
            if level is not None and level not in S.LEVELS: raise ValueError("Choose a difficulty level.")
            obj = d.get("objectives", [])
            if not isinstance(obj, list) or len(obj) > 10 or any(not isinstance(x, str) or not 3 <= len(x.strip()) <= 200 for x in obj): raise ValueError("Objectives: up to 10, each 3 to 200 characters.")
            dur = d.get("duration_minutes"); dur = int(dur) if dur not in (None, "") else None
            if dur is not None and not 1 <= dur <= 6000: raise ValueError("Duration: 1 to 6000 minutes.")
            price = d.get("price_naira", 0); price = int(round(float(price or 0) * 100))
            if not 0 <= price <= 100_000_000_00: raise ValueError("Price must be 0 (free) or a positive amount.")
            if price and price < 50_000: raise ValueError("A paid course must cost at least ₦500.")
        except (ValueError, TypeError) as e:
            return h._json(400, {"error": str(e) if isinstance(e, ValueError) else "Check the duration and price are numbers."})
        with db() as k:
            k.execute("UPDATE courses SET title=?,description=?,category=?,level=?,objectives=?,duration_minutes=?,price_kobo=?,certificate=?,updated=? WHERE id=?",
                      (title, desc, cat, level, json.dumps([x.strip() for x in obj]), dur, price, 1 if d.get("certificate") else 0, now(), cid))
        h._json(200, {"ok": True})

    def collect_files(cid):
        with db() as c:
            names = [r["stored_name"] for r in c.execute("SELECT stored_name FROM course_resources WHERE course_id=?", (cid,))]
            t = c.execute("SELECT thumb_stored FROM courses WHERE id=?", (cid,)).fetchone()
        return names + ([t["thumb_stored"]] if t and t["thumb_stored"] else [])

    def i_delete(h, cid):
        u = instructor(h)
        if not u: return
        c = own_course(h, u, cid, True)
        if not c: return
        files = collect_files(cid)
        with db() as k: k.execute("DELETE FROM courses WHERE id=?", (cid,))
        for f in files: unlink(f)
        h._json(200, {"ok": True})

    def i_thumb(h, cid, d):
        u = instructor(h)
        if not u: return
        c = own_course(h, u, cid, True)
        if not c: return
        try: raw = decode_upload(d, S.MAX_FILE)
        except ValueError as e: return h._json(400, {"error": str(e)})
        mime = S.sniff(raw)
        if mime not in ("image/png", "image/jpeg"): return h._json(400, {"error": "The thumbnail must be a JPG or PNG image."})
        old = c["thumb_stored"]; name = store(raw)
        with db() as k: k.execute("UPDATE courses SET thumb_stored=?,thumb_mime=?,updated=? WHERE id=?", (name, mime, now(), cid))
        unlink(old); h._json(200, {"ok": True})

    def i_submit(h, cid):
        u = instructor(h)
        if not u: return
        c = own_course(h, u, cid, True)
        if not c: return
        g = gaps(c)
        if g: return h._json(400, {"error": "Still needed: " + ", ".join(g) + "."})
        with db() as k: k.execute("UPDATE courses SET publication_status='in_review',submitted_at=?,review_note=NULL,updated=? WHERE id=?", (now(), now(), cid))
        h._json(200, {"ok": True, "status": "in_review"})

    def i_withdraw(h, cid):
        u = instructor(h)
        if not u: return
        c = own_course(h, u, cid)
        if not c: return
        if c["publication_status"] not in ("in_review", "approved"): return h._json(409, {"error": "Only a course in review or published can be withdrawn."})
        with db() as k: k.execute("UPDATE courses SET publication_status='draft',updated=? WHERE id=?", (now(), cid))
        h._json(200, {"ok": True, "status": "draft"})

    # ---------------- instructor: sections, lessons ----------------
    def next_pos(table, col, pid):
        with db() as c: return (c.execute(f"SELECT COALESCE(MAX(position),0)+1 p FROM {table} WHERE {col}=?", (pid,)).fetchone()["p"])

    def i_section_add(h, cid, d):
        u = instructor(h)
        if not u: return
        if not own_course(h, u, cid, True): return
        try: title = text(d, "title", 2, 100, "Module title")
        except ValueError as e: return h._json(400, {"error": str(e)})
        with db() as c:
            if c.execute("SELECT COUNT(*) n FROM course_sections WHERE course_id=?", (cid,)).fetchone()["n"] >= 40: return h._json(400, {"error": "Up to 40 modules per course."})
            cur = c.execute("INSERT INTO course_sections(course_id,title,position) VALUES(?,?,?)", (cid, title, next_pos("course_sections", "course_id", cid)))
        touch(cid); h._json(201, {"id": cur.lastrowid})

    def i_section_edit(h, sid, d):
        u = instructor(h)
        if not u or not own_child(h, u, "sections", sid): return
        try: title = text(d, "title", 2, 100, "Module title")
        except ValueError as e: return h._json(400, {"error": str(e)})
        with db() as c: c.execute("UPDATE course_sections SET title=? WHERE id=?", (title, sid))
        h._json(200, {"ok": True})

    def i_section_delete(h, sid):
        u = instructor(h)
        c = own_child(h, u, "sections", sid) if u else None
        if not c: return
        with db() as k: k.execute("DELETE FROM course_sections WHERE id=?", (sid,))
        touch(c["id"]); h._json(200, {"ok": True})

    def lesson_values(d):
        title = text(d, "title", 2, 120, "Lesson title"); kind = d.get("kind", "video")
        if kind not in LESSON_KINDS: raise ValueError("Lesson type must be video or text.")
        dur = int(d.get("duration_minutes") or 0)
        if not 0 <= dur <= 600: raise ValueError("Lesson duration: 0 to 600 minutes.")
        body = text(d, "content_text", 0, 20000, "Lesson text", True)
        prov = vid = None
        if kind == "video": prov, vid = parse_video(d.get("video_url"))
        elif not body or len(body) < 20: raise ValueError("A text lesson needs at least 20 characters of text.")
        return title, kind, prov, vid, body, dur or None

    def i_lesson_add(h, sid, d):
        u = instructor(h)
        c = own_child(h, u, "sections", sid) if u else None
        if not c: return
        try: v = lesson_values(d)
        except (ValueError, TypeError) as e: return h._json(400, {"error": str(e) if isinstance(e, ValueError) else "Duration must be a number."})
        with db() as k:
            if k.execute("SELECT COUNT(*) n FROM lessons WHERE section_id=?", (sid,)).fetchone()["n"] >= 60: return h._json(400, {"error": "Up to 60 lessons per module."})
            cur = k.execute("INSERT INTO lessons(section_id,title,kind,video_provider,video_id,content_text,duration_minutes,position) VALUES(?,?,?,?,?,?,?,?)",
                            (sid, v[0], v[1], v[2], v[3], v[4], v[5], next_pos("lessons", "section_id", sid)))
        touch(c["id"]); h._json(201, {"id": cur.lastrowid})

    def i_lesson_edit(h, lid, d):
        u = instructor(h)
        c = own_child(h, u, "lessons", lid) if u else None
        if not c: return
        try: v = lesson_values(d)
        except (ValueError, TypeError) as e: return h._json(400, {"error": str(e) if isinstance(e, ValueError) else "Duration must be a number."})
        with db() as k: k.execute("UPDATE lessons SET title=?,kind=?,video_provider=?,video_id=?,content_text=?,duration_minutes=? WHERE id=?", (*v, lid))
        touch(c["id"]); h._json(200, {"ok": True})

    def i_lesson_delete(h, lid):
        u = instructor(h)
        c = own_child(h, u, "lessons", lid) if u else None
        if not c: return
        with db() as k: k.execute("DELETE FROM lessons WHERE id=?", (lid,))
        touch(c["id"]); h._json(200, {"ok": True})

    # ---------------- instructor: resources, quizzes, assignments ----------------
    def i_resource_add(h, cid, d):
        u = instructor(h)
        if not u or not own_course(h, u, cid, True): return
        try:
            title = text(d, "title", 2, 120, "Resource title"); raw = decode_upload(d, MAX_RESOURCE)
        except ValueError as e: return h._json(400, {"error": str(e)})
        mime = sniff_document(raw)
        if not mime: return h._json(400, {"error": "Resources must be PDF, Word (.docx) or PowerPoint (.pptx) files."})
        with db() as k:
            if k.execute("SELECT COUNT(*) n FROM course_resources WHERE course_id=?", (cid,)).fetchone()["n"] >= 40: return h._json(400, {"error": "Up to 40 resources per course."})
            cur = k.execute("INSERT INTO course_resources(course_id,title,stored_name,mime,size,original_name,created) VALUES(?,?,?,?,?,?,?)", (cid, title, store(raw), mime, len(raw), clean_name(d), now()))
        touch(cid); h._json(201, {"id": cur.lastrowid})

    def i_resource_delete(h, rid):
        u = instructor(h)
        c = own_child(h, u, "resources", rid) if u else None
        if not c: return
        with db() as k:
            r = k.execute("SELECT stored_name FROM course_resources WHERE id=?", (rid,)).fetchone(); k.execute("DELETE FROM course_resources WHERE id=?", (rid,))
        unlink(r["stored_name"]); touch(c["id"]); h._json(200, {"ok": True})

    def quiz_values(d):
        title = text(d, "title", 2, 120, "Quiz title"); pm = int(d.get("pass_mark", 70))
        if not 1 <= pm <= 100: raise ValueError("Pass mark: 1 to 100 percent.")
        qs = d.get("questions")
        if not isinstance(qs, list) or not 1 <= len(qs) <= 30: raise ValueError("A quiz needs 1 to 30 questions.")
        out = []
        for i, q in enumerate(qs, 1):
            if not isinstance(q, dict): raise ValueError(f"Question {i} is not valid.")
            prompt = text(q, "prompt", 3, 300, f"Question {i}"); opts = q.get("options")
            if not isinstance(opts, list) or not 2 <= len(opts) <= 6 or any(not isinstance(o, str) or not 1 <= len(o.strip()) <= 150 for o in opts): raise ValueError(f"Question {i}: give 2 to 6 answer options.")
            if len({o.strip() for o in opts}) != len(opts): raise ValueError(f"Question {i}: answer options must be different.")
            ans = q.get("answer")
            if not isinstance(ans, int) or isinstance(ans, bool) or not 0 <= ans < len(opts): raise ValueError(f"Question {i}: mark the correct answer.")
            out.append((prompt, json.dumps([o.strip() for o in opts]), ans, text(q, "feedback", 0, 300, f"Question {i} feedback", True)))
        return title, pm, out

    def write_quiz(qid, qs):
        with db() as k:
            k.execute("DELETE FROM quiz_questions WHERE quiz_id=?", (qid,))
            k.executemany("INSERT INTO quiz_questions(quiz_id,prompt,options,answer_index,feedback,position) VALUES(?,?,?,?,?,?)", [(qid, *q, i) for i, q in enumerate(qs)])

    def i_quiz_add(h, cid, d):
        u = instructor(h)
        if not u or not own_course(h, u, cid, True): return
        try: title, pm, qs = quiz_values(d)
        except (ValueError, TypeError) as e: return h._json(400, {"error": str(e) if isinstance(e, ValueError) else "Pass mark must be a number."})
        with db() as k:
            if k.execute("SELECT COUNT(*) n FROM quizzes WHERE course_id=?", (cid,)).fetchone()["n"] >= 30: return h._json(400, {"error": "Up to 30 quizzes per course."})
            cur = k.execute("INSERT INTO quizzes(course_id,title,pass_mark,created) VALUES(?,?,?,?)", (cid, title, pm, now()))
        write_quiz(cur.lastrowid, qs); touch(cid); h._json(201, {"id": cur.lastrowid})

    def i_quiz_edit(h, qid, d):
        u = instructor(h)
        c = own_child(h, u, "quizzes", qid) if u else None
        if not c: return
        try: title, pm, qs = quiz_values(d)
        except (ValueError, TypeError) as e: return h._json(400, {"error": str(e) if isinstance(e, ValueError) else "Pass mark must be a number."})
        with db() as k: k.execute("UPDATE quizzes SET title=?,pass_mark=? WHERE id=?", (title, pm, qid))
        write_quiz(qid, qs); touch(c["id"]); h._json(200, {"ok": True})

    def i_quiz_delete(h, qid):
        u = instructor(h)
        c = own_child(h, u, "quizzes", qid) if u else None
        if not c: return
        with db() as k: k.execute("DELETE FROM quizzes WHERE id=?", (qid,))
        touch(c["id"]); h._json(200, {"ok": True})

    def asg_values(d):
        pts = int(d.get("max_points", 100))
        if not 1 <= pts <= 1000: raise ValueError("Points: 1 to 1000.")
        return text(d, "title", 2, 120, "Assignment title"), text(d, "instructions", 10, 3000, "Instructions"), pts

    def i_asg_add(h, cid, d):
        u = instructor(h)
        if not u or not own_course(h, u, cid, True): return
        try: v = asg_values(d)
        except (ValueError, TypeError) as e: return h._json(400, {"error": str(e) if isinstance(e, ValueError) else "Points must be a number."})
        with db() as k:
            if k.execute("SELECT COUNT(*) n FROM assignments WHERE course_id=?", (cid,)).fetchone()["n"] >= 30: return h._json(400, {"error": "Up to 30 assignments per course."})
            cur = k.execute("INSERT INTO assignments(course_id,title,instructions,max_points,created) VALUES(?,?,?,?,?)", (cid, *v, now()))
        touch(cid); h._json(201, {"id": cur.lastrowid})

    def i_asg_edit(h, aid, d):
        u = instructor(h)
        c = own_child(h, u, "assignments", aid) if u else None
        if not c: return
        try: v = asg_values(d)
        except (ValueError, TypeError) as e: return h._json(400, {"error": str(e) if isinstance(e, ValueError) else "Points must be a number."})
        with db() as k: k.execute("UPDATE assignments SET title=?,instructions=?,max_points=? WHERE id=?", (*v, aid))
        touch(c["id"]); h._json(200, {"ok": True})

    def i_asg_delete(h, aid):
        u = instructor(h)
        c = own_child(h, u, "assignments", aid) if u else None
        if not c: return
        with db() as k: k.execute("DELETE FROM assignments WHERE id=?", (aid,))
        touch(c["id"]); h._json(200, {"ok": True})

    # ---------------- administrator: course review ----------------
    def a_list(h, query):
        if not admin(h): return
        st = (parse_qs(query).get("status") or ["in_review"])[0]
        if st not in COURSE_STATUSES and st != "all": return h._json(400, {"error": "Bad status."})
        sql = "SELECT k.*,u.name tutor FROM courses k JOIN users u ON u.id=k.instructor_id" + ("" if st == "all" else " WHERE k.publication_status=?") + " ORDER BY k.submitted_at IS NULL, k.submitted_at"
        with db() as c: rows = c.execute(sql, () if st == "all" else (st,)).fetchall()
        h._json(200, {"courses": [{**course_view(r), "tutor": r["tutor"], "submitted_at": r["submitted_at"]} for r in rows]})

    def a_detail(h, cid):
        if not admin(h): return
        with db() as c: r = c.execute("SELECT k.*,u.name tutor FROM courses k JOIN users u ON u.id=k.instructor_id WHERE k.id=?", (cid,)).fetchone()
        if not r: return h._json(404, {"error": "Not found"})
        h._json(200, {"course": course_view(r, True, answers=True), "tutor": r["tutor"], "submitted_at": r["submitted_at"]})

    def a_decide(h, cid, d):
        a = admin(h)
        if not a: return
        action = d.get("decision"); note = str(d.get("note", "")).strip()[:1000]
        moves = {"approve": ({"in_review"}, "approved"), "reject": ({"in_review"}, "rejected"), "unpublish": ({"approved"}, "rejected")}
        if action not in moves: return h._json(400, {"error": "Unknown action."})
        if action != "approve" and len(note) < 10: return h._json(400, {"error": "Explain why (at least 10 characters). The tutor will see this."})
        with db() as c:
            r = c.execute("SELECT k.publication_status,k.title,k.instructor_id,u.email,u.name FROM courses k JOIN users u ON u.id=k.instructor_id WHERE k.id=?", (cid,)).fetchone()
            if not r: return h._json(404, {"error": "Not found"})
            if r["publication_status"] not in moves[action][0]: return h._json(409, {"error": f"Cannot {action} a course that is {r['publication_status'].replace('_', ' ')}."})
            c.execute("UPDATE courses SET publication_status=?,review_note=?,decided_at=?,decided_by=? WHERE id=?", (moves[action][1], note or None, now(), a["id"], cid))
        S.audit(a["id"], "course_" + action, r["instructor_id"], f"course {cid}: {note}")
        who = f"Hello {r['name']},\n\n"
        if action == "approve": subj, body = f"“{r['title']}” is published", who + f"Your course “{r['title']}” was approved and is now live on School of Life.\n"
        else: subj, body = f"About your course “{r['title']}”", who + f"Your course was {'taken down' if action == 'unpublish' else 'not approved yet'}.\n\nReviewer's note: {note}\n\nOpen it in your dashboard, make the changes, and submit it again.\n"
        S.send_mail(r["email"], subj, body); h._json(200, {"ok": True, "status": moves[action][1]})

    # ---------------- learners: catalogue ----------------
    LIVE = "k.publication_status='approved' AND EXISTS(SELECT 1 FROM instructor_profiles p WHERE p.user_id=k.instructor_id AND p.status='approved')"

    def live_course(cid):
        with db() as c: return c.execute(f"SELECT k.*,u.name tutor FROM courses k JOIN users u ON u.id=k.instructor_id WHERE k.id=? AND {LIVE}", (cid,)).fetchone()

    def can_open(u, c):
        """Learners need to be enrolled; the owner and administrators can always open a course."""
        if not u: return False
        if u["role"] == "admin" or c["instructor_id"] == u["id"]: return True
        with db() as k: return bool(k.execute("SELECT 1 FROM enrollments WHERE user_id=? AND course_id=?", (u["id"], c["id"])).fetchone())

    def p_list(h):
        with db() as c:
            rows = c.execute(f"SELECT k.*,u.name tutor,(SELECT COUNT(*) FROM enrollments WHERE course_id=k.id) n,(SELECT AVG(rating) FROM course_reviews WHERE course_id=k.id) rating "
                             f"FROM courses k JOIN users u ON u.id=k.instructor_id WHERE {LIVE} ORDER BY k.decided_at DESC").fetchall()
        h._json(200, {"courses": [{**course_view(r), "tutor": r["tutor"], "learners": r["n"], "rating": r["rating"]} for r in rows]})

    def p_get(h, cid):
        u = h._user()
        with db() as c: r = c.execute("SELECT k.*,u.name tutor FROM courses k JOIN users u ON u.id=k.instructor_id WHERE k.id=?", (cid,)).fetchone()
        if not r: return h._json(404, {"error": "Course not found."})
        mine = bool(u and (u["role"] == "admin" or r["instructor_id"] == u["id"]))
        if not mine and not live_course(cid): return h._json(404, {"error": "Course not found."})
        v = course_view(r, True); open_ = can_open(u, r)
        for s in v["sections"]:
            for l in s["lessons"]:
                if not open_: l["video_id"] = l["content_text"] = None   # the outline is public, the lessons are for enrolled learners
        if not open_: v["resources"] = []; v["assignments"] = [{"id": a["id"], "title": a["title"]} for a in v["assignments"]]
        for z in v["quizzes"]: z["questions"] = [{"prompt": q["prompt"], "options": q["options"]} for q in z["questions"]] if open_ else []   # never send the answers
        v["tutor"] = r["tutor"]; v["enrolled"] = open_; v["owner_preview"] = mine
        if u and u["role"] == "student" and open_: v["progress"] = S.CERT_API.progress(u["id"], cid)   # recorded by the server, never taken from the browser
        with db() as k:
            v["learners"] = k.execute("SELECT COUNT(*) n FROM enrollments WHERE course_id=?", (cid,)).fetchone()["n"]
            rv = k.execute("SELECT AVG(rating) a,COUNT(*) n FROM course_reviews WHERE course_id=?", (cid,)).fetchone(); v["rating"] = rv["a"]; v["reviews"] = rv["n"]
        h._json(200, {"course": v})

    def p_thumb(h, cid):
        u = h._user()
        with db() as c: r = c.execute("SELECT * FROM courses WHERE id=?", (cid,)).fetchone()
        if not r or not r["thumb_stored"]: return h._json(404, {"error": "Not found"})
        if not live_course(cid) and not (u and (u["role"] == "admin" or r["instructor_id"] == u["id"])): return h._json(404, {"error": "Not found"})
        try: raw = (S.PRIVATE / r["thumb_stored"]).read_bytes()
        except OSError: return h._json(404, {"error": "Not found"})
        send_file(h, raw, r["thumb_mime"], inline=True)

    def p_resource(h, cid, rid):
        u = h._user()
        with db() as c:
            r = c.execute("SELECT r.*,k.instructor_id FROM course_resources r JOIN courses k ON k.id=r.course_id WHERE r.id=? AND r.course_id=?", (rid, cid)).fetchone()
        if not r or not u: return h._json(404 if r is None else 401, {"error": "Not found" if r is None else "Not signed in"})
        if not can_open(u, {"id": cid, "instructor_id": r["instructor_id"]}) or not (live_course(cid) or u["role"] == "admin" or r["instructor_id"] == u["id"]): return h._json(403, {"error": "Enrol in this course to download its resources."})
        try: raw = (S.PRIVATE / r["stored_name"]).read_bytes()
        except OSError: return h._json(404, {"error": "Not found"})
        send_file(h, raw, r["mime"], r["original_name"])

    def p_enroll(h, cid):
        u = signed_in(h)
        if not u: return
        c = live_course(cid)
        if not c: return h._json(404, {"error": "Course not found."})
        if u["role"] != "student": return h._json(403, {"error": "Only learner accounts can enrol."})
        if c["price_kobo"] > 0: return h._json(402, {"error": "This is a paid course. Use the Buy button on the course page."})
        with db() as k: k.execute("INSERT OR IGNORE INTO enrollments(user_id,course_id,enrolled_at) VALUES(?,?,?)", (u["id"], cid, now()))
        h._json(200, {"ok": True})

    def p_grade(h, cid, qid, d):
        u = signed_in(h)
        if not u: return
        c = live_course(cid)
        if not c or not can_open(u, c): return h._json(403, {"error": "Enrol in this course first."})
        with db() as k:
            z = k.execute("SELECT * FROM quizzes WHERE id=? AND course_id=?", (qid, cid)).fetchone()
            qs = k.execute("SELECT * FROM quiz_questions WHERE quiz_id=? ORDER BY position,id", (qid,)).fetchall() if z else []
        if not z: return h._json(404, {"error": "Quiz not found."})
        ans = d.get("answers")
        if not isinstance(ans, list) or len(ans) != len(qs) or any(not isinstance(a, int) or isinstance(a, bool) for a in ans): return h._json(400, {"error": "Answer every question."})
        res = [{"correct": a == q["answer_index"], "answer": q["answer_index"], "feedback": q["feedback"]} for a, q in zip(ans, qs)]
        score = round(100 * sum(r["correct"] for r in res) / len(qs))
        passed = score >= z["pass_mark"]
        with db() as k:
            if u["role"] == "student" and k.execute("SELECT 1 FROM enrollments WHERE user_id=? AND course_id=?", (u["id"], cid)).fetchone():
                k.execute("INSERT INTO quiz_attempts(user_id,quiz_id,best_score,passed,attempts,updated) VALUES(?,?,?,?,1,?) ON CONFLICT(user_id,quiz_id) DO UPDATE SET "
                          "best_score=MAX(best_score,excluded.best_score),passed=MAX(passed,excluded.passed),attempts=attempts+1,updated=excluded.updated", (u["id"], qid, score, 1 if passed else 0, now()))
        h._json(200, {"score": score, "passed": passed, "pass_mark": z["pass_mark"], "results": res})   # unlimited retries

    def p_review(h, cid, d):
        u = signed_in(h)
        if not u: return
        c = live_course(cid)
        if not c or not can_open(u, c) or c["instructor_id"] == u["id"]: return h._json(403, {"error": "Only enrolled learners can review a course."})
        try:
            rating = int(d.get("rating"))
            if not 1 <= rating <= 5: raise ValueError
            comment = text(d, "comment", 0, 1000, "Review", True)
        except (TypeError, ValueError): return h._json(400, {"error": "Choose 1 to 5 stars (and keep the comment under 1000 characters)."})
        with db() as k: k.execute("INSERT INTO course_reviews(course_id,user_id,rating,comment,created) VALUES(?,?,?,?,?) ON CONFLICT(course_id,user_id) DO UPDATE SET rating=excluded.rating,comment=excluded.comment", (cid, u["id"], rating, comment, now()))
        h._json(200, {"ok": True})

    # ---------------- dispatcher ----------------
    R = lambda p: re.compile("^" + p + "$")
    routes = {
        "GET": [(R(r"/api/instructor/summary"), lambda h, m, d: i_summary(h)), (R(r"/api/instructor/students"), lambda h, m, d: i_students(h)),
                (R(r"/api/instructor/courses"), lambda h, m, d: i_list(h)), (R(r"/api/instructor/courses/(\d+)"), lambda h, m, d: i_get(h, int(m[1]))),
                (R(r"/api/admin/courses"), lambda h, m, d: a_list(h, urlparse(h.path).query)), (R(r"/api/admin/courses/(\d+)"), lambda h, m, d: a_detail(h, int(m[1]))),
                (R(r"/api/catalog"), lambda h, m, d: p_list(h)), (R(r"/api/catalog/(\d+)"), lambda h, m, d: p_get(h, int(m[1]))),
                (R(r"/api/catalog/(\d+)/thumb"), lambda h, m, d: p_thumb(h, int(m[1]))), (R(r"/api/catalog/(\d+)/resource/(\d+)"), lambda h, m, d: p_resource(h, int(m[1]), int(m[2])))],
        "POST": [(R(r"/api/instructor/courses"), lambda h, m, d: i_create(h, d)), (R(r"/api/instructor/courses/(\d+)/thumbnail"), lambda h, m, d: i_thumb(h, int(m[1]), d)),
                 (R(r"/api/instructor/courses/(\d+)/sections"), lambda h, m, d: i_section_add(h, int(m[1]), d)), (R(r"/api/instructor/sections/(\d+)/lessons"), lambda h, m, d: i_lesson_add(h, int(m[1]), d)),
                 (R(r"/api/instructor/courses/(\d+)/resources"), lambda h, m, d: i_resource_add(h, int(m[1]), d)), (R(r"/api/instructor/courses/(\d+)/quizzes"), lambda h, m, d: i_quiz_add(h, int(m[1]), d)),
                 (R(r"/api/instructor/courses/(\d+)/assignments"), lambda h, m, d: i_asg_add(h, int(m[1]), d)), (R(r"/api/instructor/courses/(\d+)/submit"), lambda h, m, d: i_submit(h, int(m[1]))),
                 (R(r"/api/instructor/courses/(\d+)/withdraw"), lambda h, m, d: i_withdraw(h, int(m[1]))), (R(r"/api/admin/courses/(\d+)/decision"), lambda h, m, d: a_decide(h, int(m[1]), d)),
                 (R(r"/api/catalog/(\d+)/enroll"), lambda h, m, d: p_enroll(h, int(m[1]))), (R(r"/api/catalog/(\d+)/quiz/(\d+)/grade"), lambda h, m, d: p_grade(h, int(m[1]), int(m[2]), d)),
                 (R(r"/api/catalog/(\d+)/review"), lambda h, m, d: p_review(h, int(m[1]), d))],
        "PUT": [(R(r"/api/instructor/courses/(\d+)"), lambda h, m, d: i_update(h, int(m[1]), d)), (R(r"/api/instructor/sections/(\d+)"), lambda h, m, d: i_section_edit(h, int(m[1]), d)),
                (R(r"/api/instructor/lessons/(\d+)"), lambda h, m, d: i_lesson_edit(h, int(m[1]), d)), (R(r"/api/instructor/quizzes/(\d+)"), lambda h, m, d: i_quiz_edit(h, int(m[1]), d)),
                (R(r"/api/instructor/assignments/(\d+)"), lambda h, m, d: i_asg_edit(h, int(m[1]), d))],
        "DELETE": [(R(r"/api/instructor/courses/(\d+)"), lambda h, m, d: i_delete(h, int(m[1]))), (R(r"/api/instructor/sections/(\d+)"), lambda h, m, d: i_section_delete(h, int(m[1]))),
                   (R(r"/api/instructor/lessons/(\d+)"), lambda h, m, d: i_lesson_delete(h, int(m[1]))), (R(r"/api/instructor/resources/(\d+)"), lambda h, m, d: i_resource_delete(h, int(m[1]))),
                   (R(r"/api/instructor/quizzes/(\d+)"), lambda h, m, d: i_quiz_delete(h, int(m[1]))), (R(r"/api/instructor/assignments/(\d+)"), lambda h, m, d: i_asg_delete(h, int(m[1])))]}

    def dispatch(h, method):
        """Returns True if the request belonged to this module (and has been answered)."""
        path = urlparse(h.path).path
        if not SPLIT.match(path): return False
        for rx, fn in routes[method]:
            m = rx.match(path)
            if not m: continue
            d = None
            if method != "GET":
                d = h._body(MAX_RESOURCE_BODY if path.endswith(("/resources", "/thumbnail")) else S.MAX_BODY)
                if d is None: h._json(413 if h.too_big else 400, {"error": "That file is too large." if h.too_big else "Bad request"}); return True
            fn(h, m, d); return True
        return False

    dispatch.collect_files = collect_files
    return dispatch
