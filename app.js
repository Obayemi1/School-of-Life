/* School of Life – a small client-side learning platform. State lives in localStorage. */
(() => {
const $ = (s, el = document) => el.querySelector(s);
const app = $('#app');

/* ---------- data ---------- */
const CATS = ['Personal Growth', 'Money & Career', 'Creativity', 'Health & Mind'];
const GRAD = {
  'Personal Growth': 'linear-gradient(135deg,#1f6f4a,#4fae7f)',
  'Money & Career': 'linear-gradient(135deg,#b4690e,#f2a92b)',
  'Creativity': 'linear-gradient(135deg,#9b2f6b,#e46aa6)',
  'Health & Mind': 'linear-gradient(135deg,#17757a,#52c1b5)'
};
const mk = (id, title, cat, by, level, rating, learners, blurb, outcomes, modules) =>
  ({ id, title, cat, by, level, rating, learners, blurb, outcomes, modules });

const COURSES = [
  mk('conflict', 'Communication and Conflict in Relationships', 'Relationships & Social', 'School of Life', 'Beginner', 4.9, 3200,
    'Six short lessons built on Nigerian stories. Watch a conflict, choose what to say, practise in a private workbook, then check your understanding.',
    ['Listen before you reply', 'Make clear, specific requests', 'Set boundaries with respect', 'Raise hard topics early', 'Stand up without starting a fight', 'Apologise and repair'],
    [['Six conversations', window.FLAGSHIP.lessons.map(l => l.title)]]),
  mk('habits', 'Building Habits That Last', 'Personal Growth', 'Dr. Maya Ortiz', 'Beginner', 4.8, 18400,
    'Learn the science of habit formation and design a routine you can actually keep.',
    ['Design cues and rewards', 'Track progress without burnout', 'Recover quickly after setbacks', 'Build a 30-day plan'],
    [['The Habit Loop', ['Why habits stick', 'Cues, cravings, responses', 'Rewards that work']],
     ['Designing Your System', ['Start tiny', 'Stacking habits', 'Shaping your environment']],
     ['Staying the Course', ['Tracking and reviewing', 'Handling slip-ups', 'Your 30-day plan']]]),
  mk('focus', 'Deep Focus in a Distracted World', 'Personal Growth', 'Prof. Liam Chen', 'Beginner', 4.7, 12950,
    'Reclaim your attention with practical tools for deep, meaningful work.',
    ['Reduce everyday distractions', 'Plan deep-work blocks', 'Use rest to improve output'],
    [['How Attention Works', ['The cost of switching', 'Attention and energy']],
     ['Tools and Rituals', ['Designing a workspace', 'Time-blocking', 'Taming interruptions']],
     ['Sustaining Focus', ['Rest and recovery', 'Weekly reviews']]]),
  mk('money', 'Money Basics for Everyday Life', 'Money & Career', 'Sofia Reyes, CFP', 'Beginner', 4.8, 25100,
    'Budgeting, saving, debt, and investing explained in plain language.',
    ['Build a budget that fits', 'Pay down debt strategically', 'Understand index investing', 'Set up an emergency fund'],
    [['Your Money Map', ['Income and spending', 'Building a budget', 'Emergency funds']],
     ['Debt and Credit', ['How interest works', 'Payoff strategies', 'Credit scores']],
     ['Growing Wealth', ['Investing basics', 'Index funds', 'Planning long term']]]),
  mk('interview', 'Land the Job: Interviews & Resumes', 'Money & Career', 'Jordan Blake', 'Beginner', 4.6, 9800,
    'Write a resume that gets read and answer interview questions with confidence.',
    ['Write a clear one-page resume', 'Tell strong career stories', 'Negotiate an offer'],
    [['Resume That Works', ['What recruiters scan for', 'Writing impact bullets']],
     ['Interview Skills', ['Behavioral questions', 'Telling your story', 'Questions to ask']],
     ['Offer & Negotiation', ['Evaluating offers', 'Negotiation scripts']]]),
  mk('sketch', 'Drawing for Absolute Beginners', 'Creativity', 'Noah Fischer', 'Beginner', 4.8, 11200,
    'Train your eye and hand with simple exercises, no talent required.',
    ['Draw basic shapes and forms', 'Understand light and shadow', 'Keep a sketchbook habit'],
    [['Seeing Like an Artist', ['Shapes and lines', 'Proportion']],
     ['Light and Form', ['Shading basics', 'Drawing a sphere', 'Textures']],
     ['Your Practice', ['Sketchbook routines', 'Final still life']]]),
  mk('writing', 'Write Clearly, Think Clearly', 'Creativity', 'Hannah Wells', 'Beginner', 4.7, 14600,
    'Make your letters, essays and stories sharper and more persuasive.',
    ['Structure ideas before drafting', 'Edit ruthlessly', 'Find your voice'],
    [['Before You Write', ['Know your reader', 'Outlining']],
     ['Drafting', ['Strong openings', 'Clear sentences', 'Using stories']],
     ['Editing', ['Cutting the fluff', 'Feedback loops']]]),
  mk('sleep', 'The Science of Better Sleep', 'Health & Mind', 'Dr. Tomas Rivera', 'Beginner', 4.9, 30800,
    'Evidence-based habits to fall asleep faster and wake up refreshed.',
    ['Understand sleep cycles', 'Build an evening routine', 'Handle jet lag and shift work'],
    [['How Sleep Works', ['Sleep stages', 'Your body clock']],
     ['Better Nights', ['Light and temperature', 'Caffeine and food', 'Wind-down routines']],
     ['Hard Cases', ['Insomnia basics', 'Travel and shifts']]]),
  mk('mind', 'Mindfulness & Stress Management', 'Health & Mind', 'Aisha Khan', 'Beginner', 4.8, 22400,
    'Simple daily practices to stay calm and resilient under pressure.',
    ['Practice short meditations', 'Reframe stressful thoughts', 'Build a resilience toolkit'],
    [['Foundations', ['What stress does', 'Breathing basics']],
     ['Practices', ['Body scan', 'Mindful walking', 'Thought reframing']],
     ['Everyday Calm', ['Work and relationships', 'Your toolkit']]]),
  mk('speak', 'Public Speaking with Confidence', 'Personal Growth', 'Marcus Bell', 'Intermediate', 4.7, 13300,
    'Structure talks, calm your nerves and hold any room.',
    ['Structure a talk', 'Manage nerves', 'Use voice and body well'],
    [['Prepare', ['Know your message', 'Story structure']],
     ['Deliver', ['Voice and pacing', 'Body language', 'Handling nerves']],
     ['Level Up', ['Q&A', 'Practice plan']]]),

  /* ---- Relationships & Social ---- */
  mk('relationships', 'The Art of Relationship Building', 'Relationships & Social', 'Dr. Claire Donovan', 'Beginner', 4.8, 21700,
    'Trust, communication and conflict repair: the skills behind every lasting relationship.',
    ['Communicate needs clearly', 'Listen to understand', 'Repair after conflict', 'Set healthy boundaries'],
    [['Foundations of Connection', ['What makes bonds last', 'Trust and honesty', 'Active listening']],
     ['Hard Conversations', ['Expressing needs', 'Handling conflict', 'Apologies that work']],
     ['Keeping It Strong', ['Boundaries', 'Rituals of connection', 'Growing together']]]),
  mk('friendship', 'Making and Keeping Friends', 'Relationships & Social', 'Danielle Moore', 'Beginner', 4.7, 16900,
    'How to meet people, deepen friendships and stay close as an adult.',
    ['Meet new people with ease', 'Turn acquaintances into friends', 'Maintain friendships over time'],
    [['Meeting People', ['Why adult friendship is hard', 'Becoming a regular', 'Starting conversations']],
     ['Going Deeper', ['Vulnerability and trust', 'Showing up', 'Handling friendship strain']],
     ['Staying Close', ['Keeping in touch', 'Building a circle']]]),
  mk('networking', 'Networking Without the Awkwardness', 'Relationships & Social', 'Ravi Menon', 'Beginner', 4.6, 12100,
    'Build a genuine professional network, even if you are introverted.',
    ['Prepare for events', 'Start and exit conversations gracefully', 'Follow up so people remember you', 'Give value first'],
    [['Mindset', ['Networking reframed', 'Introvert strengths']],
     ['In the Room', ['Preparing before events', 'Opening lines', 'Leaving gracefully']],
     ['After the Event', ['Follow-up messages', 'Maintaining your network']]]),
  mk('feminine', 'Exploring Femininity', 'Relationships & Social', 'Dr. Amara Okafor', 'Beginner', 4.7, 9600,
    'A thoughtful look at what femininity means across cultures, history and personal experience.',
    ['Understand how ideas of femininity evolved', 'Separate stereotype from self', 'Define your own expression of strength and softness'],
    [['History and Culture', ['Femininity across cultures', 'Media and expectations']],
     ['Psychology', ['Gender roles and identity', 'Nature, nurture and research']],
     ['Personal Expression', ['Strength and softness', 'Defining it for yourself']]]),
  mk('masculine', 'Exploring Masculinity', 'Relationships & Social', 'Dr. Daniel Reyes', 'Beginner', 4.7, 9200,
    'What masculinity means today: roles, pressure, emotional health and healthy models.',
    ['Understand changing norms of masculinity', 'Recognize pressures and stereotypes', 'Build emotional skills and healthy habits'],
    [['History and Culture', ['Masculinity across cultures', 'Models and role models']],
     ['Psychology', ['Gender roles and identity', 'Emotional expression']],
     ['Personal Expression', ['Strength and responsibility', 'Defining it for yourself']]]),

  /* ---- Personal Growth (more) ---- */
  mk('success', 'The Psychology of Success', 'Personal Growth', 'Prof. Angela Whitfield', 'Beginner', 4.8, 27300,
    'What research says actually drives long-term achievement: grit, practice and good systems.',
    ['Define success on your own terms', 'Build grit and resilience', 'Practice deliberately', 'Learn from failure'],
    [['Redefining Success', ['Your own definition', 'Goals that matter']],
     ['The Engine of Achievement', ['Grit and perseverance', 'Deliberate practice', 'Learning from failure']],
     ['Making It Last', ['Systems over goals', 'Avoiding burnout']]]),
  mk('selfact', 'Self-Actualization: Becoming Who You Are', 'Personal Growth', 'Dr. Helen Marsh', 'Intermediate', 4.8, 14800,
    'Explore Maslow’s ideas on growth, meaning and living to your full potential.',
    ['Explain the hierarchy of needs and its critiques', 'Identify your values and strengths', 'Create a personal growth plan'],
    [['Understanding Needs', ['Maslow’s hierarchy', 'Deficiency vs growth needs']],
     ['Knowing Yourself', ['Values and strengths', 'Peak experiences', 'Authenticity']],
     ['Growing Into It', ['Meaning and purpose', 'Your growth plan']]]),
  mk('lifedesign', 'Design Your Life', 'Personal Growth', 'Maria Alvarez', 'Beginner', 4.9, 19400,
    'Use design thinking to prototype your career, relationships and daily life.',
    ['Map your current life', 'Brainstorm alternative lives', 'Prototype small experiments', 'Make confident choices'],
    [['Where You Are', ['Health, work, play, love', 'Reframing problems']],
     ['Imagining Options', ['Odyssey plans', 'Mind mapping ideas']],
     ['Prototyping', ['Conversations and trial runs', 'Choosing well', 'Taking action']]]),
  mk('motivation', 'Motivation: Getting Started and Keeping Going', 'Personal Growth', 'Dr. Samuel Price', 'Beginner', 4.7, 24500,
    'The psychology of motivation and practical ways to push through low-drive days.',
    ['Understand intrinsic vs extrinsic motivation', 'Beat procrastination', 'Build momentum with small wins'],
    [['How Motivation Works', ['Drive and needs', 'Intrinsic vs extrinsic']],
     ['Getting Started', ['Why we procrastinate', 'The two-minute start', 'Small wins']],
     ['Staying Motivated', ['Accountability', 'Rewards and rest']]]),
  mk('productivity', 'Productivity Systems That Work', 'Personal Growth', 'Elena Brooks', 'Beginner', 4.8, 28900,
    'Capture, prioritize and finish: a practical system for tasks, time and focus.',
    ['Capture every commitment', 'Prioritize with the Eisenhower matrix', 'Run a weekly review', 'Use focus techniques like Pomodoro'],
    [['Capture and Clarify', ['Getting everything out of your head', 'Deciding next actions']],
     ['Prioritize and Plan', ['Urgent vs important', 'Planning your week', 'Time blocking']],
     ['Execute and Review', ['Focus sprints', 'The weekly review']]]),
  mk('energy', 'Managing Your Energy', 'Personal Growth', 'Dr. Victor Hale', 'Beginner', 4.6, 11800,
    'Manage physical, mental and emotional energy, not just your calendar.',
    ['Find your daily energy peaks', 'Schedule hard work at your best hours', 'Build recovery into your day'],
    [['Energy Basics', ['Four kinds of energy', 'Mapping your day']],
     ['Protecting Energy', ['Sleep, food and movement', 'Energy drains']],
     ['Applying It', ['Designing your schedule', 'Recovery rituals']]]),

  /* ---- Creativity (more) ---- */
  mk('creative', 'Exploring Your Creativity', 'Creativity', 'Noor Haddad', 'Beginner', 4.8, 15200,
    'Unlock creative thinking with playful exercises and daily practice.',
    ['Generate ideas on demand', 'Overcome creative blocks', 'Build a creative routine'],
    [['What Is Creativity?', ['Myths about creativity', 'Curiosity and play']],
     ['Practice', ['Idea generation', 'Constraints and remixing', 'Beating blocks']],
     ['Making It Habit', ['Daily creative practice', 'Sharing your work']]]),
  mk('talents', 'Discover Your Talents', 'Creativity', 'Jamal Carter', 'Beginner', 4.7, 13400,
    'Identify what you are naturally good at and turn strengths into direction.',
    ['Spot your natural strengths', 'Test interests with small experiments', 'Choose where to invest effort'],
    [['Self-Discovery', ['Talents vs skills', 'Strength clues']],
     ['Exploration', ['Trying new things', 'Feedback from others', 'Energy tracking']],
     ['Direction', ['Choosing a focus', 'Building mastery']]]),

  /* ---- Home & Pets ---- */
  mk('housekeeping', 'Housekeeping Made Simple', 'Home & Pets', 'Grace Linden', 'Beginner', 4.8, 23100,
    'Daily, weekly and seasonal routines for a clean, calm home without spending all day on it.',
    ['Create a realistic cleaning schedule', 'Declutter and organize', 'Clean each room efficiently', 'Pick safe products'],
    [['Routines', ['The daily reset', 'Weekly and seasonal schedules']],
     ['Room by Room', ['Kitchen', 'Bathrooms', 'Bedrooms and living areas']],
     ['Organize and Maintain', ['Decluttering', 'Storage systems', 'Laundry basics']]]),
  mk('petgroom', 'Pet Grooming at Home', 'Home & Pets', 'Chloe Bennett', 'Beginner', 4.7, 10500,
    'Brush, bathe and trim your dog or cat safely, and know when to call a professional.',
    ['Choose the right tools', 'Bathe and dry safely', 'Trim nails without cutting the quick', 'Keep your pet calm'],
    [['Getting Ready', ['Tools and setup', 'Calming your pet']],
     ['Core Grooming', ['Brushing and de-matting', 'Bathing and drying', 'Nail care']],
     ['Care and Safety', ['Ears, teeth and eyes', 'When to see a pro']]]),

  /* ---- Spirituality & Faith ---- */
  mk('religion', 'Introduction to World Religions', 'Spirituality & Faith', 'Prof. Naomi Feldman', 'Beginner', 4.8, 17800,
    'A respectful, academic tour of major religious traditions and what they share and where they differ.',
    ['Describe major world religions', 'Compare beliefs, rituals and ethics', 'Discuss faith respectfully across differences'],
    [['Studying Religion', ['What is a religion?', 'Myth, ritual and community']],
     ['Major Traditions', ['Abrahamic faiths', 'Indian religions', 'East Asian traditions']],
     ['Living Together', ['Interfaith dialogue', 'Religion in modern life']]]),
  mk('spirit', 'Spirituality & Inner Peace', 'Spirituality & Faith', 'Anand Rao', 'Beginner', 4.8, 20600,
    'Contemplative practices for presence, meaning and calm, whatever your beliefs.',
    ['Practice presence and meditation', 'Reflect on meaning and values', 'Build a simple daily spiritual practice'],
    [['Foundations', ['What spirituality means', 'Presence']],
     ['Practices', ['Meditation', 'Gratitude and compassion', 'Silence and nature']],
     ['Integration', ['Meaning and values', 'A daily practice']]])
];

// Extra categories (appended so the original order is preserved)
CATS.push('Relationships & Social', 'Home & Pets', 'Spirituality & Faith');
Object.assign(GRAD, {
  'Relationships & Social': 'linear-gradient(135deg,#a8324a,#f0817b)',
  'Home & Pets': 'linear-gradient(135deg,#6b5b2e,#c4a95a)',
  'Spirituality & Faith': 'linear-gradient(135deg,#4b3a8f,#9a86e0)'
});

// YouTube video per course (11-char ID from the watch URL). Optional per-lesson overrides:
//   LESSON_VIDEOS = { money: { 3: { id: 'XXXXXXXXXXX', start: 120 } } }   (key = lesson index)
const VIDEOS = {
  habits: 'qXnLfL0tvkM', focus: 'V4gFLCKEQvU', money: 'GWoK6amUavw', interview: 'ZU9x1vFx5lI',
  sketch: 'bkMR4uYZvAQ',
  writing: 'cYhjo5O-nfg', sleep: 'aXflBZXAucQ', mind: 'Fpiw2hH-dlc', speak: 'eIho2S0ZahI',
  relationships: 'TXNHExtL-jk', friendship: 'nOJipOy4vlM', networking: 'Cj98mr_wUA0',
  feminine: 'iLJuKuNvpTg', masculine: 'OCiDjBzhO7E', success: 'H14bBuluwB8', selfact: 'ySMGHrwrDKQ',
  lifedesign: '5Nc232obPZw', motivation: 'gz5zNx3KnrE', productivity: 'hZ0KNifv5PU', energy: 'ON_vSERRyUY',
  creative: 'iG9CE55wbtY', talents: 'CqQV7jDbnvc', housekeeping: 'EDw8BVP5klQ', petgroom: 'pXUfAiBPgrM',
  religion: '2RVSmLxyDpM', spirit: 'A0GJ9qxNSwY'
};
const LESSON_VIDEOS = {};

// Build lessons with generated study content + one quiz per lesson.
COURSES.forEach(c => {
  c.lessons = [];
  c.modules = c.modules.map(([name, ls], mi) => {
    ls.forEach(t => c.lessons.push({ title: t, module: name, mi, mins: 6 + (t.length % 7) }));
    return { name, lessons: ls };
  });
  c.lessons.forEach((l, i) => {
    const v = (LESSON_VIDEOS[c.id] || {})[i] || { id: VIDEOS[c.id] };
    l.video = v.id ? v : null; l.start = v.start || 0;
    l.body = [
      `In this lesson on “${l.title}”, part of ${c.title}, we focus on one idea you can apply today.`,
      `${c.blurb} Start by noting what you already know, then compare it with the key points below.`,
      `Try it: spend five minutes applying “${l.title.toLowerCase()}” to a real situation, and write down what happened.`
    ];
    l.points = [`Why “${l.title}” matters`, `One simple way to begin`, `A common mistake to avoid`];
    const right = `Apply it to a real situation`;
    const wrong = ['Memorize it and move on', 'Wait until you feel ready', 'Skip practice entirely'];
    const opts = [...wrong]; opts.splice(i % 4, 0, right);
    l.quiz = { q: `What is the best way to learn “${l.title}”?`, opts, ans: i % 4 };
  });
  c.hours = Math.max(1, Math.round(c.lessons.reduce((a, l) => a + l.mins, 0) / 60 * 10) / 10);
  if (c.id === 'conflict') { c.hours = 2; c.lessons.forEach(l => l.mins = 20); }
});
const byId = id => COURSES.find(c => c.id === id);

/* ---------- state ---------- */
/* In the web build the API lives on the same origin. For the .apk / .ipa builds, config.js sets
   window.SOL_APP = true and window.SOL_API_BASE = 'https://your-api-host'; the session token is then
   kept on the device and sent as a Bearer token. (Store it in secure storage, e.g. Keychain/Keystore.) */
const APP = !!window.SOL_APP, BASE = window.SOL_API_BASE || '';
let tokenCache = null;   // the app keeps the session token in the phone's secure storage (window.SolNative, see mobile/src/native.js)
const tokenStore = {
  load: async () => { const n = window.SolNative; tokenCache = n ? await n.getToken() : localStorage.getItem('sol_token'); },
  get: () => tokenCache,
  set: t => {
    tokenCache = t || null; const n = window.SolNative;
    if (n) n.setToken(tokenCache); else if (tokenCache) localStorage.setItem('sol_token', tokenCache); else localStorage.removeItem('sol_token');
  }
};
const api = (method, url, body) => {
  const headers = { 'Content-Type': 'application/json', 'X-Requested-With': 'sol' };
  if (APP) { headers['X-Client'] = 'app'; const t = tokenStore.get(); if (t) headers.Authorization = 'Bearer ' + t; }
  return fetch(BASE + url, { method, headers, credentials: APP ? 'omit' : 'same-origin', body: body ? JSON.stringify(body) : undefined })
    .then(async r => {
      const data = await r.json().catch(() => ({}));
      if (APP && data.token) tokenStore.set(data.token);
      if (APP && url === '/api/logout') tokenStore.set(null);
      return { ok: r.ok, status: r.status, data };
    })
    .catch(() => ({ ok: false, status: 0, data: { error: 'Cannot reach the server. Check your connection and try again.' } }));
};
let S = { user: null, email: null, enrolled: {}, work: {} };
let saveTimer;
const save = () => {   // progress is stored on the server, per account
  if (!S.user) return;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => api('PUT', '/api/data', { enrolled: S.enrolled, work: S.work || {} }), 400);
};
const applyAccount = (u, data) => {
  S = u ? { user: u.name, email: u.email, role: u.role || 'student', tutorStatus: u.tutor_status || null, enrolled: (data && data.enrolled) || {}, work: (data && data.work) || {} }
        : { user: null, email: null, role: null, tutorStatus: null, enrolled: {}, work: {} };
};
const done = id => (S.enrolled[id] || []);
const pct = c => Math.round(done(c.id).length / c.lessons.length * 100);

/* ---------- helpers ---------- */
const esc = s => String(s).replace(/[&<>"']/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
const fmt = n => n >= 1000 ? (n / 1000).toFixed(1).replace('.0', '') + 'k' : n;
const initials = t => t.split(/\s+/).filter(w => /^[A-Za-z]/.test(w)).slice(0, 2).map(w => w[0]).join('').toUpperCase();

function card(c) {
  const p = S.enrolled[c.id] ? pct(c) : null;
  return `<a class="card" href="#/course/${c.id}">
    <div class="thumb" style="background:${GRAD[c.cat]}">${initials(c.title)}</div>
    <div class="card-b">
      <span class="tag">${c.cat}</span>
      <h3>${esc(c.title)}</h3>
      <div class="by">${esc(c.by)}</div>
      ${p !== null ? `<div class="bar"><i style="width:${p}%"></i></div><div class="meta">${p}% complete</div>` :
      `<div class="meta"><span class="star">★ ${c.rating}</span><span>${c.level}</span><span>${c.hours}h</span><span>${fmt(c.learners)} learners</span></div>`}
    </div></a>`;
}

/* ---------- views ---------- */
function home() {
  const top = [...COURSES].sort((a, b) => b.learners - a.learners).slice(0, 4);
  const total = COURSES.reduce((a, c) => a + c.learners, 0);
  app.innerHTML = `
  <section class="hero">
    <div>
      <h1>Learn the skills that shape a better life.</h1>
      <p>Short, practical courses on habits, money, relationships, creativity, home, spirituality and wellbeing. Learn at your own pace, track your progress and earn a certificate.</p>
      <div class="cta"><a class="btn" href="#/courses">Browse all courses</a><a class="btn alt" href="#/my">My Learning</a><a class="btn alt" href="#/join">Join</a></div>
    </div>
    <div class="hero-art">
      <div class="stat"><b>${COURSES.length}</b>courses</div>
      <div class="stat"><b>${CATS.length}</b>categories</div>
      <div class="stat"><b>${fmt(total)}</b>learners</div>
      <div class="stat"><b>Free</b>to start</div>
    </div>
  </section>
  <section class="flag">
    <div><span class="tag">Flagship course</span>
      <h2>Communication and Conflict in Relationships</h2>
      <p>Six short lessons built on Nigerian stories about marriage, family, friendship, work and parenting. Learn what to say when it matters most.</p>
      <a class="btn sun" href="#/course/conflict">Start the course</a></div>
    <ol class="flag-steps">
      <li><b>Watch</b><span>A short story showing a conflict</span></li>
      <li><b>Choose</b><span>Decide what to say, see what follows</span></li>
      <li><b>Practise</b><span>Private workbook and a real-life exercise</span></li>
      <li><b>Check</b><span>Scenario questions with feedback</span></li>
    </ol>
  </section>
  <section class="block"><h2>Pick a topic</h2>
    <div class="cats">${CATS.map(c => `<a class="chip" href="#/courses?cat=${encodeURIComponent(c)}">${c}</a>`).join('')}</div></section>
  <section class="block"><h2>Most popular</h2><div class="grid">${top.map(card).join('')}</div></section>
  ${CATS.map(cat => `<section class="block"><h2>${cat}</h2><div class="grid">${COURSES.filter(c => c.cat === cat).slice(0, 4).map(card).join('')}</div></section>`).join('')}`;
}

function catalog(q) {
  const cat = q.get('cat') || '', term = (q.get('q') || '').toLowerCase(), sort = q.get('sort') || 'popular', lvl = q.get('level') || '';
  let list = COURSES.filter(c => (!cat || c.cat === cat) && (!lvl || c.level === lvl) &&
    (!term || (c.title + c.blurb + c.by + c.cat).toLowerCase().includes(term)));
  list.sort((a, b) => sort === 'rating' ? b.rating - a.rating : sort === 'short' ? a.hours - b.hours : b.learners - a.learners);
  const link = (k, v) => { const n = new URLSearchParams(q); v ? n.set(k, v) : n.delete(k); return '#/courses?' + n; };
  app.innerHTML = `
  <h1 style="margin-top:28px">${term ? `Results for “${esc(term)}”` : cat || 'All courses'}</h1>
  <div class="cats"><a class="chip ${!cat ? 'on' : ''}" href="${link('cat', '')}">All</a>
    ${CATS.map(c => `<a class="chip ${c === cat ? 'on' : ''}" href="${link('cat', c)}">${c}</a>`).join('')}</div>
  <div class="toolbar">
    <label>Level <select id="fLevel">${['', 'Beginner', 'Intermediate'].map(l => `<option value="${l}" ${l === lvl ? 'selected' : ''}>${l || 'Any'}</option>`).join('')}</select></label>
    <label>Sort <select id="fSort">${[['popular', 'Most popular'], ['rating', 'Top rated'], ['short', 'Shortest']].map(([v, t]) => `<option value="${v}" ${v === sort ? 'selected' : ''}>${t}</option>`).join('')}</select></label>
    <span class="muted">${list.length} course${list.length === 1 ? '' : 's'}</span></div>
  ${list.length ? `<div class="grid">${list.map(card).join('')}</div>` : `<div class="empty"><h3>No courses found</h3>Try a different search or category.</div>`}`;
  $('#fLevel').onchange = e => location.hash = link('level', e.target.value);
  $('#fSort').onchange = e => location.hash = link('sort', e.target.value);
}

function detail(id) {
  const c = byId(id); if (!c) return notFound();
  const enrolled = !!S.enrolled[id];
  const next = Math.max(0, c.lessons.findIndex((_, i) => !done(id).includes(i)));
  app.innerHTML = `
  <div class="c-head" style="background:${GRAD[c.cat]}">
    <div><span class="tag">${c.cat}</span><h1 style="margin-top:10px">${esc(c.title)}</h1>
      <p>${esc(c.blurb)}</p>
      <div>★ ${c.rating} · ${fmt(c.learners)} learners · ${c.level} · ${c.hours} hours · by ${esc(c.by)}</div></div>
    <div class="enroll-box">
      ${enrolled ? `<p><b>${pct(c)}% complete</b></p><div class="bar"><i style="width:${pct(c)}%"></i></div><br>
        <a class="btn" href="#/learn/${id}/${next}">${pct(c) ? 'Continue learning' : 'Start course'}</a>` :
        `<p><b>Free</b><br><span class="muted">${c.lessons.length} lessons · certificate included</span></p><button class="btn" id="enroll">Enroll for free</button>`}
    </div>
  </div>
  <div class="cols"><div>
    <h2>What you’ll learn</h2><ul class="ticks">${c.outcomes.map(o => `<li>${esc(o)}</li>`).join('')}</ul>
    <h2 style="margin-top:28px">Syllabus</h2>
    ${c.modules.map((m, i) => `<details ${i === 0 ? 'open' : ''}><summary>Module ${i + 1}: ${esc(m.name)}</summary><ul>${m.lessons.map(l => `<li>${esc(l)}</li>`).join('')}</ul></details>`).join('')}
  </div><aside><h3>Instructor</h3><p><b>${esc(c.by)}</b><br><span class="muted">Teaches ${c.cat.toLowerCase()} at School of Life.</span></p></aside></div>`;
  const b = $('#enroll');
  if (b) b.onclick = () => requireUser(() => { S.enrolled[id] = []; save(); location.hash = `#/learn/${id}/0`; });
}

function learn(id, idx) {
  const c = byId(id); if (!c) return notFound();
  if (!S.enrolled[id]) return (location.hash = `#/course/${id}`);
  idx = Math.min(Math.max(+idx || 0, 0), c.lessons.length - 1);
  if (c.id === 'conflict') return flagship(c, idx);
  const l = c.lessons[idx], d = done(id);
  let lastMod = -1;
  const side = c.lessons.map((x, i) => {
    const h = x.mi !== lastMod ? `<h4>${esc(x.module)}</h4>` : ''; lastMod = x.mi;
    return `${h}<div class="les ${i === idx ? 'cur' : ''}" data-i="${i}"><span class="dot ${d.includes(i) ? 'done' : ''}">${d.includes(i) ? '✓' : ''}</span>${esc(x.title)}</div>`;
  }).join('');
  app.innerHTML = `<div class="learn">
    <aside class="side"><a class="link" href="#/course/${id}">← ${esc(c.title)}</a>
      <div class="bar" style="margin-top:10px"><i style="width:${pct(c)}%"></i></div><div class="muted" style="font-size:.85rem">${pct(c)}% complete</div>${side}</aside>
    <section class="player">
      ${l.video ? `<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(l.video.id)}?rel=0&start=${l.start}"
          title="${esc(l.title)}" loading="lazy" referrerpolicy="strict-origin-when-cross-origin"
          allow="accelerometer; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe></div>
        <div class="muted vlink">Video not loading? <a href="https://www.youtube.com/watch?v=${encodeURIComponent(l.video.id)}&t=${l.start}s" target="_blank" rel="noopener">Watch on YouTube</a></div>` :
        `<div class="screen" style="background:${GRAD[c.cat]}">${esc(l.title)}</div>`}
      <div class="muted">Lesson ${idx + 1} of ${c.lessons.length} · ${l.mins} min</div>
      <h2>${esc(l.title)}</h2>
      ${l.body.map(p => `<p>${esc(p)}</p>`).join('')}
      <ul>${l.points.map(p => `<li>${esc(p)}</li>`).join('')}</ul>
      <div class="quiz"><b>Quick check:</b> ${esc(l.quiz.q)}<div id="opts">
        ${l.quiz.opts.map((o, i) => `<button class="opt" data-i="${i}">${esc(o)}</button>`).join('')}</div><div id="fb" class="muted"></div></div>
      <div class="row">
        ${idx > 0 ? `<a class="btn alt" href="#/learn/${id}/${idx - 1}">Previous</a>` : ''}
        <button class="btn sun" id="mark">${d.includes(idx) ? '✓ Completed' : 'Mark as complete'}</button>
        ${idx < c.lessons.length - 1 ? `<a class="btn" href="#/learn/${id}/${idx + 1}">Next lesson</a>` : ''}
      </div>
      ${pct(c) === 100 ? certificate(c) : ''}
    </section></div>`;
  app.querySelectorAll('.les').forEach(e => e.onclick = () => location.hash = `#/learn/${id}/${e.dataset.i}`);
  app.querySelectorAll('.opt').forEach(b => b.onclick = () => {
    const ok = +b.dataset.i === l.quiz.ans;
    b.classList.add(ok ? 'ok' : 'bad');
    $('#fb').textContent = ok ? 'Correct!' : 'Not quite, try another answer.';
  });
  $('#mark').onclick = () => {
    const set = new Set(S.enrolled[id]); set.has(idx) ? set.delete(idx) : set.add(idx);
    S.enrolled[id] = [...set]; save();
    if (set.has(idx) && idx < c.lessons.length - 1 && pct(c) < 100) location.hash = `#/learn/${id}/${idx + 1}`; else learn(id, idx);
  };
}

/* ---------- flagship lesson: Watch -> Choose -> Practise -> Check ---------- */
let fStage = 'watch', fLast = -1;
const STAGES = [['watch', 'Watch', '5–8 min'], ['choose', 'Choose', '2–3 min'], ['practise', 'Practise', '10 min'], ['check', 'Check', 'unlimited tries']];
const RATE = { good: 'Strong choice', ok: 'Understandable, but limited', poor: 'This tends to backfire' };

const shuffled = a => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

function flagship(c, idx) {
  const F = window.FLAGSHIP.lessons[idx], d = done(c.id);
  if (fLast !== idx) { fStage = 'watch'; fLast = idx; }
  S.work = S.work || {};
  const w = S.work[idx] = S.work[idx] || { r: ['', '', ''], s: '', ex: false };
  const total = c.lessons.length;
  const side = c.lessons.map((x, i) =>
    `<div class="les ${i === idx ? 'cur' : ''}" data-i="${i}"><span class="dot ${d.includes(i) ? 'done' : ''}" data-dot="${i}">${d.includes(i) ? '✓' : ''}</span>${esc(x.title)}</div>`).join('');

  const panels = {
    watch: () => `
      ${F.video ? `<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(F.video)}?rel=0" title="${esc(F.title)}" loading="lazy" allowfullscreen></iframe></div>` : ''}
      <div class="story"><div class="setting">${esc(F.setting)}</div>
      ${F.story.map(([who, t]) => who === 'n' ? `<p class="narr">${esc(t)}</p>` :
        `<div class="line"><b>${esc(who)}</b><span>“${esc(t)}”</span></div>`).join('')}</div>
      <div class="row"><button class="btn" data-go="choose">Next: choose what to say</button></div>`,
    choose: () => `
      <div class="quiz"><b>${esc(F.choice.prompt)}</b>
        ${F.choice.options.map((o, i) => `<button class="opt" data-c="${i}">${esc(o.text)}</button>`).join('')}</div>
      <div id="outcome"></div>
      <div class="row"><button class="btn" data-go="practise">Next: practise</button></div>`,
    practise: () => `
      <p class="muted">Private workbook: what you write is saved only in this browser.</p>
      <h3>Reflect</h3>
      ${F.workbook.reflect.map((q, i) => `<label class="wq">${esc(q)}<textarea data-w="r${i}" rows="3">${esc(w.r[i] || '')}</textarea></label>`).join('')}
      <h3>Conversation prompt</h3>
      <label class="wq">${esc(F.workbook.script)}<textarea data-w="s" rows="3">${esc(w.s || '')}</textarea></label>
      <h3>Real-life exercise</h3>
      <label class="exercise"><input type="checkbox" data-w="ex" ${w.ex ? 'checked' : ''}> <span>${esc(F.workbook.exercise)}</span></label>
      <div class="row"><button class="btn" data-go="check">Next: check understanding</button></div>`,
    check: () => `
      <p class="muted">Answer all ${F.check.length} questions. You need at least ${F.check.length - 1} right to complete the lesson, and you can retry as often as you like.</p>
      ${F.check.map((q, qi) => `<div class="quiz" data-q="${qi}"><b>${qi + 1}. ${esc(q.q)}</b>
        ${shuffled(q.opts.map((o, oi) => [o, oi])).map(([o, oi]) => `<button class="opt" data-o="${oi}">${esc(o)}</button>`).join('')}<div class="fb muted"></div></div>`).join('')}
      <div id="result"></div>`
  };

  app.innerHTML = `<div class="learn">
    <aside class="side"><a class="link" href="#/course/${c.id}">← ${esc(c.title)}</a>
      <div class="bar" style="margin-top:10px"><i id="pbar" style="width:${pct(c)}%"></i></div><div id="ptxt" class="muted" style="font-size:.85rem">${pct(c)}% complete</div>${side}</aside>
    <section class="player">
      <div class="muted">Lesson ${idx + 1} of ${total} · Skill: ${esc(F.skill)}</div>
      <h2>${esc(F.title)}</h2>
      <div class="tabs">${STAGES.map(([k, n, t], i) => `<button class="tab ${k === fStage ? 'on' : ''}" data-go="${k}"><b>${i + 1}. ${n}</b><small>${t}</small></button>`).join('')}</div>
      <div class="panel">${panels[fStage]()}</div>
      <div class="row">
        ${idx > 0 ? `<a class="btn alt" href="#/learn/${c.id}/${idx - 1}">Previous lesson</a>` : ''}
        ${idx < total - 1 ? `<a class="btn alt" href="#/learn/${c.id}/${idx + 1}">Next lesson</a>` : ''}
      </div>
    </section></div>`;

  app.querySelectorAll('.les').forEach(e => e.onclick = () => location.hash = `#/learn/${c.id}/${e.dataset.i}`);
  app.querySelectorAll('[data-go]').forEach(b => b.onclick = () => { fStage = b.dataset.go; flagship(c, idx); window.scrollTo(0, 0); });

  if (fStage === 'choose') app.querySelectorAll('[data-c]').forEach(b => b.onclick = () => {
    const o = F.choice.options[+b.dataset.c];
    app.querySelectorAll('[data-c]').forEach(x => x.classList.remove('ok', 'bad'));
    b.classList.add(o.rating === 'good' ? 'ok' : o.rating === 'poor' ? 'bad' : '');
    $('#outcome').innerHTML = `<div class="outcome ${o.rating}"><span class="badge">${RATE[o.rating]}</span>
      <p><b>What happens:</b> ${esc(o.outcome)}</p><p><b>Why:</b> ${esc(o.coach)}</p><p class="muted">Try the other options to compare.</p></div>`;
  });

  if (fStage === 'practise') app.querySelectorAll('[data-w]').forEach(el => el.oninput = el.onchange = () => {
    const k = el.dataset.w;
    if (k === 'ex') w.ex = el.checked; else if (k === 's') w.s = el.value; else w.r[+k.slice(1)] = el.value;
    save();
  });

  if (fStage === 'check') {
    let right = 0, answered = 0;
    app.querySelectorAll('.quiz[data-q]').forEach(box => {
      const q = F.check[+box.dataset.q];
      box.querySelectorAll('.opt').forEach(b => b.onclick = () => {
        if (box.dataset.done) return;
        box.dataset.done = 1; answered++;
        const ok = +b.dataset.o === q.ans; if (ok) right++;
        b.classList.add(ok ? 'ok' : 'bad');
        if (!ok) box.querySelector(`.opt[data-o="${q.ans}"]`).classList.add('ok');
        box.querySelector('.fb').textContent = (ok ? 'Correct. ' : 'Not quite. ') + q.fb;
        if (answered < F.check.length) return;
        const pass = right >= F.check.length - 1;
        if (pass && !done(c.id).includes(idx)) {
          S.enrolled[c.id] = [...done(c.id), idx]; save();
          const dot = $(`[data-dot="${idx}"]`); dot.classList.add('done'); dot.textContent = '✓';
          $('#pbar').style.width = pct(c) + '%'; $('#ptxt').textContent = pct(c) + '% complete';
        }
        $('#result').innerHTML = `<div class="outcome ${pass ? 'good' : 'ok'}"><b>You got ${right} of ${F.check.length}.</b>
          ${pass ? ' Lesson complete.' : ' Review the story and your workbook, then try again.'}
          <div class="row"><button class="btn alt" id="retry">Try again</button>
          ${pass && idx < total - 1 ? `<a class="btn" href="#/learn/${c.id}/${idx + 1}">Next lesson</a>` : ''}</div></div>
          ${pct(c) === 100 ? certificate(c) : ''}`;
        $('#retry').onclick = () => flagship(c, idx);
      });
    });
  }
}

function certificate(c) {
  return `<div class="cert"><div class="muted">Certificate of completion</div>
    <h2 style="margin:10px 0">${esc(S.user || 'Learner')}</h2>
    <p>has successfully completed</p><h3>${esc(c.title)}</h3>
    <div class="muted">School of Life · ${new Date().toLocaleDateString()}</div>
    <div class="row" style="justify-content:center"><button class="btn alt sm" onclick="window.print()">Print certificate</button></div></div>`;
}

function mine() {
  const list = COURSES.filter(c => S.enrolled[c.id]);
  app.innerHTML = `<h1 style="margin-top:28px">My Learning</h1>
  ${S.user ? `<p class="muted">Welcome back, ${esc(S.user)}.</p>` : `<p class="muted"><button class="link" id="si">Sign in</button> to save your progress.</p>`}
  ${list.length ? `<div class="grid">${list.map(card).join('')}</div>` :
    `<div class="empty"><h3>You haven’t enrolled in anything yet</h3><p>Pick a course and start today.</p><a class="btn" href="#/courses">Explore courses</a></div>`}`;
  const si = $('#si'); if (si) si.onclick = () => requireUser(mine);
  if (S.user && S.role === 'student') api('GET', '/api/my/courses').then(r => {
    if (!r.ok || (!r.data.courses.length && !r.data.orders.length)) return;
    app.insertAdjacentHTML('beforeend', `${r.data.courses.length ? `<h2 style="margin-top:32px">Tutor courses</h2><div class="grid">${r.data.courses.map(c => `<a class="card" href="#/tc/${c.id}">${c.has_thumb ? thumbImg(c.id, 'cardthumb') : '<div class="thumb">☀</div>'}<div class="card-b"><span class="tag">${esc(c.category || '')}</span><h3>${esc(c.title)}</h3><div class="by">${esc(c.tutor)}</div></div></a>`).join('')}</div>` : ''}
      ${r.data.orders.length ? `<h2 style="margin-top:32px">Purchases</h2><table class="tbl"><thead><tr><th>Date</th><th>Course</th><th>Amount</th><th>Status</th><th>Reference</th></tr></thead><tbody>${r.data.orders.map(o => `<tr><td>${when(o.paid_at || o.created)}</td><td>${esc(o.course_title)}</td><td>${naira(o.amount_kobo)}</td><td>${esc(o.status)}</td><td>${esc(o.reference)}</td></tr>`).join('')}</tbody></table>` : ''}`);
    loadThumbs();
  });
  if (S.user && S.role === 'student') api('GET', '/api/my/certificates').then(r => {
    if (!r.ok || !r.data.certificates.length) return;
    app.insertAdjacentHTML('beforeend', `<h2 style="margin-top:32px">My certificates</h2><ul>${r.data.certificates.map(c => `<li><a href="#/cert/${esc(c.code)}">${esc(c.course_title)}</a> <span class="muted">· ${when(c.issued_at)}${c.revoked_at ? ' · revoked' : ''}</span></li>`).join('')}</ul>`);
  });
  if (S.user) {
    app.insertAdjacentHTML('beforeend', '<p style="margin-top:40px"><button class="link" id="delAcc">Delete my account</button></p>');
    $('#delAcc').onclick = async () => {
      const pw = prompt('This permanently deletes your account and progress. Enter your password to confirm:');
      if (!pw) return;
      const r = await api('DELETE', '/api/account', { password: pw });
      if (!r.ok) return alert(r.data.error || 'Could not delete the account.');
      if (APP) tokenStore.set(null);
      applyAccount(null); authUI(); location.hash = '#/'; route();
    };
  }
}

async function verifyPage(token) {
  if (verifyPage.busy && (!token || verifyPage.busy === token)) return; verifyPage.busy = token;   // a one-time link must only be used once, even if the page is routed twice
  app.innerHTML = '<div class="empty"><h2>Confirming your email…</h2></div>';
  const r = await api('POST', '/api/verify-email', { token });
  if (!r.ok) { app.innerHTML = `<div class="empty"><h2>We could not confirm your email</h2><p>${esc(r.data.error || 'Try again.')}</p><button class="btn" id="again">Back to sign in</button></div>`; $('#again').onclick = () => requireUser(); return; }
  applyAccount(r.data.user, r.data.data); authUI();
  app.innerHTML = S.role === 'instructor'
    ? `<div class="empty"><h2>Email confirmed</h2><p>Welcome, ${esc(S.user)}. Next, complete your tutor profile.</p><a class="btn" href="#/teach">Continue your application</a></div>`
    : `<div class="empty"><h2>Email confirmed</h2><p>Welcome, ${esc(S.user)}. You are signed in.</p><a class="btn" href="#/courses">Start learning</a></div>`;
}
function resetPage(token) {
  app.innerHTML = `<div class="empty" style="max-width:420px;margin:0 auto;text-align:left"><h2>Choose a new password</h2>
    <form id="rf"><label style="display:block;font-weight:600">New password<input id="rp" type="password" autocomplete="new-password" maxlength="128" style="width:100%;padding:12px;margin:6px 0;border:1.5px solid var(--line);border-radius:10px;font:inherit"></label>
    <label style="display:block;font-weight:600">Repeat it<input id="rp2" type="password" autocomplete="new-password" maxlength="128" style="width:100%;padding:12px;margin:6px 0;border:1.5px solid var(--line);border-radius:10px;font:inherit"></label>
    <div id="re" class="err" role="alert"></div><button class="btn" type="submit">Save new password</button></form></div>`;
  $('#rf').onsubmit = async e => {
    e.preventDefault();
    const p = $('#rp').value;
    if (p !== $('#rp2').value) { $('#re').textContent = 'The two passwords do not match.'; return; }
    const r = await api('POST', '/api/reset', { token, password: p });
    if (!r.ok) { $('#re').textContent = r.data.error || 'Could not reset the password.'; return; }
    applyAccount(null); authUI();
    app.innerHTML = '<div class="empty"><h2>Password changed</h2><p>You have been signed out everywhere. Sign in with your new password.</p><button class="btn" id="go">Sign in</button></div>';
    $('#go').onclick = () => requireUser(() => { location.hash = '#/my'; });
  };
}

const notFound = () => app.innerHTML = `<div class="empty"><h2>Page not found</h2><a class="btn" href="#/">Go home</a></div>`;

/* ---------- auth + router ---------- */
function authUI() {
  const teach = !S.user || S.role === 'student' ? '<a class="nav-link" href="#/join">Teach</a>' : S.role === 'instructor' ? (S.tutorStatus === 'approved' ? '<a class="nav-link" href="#/dash">Dashboard</a>' : '<a class="nav-link" href="#/teach">Tutor area</a>') : S.role === 'admin' ? '<a class="nav-link" href="#/admin">Admin</a>' : '';
  $('#auth').innerHTML = teach + (S.user
    ? `<span class="avatar" title="${esc(S.email || '')}">${esc(S.user[0].toUpperCase())}</span><button class="link" id="out">Sign out</button>`
    : `<button class="btn sm" id="in">Sign in</button>`);
  const i = $('#in'), o = $('#out');
  if (i) i.onclick = () => requireUser();
  if (o) o.onclick = async () => { await api('POST', '/api/logout', {}); applyAccount(null); authUI(); location.hash = '#/'; route(); };
}
let afterSign = null, capId = null, mode = 'in';
async function newCaptcha() {
  $('#capIn').value = ''; $('#capImg').removeAttribute('src');
  const r = await api('GET', '/api/captcha');
  if (r.ok) { capId = r.data.id; $('#capImg').src = r.data.image; } else { capId = null; $('#signErr').textContent = r.data.error || 'Captcha unavailable.'; }
}
function setMode(m) {
  mode = m; const up = m === 'up', fg = m === 'forgot';
  $('#tabIn').classList.toggle('on', m === 'in'); $('#tabUp').classList.toggle('on', up);
  $('#nameRow').hidden = !up; $('#passHint').hidden = !up; $('#passRow').hidden = fg;
  $('#forgotLink').hidden = m !== 'in'; $('#resendBtn').hidden = true;
  $('#signPass').autocomplete = up ? 'new-password' : 'current-password';
  $('#signBtn').textContent = up ? 'Create account' : fg ? 'Send reset link' : 'Sign in';
  $('#signTitle').textContent = fg ? 'Reset your password' : 'Welcome to School of Life';
  $('#signErr').textContent = ''; $('#signMsg').textContent = '';
}
function requireUser(cb) {
  if (S.user) return cb && cb();
  afterSign = cb; setMode('in'); $('#signForm').reset(); $('#modal').hidden = false; $('#signEmail').focus(); newCaptcha();
}
$('#tabIn').onclick = () => setMode('in');
$('#forgotLink').onclick = () => { setMode('forgot'); newCaptcha(); };
$('#tabUp').onclick = () => setMode('up');
$('#capNew').onclick = newCaptcha;
$('#signForm').onsubmit = async e => {
  e.preventDefault();
  const err = $('#signErr'), msg = $('#signMsg'), btn = $('#signBtn'); err.textContent = ''; msg.textContent = ''; $('#resendBtn').hidden = true;
  const body = { email: $('#signEmail').value.trim(), password: $('#signPass').value, captcha_id: capId, captcha: $('#capIn').value.trim() };
  if (mode === 'up') body.name = $('#signName').value.trim();
  if (!body.email || (mode !== 'forgot' && !body.password) || !body.captcha) { err.textContent = 'Fill in every field, including the captcha.'; return; }
  btn.disabled = true;
  const url = { in: '/api/login', up: '/api/register', forgot: '/api/forgot' }[mode];
  const r = await api('POST', url, body);
  btn.disabled = false;
  const email = body.email;
  if (!r.ok) {
    err.textContent = r.data.error || 'Something went wrong.'; $('#signPass').value = ''; newCaptcha();
    if (r.data.unverified) $('#resendBtn').hidden = false;
    return;
  }
  if (mode === 'up') {   // not signed in yet: the email has to be confirmed first
    setMode('in'); $('#signEmail').value = email; newCaptcha();
    $('#signMsg').textContent = `We sent a confirmation link to ${email}. Open it, then sign in.`; $('#resendBtn').hidden = false; return;
  }
  if (mode === 'forgot') {
    setMode('in'); $('#signEmail').value = email; newCaptcha();
    $('#signMsg').textContent = r.data.message || 'If an account exists for that email, we sent a reset link.'; return;
  }
  applyAccount(r.data.user, r.data.data);
  $('#modal').hidden = true; authUI(); const f = afterSign; afterSign = null; f ? f() : route();
};
$('#resendBtn').onclick = async () => {
  const email = $('#signEmail').value.trim(), cap = $('#capIn').value.trim();
  if (!email || !cap) { $('#signErr').textContent = 'Enter your email and the captcha, then press resend.'; return; }
  const r = await api('POST', '/api/resend-verification', { email, captcha_id: capId, captcha: cap });
  newCaptcha();
  $('#signErr').textContent = r.ok ? '' : (r.data.error || 'Could not send.');
  if (r.ok) $('#signMsg').textContent = r.data.message;
};
$('#teachLink').onclick = () => { $('#modal').hidden = true; afterSign = null; };
$('#signCancel').onclick = () => { $('#modal').hidden = true; afterSign = null; };
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#modal').hidden) $('#signCancel').click(); });
$('#navSearch').onsubmit = e => { e.preventDefault(); const v = $('#navQ').value.trim(); location.hash = '#/courses' + (v ? '?q=' + encodeURIComponent(v) : ''); };

/* ---------- tutors: registration wizard, status panels, admin console ---------- */
const pairs = o => Array.isArray(o) ? o.map(x => Array.isArray(x) ? x : [x, x]) : Object.entries(o);
const optHtml = (list, cur, ph) => `<option value="">${ph || 'Choose…'}</option>` + pairs(list).map(([v, l]) => `<option value="${esc(v)}"${String(v) === String(cur) ? ' selected' : ''}>${esc(l)}</option>`).join('');
const fld = (id, label, inner, hint) => `<div class="fld"><label for="${id}">${label}</label>${inner}${hint ? `<small class="muted">${hint}</small>` : ''}</div>`;
const inp = (id, v, extra = '') => `<input id="${id}" value="${esc(v || '')}" ${extra}>`;
const area = (id, v, rows = 4, max = 1500) => `<textarea id="${id}" rows="${rows}" maxlength="${max}">${esc(v || '')}</textarea>`;
const sel = (id, list, cur, ph) => `<select id="${id}">${optHtml(list, cur, ph)}</select>`;
const checks = (name, list, cur = []) => `<div class="chk" data-name="${name}">${pairs(list).map(([v, l]) => `<label><input type="checkbox" value="${esc(v)}"${cur.includes(v) ? ' checked' : ''}> ${esc(l)}</label>`).join('')}</div>`;
const checked = name => [...document.querySelectorAll(`.chk[data-name="${name}"] input:checked`)].map(i => i.value);
const val = id => $('#' + id).value.trim();
const when = t => t ? new Date(t * 1000).toLocaleDateString() : '—';
const YEARS = [['0', 'Less than 1 year'], ['2', '1–3 years'], ['4', '3–5 years'], ['7', '5–10 years'], ['12', '10–20 years'], ['25', 'More than 20 years']];
const STATUS_LABEL = { draft: 'Draft', pending: 'Pending', under_review: 'Under review', approved: 'Approved', rejected: 'Rejected', suspended: 'Suspended' };

function join() {
  app.innerHTML = `<section class="join"><h1>How would you like to use School of Life?</h1>
    <div class="join-grid">
      <div class="join-card"><h2>I want to learn</h2><p>Browse courses, learn at your own pace, and keep your progress and certificates.</p><button class="btn" id="jl">Create a learner account</button></div>
      <div class="join-card"><h2>I want to teach</h2><p>Apply to become a tutor. We check your profile and documents before you can publish courses.</p><a class="btn alt" href="#/teach">Apply as a tutor</a></div>
    </div></section>`;
  $('#jl').onclick = () => { requireUser(() => { location.hash = '#/courses'; }); setMode('up'); };
}

/* --- tutor application --- */
let TW = { step: 2, a: null };
const AGREEMENTS = {
  terms: ['Terms and Conditions', 'The rules for using School of Life: honest information, respectful behaviour, and no sharing of other people’s private details.'],
  instructor_agreement: ['Instructor Agreement', 'You confirm the information and documents you give us are true, that you own or may share the content you publish, and that School of Life may suspend your tutor access if you break these rules.'],
  content_policy: ['Course Content Policy', 'Courses must be original or properly licensed, must not harm or mislead learners, and must not give medical, legal or financial promises you cannot support.'],
  revenue_share: ['Revenue Sharing Agreement', 'How earnings from paid courses are split between you and School of Life, and when you are paid. The exact percentages are still to be set by the School of Life team.']
};

function teachJoin() {
  app.innerHTML = `<section class="wiz"><h1>Become a tutor</h1>
    ${stepper(1)}
    <p class="muted">Step 1 of 5: create your account. Next you will confirm your email, then add your profile, documents and payment details. An administrator reviews everything before you can publish.</p>
    <form id="tf" class="card-form" novalidate>
      <div class="two">${fld('t_first', 'First name', inp('t_first', '', 'maxlength="40" autocomplete="given-name"'))}${fld('t_last', 'Last name', inp('t_last', '', 'maxlength="40" autocomplete="family-name"'))}</div>
      ${fld('t_user', 'Username', inp('t_user', '', 'maxlength="30" autocomplete="username" autocapitalize="none"'), '3 to 30 letters, numbers, dots or underscores')}
      ${fld('t_email', 'Email address', inp('t_email', '', 'type="email" maxlength="254" autocomplete="email"'))}
      ${fld('t_phone', 'Phone number', inp('t_phone', '', 'type="tel" maxlength="20" autocomplete="tel" placeholder="+234 801 234 5678"'))}
      <div class="two">${fld('t_pw', 'Password', inp('t_pw', '', 'type="password" maxlength="128" autocomplete="new-password"'), 'At least 8 characters')}${fld('t_pw2', 'Confirm password', inp('t_pw2', '', 'type="password" maxlength="128" autocomplete="new-password"'))}</div>
      <div class="cap"><img id="tcImg" alt="Captcha image" width="180" height="60"><button type="button" id="tcNew" class="link">New image</button></div>
      ${fld('t_cap', 'Type the 5 characters you see', inp('t_cap', '', 'maxlength="8" autocomplete="off" autocapitalize="characters"'))}
      <div id="tMsg" class="okmsg" role="status"></div><div id="tErr" class="err" role="alert"></div>
      <button class="btn" type="submit" id="tBtn">Create tutor account</button>
      <p class="muted">Already applied? <button type="button" class="link" id="tIn">Sign in</button> · Want to learn instead? <a href="#/join">Back</a></p>
    </form></section>`;
  let cid = null;
  const cap = async () => { $('#t_cap').value = ''; $('#tcImg').removeAttribute('src'); const r = await api('GET', '/api/captcha'); if (r.ok) { cid = r.data.id; $('#tcImg').src = r.data.image; } else $('#tErr').textContent = r.data.error || 'Captcha unavailable.'; };
  cap(); $('#tcNew').onclick = cap; $('#tIn').onclick = () => requireUser(() => route());
  $('#tf').onsubmit = async e => {
    e.preventDefault(); const err = $('#tErr'); err.textContent = ''; $('#tMsg').textContent = '';
    const b = { role: 'instructor', first_name: val('t_first'), last_name: val('t_last'), username: val('t_user'), email: val('t_email'), phone: val('t_phone'), password: $('#t_pw').value, captcha_id: cid, captcha: val('t_cap') };
    if (!b.first_name || !b.last_name || !b.username || !b.email || !b.phone || !b.password || !b.captcha) { err.textContent = 'Fill in every field, including the captcha.'; return; }
    if (b.password !== $('#t_pw2').value) { err.textContent = 'The two passwords do not match.'; return; }
    $('#tBtn').disabled = true; const r = await api('POST', '/api/register', b); $('#tBtn').disabled = false;
    if (!r.ok) { err.textContent = r.data.error || 'Something went wrong.'; $('#t_pw').value = $('#t_pw2').value = ''; cap(); return; }
    app.innerHTML = `<section class="wiz"><h1>Check your email</h1>${stepper(1)}<div class="empty"><h2>Almost there</h2><p>We sent a confirmation link to <b>${esc(b.email)}</b>. Open it to confirm your email, and you will be brought back here to continue your application.</p><button class="btn alt" id="tgo">I have confirmed: sign in</button></div></section>`;
    $('#tgo').onclick = () => requireUser(() => route());
  };
}

function stepper(n) {
  const L = ['Account', 'Profile', 'Documents', 'Payment', 'Review & submit'];
  return `<ol class="steps">${L.map((l, i) => `<li class="${i + 1 < n ? 'done' : i + 1 === n ? 'on' : ''}"><span>${i + 1 < n ? '✓' : i + 1}</span>${l}</li>`).join('')}</ol>`;
}

async function teachPage() {
  if (!S.user) return teachJoin();
  if (S.role === 'admin') { app.innerHTML = '<div class="empty"><h2>You are an administrator</h2><a class="btn" href="#/admin">Open the admin console</a></div>'; return; }
  if (S.role !== 'instructor') { app.innerHTML = '<div class="empty"><h2>This is a learner account</h2><p>Tutor applications need their own account. Sign out and create a tutor account with a different email address.</p><a class="btn" href="#/join">Back</a></div>'; return; }
  app.innerHTML = '<div class="empty"><h2>Loading your application…</h2></div>';
  const r = await api('GET', '/api/tutor/application');
  if (!r.ok) { app.innerHTML = `<div class="empty"><h2>Could not load your application</h2><p>${esc(r.data.error || '')}</p></div>`; return; }
  TW.a = r.data; S.tutorStatus = r.data.status;
  if (r.data.status !== 'draft' && r.data.status !== 'rejected') return statusPanel();
  wizard();
}

function statusPanel() {
  const a = TW.a, st = a.status;
  const body = {
    pending: ['Application received', 'Thank you. An administrator will look at your profile and documents soon. We will email you when there is a decision. You cannot edit the application while it is being reviewed.'],
    under_review: ['Your application is under review', 'An administrator is reading your profile and documents now. We will email you with a decision.'],
    approved: ['You are approved as a tutor', 'Your documents were accepted. Open your dashboard to create your first course. <p><a class="btn" href="#/dash">Open the dashboard</a></p>'],
    suspended: ['Your tutor access is suspended', 'Your courses are hidden while access is suspended. Contact support if you think this is a mistake.']
  }[st];
  app.innerHTML = `<section class="wiz"><h1>Tutor application</h1><div class="status s-${st}"><span class="pill">${STATUS_LABEL[st]}</span><h2>${body[0]}</h2><p>${body[1]}</p>
    ${st === 'suspended' && a.decision_note ? `<p><b>Reason given:</b> ${esc(a.decision_note)}</p>` : ''}</div></section>`;
}

function wizard() {
  const a = TW.a;
  if (TW.step < 2 || TW.step > 5) TW.step = 2;
  const banner = a.status === 'rejected' ? `<div class="status s-rejected"><span class="pill">Not approved yet</span><p><b>Reviewer’s note:</b> ${esc(a.decision_note || '')}</p><p>Fix what the note mentions, then submit again on the last step.</p></div>` : '';
  app.innerHTML = `<section class="wiz"><h1>Tutor application</h1>${stepper(TW.step)}${banner}<div id="stepBody"></div></section>`;
  [null, null, stepProfile, stepDocs, stepPay, stepReview][TW.step]();
}
const goStep = n => { TW.step = n; wizard(); window.scrollTo(0, 0); };

function stepProfile() {
  const a = TW.a, p = a.profile, t = p.teaching || {}, o = a.options;
  $('#stepBody').innerHTML = `<form id="pf" class="card-form" novalidate>
    <h2>Personal information</h2>
    <p class="muted">${esc(p.first_name)} ${esc(p.last_name)} · ${esc(p.phone || '')} · @${esc(a.username || '')}</p>
    <div class="two">${fld('p_country', 'Country of residence', sel('p_country', o.countries, p.country))}${fld('p_city', 'State / city', inp('p_city', p.state_city, 'maxlength="80"'))}</div>
    <div class="two">${fld('p_dob', 'Date of birth (optional)', inp('p_dob', p.dob, 'type="date"'))}${fld('p_gender', 'Gender (optional)', sel('p_gender', o.genders, p.gender, 'Prefer not to choose'))}</div>
    <h2>Professional information</h2>
    <div class="two">${fld('p_title', 'Professional title', inp('p_title', p.title, 'maxlength="100"'))}${fld('p_occ', 'Current occupation', inp('p_occ', p.occupation, 'maxlength="100"'))}</div>
    <div class="fld"><label>Area of expertise (choose up to 5)</label>${checks('expertise', o.expertise, p.expertise)}</div>
    <div class="two">${fld('p_years', 'Years of experience', sel('p_years', YEARS, p.experience_years === null ? '' : String(p.experience_years)))}${fld('p_qual', 'Highest educational qualification', sel('p_qual', o.qualifications, p.qualification_level))}</div>
    ${fld('p_bio', 'Professional biography', area('p_bio', p.bio, 5), 'At least 50 characters. Learners will see this.')}
    <div class="two">${fld('p_inst', 'Institution attended (optional)', inp('p_inst', p.institution, 'maxlength="100"'))}${fld('p_study', 'Course of study (optional)', inp('p_study', p.study_course, 'maxlength="100"'))}</div>
    <div class="two">${fld('p_li', 'LinkedIn profile (optional)', inp('p_li', p.linkedin, 'type="url" maxlength="300" placeholder="https://www.linkedin.com/in/…"'))}${fld('p_web', 'Personal website (optional)', inp('p_web', p.website, 'type="url" maxlength="300" placeholder="https://"'))}</div>
    <h2>Teaching and course information</h2>
    <div class="fld"><label>Subjects you want to teach (up to 5)</label>${checks('subjects', o.expertise, t.subjects || [])}</div>
    ${fld('c_title', 'Title of the first course you want to create', inp('c_title', t.course_title, 'maxlength="100"'))}
    ${fld('c_desc', 'Course description', area('c_desc', t.course_description, 4))}
    ${fld('c_obj', 'Course objectives', area('c_obj', t.course_objectives, 3, 1000), 'What will learners be able to do afterwards?')}
    ${fld('c_aud', 'Target audience', inp('c_aud', t.audience, 'maxlength="300"'))}
    <div class="two">${fld('c_level', 'Student skill level', sel('c_level', o.levels, t.skill_level))}${fld('c_lang', 'Preferred teaching language', sel('c_lang', o.languages, t.language))}</div>
    ${fld('p_exp', 'Teaching experience', area('p_exp', p.experience_text, 3, 1000))}
    ${fld('c_meth', 'Teaching methodology', area('c_meth', t.methodology, 3, 1000), 'How do you teach? Stories, demonstrations, exercises…')}
    <div class="fld"><label>Course delivery format</label>${checks('formats', o.formats, t.formats || [])}</div>
    ${fld('c_vid', 'Sample teaching video link (optional)', inp('c_vid', t.sample_video_url, 'type="url" maxlength="300" placeholder="https://"'))}
    <div id="pErr" class="err" role="alert"></div>
    <button class="btn" type="submit">Save and continue</button></form>`;
  $('#pf').onsubmit = async e => {
    e.preventDefault();
    const b = { country: val('p_country'), state_city: val('p_city'), dob: val('p_dob'), gender: val('p_gender'), title: val('p_title'), occupation: val('p_occ'),
      expertise: checked('expertise'), experience_years: val('p_years'), qualification_level: val('p_qual'), bio: val('p_bio'), institution: val('p_inst'), study_course: val('p_study'),
      linkedin: val('p_li'), website: val('p_web'), experience_text: val('p_exp'), subjects: checked('subjects'), course_title: val('c_title'), course_description: val('c_desc'),
      course_objectives: val('c_obj'), audience: val('c_aud'), skill_level: val('c_level'), language: val('c_lang'), methodology: val('c_meth'), formats: checked('formats'), sample_video_url: val('c_vid') };
    const r = await api('PUT', '/api/tutor/profile', b);
    if (!r.ok) { $('#pErr').textContent = r.data.error || 'Could not save.'; $('#pErr').scrollIntoView({ block: 'center' }); return; }
    await refreshApp(); goStep(3);
  };
}
async function refreshApp() { const r = await api('GET', '/api/tutor/application'); if (r.ok) TW.a = r.data; }

const b64 = f => new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(String(fr.result).split(',')[1]); fr.onerror = rej; fr.readAsDataURL(f); });
function stepDocs() {
  const a = TW.a;
  const slots = [['id_document', 'Government-issued identification', 'Passport, national ID, driver’s licence or voter’s card. JPG, PNG or PDF, up to 3 MB.', 1, true],
    ['photo', 'Profile photograph', 'A clear photo of your face. JPG or PNG.', 1, true],
    ['credentials', 'Professional or academic certificates', 'Where applicable. Up to 3 files.', 3, false],
    ['cv', 'CV / résumé (optional)', 'One file.', 1, false],
    ['experience_proof', 'Proof of professional experience (where necessary)', 'For example an employer letter or a portfolio. Up to 2 files.', 2, false]];
  $('#stepBody').innerHTML = `<div class="card-form"><h2>Verification documents</h2>
    <p class="muted">These are stored privately. Only School of Life administrators reviewing your application can open them. You need an identity document and a photo, plus at least one certificate, CV or proof of experience. A teaching licence is not required.</p>
    ${slots.map(([k, label, hint, max, req]) => {
      const mine = a.files.filter(f => f.kind === k);
      return `<div class="doc"><b>${label}${req ? ' <span class="req">required</span>' : ''}</b><small class="muted">${hint}</small>
        <ul>${mine.map(f => `<li>${esc(f.name)} <span class="muted">(${Math.round(f.size / 1024)} KB)</span> <button class="link rm" data-id="${f.id}">Remove</button></li>`).join('')}</ul>
        ${mine.length < max || max === 1 ? `<input type="file" class="up" data-kind="${k}" accept="${k === 'photo' ? 'image/png,image/jpeg' : 'image/png,image/jpeg,application/pdf'}">` : '<small class="muted">Limit reached. Remove a file to add another.</small>'}</div>`;
    }).join('')}
    <div id="dErr" class="err" role="alert"></div>
    <div class="row"><button class="btn alt" id="back">Back</button><button class="btn" id="next">Continue</button></div></div>`;
  $('#back').onclick = () => goStep(2); $('#next').onclick = () => goStep(4);
  document.querySelectorAll('.up').forEach(i => i.onchange = async () => {
    const f = i.files[0]; if (!f) return;
    if (f.size > 3_000_000) { $('#dErr').textContent = 'That file is over 3 MB.'; i.value = ''; return; }
    $('#dErr').textContent = 'Uploading…';
    const r = await api('POST', '/api/tutor/upload', { kind: i.dataset.kind, filename: f.name, data: await b64(f) });
    if (!r.ok) { $('#dErr').textContent = r.data.error || 'Upload failed.'; i.value = ''; return; }
    await refreshApp(); stepDocs();
  });
  document.querySelectorAll('.rm').forEach(b => b.onclick = async () => { const r = await api('DELETE', '/api/tutor/file', { id: +b.dataset.id }); if (!r.ok) { $('#dErr').textContent = r.data.error || 'Could not remove.'; return; } await refreshApp(); stepDocs(); });
}

