// ── DATA ─────────────────────────────────────────────────────────────────────

// name → PDF section slug. G20 + top migration-origin countries.
const COUNTRY_DATA = [
  { name: 'Canada',        slug: 'canada' },
  { name: 'USA',           slug: 'united_states' },
  { name: 'India',         slug: 'india' },
  { name: 'UK',            slug: 'uk' },
  { name: 'Australia',     slug: 'australia' },
  { name: 'UAE',           slug: 'uae' },
  { name: 'Singapore',     slug: 'singapore' },
  { name: 'Germany',       slug: 'germany' },
  { name: 'France',        slug: 'france' },
  { name: 'Brazil',        slug: 'brazil' },
  { name: 'Japan',         slug: 'japan' },
  { name: 'South Korea',   slug: 'south_korea' },
  { name: 'South Africa',  slug: 'south_africa' },
  { name: 'Mexico',        slug: 'mexico' },
  { name: 'Netherlands',   slug: 'netherlands' },
  { name: 'Sweden',        slug: 'sweden' },
  { name: 'New Zealand',   slug: 'new_zealand' },
  { name: 'Nigeria',       slug: 'nigeria' },
  { name: 'Pakistan',      slug: 'pakistan' },
  { name: 'Saudi Arabia',  slug: 'saudi_arabia' },
  { name: 'Ireland',       slug: 'ireland' },
  { name: 'Italy',         slug: 'italy' },
  { name: 'Spain',         slug: 'spain' },
  { name: 'Israel',        slug: 'israel' },
  { name: 'Argentina',     slug: 'argentina' },
  { name: 'Sri Lanka',     slug: 'sri_lanka' },
  { name: 'Bangladesh',    slug: 'bangladesh' },
  { name: 'China',         slug: 'china' },
  { name: 'Indonesia',     slug: 'indonesia' },
  { name: 'Russia',        slug: 'russia' },
  { name: 'Turkey',        slug: 'turkey' },
  { name: 'Philippines',   slug: 'philippines' },
  { name: 'Ukraine',       slug: 'ukraine' },
  { name: 'Poland',        slug: 'poland' },
  { name: 'Romania',       slug: 'romania' },
  { name: 'Vietnam',       slug: 'vietnam' },
  { name: 'Nepal',         slug: 'nepal' },
  { name: 'Egypt',         slug: 'egypt' },
  { name: 'Morocco',       slug: 'morocco' },
  { name: 'Colombia',      slug: 'colombia' },
  { name: 'Venezuela',     slug: 'venezuela' },
  { name: 'Portugal',      slug: 'portugal' },
  { name: 'Greece',        slug: 'greece' },
  { name: 'Kenya',         slug: 'kenya' },
  { name: 'Ghana',         slug: 'ghana' },
  { name: 'Ethiopia',      slug: 'ethiopia' },
  { name: 'Afghanistan',   slug: 'afghanistan' },
  { name: 'Myanmar',       slug: 'myanmar' },
];
const COUNTRY_SLUG = Object.fromEntries(COUNTRY_DATA.map(c => [c.name, c.slug]));

const CITY_MAP = {
  Canada:         ['Toronto','Vancouver','Montreal','Ottawa','Calgary'],
  USA:            ['New York','Los Angeles','Chicago','San Francisco','Miami','Washington DC'],
  India:          ['Mumbai','Delhi','Bangalore','Hyderabad','Chennai','Kolkata'],
  UK:             ['London','Manchester','Edinburgh','Birmingham'],
  Australia:      ['Sydney','Melbourne','Brisbane','Perth'],
  UAE:            ['Dubai','Abu Dhabi'],
  Singapore:      ['Singapore'],
  Germany:        ['Berlin','Munich','Hamburg','Frankfurt'],
  France:         ['Paris','Lyon','Marseille'],
  Brazil:         ['São Paulo','Rio de Janeiro','Brasília'],
  Japan:          ['Tokyo','Osaka','Kyoto'],
  'South Korea':  ['Seoul','Busan'],
  'South Africa': ['Johannesburg','Cape Town','Durban'],
  Mexico:         ['Mexico City','Guadalajara','Monterrey'],
  Netherlands:    ['Amsterdam','Rotterdam'],
  Sweden:         ['Stockholm','Gothenburg'],
  'New Zealand':  ['Auckland','Wellington'],
  Nigeria:        ['Lagos','Abuja'],
  Pakistan:       ['Karachi','Lahore','Islamabad'],
  'Saudi Arabia': ['Riyadh','Jeddah'],
  Ireland:        ['Dublin','Cork'],
  Italy:          ['Rome','Milan','Florence'],
  Spain:          ['Madrid','Barcelona','Seville'],
  Israel:         ['Tel Aviv','Jerusalem'],
  Argentina:      ['Buenos Aires','Córdoba'],
  'Sri Lanka':    ['Colombo','Kandy'],
  Bangladesh:     ['Dhaka','Chittagong'],
  China:          ['Beijing','Shanghai','Shenzhen'],
  Indonesia:      ['Jakarta','Surabaya','Bali'],
  Russia:         ['Moscow','Saint Petersburg'],
  Turkey:         ['Istanbul','Ankara','Izmir'],
  Philippines:    ['Manila','Cebu','Davao'],
  Ukraine:        ['Kyiv','Lviv','Odesa'],
  Poland:         ['Warsaw','Kraków','Gdańsk'],
  Romania:        ['Bucharest','Cluj-Napoca'],
  Vietnam:        ['Ho Chi Minh City','Hanoi','Da Nang'],
  Nepal:          ['Kathmandu','Pokhara'],
  Egypt:          ['Cairo','Alexandria'],
  Morocco:        ['Casablanca','Marrakesh','Rabat'],
  Colombia:       ['Bogotá','Medellín','Cartagena'],
  Venezuela:      ['Caracas','Maracaibo'],
  Portugal:       ['Lisbon','Porto'],
  Greece:         ['Athens','Thessaloniki'],
  Kenya:          ['Nairobi','Mombasa'],
  Ghana:          ['Accra','Kumasi'],
  Ethiopia:       ['Addis Ababa'],
  Afghanistan:    ['Kabul','Herat'],
  Myanmar:        ['Yangon','Mandalay'],
};

const TOPICS = [
  'Economy & Markets','Geopolitics','AI & Tech','Business',
  'Science','Climate','Politics','Health',
];

const INDUSTRIES = [
  'Technology','Finance','Pharma/Healthcare','Consulting',
  'Legal','Government','Creative & Media','Business & Management',
  'Design','Teaching',
];

const FUN = [
  'Cricket','Football/EPL','NBA','Podcasts','Movies','Music',
  'History','Spiritual','Tennis','F1','FIFA','Series','Horror',
  'Adventure','Travel',
];

const GAMES = [
  { label: 'Sudoku · Easy',    sub: 'the classic warm-up grid' },
  { label: 'Sudoku · Hard',    sub: 'for serious solvers' },
  { label: 'Word Scramble',    sub: 'unscramble words from today\'s headlines' },
  { label: 'Word Search',      sub: 'find today\'s news words in the grid' },
  { label: 'Cryptoquote',      sub: 'crack the cipher, reveal the quote' },
  { label: 'Number Target',    sub: 'reach the target with six numbers' },
  { label: 'News Quiz',        sub: '5 questions from today\'s paper' },
  { label: 'Common Threads',   sub: 'sort 16 words into four groups' },
  { label: 'Riddles',          sub: 'three brain-teasers with your coffee' },
];

