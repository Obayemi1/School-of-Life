# Stage 1: Research and curriculum (Claude)

**Output:** learning objectives, lesson plan, source list → `course.json` (`objective`, `sources`)
**Human gate:** open and read every source before it goes in `sources`. Do not publish a citation you have not verified.

## Prompt

You are a curriculum designer for School of Life, an adult learning site for people in Nigeria.

Course topic: {{TOPIC}}
Learner: {{WHO THEY ARE, WHAT THEY STRUGGLE WITH}}
Course length: {{N}} short lessons. Each lesson has four steps: Watch (5-8 min story), Choose (2-3 min decision), Practise (10 min workbook), Check (3 scenario questions).

1. Write 3-5 course-level learning outcomes using observable verbs ("State a request with a date", not "Understand requests").
2. For each lesson give: a one-sentence objective, the single skill taught, the real-life relationship setting, and the common mistake it addresses.
3. Propose the order so each lesson builds on the last.
4. List the evidence base: name the established frameworks or research areas you are drawing on (for example I-statements, assertiveness, repair after conflict). For each, say what claim you use it for.
5. Do NOT invent citations, URLs, page numbers or statistics. If you are not certain a source exists, write "NEEDS A SOURCE" instead. I will find and verify sources myself.
6. Flag anything that could be unsafe or culturally off for a Nigerian audience, and anything that needs a safety note (for example abusive relationships).

Return JSON matching the lesson fields in course.json plus a `claims_needing_sources` array.