function stepPay() {
  const a = TW.a, p = a.payout, o = a.options;
  $('#stepBody').innerHTML = `<form id="payf" class="card-form" novalidate><h2>Payment details</h2>
    <p class="muted">So we can pay you when your courses earn money. Your account number is encrypted, never shown on your public profile, and only an administrator can reveal it (each reveal is logged).</p>
    <div class="two">${fld('y_method', 'Payment method', sel('y_method', o.pay_methods, p.pay_method))}${fld('y_country', 'Country of the account', sel('y_country', o.countries, p.pay_country))}</div>
    <div class="two">${fld('y_bank', 'Bank name', sel('y_bank', o.banks, p.bank_name))}${fld('y_cur', 'Preferred payout currency', sel('y_cur', o.currencies, p.pay_currency))}</div>
    ${fld('y_name', 'Account holder’s name', inp('y_name', p.account_name, 'maxlength="80" autocomplete="off"'))}
    ${fld('y_num', 'Bank account number', inp('y_num', '', 'inputmode="numeric" maxlength="24" autocomplete="off"'), p.account_last4 ? `On file: ending ${esc(p.account_last4)}. Enter the number again to save changes.` : '6 to 20 digits')}
    <div class="two">${fld('y_pref', 'When should we pay you?', sel('y_pref', o.payout_prefs, p.payout_pref))}${fld('y_tax', 'Tax information (optional)', inp('y_tax', p.tax_info, 'maxlength="60"'), 'For example a tax ID number, if you have one')}</div>
    <div id="yErr" class="err" role="alert"></div>
    <div class="row"><button type="button" class="btn alt" id="back">Back</button><button class="btn" type="submit">Save and continue</button></div></form>`;
  $('#back').onclick = () => goStep(3);
  $('#payf').onsubmit = async e => {
    e.preventDefault();
    const r = await api('PUT', '/api/tutor/payout', { pay_method: val('y_method'), pay_country: val('y_country'), bank_name: val('y_bank'), pay_currency: val('y_cur'), account_name: val('y_name'), account_number: val('y_num'), payout_pref: val('y_pref'), tax_info: val('y_tax') });
    if (!r.ok) { $('#yErr').textContent = r.data.error || 'Could not save.'; return; }
    await refreshApp(); goStep(5);
  };
}