const TONES = ['Analytical','Conversational','Mix of Both'];

const WHEN = ['Morning','Evening'];

const KEEP_OUT = [
  'Violence/Crime','Celebrity Gossip','Sensationalism',
  'Extreme Politics','Dark Humor','Sensitive Content','Community',
];

const GENDER  = ['Male', 'Female'];
const PERSONA = ['Masculine', 'Feminine'];

const PHONE = [
  { label: 'Phone-free first hour', sub: 'Your brewing.affairs replaces the scroll' },
  { label: 'Sometimes check',       sub: 'Depends on the morning' },
  { label: 'First thing I open',    sub: "You know it's a problem" },
];

// How You Like It Brewed — these actually change the print
const DEPTH = [
  { label: 'Full detailed stories',    sub: 'Long-form briefs, real depth' },
  { label: 'Headlines + quick briefs', sub: 'Scan the world in minutes' },
  { label: 'Mix of both',              sub: 'Leads run deep, the rest stays brisk' },
];
const LENGTH  = ['More words', 'Balanced', 'Fewer words'];
const VISUALS = [
  { label: 'More charts & figures', sub: 'Tables, tickers, data everywhere' },
  { label: 'Balanced',              sub: 'Data where it earns its place' },
  { label: 'Text-first',            sub: 'Words over figures' },
];
const PHOTOS = ['More photos', 'Standard', 'Minimal'];

// Mirrors of the backend maps — used to build the Composing Room cards.
const TOPIC_SLUGS = {
  'Economy & Markets': 'markets', 'AI & Tech': 'ai_tech',
  'Geopolitics': 'global_business', 'Business': 'global_business',
  'Science': 'ai_tech', 'Climate': 'global_business',
  'Politics': 'global_business', 'Health': 'global_business',
};
const SPORTS_FUN = new Set(['Cricket','Football/EPL','NBA','Tennis','F1','FIFA']);
const MEDIA_FUN  = new Set(['Movies','Series','Horror','Adventure','Podcasts']);

const SECTION_TITLES = {
  canada: 'Canada', toronto: 'Toronto & Ontario', united_states: 'United States',
  india: 'India', hyderabad: 'Hyderabad & Telangana',
  markets: 'Markets & Investments', ai_tech: 'AI & Technology',
  global_business: 'Global Business', sports_entertainment: 'Sports & Entertainment',
  following: 'People & Companies You Follow', opinion: 'Opinion · Left / Center / Right',
  recreation: 'Movies & Podcasts',
};
function sectionTitle(slug) {
  return SECTION_TITLES[slug] ||
    slug.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

// ── STATE ─────────────────────────────────────────────────────────────────────

const sel = {
  gender:    null,
  persona:   null,
  countries: new Set(),
  cities:    new Set(),
  topics:    new Set(),
  industry:  null,
  fun:       new Set(),
  tone:      null,
  when:      null,
  keepOut:   new Set(),
  phone:     null,
  follows:   [],
  depth:     null,
  length:    null,
  visuals:   null,
  photos:    null,
  games:     new Set(),
};

function setStep(n) {
  document.querySelectorAll('.stepper .step').forEach(s => {
    const sn = parseInt(s.dataset.step);
    s.classList.toggle('current', sn === n);
    s.classList.toggle('done', sn < n);
  });
}

let _noticeTimer = null;
function showNotice(msg, kind = 'error') {
  const el = document.getElementById('notice');
  el.textContent = msg;
  el.className = `notice ${kind}`;
  clearTimeout(_noticeTimer);
  _noticeTimer = setTimeout(() => el.classList.add('hidden'), 6000);
}

function setPending(btn, pendingText) {
  btn.dataset.label = btn.dataset.label || btn.textContent;
  btn.disabled = true;
  btn.classList.add('pending');
  btn.textContent = pendingText;
}
function clearPending(btn) {
  btn.disabled = false;
  btn.classList.remove('pending');
  if (btn.dataset.label) btn.textContent = btn.dataset.label;
}

let currentProfile  = '';
let capturedAnswers = {};
let selectedLayout  = 'layout_1.html';
let selectedTheme   = 'theme-white';
let sectionOrder    = [];     // Composing Room running order (slugs)
let sectionDepth    = {};     // per-category locks: { slug: 'brief' | 'mix' | 'detailed' }  (absent = paper default)
let customOrder     = false;  // true once the user rearranges
let openDepthSlug   = null;   // which card's depth toggle is open

// ── TILE RENDERER ─────────────────────────────────────────────────────────────

function renderTiles(containerId, items, stateKey, options = {}) {
  const container = document.getElementById(containerId);
  if (!container) return;
  container.innerHTML = '';

  const isSingle = container.dataset.mode === 'single';
  const max      = parseInt(container.dataset.max) || Infinity;

  items.forEach(item => {
    const value = typeof item === 'object' ? item.label : item;
    const sub   = typeof item === 'object' ? item.sub   : null;

    const tile = document.createElement('button');
    tile.type = 'button';
    tile.className = 'tile';

    const isSelected = isSingle
      ? sel[stateKey] === value
      : sel[stateKey].has(value);
    if (isSelected) tile.classList.add('selected');

    if (sub) {
      tile.innerHTML = `${value}<span class="tile-sub">${sub}</span>`;
    } else {
      tile.textContent = value;
    }

    tile.addEventListener('click', () => {
      if (isSingle) {
        sel[stateKey] = value;
        renderTiles(containerId, items, stateKey, options);
      } else {
        if (sel[stateKey].has(value)) {
          sel[stateKey].delete(value);
          tile.classList.remove('selected');
        } else {
          if (sel[stateKey].size >= max) return;
          sel[stateKey].add(value);
          tile.classList.add('selected');
        }
      }
      if (options.onChange) options.onChange();
    });

    container.appendChild(tile);
  });
}

// ── COUNTRY DROPDOWN (search + chips) ────────────────────────────────────────

function renderCountryChips() {
  const wrap = document.getElementById('countryChips');
  wrap.innerHTML = '';
  [...sel.countries].forEach(name => {
    const chip = document.createElement('span');
    chip.className = 'chip';
    chip.innerHTML = `${name} <button type="button" class="chip-x" aria-label="Remove ${name}">×</button>`;
    chip.querySelector('.chip-x').addEventListener('click', () => {
      sel.countries.delete(name);
      renderCountryChips();
      renderCountryList(document.getElementById('countrySearch').value);
      updateCities();
    });
    wrap.appendChild(chip);
  });
}

function renderCountryList(query) {
  const list = document.getElementById('countryList');
  const q = (query || '').trim().toLowerCase();
  list.innerHTML = '';
  const matches = COUNTRY_DATA.filter(c => c.name.toLowerCase().includes(q));
  matches.forEach(c => {
    const li = document.createElement('li');
    const added = sel.countries.has(c.name);
    li.className = added ? 'added' : '';
    li.innerHTML = `<span>${c.name}</span><span class="iso">${added ? '✓ added' : ''}</span>`;
    li.addEventListener('click', () => {
      if (sel.countries.has(c.name)) sel.countries.delete(c.name);
      else sel.countries.add(c.name);
      renderCountryChips();
      renderCountryList(document.getElementById('countrySearch').value);
      updateCities();
    });
    list.appendChild(li);
  });
  if (!matches.length) {
    const li = document.createElement('li');
    li.className = 'empty';
    li.textContent = 'No such country in the type case yet.';
    list.appendChild(li);
  }
}

function initCountryDropdown() {
  const search = document.getElementById('countrySearch');
  const panel  = document.getElementById('countryList');
  search.addEventListener('focus', () => panel.classList.remove('hidden'));
  search.addEventListener('input', () => {
    panel.classList.remove('hidden');
    renderCountryList(search.value);
  });
  document.addEventListener('click', e => {
    if (!document.getElementById('countryCombo').contains(e.target)) {
      panel.classList.add('hidden');
    }
  });
  renderCountryList('');
  renderCountryChips();
}

// ── FOLLOWS CHIPS ─────────────────────────────────────────────────────────────

function renderFollowChips() {
  const wrap = document.getElementById('followChips');
  wrap.innerHTML = '';
  sel.follows.forEach((term, i) => {
    const chip = document.createElement('span');
    chip.className = 'chip';
    chip.innerHTML = `${term} <button type="button" class="chip-x" aria-label="Remove ${term}">×</button>`;
    chip.querySelector('.chip-x').addEventListener('click', () => {
      sel.follows.splice(i, 1);
      renderFollowChips();
    });
    wrap.appendChild(chip);
  });
}

function initFollows() {
  const input = document.getElementById('followInput');
  const addTerm = () => {
    const term = input.value.replace(/,/g, '').trim();
    if (term && sel.follows.length < 5 && !sel.follows.includes(term)) {
      sel.follows.push(term);
      renderFollowChips();
    }
    input.value = '';
  };
  input.addEventListener('keydown', e => {
    if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); addTerm(); }
  });
  input.addEventListener('blur', addTerm);
}

