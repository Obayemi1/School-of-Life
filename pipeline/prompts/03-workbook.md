# Stage 3: Workbooks (Claude + Canva)

**Output:** printable and fillable PDFs.
**Fast path:** `python build.py` makes `dist/workbooks/lesson-N.html`. Open it, Print, choose "Save as PDF". This is printable, not fillable.
**Designed path:** paste the text into a Canva A4 template for branding, then export PDF. For fillable fields, Canva does not make form fields, so use the Moodle activity (Assignment or H5P) for typed answers, or an Acrobat or LibreOffice form.

## Prompt (to improve the wording)

Here is a workbook for lesson {{N}}: {{PASTE dist/workbooks/lesson-N.html TEXT}}.
Keep the structure. Make the prompts shorter and warmer, use plain English for adults with mixed reading levels, and make sure no prompt asks the learner to write something that would be dangerous if another person read it. Return the text only.