function stepReview() {
  const a = TW.a, gaps = a.gaps;
  $('#stepBody').innerHTML = `<form id="rvf" class="card-form" novalidate><h2>Review and submit</h2>
    ${gaps.length ? `<div class="status s-rejected"><p><b>Still needed:</b> ${gaps.map(esc).join(', ')}.</p></div>` : '<div class="status s-approved"><p>Everything required is filled in.</p></div>'}
    <p class="muted">The agreement texts below are <b>drafts</b> and have not yet been reviewed by a lawyer.</p>
    ${a.options.consents.map(k => `<div class="agree"><label><input type="checkbox" data-c="${k}"> I accept the <b>${AGREEMENTS[k][0]}</b></label><details><summary>Read it</summary><p>${AGREEMENTS[k][1]}</p></details></div>`).join('')}
    <div id="rErr" class="err" role="alert"></div>
    <div class="row"><button type="button" class="btn alt" id="back">Back</button><button class="btn" type="submit"${gaps.length ? ' disabled' : ''}>Submit application</button></div></form>`;
  $('#back').onclick = () => goStep(4);
  $('#rvf').onsubmit = async e => {
    e.preventDefault();
    const consents = {}; document.querySelectorAll('[data-c]').forEach(c => consents[c.dataset.c] = c.checked);
    const r = await api('POST', '/api/tutor/submit', { consents });
    if (!r.ok) { $('#rErr').textContent = r.data.error || 'Could not submit.'; return; }
    S.tutorStatus = 'pending'; await refreshApp(); statusPanel(); window.scrollTo(0, 0);
  };
}