// ── DYNAMIC CITIES ────────────────────────────────────────────────────────────

function updateCities() {
  const cityBlock = document.getElementById('cityBlock');
  const available = [...sel.countries].flatMap(c => CITY_MAP[c] || []);

  // Drop any selected cities no longer in available list
  sel.cities.forEach(c => { if (!available.includes(c)) sel.cities.delete(c); });

  if (available.length === 0) {
    cityBlock.classList.add('hidden');
    return;
  }
  cityBlock.classList.remove('hidden');
  renderTiles('cityGrid', available, 'cities');
}

// ── COMPOSING ROOM (design your own running order) ───────────────────────────

function standardSectionOrder() {
  const slugs = [];
  const countrySlugs = [...sel.countries].map(n => COUNTRY_SLUG[n]).filter(Boolean);
  const curated = ['canada', 'united_states', 'india'];

  if (countrySlugs.includes('canada')) slugs.push('canada');
  if (sel.cities.has('Toronto')) slugs.push('toronto');
  if (countrySlugs.includes('united_states')) slugs.push('united_states');
  if (countrySlugs.includes('india')) slugs.push('india');
  if (sel.cities.has('Hyderabad')) slugs.push('hyderabad');
  countrySlugs.filter(s => !curated.includes(s)).sort().forEach(s => slugs.push(s));

  slugs.push('markets');
  const topicSlugs = new Set([...sel.topics].map(t => TOPIC_SLUGS[t]).filter(Boolean));
  if (topicSlugs.has('ai_tech')) slugs.push('ai_tech');
  if (topicSlugs.has('global_business')) slugs.push('global_business');
  if ([...sel.fun].some(f => SPORTS_FUN.has(f))) slugs.push('sports_entertainment');
  if (sel.follows.length) slugs.push('following');
  slugs.push('opinion');
  if ([...sel.fun].some(f => MEDIA_FUN.has(f))) slugs.push('recreation');
  return [...new Set(slugs)];
}

// One flat running order. Drag a card (or ▲▼) to sequence the paper; click a
// card to lock how that category is written: Brief / Mix / Detailed.

const DEPTH_LOCKS = ['brief', 'mix', 'detailed'];
const DEPTH_BADGE = { brief: 'BRIEF', mix: 'MIX', detailed: 'IN DEPTH' };

// screen-2 global trio ↔ Section G tiles (same sel.depth, always in sync)
const TRIO_TO_G = {
  mix:      'Mix of both',
  detailed: 'Full detailed stories',
  brief:    'Headlines + quick briefs',
};
const G_TO_TRIO = Object.fromEntries(Object.entries(TRIO_TO_G).map(([k, v]) => [v, k]));

function renderDepthTrio() {
  const wrap = document.getElementById('depthTrio');
  if (!wrap) return;
  wrap.innerHTML = '';
  const current = G_TO_TRIO[sel.depth] || 'mix';
  [['mix', 'Mix', 'leads run deep, the rest brisk'],
   ['detailed', 'Detailed', 'long-form briefs, real depth'],
   ['brief', 'Brief', 'headlines & quick briefs']].forEach(([key, label, sub]) => {
    const tile = document.createElement('button');
    tile.type = 'button';
    tile.className = 'tile trio-tile' + (key === current ? ' selected' : '');
    tile.innerHTML = `${label}<span class="tile-sub">${sub}</span>`;
    tile.addEventListener('click', () => {
      sel.depth = TRIO_TO_G[key];
      renderTiles('depthGrid', DEPTH, 'depth');   // keep Section G in sync
      renderDepthTrio();
    });
    wrap.appendChild(tile);
  });
}

function setDepthLock(slug, value) {
  if (sectionDepth[slug] === value) delete sectionDepth[slug];  // pick again = unlock
  else sectionDepth[slug] = value;
  customOrder = true;
  renderComposingRoom();
}

function renderComposingRoom() {
  const board = document.getElementById('crBoard');
  board.innerHTML = '';
  sectionOrder.forEach((slug, i) => {
    const d = sectionDepth[slug];
    const open = openDepthSlug === slug;
    const card = document.createElement('div');
    card.className = 'cr-card' + (i === 0 ? ' lead' : '') + (open ? ' open' : '');
    card.draggable = true;
    card.dataset.slug = slug;
    card.innerHTML = `
      <span class="cr-n">${i + 1}</span>
      <span class="cr-name">${sectionTitle(slug)}</span>
      ${i === 0 ? '<span class="cr-tag">leads your paper</span>' : ''}
      ${d ? `<span class="cr-depth">${DEPTH_BADGE[d]}</span>` : ''}
      <span class="cr-arrows">
        <button type="button" class="cr-up" aria-label="Move up">▲</button>
        <button type="button" class="cr-down" aria-label="Move down">▼</button>
      </span>
      ${open ? `<span class="cr-lock-row">${DEPTH_LOCKS.map(k =>
        `<button type="button" class="cr-lock${d === k ? ' locked' : ''}" data-depth="${k}">${DEPTH_BADGE[k]}</button>`
      ).join('')}</span>` : ''}`;

    card.addEventListener('dragstart', e => {
      e.dataTransfer.setData('text/plain', slug);
      card.classList.add('dragging');
    });
    card.addEventListener('dragend', () => card.classList.remove('dragging'));
    card.addEventListener('dragover', e => e.preventDefault());
    card.addEventListener('drop', e => {
      e.preventDefault();
      const from = e.dataTransfer.getData('text/plain');
      if (!from || from === slug) return;
      moveSection(from, sectionOrder.indexOf(slug));
    });
    // click the card = open its Brief / Mix / Detailed lock row
    card.addEventListener('click', () => {
      openDepthSlug = open ? null : slug;
      renderComposingRoom();
    });
    const btn = (elm, fn) => elm.addEventListener('click', e => {
      e.stopPropagation();                 // arrows & locks don't toggle the row
      fn();
    });
    btn(card.querySelector('.cr-up'),   () => moveSection(slug, i - 1));
    btn(card.querySelector('.cr-down'), () => moveSection(slug, i + 1));
    card.querySelectorAll('.cr-lock').forEach(b =>
      btn(b, () => setDepthLock(slug, b.dataset.depth)));
    board.appendChild(card);
  });

  const fixed = document.createElement('div');
  fixed.className = 'cr-card fixed';
  fixed.innerHTML = `<span class="cr-n">✦</span>
    <span class="cr-name">Puzzles + Your Journal</span>
    <span class="cr-tag">always the back page</span>`;
  board.appendChild(fixed);

  document.getElementById('crStatus').textContent = customOrder
    ? 'Custom edition — this exact sequence prints, each category written the way you locked it.'
    : 'Standard edition order. Drag a card (or use ▲▼) to re-sequence; click one to lock Brief / Mix / Detailed.';
}

