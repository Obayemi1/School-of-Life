# Stage 2: Story development (Claude)

**Output:** script, dialogue and branching scenario → `course.json` (`story`, `choice`, `check`)
**Human gate:** a Nigerian reader from the relevant community reviews tone, names, money amounts, idiom and family dynamics.

## Prompt

Write lesson {{N}} of "{{COURSE TITLE}}".

Objective: {{OBJECTIVE}}
Skill: {{SKILL}}
Setting: {{SETTING}} (specific city or town in Nigeria, specific relationship)

**Story (Watch step).** 800-1100 words, which is about 5-8 minutes narrated. Original characters with Nigerian names. Show the conflict escalating through concrete details (food, transport, money in naira, family expectations), not through explanation. Use plain, natural English and light, respectful use of local expressions only where a native speaker would use them. No stereotypes, no mocking of any ethnic group, religion or class. Do not name the skill inside the story: let the learner see it fail.
Format: a list of [speaker, text] pairs. Use "n" for narration.

**Choice (Choose step).** End the story at the decision point. Give the question and exactly three replies:
- one strong reply that demonstrates the skill,
- one that avoids or limits the problem ("ok"),
- one that escalates or backfires ("poor").
For each reply write: what happens next (2-3 sentences, realistic, not a moral lecture) and a coaching note explaining why. Do not put the strong reply in the same position every time.

**Check (Check step).** Three scenario questions with four options, one correct answer. The wrong options must be things real people would say. Put the correct answer in varying positions. Feedback explains why, in one or two sentences.

**Practise (workbook).** Three reflection prompts, one fill-in sentence frame for the skill, and one real-life exercise that takes under a week and is safe to try.

Return JSON in the same shape as one lesson in course.json.