/* --- administrator console --- */
const ADMIN_TABS = ['pending', 'under_review', 'approved', 'rejected', 'suspended'];
async function adminPage(id) {
  if (!S.user) { app.innerHTML = '<div class="empty"><h2>Administrators only</h2><button class="btn" id="ai">Sign in</button></div>'; $('#ai').onclick = () => requireUser(() => route()); return; }
  if (S.role !== 'admin') { app.innerHTML = '<div class="empty"><h2>Administrators only</h2><p>This page is not available for your account.</p></div>'; return; }
  if (id) return adminDetail(+id);
  const tab = ADMIN_TABS.includes(adminPage.tab) ? adminPage.tab : 'pending';
  app.innerHTML = `<section class="wiz wide"><h1>Tutor applications</h1><p><b>Tutor applications</b> · <a href="#/admin/courses">Courses</a> · <a href="#/admin/payouts">Payouts</a> · <a href="#/admin/certs">Certificates</a></p><div class="tabs2 admintabs">${ADMIN_TABS.map(t => `<button type="button" data-t="${t}" class="${t === tab ? 'on' : ''}">${STATUS_LABEL[t]}</button>`).join('')}</div><div id="adList"><p class="muted">Loading…</p></div></section>`;
  document.querySelectorAll('[data-t]').forEach(b => b.onclick = () => { adminPage.tab = b.dataset.t; adminPage(); });
  const r = await api('GET', '/api/admin/tutors?status=' + tab);
  if (!r.ok) { $('#adList').innerHTML = `<p class="err">${esc(r.data.error || 'Could not load.')}</p>`; return; }
  $('#adList').innerHTML = r.data.tutors.length ? `<table class="tbl"><thead><tr><th>Name</th><th>Email</th><th>Title</th><th>Submitted</th><th></th></tr></thead><tbody>${r.data.tutors.map(t =>
    `<tr><td>${esc(t.name)}</td><td>${esc(t.email)}</td><td>${esc(t.title || '—')}</td><td>${when(t.submitted_at)}</td><td><a class="btn sm" href="#/admin/${t.user_id}">Open</a></td></tr>`).join('')}</tbody></table>` : `<div class="empty"><p>No applications here.</p></div>`;
}