function moveSection(slug, toIndex) {
  const from = sectionOrder.indexOf(slug);
  if (from < 0 || toIndex < 0 || toIndex >= sectionOrder.length) return;
  sectionOrder.splice(from, 1);
  sectionOrder.splice(toIndex, 0, slug);
  customOrder = true;
  renderComposingRoom();
}

function initComposingRoom() {
  const standard = standardSectionOrder();
  if (customOrder && sectionOrder.length) {
    // returning reader: keep their saved order, refreshed against the
    // sections their current answers actually produce
    const valid = sectionOrder.filter(s => standard.includes(s));
    sectionOrder = [...valid, ...standard.filter(s => !valid.includes(s))];
    Object.keys(sectionDepth).forEach(s => {
      if (!standard.includes(s)) delete sectionDepth[s];
    });
  } else {
    sectionOrder = standard;
    customOrder = false;
  }
  openDepthSlug = null;
  renderDepthTrio();
  renderComposingRoom();
  document.getElementById('crReset').onclick = () => {
    sectionOrder = standardSectionOrder();
    sectionDepth = {};
    openDepthSlug = null;
    customOrder = false;
    renderComposingRoom();
  };
}

// ── AUTH & SERVER-SIDE SUBSCRIPTION ──────────────────────────────────────────
// The saved profile lives on the server (profiles/user_*.json) — the daily
// press reads it every morning. The browser only keeps the session token.

// config.js (loaded before this file) sets window.BA_API per environment
const API = window.BA_API || 'http://localhost:8000';
const TOKEN_KEY = 'ba_token';

function getToken() { return localStorage.getItem(TOKEN_KEY); }
function setToken(t) { localStorage.setItem(TOKEN_KEY, t); }
function clearToken() { localStorage.removeItem(TOKEN_KEY); }

function authHeaders() {
  const t = getToken();
  return t ? { 'Authorization': 'Bearer ' + t } : {};
}

let authMode = 'login'; // or 'signup'

function setAuthMode(mode) {
  authMode = mode;
  const signup = mode === 'signup';
  document.getElementById('authNameField').classList.toggle('hidden', !signup);
  document.getElementById('authTitle').textContent = signup ? 'Start Your Subscription' : 'Subscriber Sign-In';
  document.getElementById('authBtn').textContent = signup ? 'Subscribe →' : 'Sign in →';
  document.getElementById('authToggleText').textContent = signup ? 'Already a reader?' : 'New reader?';
  document.getElementById('authToggleLink').textContent = signup ? 'Sign in instead' : 'Start your subscription';
  document.getElementById('authPassword').autocomplete = signup ? 'new-password' : 'current-password';
}

function showAuth() {
  document.getElementById('appUser').classList.add('hidden');
  document.getElementById('intakeSection').classList.add('hidden');
  document.getElementById('profileSection').classList.add('hidden');
  document.getElementById('newspaper').classList.add('hidden');
  document.getElementById('authSection').classList.remove('hidden');
  setStep(1);
}

function enterPortal(profile) {
  document.getElementById('authSection').classList.add('hidden');
  document.getElementById('userEmail').textContent = profile.email;
  document.getElementById('appUser').classList.remove('hidden');
  const hadProfile = applyServerProfile(profile);
  rerenderAllTiles();
  renderCountryChips();
  renderCountryList('');
  renderFollowChips();
  updateCities();
  document.getElementById('intakeSection').classList.remove('hidden');
  setStep(1);
  if (hadProfile) {
    showNotice(`Welcome back, ${profile.name || 'reader'} — your subscription is on file. ` +
      `Change anything and regenerate, or just wait for tomorrow's email.`, 'info');
  }
  window.scrollTo(0, 0);
}

function applyServerProfile(profile) {
  const a = profile.answers;
  if (!a) {
    document.getElementById('inputName').value = profile.name || '';
    return false;
  }
  document.getElementById('inputName').value = a.name || profile.name || '';
  document.getElementById('inputAge').value  = a.age || '';
  sel.gender   = a.gender || null;
  sel.persona  = a.persona || null;
  sel.industry = a.industry || null;
  sel.tone     = a.tone || null;
  sel.when     = a.when || null;
  sel.phone    = a.phone || null;
  sel.depth    = a.depth || null;
  sel.length   = a.length || null;
  sel.visuals  = a.visuals || null;
  sel.photos   = a.photos || null;
  sel.countries = new Set(a.countries || []);
  sel.cities    = new Set(a.cities || []);
  sel.topics    = new Set(a.topics || []);
  sel.fun       = new Set(a.fun || []);
  sel.games     = new Set(a.games || []);
  sel.keepOut   = new Set(a.keepOut || []);
  sel.follows   = [...(a.follows || [])];
  (a.special_dates || []).forEach((d, i) => {
    if (i > 2) return;
    document.getElementById('date' + i).value  = d.date || '';
    document.getElementById('label' + i).value = d.label || '';
  });
  document.getElementById('openNotes').value = profile.notes || '';
  // saved running order; a v2-era page_plan flattens into the sequence
  sectionOrder = (profile.section_order && profile.section_order.length)
    ? profile.section_order
    : (profile.page_plan || []).flat();
  sectionDepth = profile.section_depth || {};
  customOrder  = !!profile.custom_order;
  return true;
}

function rerenderAllTiles() {
  renderTiles('genderGrid',   GENDER,      'gender');
  renderTiles('personaGrid',  PERSONA,     'persona');
  renderTiles('topicsGrid',   TOPICS,      'topics');
  renderTiles('industryGrid', INDUSTRIES,  'industry');
  renderTiles('funGrid',      FUN,         'fun');
  renderTiles('gamesGrid',    GAMES,       'games');
  renderTiles('toneGrid',     TONES,       'tone');
  renderTiles('whenGrid',     WHEN,        'when');
  renderTiles('keepOutGrid',  KEEP_OUT,    'keepOut');
  renderTiles('phoneGrid',    PHONE,       'phone');
  renderTiles('depthGrid',    DEPTH,       'depth');
  renderTiles('lengthGrid',   LENGTH,      'length');
  renderTiles('visualsGrid',  VISUALS,     'visuals');
  renderTiles('photosGrid',   PHOTOS,      'photos');
}

