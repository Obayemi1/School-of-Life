# School of Life production pipeline

One source of truth, `course.json`, feeds every stage. Run `python build.py` after any edit to regenerate all outputs in `dist/` and the web app data in `../flagship.js`.

| Stage | Tool | What you give it | What it produces | Status in this repo |
|---|---|---|---|---|
| 1. Research and curriculum | Claude | `prompts/01-research-curriculum.md` | Objectives, lesson plans, source list | Prompt ready. Objectives for the six lessons are in `course.json`. **Sources list is empty: a human must find and verify sources.** |
| 2. Story development | Claude | `prompts/02-story-development.md` | Scripts, dialogue, branching scenarios | Six short drafts exist (~1 min each). **They need expanding to 800-1100 words for the 5-8 minute target.** |
| 3. Video production | Canva or CapCut | `dist/video/lesson-N-shotlist.md`, `.srt` | Edited video, graphics, captions | Shot lists and *estimated* captions generated. **Video itself is manual.** |
| 4. Voice-over | ElevenLabs or a human narrator | `dist/narration/lesson-N.txt` | Narration and audio lessons | Scripts with role tags and pronunciation notes. **Recording is manual.** |
| 5. Workbooks | Canva + Claude | `dist/workbooks/lesson-N.html`, `prompts/03-workbook.md` | Printable PDFs | Printable HTML generated (Print > Save as PDF). Fillable fields are not produced. |
| 6. Interactive exercises | H5P | `dist/h5p/lesson-N-branching.md` | Decision trees, quizzes, scenarios | Blueprints generated. **H5P content is built by hand in the editor.** |
| 7. Course delivery | MoodleCloud | `dist/moodle/conflict-all.xml` | Enrolment, lessons, progress | Question bank generated and validated as XML. **Course setup in MoodleCloud is manual.** |

The review gates in `prompts/04-review-checklist.md` apply to every lesson before publishing.

## How to run it

```
cd pipeline
python build.py
```

It prints anything that fails validation and writes `dist/report.md`. Answer positions, choice ratings, story length against the 5-8 minute target, and the sources list are all checked.

To change content, edit `course.json`, then rebuild. Do not edit `../flagship.js` or anything in `dist/` by hand.

## Loading into MoodleCloud (manual steps)

1. **Question bank.** In your course: *More > Question bank > Import*, format **Moodle XML**, upload `dist/moodle/conflict-all.xml`. This creates 6 categories (one per lesson) with 3 multiple-choice questions each, with feedback and shuffled answers.
2. **Quizzes.** Add one Quiz per lesson. In settings set *Attempts allowed* to **Unlimited** (the "unlimited retries" rule), *Grade to pass* to **66%**, and *Completion tracking* to "Student must receive a grade" and "receive a passing grade". Add random questions from that lesson's category.
3. **H5P.** Build each Branching Scenario from `dist/h5p/lesson-N-branching.md` in the *Content bank*, then add it to the lesson as an H5P activity.
4. **Lesson page.** Per lesson, add a Page or Lesson activity: the video (or audio) from steps 3-4, the printable workbook PDF as a File, then the H5P, then the Quiz. Use *Restrict access* or activity completion so the order is Watch, Choose, Practise, Check.
5. **Check** that your MoodleCloud plan includes H5P, the user limit and the reporting you need. I could not verify current plan limits: confirm them on the Moodle site before relying on them.

## What this pipeline does not do

- It does not call Canva, CapCut, ElevenLabs or MoodleCloud. It prepares the inputs for each and says which steps are manual.
- It does not write or verify research sources.
- It does not produce video, audio or H5P packages.
- Estimated caption timings come from word count, not speech. Re-time them after recording.

## Files

```
course.json          source of truth (edit this)
build.py             generator and validator
prompts/             Claude prompts and the review checklist
dist/                generated outputs (safe to delete and rebuild)
```