async function adminDownload(fid, name) {
  const headers = { 'X-Requested-With': 'sol' };
  if (APP) { headers['X-Client'] = 'app'; const t = tokenStore.get(); if (t) headers.Authorization = 'Bearer ' + t; }
  const r = await fetch(BASE + '/api/admin/file?id=' + fid, { headers, credentials: APP ? 'omit' : 'same-origin' });
  if (!r.ok) return alert('Could not download that file.');
  const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

async function adminDetail(uid) {
  app.innerHTML = '<div class="empty"><h2>Loading…</h2></div>';
  const r = await api('GET', '/api/admin/tutors/' + uid);
  if (!r.ok) { app.innerHTML = `<div class="empty"><h2>${esc(r.data.error || 'Not found')}</h2><a class="btn" href="#/admin">Back</a></div>`; return; }
  const d = r.data, p = d.profile, t = p.teaching || {};
  const row = (k, v) => `<tr><th>${k}</th><td>${v === null || v === undefined || v === '' ? '—' : esc(v)}</td></tr>`;
  const list = x => (x || []).join(', ');
  const acts = { pending: ['start_review', 'approve', 'reject'], under_review: ['approve', 'reject'], approved: ['suspend'], suspended: ['reinstate'], rejected: [], draft: [] }[d.status];
  const lbl = { start_review: 'Start review', approve: 'Approve', reject: 'Reject', suspend: 'Suspend', reinstate: 'Reinstate' };
  app.innerHTML = `<section class="wiz wide"><a href="#/admin">← All applications</a>
    <h1>${esc(d.name)} <span class="pill s-${d.status}">${STATUS_LABEL[d.status]}</span></h1>
    <div class="cols"><div>
      <h2>Personal</h2><table class="tbl kv">${row('Email', d.email)}${row('Username', d.username)}${row('Phone', p.phone)}${row('Country', p.country)}${row('State / city', p.state_city)}${row('Date of birth', p.dob)}${row('Gender', p.gender)}</table>
      <h2>Professional</h2><table class="tbl kv">${row('Title', p.title)}${row('Occupation', p.occupation)}${row('Expertise', list(p.expertise))}${row('Years of experience', p.experience_years)}${row('Qualification', p.qualification_level)}${row('Institution', p.institution)}${row('Course of study', p.study_course)}${row('LinkedIn', p.linkedin)}${row('Website', p.website)}${row('Biography', p.bio)}${row('Teaching experience', p.experience_text)}</table>
      <h2>Teaching</h2><table class="tbl kv">${row('Subjects', list(t.subjects))}${row('Course title', t.course_title)}${row('Description', t.course_description)}${row('Objectives', t.course_objectives)}${row('Audience', t.audience)}${row('Level', t.skill_level)}${row('Language', t.language)}${row('Methodology', t.methodology)}${row('Formats', list(t.formats))}${row('Sample video', t.sample_video_url)}</table>
    </div><div>
      <h2>Documents</h2>${d.files.length ? `<ul class="docs">${d.files.map(f => `<li><b>${esc(f.kind.replace('_', ' '))}</b>: ${esc(f.name)} <button class="btn sm alt dl" data-id="${f.id}" data-name="${esc(f.name)}">Download</button></li>`).join('')}</ul><p class="muted">Documents download to your device; they are never displayed in the page. Each download is logged.</p>` : '<p class="muted">None uploaded.</p>'}
      <h2>Payment</h2><table class="tbl kv">${row('Method', d.pay_method)}${row('Bank', d.bank_name)}${row('Account holder', d.account_name)}${row('Account number', d.account_last4 ? '•••• ' + d.account_last4 : '')}${row('Country', d.pay_country)}${row('Currency', d.pay_currency)}${row('Payout', d.payout_pref)}${row('Tax information', d.tax_info)}</table>
      ${d.account_last4 ? '<button class="btn sm alt" id="reveal">Reveal full account number (logged)</button> <span id="revOut"></span>' : ''}
      <h2>Agreements</h2><p>${Object.keys(d.consents).length ? Object.keys(d.consents).map(esc).join(', ') + ` accepted ${when(d.agreed_at)} (version ${esc(d.agreement_version)})` : 'Not yet accepted.'}</p>
      <h2>Decision</h2>${d.decision_note ? `<p><b>Last note:</b> ${esc(d.decision_note)}</p>` : ''}
      ${acts.length ? `<label class="fld" for="note"><span>Note to the tutor (required to reject or suspend)</span><textarea id="note" rows="3" maxlength="1000"></textarea></label><div id="dcErr" class="err" role="alert"></div><div class="row">${acts.map(x => `<button class="btn ${x === 'reject' || x === 'suspend' ? 'danger' : ''}" data-a="${x}">${lbl[x]}</button>`).join('')}</div>` : '<p class="muted">No actions available in this status.</p>'}
    </div></div></section>`;
  document.querySelectorAll('.dl').forEach(b => b.onclick = () => adminDownload(b.dataset.id, b.dataset.name));
  const rv = $('#reveal'); if (rv) rv.onclick = async () => { const x = await api('POST', `/api/admin/tutors/${uid}/reveal`, {}); $('#revOut').textContent = x.ok ? x.data.account_number : (x.data.error || 'Failed'); rv.disabled = true; };
  document.querySelectorAll('[data-a]').forEach(b => b.onclick = async () => {
    const x = await api('POST', `/api/admin/tutors/${uid}/decision`, { decision: b.dataset.a, note: $('#note').value.trim() });
    if (!x.ok) { $('#dcErr').textContent = x.data.error || 'Failed.'; return; }
    adminDetail(uid);
  });
}

/* ---------- instructor dashboard, course builder, tutor courses for learners ---------- */
const authHeaders = () => { const h = { 'X-Requested-With': 'sol' }; if (APP) { h['X-Client'] = 'app'; const t = tokenStore.get(); if (t) h.Authorization = 'Bearer ' + t; } return h; };
const authFetch = path => fetch(BASE + path, { headers: authHeaders(), credentials: APP ? 'omit' : 'same-origin' });
async function saveBlob(path, name) {
  const r = await authFetch(path); if (!r.ok) return alert('Could not download that file.');
  const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
const thumbImg = (cid, cls = 'tthumb') => `<img class="${cls}" alt="" data-thumb="${cid}">`;
function loadThumbs(root = app) {   // images come through fetch so the sign-in token (needed in the phone apps) is sent
  root.querySelectorAll('img[data-thumb]').forEach(async i => { const r = await authFetch(`/api/catalog/${i.dataset.thumb}/thumb`); if (r.ok) i.src = URL.createObjectURL(await r.blob()); else i.classList.add('nothumb'); });
}
const naira = k => k ? '₦' + (k / 100).toLocaleString() : 'Free';
const CSTATUS = { draft: 'Draft', in_review: 'In review', approved: 'Published', rejected: 'Changes requested' };
const cpill = s => `<span class="pill s-${s}">${CSTATUS[s] || s}</span>`;
const stars = r => r ? '★ ' + Number(r).toFixed(1) : 'No ratings yet';
const fileB64 = f => new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(String(fr.result).split(',')[1]); fr.onerror = rej; fr.readAsDataURL(f); });

/* --- dashboard shell --- */
const DASH = [['courses', 'My Courses'], ['students', 'My Students'], ['content', 'Course Content'], ['analytics', 'Analytics'], ['earnings', 'Earnings'], ['discussions', 'Discussions'], ['assignments', 'Assignments'], ['settings', 'Settings']];
async function dashPage(sec, id) {
  if (!S.user) { app.innerHTML = '<div class="empty"><h2>Sign in to open your dashboard</h2><button class="btn" id="di">Sign in</button></div>'; $('#di').onclick = () => requireUser(() => route()); return; }
  if (S.role !== 'instructor') { app.innerHTML = '<div class="empty"><h2>The dashboard is for tutors</h2><a class="btn" href="#/join">Become a tutor</a></div>'; return; }
  if (S.tutorStatus !== 'approved') { app.innerHTML = '<div class="empty"><h2>Your tutor account is not approved yet</h2><p>You can open your dashboard once an administrator approves your application.</p><a class="btn" href="#/teach">View my application</a></div>'; return; }
  if (sec === 'course') return builderPage(+id);
  sec = DASH.some(d => d[0] === sec) ? sec : 'courses';
  app.innerHTML = `<div class="dash"><nav class="dnav" aria-label="Dashboard">${DASH.map(([k, l]) => `<a href="#/dash/${k}" class="${k === sec ? 'on' : ''}">${l}</a>`).join('')}</nav><div id="dbody" class="dbody"><p class="muted">Loading…</p></div></div>`;
  const body = $('#dbody');
  if (sec === 'students') {
    const r = await api('GET', '/api/instructor/students');
    body.innerHTML = `<h1>My Students</h1>${r.data.students && r.data.students.length ? `<table class="tbl"><thead><tr><th>Learner</th><th>Course</th><th>Enrolled</th></tr></thead><tbody>${r.data.students.map(s => `<tr><td>${esc(s.name)}</td><td>${esc(s.course)}</td><td>${when(s.enrolled_at)}</td></tr>`).join('')}</tbody></table><p class="muted">Learners’ email addresses are not shared with tutors.</p>` : '<div class="empty"><p>No one has enrolled yet. Learners can enrol once a course is published.</p></div>'}`;
  } else if (sec === 'courses' || sec === 'content') {
    const r = await api('GET', '/api/instructor/courses');
    const list = r.data.courses || [];
    body.innerHTML = `<h1>${sec === 'courses' ? 'My Courses' : 'Course Content'}</h1>
      ${sec === 'content' ? '<p class="muted">Pick a course to edit its modules, video lessons, resources and quizzes.</p>' : ''}
      <form id="newc" class="inline-form"><input id="nc" maxlength="100" placeholder="Title of a new course" aria-label="Course title"><button class="btn">Create course</button></form><div id="ncErr" class="err" role="alert"></div>
      ${list.length ? `<div class="clist">${list.map(c => `<div class="crow">${c.has_thumb ? thumbImg(c.id) : '<div class="tthumb nothumb"></div>'}<div class="cinfo"><b>${esc(c.title)}</b><div class="muted">${cpill(c.status)} · ${naira(c.price_kobo)} · updated ${when(c.updated)}</div>${c.status === 'rejected' && c.review_note ? `<div class="err">Reviewer: ${esc(c.review_note)}</div>` : ''}</div><a class="btn sm" href="#/dash/course/${c.id}">${sec === 'courses' ? 'Edit' : 'Open builder'}</a></div>`).join('')}</div>` : '<div class="empty"><p>You have not created a course yet.</p></div>'}`;
    loadThumbs(body);
    $('#newc').onsubmit = async e => { e.preventDefault(); const x = await api('POST', '/api/instructor/courses', { title: $('#nc').value.trim() }); if (!x.ok) { $('#ncErr').textContent = x.data.error || 'Could not create.'; return; } location.hash = '#/dash/course/' + x.data.id; };
  } else if (sec === 'analytics' || sec === 'earnings' || sec === 'settings') {
    const r = await api('GET', '/api/instructor/summary'), s = r.data;
    if (!r.ok) { body.innerHTML = `<p class="err">${esc(s.error || 'Could not load.')}</p>`; return; }
    if (sec === 'analytics') {
      const by = s.courses_by_status;
      body.innerHTML = `<h1>Analytics</h1><div class="stats"><div><b>${s.enrollments}</b>enrolments</div><div><b>${s.rating ? Number(s.rating).toFixed(1) : '—'}</b>average rating (${s.reviews} reviews)</div><div><b>${by.approved || 0}</b>published courses</div><div><b>${(by.draft || 0) + (by.rejected || 0) + (by.in_review || 0)}</b>not published</div></div>
        ${s.per_course.length ? `<table class="tbl"><thead><tr><th>Course</th><th>Status</th><th>Enrolments</th><th>Rating</th></tr></thead><tbody>${s.per_course.map(c => `<tr><td>${esc(c.title)}</td><td>${cpill(c.status)}</td><td>${c.enrollments}</td><td>${stars(c.rating)}</td></tr>`).join('')}</tbody></table>` : ''}
        <p class="muted">Enrolments and ratings only. Page views, completion rates and watch time are not tracked yet.</p>`;
    } else if (sec === 'earnings') {
      const e = s.earnings;
      const dt = t => t ? new Date(t * 1000).toLocaleDateString() : '';
      body.innerHTML = `<h1>Earnings</h1>${e.payments_enabled ? '' : '<div class="status s-pending"><span class="pill">Payments not switched on</span><p>Learners cannot buy courses until the payment key is added to the server.</p></div>'}
        <div class="stats"><div><b>${naira(e.earned_kobo) === 'Free' ? '₦0' : naira(e.earned_kobo)}</b>earned (${e.share_percent}% of each sale)</div><div><b>${naira(e.paid_out_kobo) === 'Free' ? '₦0' : naira(e.paid_out_kobo)}</b>paid out to you</div><div><b>${naira(e.available_kobo) === 'Free' ? '₦0' : naira(e.available_kobo)}</b>waiting to be paid</div></div>
        <h2>Sales</h2>${e.sales.length ? `<table class="tbl"><thead><tr><th>Date</th><th>Course</th><th>Learner</th><th>Sale</th><th>Your share</th></tr></thead><tbody>${e.sales.map(x => `<tr><td>${dt(x.paid_at)}</td><td>${esc(x.course_title)}</td><td>${esc((x.buyer || 'Former learner').split(' ')[0])}</td><td>${naira(x.amount_kobo)}</td><td>${naira(x.tutor_share_kobo)}</td></tr>`).join('')}</tbody></table>` : '<p class="muted">No sales yet.</p>'}
        <h2>Payouts</h2>${e.payouts.length ? `<table class="tbl"><thead><tr><th>Date</th><th>Amount</th><th>Reference</th></tr></thead><tbody>${e.payouts.map(x => `<tr><td>${dt(x.paid_at)}</td><td>${naira(x.amount_kobo)}</td><td>${esc(x.reference)}</td></tr>`).join('')}</tbody></table>` : '<p class="muted">No payouts yet.</p>'}
        <p>Paid to: ${e.bank_name ? `${esc(e.bank_name)} account ending ${esc(e.account_last4)} · ${esc(e.currency)} · ${esc(e.payout_pref || '')}` : 'no payout details on file'}.</p>
        <p class="muted">An administrator sends your balance by bank transfer and records it here. Payment-processor fees are not deducted from your share. The split shown is a placeholder until the Revenue Sharing Agreement is finalised.</p>`;
    } else {
      body.innerHTML = `<h1>Settings</h1><table class="tbl kv"><tr><th>Name</th><td>${esc(s.settings.name)}</td></tr><tr><th>Email</th><td>${esc(s.settings.email)}</td></tr><tr><th>Professional title</th><td>${esc(s.settings.title || '—')}</td></tr><tr><th>Country</th><td>${esc(s.settings.country || '—')}</td></tr></table>
        <p class="muted">Editing your profile or payout details after approval is not built yet. To change them, contact support.</p><p><a href="#/my">Delete my account</a> is on the My Learning page.</p>`;
    }
  } else if (sec === 'discussions') {
    body.innerHTML = '<h1>Discussions</h1><div class="empty"><h2>Not built yet</h2><p>Learner questions and course discussions are planned but do not exist yet.</p></div>';
  } else if (sec === 'assignments') {
    const r = await api('GET', '/api/instructor/courses'); const out = [];
    for (const c of r.data.courses || []) { const x = await api('GET', '/api/instructor/courses/' + c.id); if (x.ok) out.push(x.data.course); }
    body.innerHTML = `<h1>Assignments</h1>${out.some(c => c.assignments.length) ? out.filter(c => c.assignments.length).map(c => `<h2>${esc(c.title)}</h2><ul>${c.assignments.map(a => `<li><b>${esc(a.title)}</b> (${a.max_points} points)<br><span class="muted">${esc(a.instructions)}</span></li>`).join('')}</ul><a class="btn sm alt" href="#/dash/course/${c.id}">Edit in builder</a>`).join('') : '<div class="empty"><p>No assignments yet. Add them from a course in the builder.</p></div>'}<p class="muted">You can write assignments now. Learners submitting work and you grading it is not built yet.</p>`;
  }
}