async function submitAuth() {
  const email    = document.getElementById('authEmail').value.trim();
  const password = document.getElementById('authPassword').value;
  const name     = document.getElementById('authName').value.trim();
  if (!email || !password || (authMode === 'signup' && !name)) {
    showNotice('The front desk needs ' + (authMode === 'signup' ? 'your name, email and a password.' : 'your email and password.'));
    return;
  }
  const btn = document.getElementById('authBtn');
  setPending(btn, authMode === 'signup' ? 'Opening your file…' : 'Checking the ledger…');
  try {
    const res = await fetch(`${API}/${authMode === 'signup' ? 'signup' : 'login'}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password, name }),
    });
    const data = await res.json();
    if (!res.ok) { showNotice(data.error || 'Something went wrong at the front desk.'); return; }
    setToken(data.token);
    enterPortal(data);
  } catch (err) {
    console.error('Auth error:', err);
    showNotice('The front desk is unreachable — is the press (backend) running?');
  } finally {
    clearPending(btn);
  }
}

// ── SIGN IN WITH GOOGLE (optional — hidden unless BA_GOOGLE_CLIENT_ID is set) ──

function initGoogleSignIn(attempt = 0) {
  const clientId = window.BA_GOOGLE_CLIENT_ID;
  if (!clientId) return;                       // feature off — button stays hidden
  if (!window.google?.accounts?.id) {          // GIS script still loading
    if (attempt < 20) setTimeout(() => initGoogleSignIn(attempt + 1), 250);
    return;
  }
  google.accounts.id.initialize({ client_id: clientId, callback: onGoogleCredential });
  google.accounts.id.renderButton(document.getElementById('gsiButton'), {
    theme: 'outline', size: 'large', text: 'continue_with', width: 280,
  });
  document.getElementById('authDivider').classList.remove('hidden');
  document.getElementById('gsiButton').classList.remove('hidden');
}

async function onGoogleCredential(resp) {
  try {
    const res  = await fetch(`${API}/auth/google`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ credential: resp.credential }),
    });
    const data = await res.json();
    if (!res.ok) { showNotice(data.error || 'Google sign-in failed at the front desk.'); return; }
    setToken(data.token);
    enterPortal(data);
  } catch (err) {
    console.error('Google auth error:', err);
    showNotice('The front desk is unreachable — is the press (backend) running?');
  }
}

// ── MY PAGE (the Community Wire: profile, publishing, friends) ────────────────

let ppEmail   = null;       // whose page is on screen
let wireKind  = 'thought';

function hideAllSheets() {
  ['authSection', 'intakeSection', 'profileSection', 'newspaper', 'profilePage']
    .forEach(id => document.getElementById(id).classList.add('hidden'));
}

async function openProfile(email) {
  try {
    const res  = await fetch(`${API}/profile/${encodeURIComponent(email)}`, { headers: authHeaders() });
    const data = await res.json();
    if (!res.ok) { showNotice(data.error || 'That page is missing from the archive.'); return; }
    ppEmail = email;
    renderProfilePage(data);
    hideAllSheets();
    document.getElementById('profilePage').classList.remove('hidden');
    window.scrollTo(0, 0);
  } catch (err) {
    console.error('Profile error:', err);
    showNotice('The wire to the archive is down — is the press running?');
  }
}

function renderProfilePage(data) {
  const p    = data.profile;
  const self = data.relationship === 'self';
  document.getElementById('ppName').textContent     = p.name || p.email;
  document.getElementById('ppLocation').textContent = p.location || 'location unlisted';
  document.getElementById('ppSince').textContent    = p.member_since || '—';
  document.getElementById('ppBio').textContent      = p.bio || '';
  document.getElementById('ppEarRight').innerHTML   = `<b>Member</b><br>since ${p.member_since || '—'}`;
  document.getElementById('ppEarLeft').innerHTML    =
    `<b>THE WIRE</b><br>${self ? 'Your Page' : "Reader's Page"}`;

  // own-page controls vs friendship button
  document.getElementById('ppOwnMeta').classList.toggle('hidden', !self);
  document.getElementById('wireDesk').classList.toggle('hidden', !self);
  document.getElementById('ppAddRow').classList.toggle('hidden', !self);
  if (self) {
    document.getElementById('ppLocationInput').value = p.location || '';
    document.getElementById('ppBioInput').value      = p.bio || '';
    const a = data.address || {};
    document.getElementById('addrStreet').value  = a.street || '';
    document.getElementById('addrCity').value    = a.city || '';
    document.getElementById('addrRegion').value  = a.region || '';
    document.getElementById('addrPostal').value  = a.postal || '';
    document.getElementById('addrCountry').value = a.country || '';
    document.getElementById('addrLat').value     = a.lat ?? '';
    document.getElementById('addrLon').value     = a.lon ?? '';
    document.getElementById('ppGeoStatus').textContent = '';
  }
  const rel = document.getElementById('ppRelation');
  rel.classList.toggle('hidden', self);
  if (!self) {
    const btn  = document.getElementById('ppAddFriend');
    const note = document.getElementById('ppRelNote');
    btn.classList.toggle('hidden', data.relationship !== 'none');
    note.textContent =
      data.relationship === 'friends'     ? 'In your circle ✓' :
      data.relationship === 'pending_out' ? 'Request sent — awaiting their nod.' :
      data.relationship === 'pending_in'  ? 'They asked you — respond on your page.' : '';
  }

  // requests (own page only)
  const reqBox = document.getElementById('ppRequestsBox');
  reqBox.classList.toggle('hidden', !self || !data.requests.length);
  const reqWrap = document.getElementById('ppRequests');
  reqWrap.innerHTML = '';
  (data.requests || []).forEach(r => {
    const row = document.createElement('div');
    row.className = 'pp-req';
    row.innerHTML = `<span>${r.name || r.email}</span>
      <span><button type="button" class="ghost-btn" data-acc="1">Accept</button>
      <button type="button" class="ghost-btn" data-acc="0">Decline</button></span>`;
    row.querySelectorAll('button').forEach(b => b.addEventListener('click', async () => {
      await fetch(`${API}/friends/respond`, {
        method: 'POST', headers: { 'Content-Type': 'application/json', ...authHeaders() },
        body: JSON.stringify({ email: r.email, accept: b.dataset.acc === '1' }),
      });
      openProfile(ppEmail);
    }));
    reqWrap.appendChild(row);
  });

  // friends
  const frWrap = document.getElementById('ppFriends');
  frWrap.innerHTML = data.friends.length ? '' :
    '<p class="pp-empty">No friends in the circle yet.</p>';
  data.friends.forEach(f => {
    const a = document.createElement('button');
    a.type = 'button';
    a.className = 'pp-friend';
    a.innerHTML = `${f.name || f.email}${f.location ? `<span class="tile-sub">${f.location}</span>` : ''}`;
    a.addEventListener('click', () => openProfile(f.email));
    frWrap.appendChild(a);
  });

  // timeline (paper-first: server only sends printed pieces of others)
  const tl = document.getElementById('ppTimeline');
  tl.innerHTML = data.timeline.length ? '' :
    `<p class="pp-empty">${self ? 'Nothing published yet — the Wire Desk above awaits.' : 'Nothing in print yet.'}</p>`;
  data.timeline.forEach(post => tl.appendChild(renderPost(post, data.relationship)));
}

function renderPost(post, relationship) {
  const el = document.createElement('div');
  el.className = 'pp-post' + (post.printed ? '' : ' pending');
  const myEmail = document.getElementById('userEmail').textContent;
  const liked   = (post.likes || []).includes(myEmail);
  const kindTag = post.kind === 'classified' ? 'CLASSIFIED' : 'THOUGHT';
  el.innerHTML = `
    <div class="pp-post-head"><span class="cr-depth">${kindTag}</span>
      <span class="pp-date">${post.printed
        ? `ran in the ${post.print_date} edition`
        : 'at the presses — prints tomorrow morning'}</span></div>
    ${post.title ? `<h3 class="pp-post-title">${post.title}</h3>` : ''}
    <p class="pp-post-body">${post.body}${post.price ? ` · <b>${post.price}</b>` : ''}</p>
    ${post.printed ? `
      <div class="pp-social">
        <button type="button" class="pp-like${liked ? ' liked' : ''}">♥ ${(post.likes || []).length}</button>
        <span class="pp-comment-count">${(post.comments || []).length} responses</span>
      </div>
      <div class="pp-comments">${(post.comments || []).map(c =>
        `<p class="pp-comment"><b>${c.email.split('@')[0]}</b> ${c.body}</p>`).join('')}</div>
      <div class="chat-row pp-comment-row">
        <input type="text" placeholder="Respond to this piece…">
        <button type="button" class="send-btn">Send</button>
      </div>` : ''}`;

  if (post.printed) {
    el.querySelector('.pp-like').addEventListener('click', async () => {
      const r = await fetch(`${API}/posts/${post.id}/like`, { method: 'POST', headers: authHeaders() });
      if (r.ok) openProfile(ppEmail);
      else showNotice((await r.json()).error || 'The wire refused that.');
    });
    const input = el.querySelector('.pp-comment-row input');
    const send  = async () => {
      if (!input.value.trim()) return;
      const r = await fetch(`${API}/posts/${post.id}/comments`, {
        method: 'POST', headers: { 'Content-Type': 'application/json', ...authHeaders() },
        body: JSON.stringify({ body: input.value.trim() }),
      });
      if (r.ok) openProfile(ppEmail);
      else showNotice((await r.json()).error || 'The wire refused that.');
    };
    el.querySelector('.pp-comment-row .send-btn').addEventListener('click', send);
    input.addEventListener('keydown', e => { if (e.key === 'Enter') send(); });
  }
  return el;
}

function initWireDesk() {
  document.getElementById('myPageBtn').addEventListener('click', () =>
    openProfile(document.getElementById('userEmail').textContent));
  document.getElementById('ppBack').addEventListener('click', () => {
    hideAllSheets();
    document.getElementById('intakeSection').classList.remove('hidden');
    setStep(1);
    window.scrollTo(0, 0);
  });

  document.querySelectorAll('#wireKind .tile').forEach(t => t.addEventListener('click', () => {
    document.querySelectorAll('#wireKind .tile').forEach(x => x.classList.remove('selected'));
    t.classList.add('selected');
    wireKind = t.dataset.kind;
    document.getElementById('wirePrice').classList.toggle('hidden', wireKind !== 'classified');
    updateWireCount();
  }));
  const body = document.getElementById('wireBody');
  const updateWireCount = () => {
    const cap = wireKind === 'classified' ? 60 : 120;
    const n = body.value.trim() ? body.value.trim().split(/\s+/).length : 0;
    const el = document.getElementById('wireCount');
    el.textContent = `${n} / ${cap} words`;
    el.classList.toggle('over', n > cap);
  };
  body.addEventListener('input', updateWireCount);

  document.getElementById('wirePublish').addEventListener('click', async () => {
    const payload = {
      kind:  wireKind,
      title: document.getElementById('wireTitle').value.trim(),
      body:  body.value.trim(),
      price: document.getElementById('wirePrice').value.trim(),
    };
    const r = await fetch(`${API}/posts`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify(payload),
    });
    const data = await r.json();
    if (!r.ok) { showNotice(data.error || 'The press rejected that piece.'); return; }
    showNotice(data.note, 'info');
    document.getElementById('wireTitle').value = '';
    body.value = '';
    document.getElementById('wirePrice').value = '';
    updateWireCount();
    openProfile(ppEmail);
  });

  document.getElementById('ppSaveMeta').addEventListener('click', async () => {
    await fetch(`${API}/profile`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({
        location: document.getElementById('ppLocationInput').value,
        bio:      document.getElementById('ppBioInput').value,
        address: {
          street:  document.getElementById('addrStreet').value,
          city:    document.getElementById('addrCity').value,
          region:  document.getElementById('addrRegion').value,
          postal:  document.getElementById('addrPostal').value,
          country: document.getElementById('addrCountry').value,
          lat: parseFloat(document.getElementById('addrLat').value) || null,
          lon: parseFloat(document.getElementById('addrLon').value) || null,
        },
      }),
    });
    showNotice('Filed with the front desk — your details are on record.', 'info');
    openProfile(ppEmail);
  });

  // 📍 auto-detect: browser geolocation → OpenStreetMap reverse geocode.
  // Free, keyless; the address stays private to the reader.
  document.getElementById('ppGeoBtn').addEventListener('click', () => {
    const status = document.getElementById('ppGeoStatus');
    if (!navigator.geolocation) { status.textContent = 'This browser keeps its whereabouts secret.'; return; }
    status.textContent = 'Locating…';
    navigator.geolocation.getCurrentPosition(async pos => {
      const { latitude: lat, longitude: lon } = pos.coords;
      document.getElementById('addrLat').value = lat;
      document.getElementById('addrLon').value = lon;
      try {
        const r = await fetch(`https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${lat}&lon=${lon}`,
                              { headers: { 'Accept': 'application/json' } });
        const d = await r.json();
        const a = d.address || {};
        const road  = [a.house_number, a.road].filter(Boolean).join(' ');
        const city  = a.city || a.town || a.village || '';
        const hood  = a.suburb || a.neighbourhood || a.borough || '';
        if (road) document.getElementById('addrStreet').value = road;
        if (city) document.getElementById('addrCity').value = city;
        if (a.state)    document.getElementById('addrRegion').value = a.state;
        if (a.postcode) document.getElementById('addrPostal').value = a.postcode;
        if (a.country)  document.getElementById('addrCountry').value = a.country;
        const label = [hood, city].filter(Boolean).join(', ') || city;
        if (label) document.getElementById('ppLocationInput').value = label;
        status.textContent = 'Found you — check the details, then Save.';
      } catch {
        status.textContent = `Pinned (${lat.toFixed(3)}, ${lon.toFixed(3)}) — type the address in.`;
      }
    }, () => { status.textContent = 'Location permission declined — type it in instead.'; },
    { timeout: 10000 });
  });

  // neighbourhood autocomplete while typing (Open-Meteo geocoding, keyless —
  // the same service the weather almanac uses)
  let locTimer = null;
  document.getElementById('ppLocationInput').addEventListener('input', e => {
    clearTimeout(locTimer);
    const q = e.target.value.trim();
    if (q.length < 3) return;
    locTimer = setTimeout(async () => {
      try {
        const r = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(q)}&count=5`);
        const d = await r.json();
        const dl = document.getElementById('locSuggest');
        dl.innerHTML = '';
        (d.results || []).forEach(x => {
          const opt = document.createElement('option');
          opt.value = [x.name, x.admin1 || x.country].filter(Boolean).join(', ');
          dl.appendChild(opt);
        });
      } catch { /* suggestions are a nicety — typing still works */ }
    }, 300);
  });

  document.getElementById('ppSendRequest').addEventListener('click', async () => {
    const email = document.getElementById('ppFriendEmail').value.trim();
    if (!email) return;
    const r = await fetch(`${API}/friends/request`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ email }),
    });
    const data = await r.json();
    showNotice(r.ok ? 'Request sent — they\'ll see it on their page.' : data.error,
               r.ok ? 'info' : undefined);
    document.getElementById('ppFriendEmail').value = '';
    if (r.ok) openProfile(ppEmail);
  });

  document.getElementById('ppAddFriend').addEventListener('click', async () => {
    const r = await fetch(`${API}/friends/request`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', ...authHeaders() },
      body: JSON.stringify({ email: ppEmail }),
    });
    const data = await r.json();
    if (!r.ok) showNotice(data.error);
    openProfile(ppEmail);
  });
}

async function trySession() {
  if (!getToken()) { showAuth(); return; }
  try {
    const res = await fetch(`${API}/me`, { headers: authHeaders() });
    if (!res.ok) { clearToken(); showAuth(); return; }
    enterPortal(await res.json());
  } catch (err) {
    showAuth();
  }
}

function signOut() {
  clearToken();
  location.reload();
}

// ── INIT ──────────────────────────────────────────────────────────────────────

window.addEventListener('DOMContentLoaded', () => {
  renderTiles('genderGrid',   GENDER,      'gender');
  renderTiles('personaGrid',  PERSONA,     'persona');
  renderTiles('topicsGrid',   TOPICS,      'topics');
  renderTiles('industryGrid', INDUSTRIES,  'industry');
  renderTiles('funGrid',      FUN,         'fun');
  renderTiles('gamesGrid',    GAMES,       'games');
  renderTiles('toneGrid',     TONES,       'tone');
  renderTiles('whenGrid',     WHEN,        'when');
  renderTiles('keepOutGrid',  KEEP_OUT,    'keepOut');
  renderTiles('phoneGrid',    PHONE,       'phone');
  renderTiles('depthGrid',    DEPTH,       'depth');
  renderTiles('lengthGrid',   LENGTH,      'length');
  renderTiles('visualsGrid',  VISUALS,     'visuals');
  renderTiles('photosGrid',   PHOTOS,      'photos');
  initCountryDropdown();
  initFollows();

  // Front Desk wiring
  document.getElementById('authBtn').addEventListener('click', submitAuth);
  document.getElementById('authToggleLink').addEventListener('click', e => {
    e.preventDefault();
    setAuthMode(authMode === 'login' ? 'signup' : 'login');
  });
  document.getElementById('authPassword').addEventListener('keydown', e => {
    if (e.key === 'Enter') submitAuth();
  });
  document.getElementById('signOutBtn').addEventListener('click', signOut);
  trySession();
  initGoogleSignIn();
  initWireDesk();

  document.getElementById('buildProfileBtn').addEventListener('click', buildProfile);
  document.getElementById('chatSendBtn').addEventListener('click', sendChat);
  document.getElementById('chatInput').addEventListener('keydown', e => {
    if (e.key === 'Enter') sendChat();
  });
  document.getElementById('generateBtn').addEventListener('click', generateIssue);
  document.getElementById('printAnotherBtn').addEventListener('click', () => {
    document.getElementById('newspaper').classList.add('hidden');
    document.getElementById('intakeSection').classList.remove('hidden');
    setStep(1);
    window.scrollTo(0, 0);
  });

  // back-and-forth between screens — state lives in `sel`/DOM, so nothing is lost
  document.getElementById('backToIntake').addEventListener('click', () => {
    document.getElementById('profileSection').classList.add('hidden');
    document.getElementById('intakeSection').classList.remove('hidden');
    setStep(1);
    window.scrollTo(0, 0);
  });
  document.getElementById('backToPress').addEventListener('click', () => {
    document.getElementById('newspaper').classList.add('hidden');
    document.getElementById('profileSection').classList.remove('hidden');
    setStep(2);
    window.scrollTo(0, 0);
  });

  document.querySelectorAll('.layout-icon').forEach(icon => {
    icon.addEventListener('click', e => {
      document.querySelectorAll('.layout-icon').forEach(i => i.classList.remove('selected'));
      e.currentTarget.classList.add('selected');
      selectedLayout = e.currentTarget.dataset.layout;
    });
  });

  document.querySelectorAll('.theme-swatch').forEach(swatch => {
    swatch.addEventListener('click', e => {
      document.querySelectorAll('.theme-swatch').forEach(s => s.classList.remove('selected'));
      e.currentTarget.classList.add('selected');
      selectedTheme = e.currentTarget.dataset.theme;
    });
  });
});