/* --- course builder --- */
let CB = { tab: 'details', c: null, edit: null };
async function builderPage(id) {
  if (CB.id !== id) CB = { tab: 'details', c: null, edit: null, id };
  app.innerHTML = '<div class="empty"><h2>Loading…</h2></div>';
  const r = await api('GET', '/api/instructor/courses/' + id);
  if (!r.ok) { app.innerHTML = `<div class="empty"><h2>${esc(r.data.error || 'Not found')}</h2><a class="btn" href="#/dash/courses">Back</a></div>`; return; }
  CB.c = r.data.course; CB.gaps = r.data.gaps; CB.opts = r.data.options; builderDraw();
}
const refreshBuilder = () => builderPage(CB.id);
function builderDraw() {
  const c = CB.c, locked = c.status === 'in_review' || c.status === 'approved';
  const tabs = [['details', 'Details'], ['curriculum', 'Curriculum'], ['resources', 'Resources'], ['quizzes', 'Quizzes'], ['assignments', 'Assignments'], ['publish', 'Publish']];
  app.innerHTML = `<section class="wiz wide"><a href="#/dash/courses">← My courses</a><h1>${esc(c.title)} ${cpill(c.status)}</h1>
    ${c.status === 'rejected' && c.review_note ? `<div class="status s-rejected"><p><b>Reviewer’s note:</b> ${esc(c.review_note)}</p></div>` : ''}
    ${locked ? `<div class="status s-pending"><p>${c.status === 'in_review' ? 'This course is being reviewed.' : 'This course is published.'} It is locked for editing. <button class="btn sm alt" id="wd">Withdraw to edit</button></p></div>` : ''}
    <div class="tabs2 admintabs">${tabs.map(([k, l]) => `<button type="button" data-tab="${k}" class="${CB.tab === k ? 'on' : ''}">${l}</button>`).join('')}</div><div id="tabBody"></div></section>`;
  document.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { CB.tab = b.dataset.tab; CB.edit = null; builderDraw(); });
  const wd = $('#wd'); if (wd) wd.onclick = async () => { const x = await api('POST', `/api/instructor/courses/${c.id}/withdraw`, {}); if (!x.ok) return alert(x.data.error); refreshBuilder(); };
  ({ details: tabDetails, curriculum: tabCurriculum, resources: tabResources, quizzes: tabQuizzes, assignments: tabAssignments, publish: tabPublish })[CB.tab](locked);
}
const ro = locked => locked ? ' disabled' : '';

function tabDetails(locked) {
  const c = CB.c, o = CB.opts;
  $('#tabBody').innerHTML = `<form id="df" class="card-form" novalidate>
    ${fld('d_title', 'Course title', inp('d_title', c.title, 'maxlength="100"' + ro(locked)))}
    <div class="two">${fld('d_cat', 'Category', `<select id="d_cat"${ro(locked)}>${optHtml(o.categories, c.category)}</select>`)}${fld('d_level', 'Difficulty', `<select id="d_level"${ro(locked)}>${optHtml(o.levels, c.level)}</select>`)}</div>
    ${fld('d_desc', 'Description', `<textarea id="d_desc" rows="5" maxlength="3000"${ro(locked)}>${esc(c.description || '')}</textarea>`, 'At least 50 characters. This is what learners read before they enrol.')}
    ${fld('d_obj', 'Learning objectives', `<textarea id="d_obj" rows="4"${ro(locked)}>${esc(c.objectives.join('\n'))}</textarea>`, 'One per line, up to 10. What will learners be able to do?')}
    <div class="two">${fld('d_dur', 'Total duration (minutes)', inp('d_dur', c.duration_minutes || '', 'type="number" min="1" max="6000"' + ro(locked)))}${fld('d_price', 'Price in naira (0 = free)', inp('d_price', (c.price_kobo || 0) / 100, 'type="number" min="0" step="1"' + ro(locked)), 'Paid courses can be created now, but learners cannot buy them until payments are set up.')}</div>
    <label class="chkline"><input type="checkbox" id="d_cert"${c.certificate ? ' checked' : ''}${ro(locked)}> Offer a certificate of completion</label>
    <div class="fld"><label>Thumbnail</label>${c.has_thumb ? thumbImg(c.id, 'tthumb big') : '<p class="muted">No thumbnail yet.</p>'}<input type="file" id="d_thumb" accept="image/png,image/jpeg"${ro(locked)}><small class="muted">JPG or PNG, up to 3 MB.</small></div>
    <div id="dErr" class="err" role="alert"></div>${locked ? '' : '<button class="btn" type="submit">Save details</button> <button type="button" class="btn alt danger" id="delc">Delete course</button>'}</form>`;
  loadThumbs($('#tabBody'));
  if (locked) return;
  $('#d_thumb').onchange = async e => {
    const f = e.target.files[0]; if (!f) return; if (f.size > 3_000_000) { $('#dErr').textContent = 'That image is over 3 MB.'; return; }
    const x = await api('POST', `/api/instructor/courses/${c.id}/thumbnail`, { filename: f.name, data: await fileB64(f) });
    if (!x.ok) { $('#dErr').textContent = x.data.error || 'Upload failed.'; return; } refreshBuilder();
  };
  $('#delc').onclick = async () => { if (!confirm('Delete this course and everything in it? This cannot be undone.')) return; const x = await api('DELETE', `/api/instructor/courses/${c.id}`, {}); if (!x.ok) return alert(x.data.error); location.hash = '#/dash/courses'; };
  $('#df').onsubmit = async e => {
    e.preventDefault();
    const x = await api('PUT', `/api/instructor/courses/${c.id}`, { title: val('d_title'), category: val('d_cat'), level: val('d_level'), description: val('d_desc'),
      objectives: $('#d_obj').value.split('\n').map(s => s.trim()).filter(Boolean), duration_minutes: val('d_dur'), price_naira: val('d_price') || 0, certificate: $('#d_cert').checked });
    if (!x.ok) { $('#dErr').textContent = x.data.error || 'Could not save.'; return; } $('#dErr').textContent = ''; await refreshBuilder(); $('#tabBody').insertAdjacentHTML('afterbegin', '<div class="okmsg">Saved.</div>');
  };
}

function lessonForm(sid, l) {
  l = l || { kind: 'video' };
  return `<form class="lform card-form" data-sid="${sid}" data-lid="${l.id || ''}" novalidate>
    ${fld('l_title', 'Lesson title', inp('l_title', l.title, 'maxlength="120"'))}
    <div class="fld"><label>Type</label><label class="chkline"><input type="radio" name="l_kind" value="video"${l.kind === 'video' ? ' checked' : ''}> Video</label> <label class="chkline"><input type="radio" name="l_kind" value="text"${l.kind === 'text' ? ' checked' : ''}> Text</label></div>
    ${fld('l_url', 'Video link (YouTube or Vimeo)', inp('l_url', l.video_id ? (l.video_provider === 'vimeo' ? 'https://vimeo.com/' + l.video_id : 'https://www.youtube.com/watch?v=' + l.video_id) : '', 'type="url" placeholder="https://www.youtube.com/watch?v=…"'), 'Upload your video to YouTube (unlisted works) or Vimeo, then paste the link. Video files are not uploaded to School of Life.')}
    ${fld('l_text', 'Lesson text / notes', `<textarea id="l_text" rows="6" maxlength="20000">${esc(l.content_text || '')}</textarea>`, 'Required for text lessons. Optional notes for video lessons.')}
    ${fld('l_min', 'Minutes', inp('l_min', l.duration_minutes || '', 'type="number" min="0" max="600"'))}
    <div class="lErr err" role="alert"></div><button class="btn sm" type="submit">${l.id ? 'Save lesson' : 'Add lesson'}</button> <button type="button" class="btn sm alt lcancel">Cancel</button></form>`;
}
function tabCurriculum(locked) {
  const c = CB.c;
  $('#tabBody').innerHTML = `${c.sections.map((s, i) => `<div class="module card-form"><div class="mhead"><b>Module ${i + 1}: ${esc(s.title)}</b>${locked ? '' : ` <button class="link ren" data-s="${s.id}" data-t="${esc(s.title)}">Rename</button> <button class="link del-s" data-s="${s.id}">Delete</button>`}</div>
      <ul class="lessons">${s.lessons.map(l => `<li><span>${l.kind === 'video' ? '▶' : '📄'} ${esc(l.title)}${l.duration_minutes ? ` <span class="muted">· ${l.duration_minutes} min</span>` : ''}</span>${locked ? '' : ` <button class="link el" data-l="${l.id}">Edit</button> <button class="link dl-l" data-l="${l.id}">Delete</button>`}</li>`).join('') || '<li class="muted">No lessons yet.</li>'}</ul>
      ${locked ? '' : (CB.edit && CB.edit.sid === s.id ? lessonForm(s.id, CB.edit.lesson) : `<button class="btn sm alt al" data-s="${s.id}">+ Add lesson</button>`)}</div>`).join('') || '<div class="empty"><p>Add a module, then add lessons to it.</p></div>'}
    ${locked ? '' : '<form id="ms" class="inline-form"><input id="mt" maxlength="100" placeholder="New module title" aria-label="Module title"><button class="btn">Add module</button></form><div id="mErr" class="err" role="alert"></div>'}`;
  if (locked) return;
  const find = id => c.sections.flatMap(s => s.lessons).find(l => l.id == id);
  $('#ms').onsubmit = async e => { e.preventDefault(); const x = await api('POST', `/api/instructor/courses/${c.id}/sections`, { title: val('mt') }); if (!x.ok) { $('#mErr').textContent = x.data.error; return; } await refreshBuilder(); };
  document.querySelectorAll('.ren').forEach(b => b.onclick = async () => { const t = prompt('Module title', b.dataset.t); if (!t) return; const x = await api('PUT', `/api/instructor/sections/${b.dataset.s}`, { title: t }); if (!x.ok) return alert(x.data.error); refreshBuilder(); });
  document.querySelectorAll('.del-s').forEach(b => b.onclick = async () => { if (!confirm('Delete this module and its lessons?')) return; const x = await api('DELETE', `/api/instructor/sections/${b.dataset.s}`, {}); if (!x.ok) return alert(x.data.error); refreshBuilder(); });
  document.querySelectorAll('.dl-l').forEach(b => b.onclick = async () => { if (!confirm('Delete this lesson?')) return; const x = await api('DELETE', `/api/instructor/lessons/${b.dataset.l}`, {}); if (!x.ok) return alert(x.data.error); refreshBuilder(); });
  document.querySelectorAll('.al').forEach(b => b.onclick = () => { CB.edit = { sid: +b.dataset.s }; builderDraw(); });
  document.querySelectorAll('.el').forEach(b => b.onclick = () => { const l = find(b.dataset.l); CB.edit = { sid: c.sections.find(s => s.lessons.includes(l)).id, lesson: l }; builderDraw(); });
  document.querySelectorAll('.lcancel').forEach(b => b.onclick = () => { CB.edit = null; builderDraw(); });
  document.querySelectorAll('.lform').forEach(f => f.onsubmit = async e => {
    e.preventDefault(); const kind = f.querySelector('[name=l_kind]:checked').value;
    const body = { title: f.querySelector('#l_title').value.trim(), kind, video_url: f.querySelector('#l_url').value.trim(), content_text: f.querySelector('#l_text').value.trim(), duration_minutes: f.querySelector('#l_min').value || 0 };
    const x = f.dataset.lid ? await api('PUT', `/api/instructor/lessons/${f.dataset.lid}`, body) : await api('POST', `/api/instructor/sections/${f.dataset.sid}/lessons`, body);
    if (!x.ok) { f.querySelector('.lErr').textContent = x.data.error || 'Could not save.'; return; } CB.edit = null; refreshBuilder();
  });
}

function tabResources(locked) {
  const c = CB.c;
  $('#tabBody').innerHTML = `<div class="card-form"><h2>Learning resources</h2><p class="muted">PDFs, Word documents (.docx) and PowerPoint slides (.pptx), up to 6 MB each. Only enrolled learners can download them.</p>
    <ul>${c.resources.map(r => `<li>${esc(r.title)} <span class="muted">(${esc(r.name)}, ${Math.round(r.size / 1024)} KB)</span>${locked ? '' : ` <button class="link rr" data-r="${r.id}">Remove</button>`}</li>`).join('') || '<li class="muted">None yet.</li>'}</ul>
    ${locked ? '' : `<form id="rf2"><div class="two">${fld('r_title', 'Title', inp('r_title', '', 'maxlength="120"'))}${fld('r_file', 'File', '<input type="file" id="r_file" accept=".pdf,.docx,.pptx">')}</div><div id="rErr2" class="err" role="alert"></div><button class="btn sm">Upload</button></form>`}</div>`;
  if (locked) return;
  document.querySelectorAll('.rr').forEach(b => b.onclick = async () => { const x = await api('DELETE', `/api/instructor/resources/${b.dataset.r}`, {}); if (!x.ok) return alert(x.data.error); refreshBuilder(); });
  $('#rf2').onsubmit = async e => {
    e.preventDefault(); const f = $('#r_file').files[0]; if (!f) { $('#rErr2').textContent = 'Choose a file.'; return; }
    if (f.size > 6_000_000) { $('#rErr2').textContent = 'That file is over 6 MB.'; return; }
    $('#rErr2').textContent = 'Uploading…';
    const x = await api('POST', `/api/instructor/courses/${c.id}/resources`, { title: val('r_title') || f.name, filename: f.name, data: await fileB64(f) });
    if (!x.ok) { $('#rErr2').textContent = x.data.error || 'Upload failed.'; return; } refreshBuilder();
  };
}