// ── BUILD PROFILE ─────────────────────────────────────────────────────────────

async function buildProfile() {
  const answers = {
    name:      document.getElementById('inputName').value.trim(),
    age:       document.getElementById('inputAge').value.trim(),
    gender:    sel.gender,
    persona:   sel.persona,
    countries: [...sel.countries],
    cities:    [...sel.cities],
    topics:    [...sel.topics],
    industry:  sel.industry,
    fun:       [...sel.fun],
    games:     [...sel.games],
    tone:      sel.tone,
    when:      sel.when,
    keepOut:   [...sel.keepOut],
    phone:     sel.phone,
    depth:     sel.depth,
    length:    sel.length,
    visuals:   sel.visuals,
    photos:    sel.photos,
    follows:   [...sel.follows],
    special_dates: [
      { date: (document.getElementById('date0')?.value || '').trim(), label: (document.getElementById('label0')?.value || '').trim() },
      { date: (document.getElementById('date1')?.value || '').trim(), label: (document.getElementById('label1')?.value || '').trim() },
      { date: (document.getElementById('date2')?.value || '').trim(), label: (document.getElementById('label2')?.value || '').trim() },
    ].filter(d => d.date && d.label),
  };
  const notes = document.getElementById('openNotes').value.trim();

  const missing = [];
  if (!answers.name) missing.push('your name (The Reader)');
  if (answers.countries.length === 0) missing.push('at least one country (Section A)');
  if (answers.topics.length === 0) missing.push('a topic (Section B)');
  if (missing.length) {
    showNotice('Before the editor can file you: add ' + missing.join(', ') + '.');
    window.scrollTo({ top: 0, behavior: 'smooth' });
    return;
  }
  capturedAnswers = answers;

  const btn = document.getElementById('buildProfileBtn');
  setPending(btn, 'Wiring the editor…');
  document.getElementById('intakeSection').classList.add('hidden');
  toggleLoading(true, 'profile');

  try {
    const res  = await fetch(`${API}/create_profile`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ answers, notes }),
    });
    const data = await res.json();
    currentProfile = (data.profile || '').replace(/^#+\s*/gm, '').replace(/\*/g, '');
    document.getElementById('profileText').textContent = currentProfile;
    toggleLoading(false);
    initComposingRoom();
    setStep(2);
    document.getElementById('profileSection').classList.remove('hidden');
    window.scrollTo(0, 0);
  } catch (err) {
    console.error('Profile error:', err);
    toggleLoading(false);
    showNotice("The wire to the editor is down — check that the press (backend) is running, then try again.");
    document.getElementById('intakeSection').classList.remove('hidden');
  } finally {
    clearPending(document.getElementById('buildProfileBtn'));
  }
}