function quizEditor(q) {
  q = q || { title: '', pass_mark: 70, questions: [{ prompt: '', options: ['', '', '', ''], answer: 0, feedback: '' }] };
  const qrow = (x, i) => `<div class="qrow" data-i="${i}"><b>Question ${i + 1}</b> <button type="button" class="link rmq">Remove</button>
    <input class="qp" placeholder="Question" maxlength="300" value="${esc(x.prompt)}">
    ${[0, 1, 2, 3].map(k => `<div class="opt"><input type="radio" name="ans${i}" value="${k}"${x.answer === k ? ' checked' : ''} aria-label="Correct answer ${k + 1}"><input class="qo" maxlength="150" placeholder="Answer option ${k + 1}" value="${esc(x.options[k] || '')}"></div>`).join('')}
    <input class="qf" placeholder="Feedback shown after answering (optional)" maxlength="300" value="${esc(x.feedback || '')}"></div>`;
  return `<form id="qf" class="card-form" data-id="${q.id || ''}" novalidate><h2>${q.id ? 'Edit quiz' : 'New quiz'}</h2>
    <div class="two">${fld('q_title', 'Quiz title', inp('q_title', q.title, 'maxlength="120"'))}${fld('q_pass', 'Pass mark (%)', inp('q_pass', q.pass_mark, 'type="number" min="1" max="100"'))}</div>
    <p class="muted">Select the round button next to the correct answer. Leave unused option boxes empty (at least 2 options).</p>
    <div id="qs">${q.questions.map(qrow).join('')}</div><button type="button" class="btn sm alt" id="addq">+ Add question</button>
    <div id="qErr" class="err" role="alert"></div><div class="row"><button class="btn">Save quiz</button><button type="button" class="btn alt" id="qcancel">Cancel</button></div></form>`;
}
function readQuiz() {
  const questions = [...document.querySelectorAll('.qrow')].map((r, i) => {
    const sel = r.querySelector('input[type=radio]:checked'), opts = [...r.querySelectorAll('.qo')].map(o => o.value.trim());
    const keep = []; let ans = -1;
    opts.forEach((o, k) => { if (o) { if (sel && +sel.value === k) ans = keep.length; keep.push(o); } });
    if (!sel || ans < 0) throw new Error(`Question ${i + 1}: select a correct answer that has text.`);
    return { prompt: r.querySelector('.qp').value.trim(), options: keep, answer: ans, feedback: r.querySelector('.qf').value.trim() };
  });
  return { title: val('q_title'), pass_mark: +val('q_pass') || 0, questions };
}
function tabQuizzes(locked) {
  const c = CB.c;
  if (CB.edit && CB.edit.quiz && !locked) {
    $('#tabBody').innerHTML = quizEditor(CB.edit.quiz.id ? CB.edit.quiz : CB.edit.quiz.blank ? null : CB.edit.quiz);
    const bind = () => document.querySelectorAll('.rmq').forEach(b => b.onclick = () => { if (document.querySelectorAll('.qrow').length > 1) { b.closest('.qrow').remove(); } });
    bind();
    $('#addq').onclick = () => { const n = document.querySelectorAll('.qrow').length; const t = document.createElement('div'); t.innerHTML = quizEditor({ title: '', pass_mark: 70, questions: Array.from({ length: n + 1 }, () => ({ prompt: '', options: ['', '', '', ''], answer: 0 })) }); $('#qs').appendChild(t.querySelectorAll('.qrow')[n]); bind(); };
    $('#qcancel').onclick = () => { CB.edit = null; builderDraw(); };
    $('#qf').onsubmit = async e => {
      e.preventDefault(); let body; try { body = readQuiz(); } catch (er) { $('#qErr').textContent = er.message; return; }
      const id = $('#qf').dataset.id, x = id ? await api('PUT', `/api/instructor/quizzes/${id}`, body) : await api('POST', `/api/instructor/courses/${c.id}/quizzes`, body);
      if (!x.ok) { $('#qErr').textContent = x.data.error || 'Could not save.'; return; } CB.edit = null; refreshBuilder();
    };
    return;
  }
  $('#tabBody').innerHTML = `<div class="card-form"><h2>Quizzes</h2><ul>${c.quizzes.map(z => `<li><b>${esc(z.title)}</b> <span class="muted">${z.questions.length} questions · pass at ${z.pass_mark}%</span>${locked ? '' : ` <button class="link eq" data-q="${z.id}">Edit</button> <button class="link dq" data-q="${z.id}">Delete</button>`}</li>`).join('') || '<li class="muted">None yet.</li>'}</ul>
    ${locked ? '' : '<button class="btn sm" id="nq">+ New quiz</button>'}<p class="muted">Quizzes are graded on the server and learners can retry as often as they like.</p></div>`;
  if (locked) return;
  $('#nq').onclick = () => { CB.edit = { quiz: { blank: true } }; builderDraw(); };
  document.querySelectorAll('.eq').forEach(b => b.onclick = () => { const z = c.quizzes.find(z => z.id == b.dataset.q); CB.edit = { quiz: { id: z.id, title: z.title, pass_mark: z.pass_mark, questions: z.questions.map(q => ({ prompt: q.prompt, options: q.options, answer: q.answer, feedback: q.feedback })) } }; builderDraw(); });
  document.querySelectorAll('.dq').forEach(b => b.onclick = async () => { if (!confirm('Delete this quiz?')) return; const x = await api('DELETE', `/api/instructor/quizzes/${b.dataset.q}`, {}); if (!x.ok) return alert(x.data.error); refreshBuilder(); });
}

function tabAssignments(locked) {
  const c = CB.c, e = (CB.edit && CB.edit.asg) || {};
  $('#tabBody').innerHTML = `<div class="card-form"><h2>Assignments</h2><ul>${c.assignments.map(a => `<li><b>${esc(a.title)}</b> <span class="muted">${a.max_points} points</span>${locked ? '' : ` <button class="link ea" data-a="${a.id}">Edit</button> <button class="link da" data-a="${a.id}">Delete</button>`}</li>`).join('') || '<li class="muted">None yet.</li>'}</ul>
    ${locked ? '' : `<form id="af" data-id="${e.id || ''}"><h3>${e.id ? 'Edit assignment' : 'New assignment'}</h3>${fld('a_title', 'Title', inp('a_title', e.title, 'maxlength="120"'))}${fld('a_ins', 'Instructions', `<textarea id="a_ins" rows="4" maxlength="3000">${esc(e.instructions || '')}</textarea>`)}${fld('a_pts', 'Points', inp('a_pts', e.max_points || 100, 'type="number" min="1" max="1000"'))}<div id="aErr" class="err" role="alert"></div><button class="btn sm">Save assignment</button></form>`}
    <p class="muted">Learners seeing the assignment is supported. Submitting and grading work is not built yet.</p></div>`;
  if (locked) return;
  document.querySelectorAll('.ea').forEach(b => b.onclick = () => { CB.edit = { asg: c.assignments.find(a => a.id == b.dataset.a) }; builderDraw(); });
  document.querySelectorAll('.da').forEach(b => b.onclick = async () => { if (!confirm('Delete this assignment?')) return; const x = await api('DELETE', `/api/instructor/assignments/${b.dataset.a}`, {}); if (!x.ok) return alert(x.data.error); refreshBuilder(); });
  $('#af').onsubmit = async ev => {
    ev.preventDefault(); const id = $('#af').dataset.id, body = { title: val('a_title'), instructions: val('a_ins'), max_points: val('a_pts') };
    const x = id ? await api('PUT', `/api/instructor/assignments/${id}`, body) : await api('POST', `/api/instructor/courses/${c.id}/assignments`, body);
    if (!x.ok) { $('#aErr').textContent = x.data.error || 'Could not save.'; return; } CB.edit = null; refreshBuilder();
  };
}