// ── CHAT UPDATE ───────────────────────────────────────────────────────────────

async function sendChat() {
  const input   = document.getElementById('chatInput');
  const message = input.value.trim();
  if (!message) return;

  input.value = '';
  const btn = document.getElementById('chatSendBtn');
  btn.disabled    = true;
  btn.textContent = '…';

  try {
    const res  = await fetch(`${API}/update_profile`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ profile: currentProfile, message }),
    });
    const data = await res.json();
    currentProfile = data.profile;
    document.getElementById('profileText').textContent = currentProfile;
  } catch (err) {
    console.error('Chat error:', err);
  } finally {
    btn.disabled    = false;
    btn.textContent = 'Send';
  }
}

// ── GENERATE ISSUE ────────────────────────────────────────────────────────────

function generateIssue() {
  const topics = sel.topics.size > 0 ? [...sel.topics] : ['general news'];

  setStep(3);
  setPending(document.getElementById('generateBtn'), 'Rolling the presses…');
  document.getElementById('profileSection').classList.add('hidden');
  toggleLoading(true, 'generate');

  fetch(`${API}/generate_journal`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body:    JSON.stringify({
      topics,
      layout:        selectedLayout,
      theme:         selectedTheme,
      profile:       currentProfile,
      answers:       capturedAnswers,
      notes:         document.getElementById('openNotes').value.trim(),
      section_depth: sectionDepth,
      section_order: customOrder ? sectionOrder : [],
    }),
  })
  .then(r => {
    if (r.status === 401) { clearToken(); showAuth(); throw new Error('signed out'); }
    if (!r.ok) throw new Error('press error ' + r.status);
    return r.json();
  })
  .then(data => {
    // job-based press: poll until the worker finishes (legacy sync response
    // still handled for the old backend)
    if (data.path) return data;
    if (!data.job_id) throw new Error('no job in response');
    return pollJob(data.job_id);
  })
  .then(data => {
    toggleLoading(false);
    showResult(data.path, data.preview, data.issues || [], data.email_daily);
  })
  .catch(err => {
    console.error('Generate error:', err);
    toggleLoading(false);
    showNotice(err.pressError || 'The press jammed — your issue was not generated. Try again in a moment.');
    document.getElementById('profileSection').classList.remove('hidden');
  })
  .finally(() => clearPending(document.getElementById('generateBtn')));
}

function pollJob(jobId) {
  // the press takes 5–10 minutes; poll gently, give up after 20
  const started = Date.now();
  return new Promise((resolve, reject) => {
    const tick = () => {
      if (Date.now() - started > 20 * 60 * 1000) {
        return reject(new Error('press timeout'));
      }
      fetch(`${API}/jobs/${jobId}`, { headers: authHeaders() })
        .then(r => r.json())
        .then(job => {
          if (job.status === 'done' && job.result) return resolve(job.result);
          if (job.status === 'failed') {
            const e = new Error('press failed');
            e.pressError = 'The press jammed: ' + (job.error || 'unknown fault') +
                           ' — try again in a moment.';
            return reject(e);
          }
          setTimeout(tick, 5000);
        })
        .catch(() => setTimeout(tick, 8000));   // transient network blip — keep polling
    };
    tick();
  });
}

// ── RESULT SCREEN ─────────────────────────────────────────────────────────────

function renderPastIssues(issues) {
  const wrap = document.getElementById('pastIssues');
  wrap.innerHTML = '';
  if (!issues || issues.length < 2) { wrap.classList.add('hidden'); return; }
  wrap.classList.remove('hidden');
  const head = document.createElement('div');
  head.className = 'past-head';
  head.textContent = 'Past editions · last ' + issues.length + ' days';
  wrap.appendChild(head);
  issues.forEach(it => {
    const row = document.createElement('a');
    row.className = 'past-row';
    row.href = it.path;
    row.target = '_blank';
    row.rel = 'noopener';
    row.innerHTML = `<span>${it.date}</span><span class="past-open">open →</span>`;
    wrap.appendChild(row);
  });
}

function showResult(pdfUrl, previewUrl, issues = [], emailDaily = false) {
  document.getElementById('dailyNote').textContent = emailDaily
    ? 'Your subscription is on file — from tomorrow, each morning\'s edition lands in your inbox automatically.'
    : 'Your subscription is on file. Email delivery isn\'t switched on yet — issues appear here whenever you generate.';
  const img = document.getElementById('previewImg');
  const fb  = document.getElementById('previewFallback');
  if (previewUrl) {
    img.src = previewUrl + '?t=' + Date.now();
    img.classList.remove('hidden');
    fb.classList.add('hidden');
  } else {
    img.classList.add('hidden');
    fb.classList.remove('hidden');
  }
  document.getElementById('openBtn').href = pdfUrl;
  const dl = document.getElementById('downloadBtn');
  dl.href = pdfUrl;
  dl.download = pdfUrl.split('/').pop();
  const today = new Date().toLocaleDateString('en-US',
    { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });
  document.getElementById('resultMeta').textContent =
    `Printed for ${capturedAnswers.name || 'you'} · ${today}`;
  const nSections = (customOrder ? sectionOrder : standardSectionOrder()).length;
  document.getElementById('resultSections').textContent =
    `${nSections} sections + puzzles & journal`;
  renderPastIssues(issues);
  setStep(4);
  document.getElementById('newspaper').classList.remove('hidden');
  window.scrollTo(0, 0);
}

// ── LOADING ───────────────────────────────────────────────────────────────────

function toggleLoading(isLoading, mode = 'generate') {
  const section  = document.getElementById('loading');
  const messages = document.getElementById('loadingMessages');
  const elapsed  = document.getElementById('loadingElapsed');
  const note     = document.getElementById('loadingNote');
  const msgs = [
    'Wiring today\'s news off the telegraph…',
    'Setting your type, letter by letter…',
    'Inking the plates…',
    'Rolling the presses…',
    'Folding page one…',
    'Bundling your edition…',
  ];

  if (isLoading) {
    section.classList.remove('hidden');
    note.textContent = mode === 'generate'
      ? 'A real broadsheet takes a while to print — usually 5–10 minutes. Keep this tab open.'
      : '';
    let i = 0;
    messages.textContent = msgs[i];
    const t0 = Date.now();
    elapsed.textContent = '';
    const interval = setInterval(() => {
      i = (i + 1) % msgs.length;
      messages.textContent = msgs[i];
    }, 15000);
    const tick = setInterval(() => {
      const s = Math.floor((Date.now() - t0) / 1000);
      elapsed.textContent = mode === 'generate'
        ? `on the press for ${Math.floor(s / 60)}m ${String(s % 60).padStart(2, '0')}s`
        : '';
    }, 1000);
    section.dataset.intervalId = interval;
    section.dataset.tickId = tick;
  } else {
    section.classList.add('hidden');
    clearInterval(section.dataset.intervalId);
    clearInterval(section.dataset.tickId);
  }
}