function tabPublish(locked) {
  const c = CB.c, g = CB.gaps;
  $('#tabBody').innerHTML = `<div class="card-form"><h2>Publish</h2>
    ${c.status === 'approved' ? '<div class="status s-approved"><p>This course is live. Learners can find it under “Tutor courses”.</p></div>' : c.status === 'in_review' ? '<div class="status s-pending"><p>Submitted. An administrator will review it and email you.</p></div>' : g.length ? `<div class="status s-rejected"><p><b>Before you can submit:</b></p><ul>${g.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>` : '<div class="status s-approved"><p>Everything required is filled in.</p></div>'}
    ${locked ? '' : `<div id="pubErr" class="err" role="alert"></div><button class="btn" id="sub"${g.length ? ' disabled' : ''}>Submit for review</button>`}
    <p class="muted">Publishing is separate from your tutor approval: every course is reviewed before learners can see it.</p>
    <p><a href="#/tc/${c.id}">Preview as a learner</a></p></div>`;
  const s = $('#sub'); if (s) s.onclick = async () => { const x = await api('POST', `/api/instructor/courses/${c.id}/submit`, {}); if (!x.ok) { $('#pubErr').textContent = x.data.error; return; } refreshBuilder(); };
}

/* --- admin: course review --- */
const ADMIN_CTABS = ['in_review', 'approved', 'rejected', 'draft'];
async function adminCourses(id) {
  if (!S.user || S.role !== 'admin') return adminPage();
  if (id) return adminCourse(+id);
  const tab = ADMIN_CTABS.includes(adminCourses.tab) ? adminCourses.tab : 'in_review';
  app.innerHTML = `<section class="wiz wide"><h1>Course review</h1><p><a href="#/admin">Tutor applications</a> · <b>Courses</b> · <a href="#/admin/payouts">Payouts</a></p><div class="tabs2 admintabs">${ADMIN_CTABS.map(t => `<button type="button" data-t="${t}" class="${t === tab ? 'on' : ''}">${CSTATUS[t]}</button>`).join('')}</div><div id="adList"><p class="muted">Loading…</p></div></section>`;
  document.querySelectorAll('[data-t]').forEach(b => b.onclick = () => { adminCourses.tab = b.dataset.t; adminCourses(); });
  const r = await api('GET', '/api/admin/courses?status=' + tab);
  $('#adList').innerHTML = r.ok && r.data.courses.length ? `<table class="tbl"><thead><tr><th>Course</th><th>Tutor</th><th>Price</th><th>Submitted</th><th></th></tr></thead><tbody>${r.data.courses.map(c => `<tr><td>${esc(c.title)}</td><td>${esc(c.tutor)}</td><td>${naira(c.price_kobo)}</td><td>${when(c.submitted_at)}</td><td><a class="btn sm" href="#/admin/course/${c.id}">Open</a></td></tr>`).join('')}</tbody></table>` : '<div class="empty"><p>No courses here.</p></div>';
}
async function adminCourse(id) {
  app.innerHTML = '<div class="empty"><h2>Loading…</h2></div>';
  const r = await api('GET', '/api/admin/courses/' + id);
  if (!r.ok) { app.innerHTML = `<div class="empty"><h2>${esc(r.data.error || 'Not found')}</h2><a class="btn" href="#/admin/courses">Back</a></div>`; return; }
  const c = r.data.course, acts = { in_review: ['approve', 'reject'], approved: ['unpublish'] }[c.status] || [];
  app.innerHTML = `<section class="wiz wide"><a href="#/admin/courses">← All courses</a><h1>${esc(c.title)} ${cpill(c.status)}</h1><p class="muted">By ${esc(r.data.tutor)} · ${naira(c.price_kobo)} · ${esc(c.category || '—')} · ${esc(c.level || '—')} · ${c.duration_minutes || '?'} min · certificate: ${c.certificate ? 'yes' : 'no'}</p>
    ${c.has_thumb ? thumbImg(c.id, 'tthumb big') : ''}<p>${esc(c.description || '')}</p><h2>Objectives</h2><ul>${c.objectives.map(o => `<li>${esc(o)}</li>`).join('')}</ul>
    <h2>Curriculum</h2>${c.sections.map(s => `<p><b>${esc(s.title)}</b></p><ul>${s.lessons.map(l => `<li>${l.kind === 'video' ? `▶ ${esc(l.title)} — <a href="${l.video_provider === 'vimeo' ? 'https://vimeo.com/' : 'https://www.youtube.com/watch?v='}${esc(l.video_id)}" target="_blank" rel="noopener noreferrer">open video</a>` : `📄 ${esc(l.title)}`}${l.content_text ? `<details><summary>Text</summary><div class="ltext">${esc(l.content_text)}</div></details>` : ''}</li>`).join('')}</ul>`).join('')}
    <h2>Resources</h2><ul>${c.resources.map(x => `<li>${esc(x.title)} (${esc(x.name)}) <button class="btn sm alt rdl" data-r="${x.id}" data-n="${esc(x.name)}">Download</button></li>`).join('') || '<li class="muted">None</li>'}</ul>
    <h2>Quizzes</h2>${c.quizzes.map(z => `<p><b>${esc(z.title)}</b> (pass ${z.pass_mark}%)</p><ol>${z.questions.map(q => `<li>${esc(q.prompt)}<ul>${q.options.map((o, k) => `<li>${k === q.answer ? '✔ ' : ''}${esc(o)}</li>`).join('')}</ul></li>`).join('')}</ol>`).join('') || '<p class="muted">None</p>'}
    <h2>Assignments</h2><ul>${c.assignments.map(a => `<li><b>${esc(a.title)}</b>: ${esc(a.instructions)}</li>`).join('') || '<li class="muted">None</li>'}</ul>
    <h2>Decision</h2>${c.review_note ? `<p><b>Last note:</b> ${esc(c.review_note)}</p>` : ''}
    ${acts.length ? `<label class="fld" for="cnote"><span>Note to the tutor (required to reject or unpublish)</span><textarea id="cnote" rows="3" maxlength="1000"></textarea></label><div id="cErr" class="err" role="alert"></div><div class="row">${acts.map(a => `<button class="btn ${a === 'approve' ? '' : 'danger'}" data-a="${a}">${{ approve: 'Approve and publish', reject: 'Request changes', unpublish: 'Unpublish' }[a]}</button>`).join('')}</div>` : '<p class="muted">No actions available.</p>'}</section>`;
  loadThumbs();
  document.querySelectorAll('.rdl').forEach(b => b.onclick = () => saveBlob(`/api/catalog/${id}/resource/${b.dataset.r}`, b.dataset.n));
  document.querySelectorAll('[data-a]').forEach(b => b.onclick = async () => { const x = await api('POST', `/api/admin/courses/${id}/decision`, { decision: b.dataset.a, note: $('#cnote').value.trim() }); if (!x.ok) { $('#cErr').textContent = x.data.error || 'Failed.'; return; } adminCourse(id); });
}

/* --- admin: payouts --- */
async function adminPayouts() {
  if (!S.user || S.role !== 'admin') return adminPage();
  app.innerHTML = '<section class="wiz wide"><h1>Payouts</h1><p><a href="#/admin">Tutor applications</a> · <a href="#/admin/courses">Courses</a> · <b>Payouts</b></p><div id="po"><p class="muted">Loading…</p></div></section>';
  const r = await api('GET', '/api/admin/payouts'); if (!r.ok) { $('#po').innerHTML = `<p class="err">${esc(r.data.error || 'Could not load.')}</p>`; return; }
  const d = r.data, n = k => naira(k) === 'Free' ? '₦0' : naira(k);
  $('#po').innerHTML = `<div class="stats"><div><b>${n(d.sales.gross_kobo)}</b>gross sales (${d.sales.orders} orders)</div><div><b>${n(d.sales.platform_kobo)}</b>School of Life share</div><div><b>${d.tutor_share_percent}%</b>tutor share (set by SOL_TUTOR_SHARE_PERCENT)</div></div>
    <p class="muted">Pay tutors by bank transfer from your own bank, then record the transfer here. Open the tutor’s application to reveal the full account number (that is logged).</p>
    <h2>Balances</h2>${d.tutors.length ? `<table class="tbl"><thead><tr><th>Tutor</th><th>Bank</th><th>Earned</th><th>Paid out</th><th>Owed</th><th>Record a payout</th></tr></thead><tbody>${d.tutors.map(t => `<tr><td><a href="#/admin/${t.instructor_id}">${esc(t.name)}</a></td><td>${esc(t.bank_name || '—')} ••••${esc(t.account_last4 || '')}</td><td>${n(t.earned_kobo)}</td><td>${n(t.paid_out_kobo)}</td><td><b>${n(t.available_kobo)}</b></td><td>${t.available_kobo ? `<form class="pf" data-i="${t.instructor_id}" data-max="${t.available_kobo}"><input class="pa" type="number" step="0.01" min="0.01" value="${t.available_kobo / 100}" aria-label="Amount in naira"><input class="pr" placeholder="Transfer reference" maxlength="60"><button class="btn sm">Record</button><div class="err pe"></div></form>` : '—'}</td></tr>`).join('')}</tbody></table>` : '<p class="muted">No sales yet.</p>'}
    <h2>History</h2>${d.history.length ? `<table class="tbl"><thead><tr><th>Date</th><th>Tutor</th><th>Amount</th><th>Reference</th></tr></thead><tbody>${d.history.map(x => `<tr><td>${when(x.paid_at)}</td><td>${esc(x.name)}</td><td>${n(x.amount_kobo)}</td><td>${esc(x.reference)}</td></tr>`).join('')}</tbody></table>` : '<p class="muted">None yet.</p>'}`;
  document.querySelectorAll('.pf').forEach(f => f.onsubmit = async e => {
    e.preventDefault(); const amt = Math.round(parseFloat(f.querySelector('.pa').value) * 100);
    if (!confirm(`Record a payout of ₦${(amt / 100).toLocaleString()}? Only do this after the bank transfer has been sent.`)) return;
    const x = await api('POST', '/api/admin/payouts', { instructor_id: +f.dataset.i, amount_kobo: amt, reference: f.querySelector('.pr').value.trim() });
    if (!x.ok) { f.querySelector('.pe').textContent = x.data.error || 'Failed.'; return; } adminPayouts();
  });
}

/* --- learners: tutor courses --- */
async function tutorCourses() {
  app.innerHTML = '<h1 style="margin-top:28px">Tutor courses</h1><div id="tcl"><p class="muted">Loading…</p></div>';
  const r = await api('GET', '/api/catalog'), list = r.data.courses || [];
  $('#tcl').innerHTML = list.length ? `<div class="grid">${list.map(c => `<a class="card" href="#/tc/${c.id}">${c.has_thumb ? thumbImg(c.id, 'cardthumb') : '<div class="thumb">☀</div>'}<div class="card-b"><span class="tag">${esc(c.category || '')}</span><h3>${esc(c.title)}</h3><div class="by">${esc(c.tutor)}</div><div class="meta"><span class="star">${stars(c.rating)}</span><span>${esc(S_LEVEL[c.level] || '')}</span><span>${naira(c.price_kobo)}</span><span>${c.learners} learners</span></div></div></a>`).join('')}</div>` : '<div class="empty"><h3>No tutor courses yet</h3><p>Approved tutors are building their courses. Check back soon.</p></div>';
  loadThumbs();
}
const S_LEVEL = { beginner: 'Beginner', intermediate: 'Intermediate', advanced: 'Advanced' };
function drawCert(id, pr) {
  const box = $('#certbox'); if (!box) return;
  if (pr.certificate) { box.innerHTML = `<b>🎓 You earned a certificate.</b> <a class="btn sm" href="#/cert/${pr.certificate}">View and print it</a>`; return; }
  if (!pr.complete) { box.innerHTML = `<b>Certificate:</b> finish every lesson (${pr.lessons.length} of ${pr.total_lessons}) and pass every quiz (${pr.quizzes_passed} of ${pr.total_quizzes}) to earn one.`; return; }
  box.innerHTML = `<b>🎓 You completed the course!</b><form id="cf" class="inline-form"><input id="cname" maxlength="60" value="${esc(S.user || '')}" aria-label="Name on the certificate"><button class="btn sm">Get my certificate</button></form><small class="muted">Check the spelling of your name: it cannot be changed afterwards.</small><div id="cerr" class="err" role="alert"></div>`;
  $('#cf').onsubmit = async e => { e.preventDefault(); const x = await api('POST', `/api/catalog/${id}/certificate`, { name: $('#cname').value.trim() }); if (!x.ok) { $('#cerr').textContent = x.data.error || 'Could not issue it.'; return; } location.hash = '#/cert/' + x.data.code; };
}
async function certPage(code) {
  app.innerHTML = '<div class="empty"><h2>Looking up the certificate…</h2></div>';
  const r = await api('GET', '/api/certificates/' + encodeURIComponent(code));
  if (!r.ok) { app.innerHTML = `<div class="empty"><h2>Certificate not found</h2><p>${esc(r.data.error || 'Check the code and try again.')}</p><a class="btn" href="#/">Home</a></div>`; return; }
  const c = r.data;
  app.innerHTML = `<section class="wiz"><div class="certpage${c.valid ? '' : ' revoked'}">${c.valid ? '' : '<div class="stamp">REVOKED</div>'}
    <div class="muted">☀ School of Life</div><div class="ctitle">Certificate of completion</div><p>This certifies that</p><h2 class="cname">${esc(c.learner_name)}</h2>
    <p>has completed the course</p><h3>${esc(c.course_title)}</h3><p>taught by ${esc(c.tutor_name)}</p><p class="muted">Issued ${new Date(c.issued_at * 1000).toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' })}</p>
    <div class="ccode">Certificate code <b>${esc(c.code)}</b><br>Verify at ${esc(c.verify_url)}</div></div>
    <p class="noprint ${c.valid ? 'okmsg' : 'err'}" role="status">${c.valid ? '✓ This certificate is valid.' : 'This certificate has been revoked and is no longer valid.'}</p>
    <div class="row noprint"><button class="btn" id="pc">Print or save as PDF</button><a class="btn alt" href="#/my">My Learning</a></div></section>`;
  $('#pc').onclick = () => window.print();
}
async function adminCerts() {
  if (!S.user || S.role !== 'admin') return adminPage();
  app.innerHTML = `<section class="wiz"><h1>Certificates</h1><p><a href="#/admin">Tutor applications</a> · <a href="#/admin/courses">Courses</a> · <a href="#/admin/payouts">Payouts</a> · <b>Certificates</b></p>
    <form id="cl" class="inline-form"><input id="ccode" placeholder="Certificate code, e.g. AB3D-EF4G-HJ5K" maxlength="14" aria-label="Certificate code"><button class="btn">Look up</button></form><div id="cres"></div></section>`;
  $('#cl').onsubmit = async e => {
    e.preventDefault(); const code = $('#ccode').value.trim().toUpperCase(); const r = await api('GET', '/api/certificates/' + encodeURIComponent(code));
    if (!r.ok) { $('#cres').innerHTML = `<p class="err">${esc(r.data.error || 'Not found.')}</p>`; return; }
    const c = r.data;
    $('#cres').innerHTML = `<table class="tbl kv"><tr><th>Learner</th><td>${esc(c.learner_name)}</td></tr><tr><th>Course</th><td>${esc(c.course_title)}</td></tr><tr><th>Tutor</th><td>${esc(c.tutor_name)}</td></tr><tr><th>Issued</th><td>${when(c.issued_at)}</td></tr><tr><th>Status</th><td>${c.valid ? 'Valid' : 'Revoked ' + when(c.revoked_at)}</td></tr></table>
      ${c.valid ? '<label class="fld" for="rnote"><span>Reason for revoking (the learner is not emailed; this is logged)</span><textarea id="rnote" rows="2" maxlength="500"></textarea></label><div id="rerr" class="err" role="alert"></div><button class="btn danger" id="rv">Revoke this certificate</button>' : ''}`;
    const rv = $('#rv'); if (rv) rv.onclick = async () => { if (!confirm('Revoke this certificate?')) return; const x = await api('POST', `/api/admin/certificates/${c.code}/revoke`, { note: $('#rnote').value.trim() }); if (!x.ok) { $('#rerr').textContent = x.data.error || 'Failed.'; return; } $('#cl').requestSubmit(); };
  };
}
let TC = { sel: null };
async function tutorCourse(id) {
  app.innerHTML = '<div class="empty"><h2>Loading…</h2></div>';
  const r = await api('GET', '/api/catalog/' + id);
  if (!r.ok) { app.innerHTML = `<div class="empty"><h2>${esc(r.data.error || 'Not found')}</h2><a class="btn" href="#/tutors">Back</a></div>`; return; }
  const c = r.data.course, all = c.sections.flatMap(s => s.lessons), pr = c.progress || { lessons: [], total_lessons: all.length, total_quizzes: c.quizzes.length, quizzes_passed: 0, complete: false, certificate: null }, doneL = pr.lessons;   // progress comes from the server, so a certificate can be trusted
  if (TC.id !== id) TC = { id, sel: all.length ? all[0].id : null };
  const cur = all.find(l => l.id === TC.sel), pctv = all.length ? Math.round(doneL.length / all.length * 100) : 0;
  const head = `<a href="#/tutors">← Tutor courses</a><h1>${esc(c.title)}</h1><p class="muted">By ${esc(c.tutor)} · ${esc(c.category || '')} · ${esc(S_LEVEL[c.level] || '')} · ${c.duration_minutes || '?'} min · ${stars(c.rating)} (${c.reviews}) · ${c.learners} learners · ${naira(c.price_kobo)}${c.certificate ? ' · certificate' : ''}</p>${c.owner_preview && c.status !== 'approved' ? '<div class="status s-pending"><p>Preview: this course is not published yet.</p></div>' : ''}`;
  if (!c.enrolled) {
    app.innerHTML = `<section class="wiz wide">${head}${c.has_thumb ? thumbImg(c.id, 'tthumb big') : ''}<p>${esc(c.description || '')}</p><h2>What you will learn</h2><ul>${c.objectives.map(o => `<li>${esc(o)}</li>`).join('')}</ul>
      <h2>Course outline</h2>${c.sections.map(s => `<p><b>${esc(s.title)}</b></p><ul>${s.lessons.map(l => `<li>${l.kind === 'video' ? '▶' : '📄'} ${esc(l.title)}</li>`).join('')}</ul>`).join('')}
      <div id="enMsg" class="err" role="alert"></div><button class="btn" id="enr">${c.price_kobo ? 'Buy this course (' + naira(c.price_kobo) + ')' : 'Enrol for free'}</button></section>`;
    loadThumbs(); $('#enr').onclick = () => requireUser(async () => {
      if (c.price_kobo) {   // paid: Paystack's page takes the card details, never ours
        $('#enMsg').textContent = ''; $('#enr').disabled = true;
        const p = await api('POST', `/api/catalog/${id}/checkout`, {}); $('#enr').disabled = false;
        if (!p.ok) { $('#enMsg').textContent = p.data.error || 'Could not start the payment.'; return; }
        if (APP) window.open(p.data.authorization_url, '_system'); else location.href = p.data.authorization_url;
        return;
      }
      const x = await api('POST', `/api/catalog/${id}/enroll`, {}); if (!x.ok) { $('#enMsg').textContent = x.data.error || 'Could not enrol.'; return; } tutorCourse(id); });
    return;
  }
  const embed = l => l.kind === 'video' && l.video_id ? `<div class="vwrap"><iframe src="${l.video_provider === 'vimeo' ? 'https://player.vimeo.com/video/' : 'https://www.youtube-nocookie.com/embed/'}${esc(l.video_id)}" title="${esc(l.title)}" allowfullscreen loading="lazy" referrerpolicy="strict-origin-when-cross-origin"></iframe></div>` : '';
  app.innerHTML = `<section class="wiz wide">${head}<div class="bar"><i style="width:${pctv}%"></i></div><div class="meta">${pctv}% complete (${doneL.length} of ${all.length} lessons${c.quizzes.length ? `, ${pr.quizzes_passed} of ${c.quizzes.length} quizzes passed` : ''})</div>${c.certificate && !c.owner_preview ? '<div id="certbox" class="certbox"></div>' : ''}
    <div class="cols tcols"><div class="lbody">${cur ? `<h2>${esc(cur.title)}</h2>${embed(cur)}${cur.content_text ? `<div class="ltext">${esc(cur.content_text)}</div>` : ''}<p>${doneL.includes(cur.id) ? '✓ Completed' : '<button class="btn" id="mk">Mark as complete</button>'}</p>` : '<p class="muted">No lessons yet.</p>'}</div>
    <aside>${c.sections.map(s => `<p><b>${esc(s.title)}</b></p><ul class="lessons">${s.lessons.map(l => `<li><button class="link pick${l.id === TC.sel ? ' on' : ''}" data-l="${l.id}">${doneL.includes(l.id) ? '✓' : l.kind === 'video' ? '▶' : '📄'} ${esc(l.title)}</button></li>`).join('')}</ul>`).join('')}</aside></div>
    ${c.resources.length ? `<h2>Resources</h2><ul>${c.resources.map(x => `<li>${esc(x.title)} <button class="btn sm alt rdl" data-r="${x.id}" data-n="${esc(x.name)}">Download</button></li>`).join('')}</ul>` : ''}
    ${c.assignments.length ? `<h2>Assignments</h2><ul>${c.assignments.map(a => `<li><b>${esc(a.title)}</b>: ${esc(a.instructions)} <span class="muted">(${a.max_points} points)</span></li>`).join('')}</ul><p class="muted">Submitting assignments is not available yet.</p>` : ''}
    ${c.quizzes.map(z => `<form class="card-form qz" data-q="${z.id}"><h2>${esc(z.title)}</h2>${z.questions.map((q, i) => `<fieldset><legend>${i + 1}. ${esc(q.prompt)}</legend>${q.options.map((o, k) => `<label class="chkline"><input type="radio" name="z${z.id}_${i}" value="${k}"> ${esc(o)}</label>`).join('')}<div class="fb muted"></div></fieldset>`).join('')}<div class="qres" role="status"></div><button class="btn">Check my answers</button></form>`).join('')}
    ${c.owner_preview ? '' : `<form id="rvw" class="card-form"><h2>Rate this course</h2><div class="two">${fld('rv_n', 'Rating', `<select id="rv_n">${optHtml([['5', '5 stars'], ['4', '4 stars'], ['3', '3 stars'], ['2', '2 stars'], ['1', '1 star']], '', 'Choose…')}</select>`)}${fld('rv_c', 'Comment (optional)', inp('rv_c', '', 'maxlength="1000"'))}</div><div id="rvm" class="err" role="alert"></div><button class="btn sm">Save review</button></form>`}</section>`;
  document.querySelectorAll('.pick').forEach(b => b.onclick = () => { TC.sel = +b.dataset.l; tutorCourse(id); });
  drawCert(id, pr);
  const mk = $('#mk'); if (mk) mk.onclick = async () => { const x = await api('POST', `/api/catalog/${id}/lessons/${cur.id}/complete`, {}); if (!x.ok) return alert(x.data.error || 'Could not save your progress.'); tutorCourse(id); };
  document.querySelectorAll('.rdl').forEach(b => b.onclick = () => saveBlob(`/api/catalog/${id}/resource/${b.dataset.r}`, b.dataset.n));
  document.querySelectorAll('.qz').forEach(f => f.onsubmit = async e => {
    e.preventDefault(); const n = f.querySelectorAll('fieldset').length, ans = [];
    for (let i = 0; i < n; i++) { const p = f.querySelector(`[name="z${f.dataset.q}_${i}"]:checked`); if (!p) { f.querySelector('.qres').textContent = 'Answer every question first.'; return; } ans.push(+p.value); }
    const x = await api('POST', `/api/catalog/${id}/quiz/${f.dataset.q}/grade`, { answers: ans });
    if (!x.ok) { f.querySelector('.qres').textContent = x.data.error || 'Could not check.'; return; }
    f.querySelectorAll('fieldset').forEach((fs, i) => { const rs = x.data.results[i]; fs.querySelector('.fb').textContent = (rs.correct ? '✓ Correct. ' : '✗ Not quite. ') + (rs.feedback || ''); fs.classList.toggle('good', rs.correct); fs.classList.toggle('bad', !rs.correct); });
    f.querySelector('.qres').textContent = `Score ${x.data.score}% — ${x.data.passed ? 'passed' : 'not passed yet (need ' + x.data.pass_mark + '%). You can try again.'}`;
    if (x.data.passed) { const p = await api('GET', `/api/catalog/${id}/progress`); if (p.ok) drawCert(id, p.data); }
  });
  const rv = $('#rvw'); if (rv) rv.onsubmit = async e => { e.preventDefault(); const x = await api('POST', `/api/catalog/${id}/review`, { rating: +val('rv_n'), comment: val('rv_c') }); $('#rvm').textContent = x.ok ? 'Thank you! Your review is saved.' : (x.data.error || 'Could not save.'); };
}

async function payReturn(ref) {
  app.innerHTML = '<div class="empty"><h2>Checking your payment…</h2></div>';
  if (!S.user) { app.innerHTML = '<div class="empty"><h2>Sign in to finish</h2><p>Sign in to the account you paid with and we will confirm your payment.</p><button class="btn" id="pi">Sign in</button></div>'; $('#pi').onclick = () => requireUser(() => payReturn(ref)); return; }
  let r = await api('POST', '/api/payments/verify', { reference: ref });
  for (let i = 0; r.ok && r.data.status === 'pending' && i < 4; i++) { await new Promise(x => setTimeout(x, 2000)); r = await api('POST', '/api/payments/verify', { reference: ref }); }
  const st = r.ok ? r.data.status : 'error';
  if (st === 'paid') { app.innerHTML = `<div class="empty"><h2>Payment received</h2><p>Thank you! The course is yours. A receipt is on its way to your email.</p><a class="btn" href="#/tc/${r.data.course_id}">Start learning</a></div>`; return; }
  const why = { pending: 'Your payment has not been confirmed yet. If you were charged, wait a minute and press the button again; it is safe to retry.', failed: 'The payment did not go through. You have not been charged.', mismatch: 'The amount paid did not match the price, so the course was not unlocked. Please contact support with your reference.', error: 'We could not reach the payment service. If you were charged, press the button again in a minute.' }[st] || 'Something went wrong.';
  app.innerHTML = `<div class="empty"><h2>We could not confirm the payment</h2><p>${why}</p><p class="muted">Reference: ${esc(ref || '')}</p><button class="btn" id="pr">Check again</button> <a class="btn alt" href="#/tutors">Tutor courses</a></div>`;
  $('#pr').onclick = () => payReturn(ref);
}

function route() {
  const [path, qs] = (location.hash.slice(1) || '/').split('?');
  const p = path.split('/').filter(Boolean), q = new URLSearchParams(qs || '');
  window.scrollTo(0, 0);
  if (!p.length) home();
  else if (p[0] === 'courses') catalog(q);
  else if (p[0] === 'course') detail(p[1]);
  else if (p[0] === 'learn') learn(p[1], p[2]);
  else if (p[0] === 'my') mine();
  else if (p[0] === 'join') join();
  else if (p[0] === 'teach') teachPage();
  else if (p[0] === 'admin' && p[1] === 'courses') adminCourses();
  else if (p[0] === 'admin' && p[1] === 'course') adminCourses(p[2]);
  else if (p[0] === 'admin' && p[1] === 'payouts') adminPayouts();
  else if (p[0] === 'admin' && p[1] === 'certs') adminCerts();
  else if (p[0] === 'admin') adminPage(p[1]);
  else if (p[0] === 'dash') dashPage(p[1], p[2]);
  else if (p[0] === 'tutors') tutorCourses();
  else if (p[0] === 'cert') certPage(p[1] || '');
  else if (p[0] === 'pay') payReturn(q.get('reference') || q.get('trxref') || '');
  else if (p[0] === 'tc') tutorCourse(+p[1]);
  else if (p[0] === 'verify') { const t = q.get('token') || ''; history.replaceState(null, '', '#/verify'); verifyPage(t); }   // keep the one-time token out of the address bar and history
  else if (p[0] === 'reset') { const t = q.get('token') || ''; history.replaceState(null, '', '#/reset'); resetPage(t); }
  else notFound();
}
window.addEventListener('hashchange', route);
// Emailed links are /verify?token=... and /reset?token=... (path-based so phones can open them in the app); turn them into app routes.
if (location.pathname === '/verify' || location.pathname === '/reset' || location.pathname === '/pay-return') {
  history.replaceState(null, '', '/#' + location.pathname.replace('/pay-return', '/pay') + location.search);   // no hashchange event: the boot code below routes once
}
(APP ? tokenStore.load() : Promise.resolve()).then(() => api('GET', '/api/me')).then(r => { applyAccount(r.ok ? r.data.user : null, r.ok ? r.data.data : null); authUI(); route(); });
})();
