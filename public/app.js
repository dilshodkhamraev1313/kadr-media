// ============================================================
//  Kadr Media Dashboard — Frontend
// ============================================================

const STAGES = [
  { key: 'ssenariy', label: 'Ssenariy' },
  { key: 'syomka',   label: 'Syomka' },
  { key: 'montaj',   label: 'Montaj' },
  { key: 'tasdiq',   label: 'Tasdiq' },
  { key: 'joylash',  label: 'Joylash' },
];
const STATUS_LABEL = { kutilmoqda: 'Kutilmoqda', jarayonda: 'Jarayonda', tayyor: 'Tayyor' };
const COLORS = ['#0a84ff', '#bf5af2', '#ff9f0a', '#30d158', '#ff375f', '#ffd60a', '#64d2ff', '#ff453a'];

const SCRIPT_ST = {
  yozilmoqda:        { label: 'Yozilmoqda',        dot: '🟡', cls: 'st-yellow' },
  tasdiq_kutilmoqda: { label: 'Tasdiq kutilmoqda', dot: '🟠', cls: 'st-orange' },
  tasdiqlandi:       { label: 'Tasdiqlandi',       dot: '🟢', cls: 'st-green' },
  qaytarildi:        { label: 'Qaytarildi',        dot: '🔴', cls: 'st-red' },
};
const VIDEO_ST = {
  biriktirildi:   { label: 'Montaj kerak',    cls: 'st-yellow' },
  montaj_qilindi: { label: 'Sifat nazoratida', cls: 'st-orange' },
  sifat_ok:       { label: 'Rahbar qabulida',  cls: 'st-blue' },
  qabul_qilindi:  { label: 'Qabul · joylashga', cls: 'st-green' },
  joylandi:       { label: 'Joylandi ✓',       cls: 'st-green' },
  qaytarildi:     { label: 'Qaytarildi',       cls: 'st-red' },
  bekor_qilindi:  { label: 'Bekor qilindi',    cls: 'st-gray' },
};
const VIDEO_TYPE_LABEL = { reels: 'Reels', podcast: 'Podcast', youtube: 'YouTube video', ai_video: 'AI video', ai_karusel: 'AI karusel post', claude_reels: 'Claude reels montaj', claude_podcast: 'Claude podcast montaj', oblojka: 'Obloshka' };
const STUDIO_ROOMS_DEFAULT = {
  white: { label: '1-xona · White', color: '#0A84FF' },
  black: { label: '2-xona · Black', color: '#1C1C1E' },
};
const SHOOT_TYPE_LABEL = { reels: 'Reels', podcast: 'Podcast', youtube: 'YouTube video', vebinar: 'Vebinar', tadbir: 'Tadbir', kadr_media: 'Kadr Media' };
const LEAD_STAGES = {
  yangi: '🆕 Yangi', boglanildi: '📞 Bog\'lanildi', qiziqdi: '🔥 Qiziqdi',
  taklif: '📨 Taklif yuborildi', mijoz: '✅ Mijoz bo\'ldi', rad: '❌ Rad etildi',
};
const LEAD_STAGE_ORDER = ['yangi', 'boglanildi', 'qiziqdi', 'taklif', 'mijoz', 'rad'];
const CRM_USERS = ['Gulro'];
const LEAD_SOURCES = {
  reklama: 'Instagram/Telegram reklama', tavsiya: 'Tavsiya',
  sovuq: 'Sovuq qidiruv', boshqa: 'Sayt/boshqa', sayt: 'Premium sayt (target)', akademiya: 'Kadr Akademiya sayti', kadr_studio: 'Kadr Studio (Instagram forma)',
};
// Bron rangi MANBA bo'yicha: Kadr Studio = tilla, Kadr Media = ko'k (adashmaslik uchun)
const SOURCE_COLOR = { studio: '#D4AF37', media: '#0A84FF' };
// Tashqi syomka "har video" tizimi shu sanadan boshlab amal qiladi (eski syomkalarga tegmaydi)
const PERVIDEO_START = '2026-07-24';
const LOC_LABEL = { white: '1-xona · White', black: '2-xona · Black', tashqi: 'Boshqa joy (tashqi)', '': 'Boshqa joy' };
// Oylik kalendar katakchalarini quradi (studio + media umumiy)
function calMonthCells(events, y, m, pillFn) {
  const byDate = {};
  events.forEach((b) => { const d = b.bdate || b.sdate; if (d) (byDate[d] = byDate[d] || []).push(b); });
  const first = new Date(y, m, 1);
  const startDow = (first.getDay() + 6) % 7;
  const daysInMonth = new Date(y, m + 1, 0).getDate();
  const now = new Date();
  const todayISO = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
  const wd = ['Du', 'Se', 'Cho', 'Pa', 'Ju', 'Sha', 'Ya'];
  let cells = wd.map((d) => `<div class="cal-wd">${d}</div>`).join('');
  for (let i = 0; i < startDow; i++) cells += `<div class="cal-cell empty"></div>`;
  for (let day = 1; day <= daysInMonth; day++) {
    const iso = `${y}-${String(m + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
    const list = (byDate[iso] || []).slice().sort((a, b) => (a.start_time || '').localeCompare(b.start_time || ''));
    cells += `<div class="cal-cell${iso === todayISO ? ' today' : ''}" data-day="${iso}"><div class="cal-daynum">${day}</div>${list.map(pillFn).join('')}</div>`;
  }
  return cells;
}
// Studio broni kirita oladiganlar (faqat Dilshod va Gulmira)
const studioCanEdit = () => !!ME && ['Dilshod Khamraev', 'Gulmira'].includes(ME.name);

let ME = null;
let TOKEN = localStorage.getItem('km_token') || null;
let TIERS = {};
let RANKS = { ranks: [], prices: {}, step: 100 };
// Lavozim chipi (montajyor rangi/darajasi)
const rankChip = (v) => v && v.editor_rank_label
  ? `<span class="rank-chip rank-${esc(v.editor_rank)}">${v.editor_rank_icon || '🎖'} ${esc(v.editor_rank_label)}</span>` : '';
// Deadline chipi (montaj muddati / kechikkan)
function deadlineChip(v) {
  if (v.is_late) return `<span class="dl-chip dl-late">⏰ Kechikkan</span>`;
  if (v.deadline_at && ['biriktirildi', 'montaj_qilindi', 'sifat_ok', 'qaytarildi'].includes(v.status)) {
    if (v.overdue) return `<span class="dl-chip dl-late">⏰ Muddat o'tdi</span>`;
    const h = v.hours_left;
    if (h != null) {
      const cls = h < 6 ? 'dl-soon' : 'dl-ok';
      // Ko'p kunlik muddat bo'lsa — sanani ko'rsatamiz (3/kun taqsimot)
      if (h >= 24) return `<span class="dl-chip ${cls}">📅 ${fmtDate(v.deadline_at)} gacha</span>`;
      const txt = h >= 1 ? `${Math.round(h)} soat` : `${Math.round(h * 60)} daq`;
      return `<span class="dl-chip ${cls}">⏱ ${txt} qoldi</span>`;
    }
  }
  return '';
}
let VIEW = '';
let FILTER = 'all';
let SEARCH = '';
let PAYROLL_YM = ''; // Maosh sahifasida CEO tanlagan oy ('' = joriy oy)
const DATA = {}; // cache: projects, scripts, videos, editors, team, clients, finance, audit, cabinet

// ---------- Utils ----------
const $ = (s) => document.querySelector(s);
const $$ = (s) => Array.from(document.querySelectorAll(s));
const esc = (s) => (s == null ? '' : String(s)).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const initials = (n) => (n || '?').trim().split(/\s+/).map((w) => w[0]).slice(0, 2).join('').toUpperCase();
const colorFor = (n) => { let h = 0; for (const c of (n || '')) h = c.charCodeAt(0) + ((h << 5) - h); return COLORS[Math.abs(h) % COLORS.length]; };
const money = (n) => String(n || 0).replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + " so'm";

// ---------- Avatar ----------
// Kartalar uchun avatar HTML (rasm bo'lsa rasm, bo'lmasa bosh harflar)
function avatarEl(name, color, avatar, cls) {
  if (avatar) return `<div class="${cls} has-photo" style="background-image:url('${esc(avatar)}')"></div>`;
  return `<div class="${cls}" style="background:${color || colorFor(name)}">${initials(name)}</div>`;
}
// Mavjud DOM elementiga avatar qo'llash
function applyAvatar(el, name, color, avatar) {
  if (!el) return;
  if (avatar) {
    el.textContent = '';
    el.classList.add('has-photo');
    el.style.backgroundImage = `url('${avatar}')`;
    el.style.backgroundColor = 'transparent';
  } else {
    el.classList.remove('has-photo');
    el.textContent = initials(name);
    el.style.backgroundImage = '';
    el.style.background = color || colorFor(name);
  }
}
// Rasmni kichraytirib data URL (JPEG ~256px) qaytaradi
function resizeImage(file, max = 256) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const scale = Math.min(max / img.width, max / img.height, 1);
      const w = Math.round(img.width * scale), h = Math.round(img.height * scale);
      const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
      cv.getContext('2d').drawImage(img, 0, 0, w, h);
      resolve(cv.toDataURL('image/jpeg', 0.82));
    };
    img.onerror = reject;
    const fr = new FileReader();
    fr.onload = () => { img.src = fr.result; };
    fr.onerror = reject;
    fr.readAsDataURL(file);
  });
}
// Sidebar avatarni bosib rasm yuklash
function setupAvatarUpload() {
  const av = $('#meAvatar');
  if (!av || av._wired) return;
  av._wired = true;
  av.classList.add('editable');
  av.title = 'Rasm qo\'yish uchun bosing';
  let inp = $('#avatarInput');
  if (!inp) {
    inp = document.createElement('input');
    inp.type = 'file'; inp.accept = 'image/*'; inp.id = 'avatarInput'; inp.style.display = 'none';
    document.body.appendChild(inp);
  }
  av.addEventListener('click', () => inp.click());
  inp.addEventListener('change', async () => {
    const f = inp.files && inp.files[0];
    if (!f) return;
    try {
      const dataUrl = await resizeImage(f, 256);
      const res = await api('/api/avatar', { method: 'POST', body: JSON.stringify({ avatar: dataUrl }) });
      if (res.error) { toast(res.error); return; }
      ME.avatar = dataUrl;
      applyAvatar($('#meAvatar'), ME.name, ME.color, ME.avatar);
      toast('📷 Rasm qo\'yildi'); render();
    } catch (e) { toast('Rasmni yuklab bo\'lmadi'); }
    inp.value = '';
  });
}

const _inflight = {};
async function api(url, opts = {}) {
  const method = (opts.method || 'GET').toUpperCase();
  // Double-submit himoyasi: bir xil o'zgartiruvchi so'rov navbatda bo'lsa, uni takrorlamaymiz
  let key = null;
  if (method !== 'GET') {
    key = method + ' ' + url + ' ' + (opts.body || '');
    if (_inflight[key]) return _inflight[key];
  }
  const p = (async () => {
    const r = await fetch(url, { headers: { 'Content-Type': 'application/json', 'X-Token': TOKEN || '' }, ...opts });
    if (r.status === 401) { doLogout(); throw new Error('401'); }
    return r.json();
  })();
  if (key) { _inflight[key] = p; p.finally(() => { delete _inflight[key]; }); }
  return p;
}
function toast(msg) {
  const t = $('#toast'); t.textContent = msg; t.classList.remove('hidden');
  clearTimeout(t._t); t._t = setTimeout(() => t.classList.add('hidden'), 2400);
}
const UZ_MONTHS = ['yan', 'fev', 'mar', 'apr', 'may', 'iyn', 'iyl', 'avg', 'sen', 'okt', 'noy', 'dek'];
function fmtDate(d) {
  if (!d) return '—';
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(d));
  if (m) return parseInt(m[3], 10) + ' ' + UZ_MONTHS[parseInt(m[2], 10) - 1];
  return d;
}

// ============================================================
//  AUTH
// ============================================================
$('#loginForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const username = $('#loginUser').value.trim();
  const password = $('#loginPass').value;
  $('#loginBtn').textContent = 'Tekshirilmoqda...';
  $('#loginError').classList.add('hidden');
  try {
    const r = await fetch('/api/login', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    if (!r.ok) { const e = new Error(r.status >= 500 ? 'server' : 'bad'); e.status = r.status; throw e; }
    const d = await r.json();
    TOKEN = d.token; ME = d.user;
    localStorage.setItem('km_token', TOKEN);
    startApp();
  } catch (err) {
    // Server/baza xatosi (502/503/500) — "parol xato" deb aldamaymiz
    $('#loginError').textContent = (err && err.message === 'bad') ? 'Login yoki parol noto\'g\'ri'
      : 'Server yoki baza vaqtincha ishlamayapti. Parolingiz to\'g\'ri bo\'lishi mumkin — birozdan keyin qayta urinib ko\'ring.';
    $('#loginError').classList.remove('hidden');
  }
  $('#loginBtn').textContent = 'Kirish';
});

async function tryRestore() {
  if (!TOKEN) return showLogin();
  try {
    ME = await api('/api/me');
    if (ME && ME.id) startApp(); else showLogin();
  } catch (e) { showLogin(); }
}
function showLogin() { $('#login').classList.remove('hidden'); $('#app').classList.add('hidden'); }
function doLogout() {
  try { api('/api/logout', { method: 'POST' }); } catch (e) {}
  TOKEN = null; ME = null; localStorage.removeItem('km_token');
  location.reload();
}
$('#logoutBtn').addEventListener('click', doLogout);

async function startApp() {
  $('#login').classList.add('hidden');
  $('#app').classList.remove('hidden');
  $('#meName').textContent = ME.name;
  $('#meRole').textContent = ME.title || ME.role;
  applyAvatar($('#meAvatar'), ME.name, ME.color, ME.avatar);
  setupAvatarUpload();
  try { TIERS = await api('/api/tiers'); } catch (e) { TIERS = {}; }
  try { RANKS = await api('/api/ranks'); } catch (e) { RANKS = { ranks: [], prices: {}, step: 100 }; }
  buildNav();
  VIEW = NAV_FOR(ME.role)[0].view;
  // Telegram "CRMda ochish" tugmasi: /#crm-<lid> → CRM bo'limi + o'sha lid kartasi
  const m = (location.hash || '').match(/^#crm(?:-(\d+))?$/);
  if (m && NAV_FOR(ME.role).some((n) => n.view === 'crm')) {
    VIEW = 'crm';
    history.replaceState(null, '', location.pathname + location.search);
    await render();
    if (m[1]) openLeadDetailModal(m[1]);
    return;
  }
  render();
}

// ============================================================
//  NAVIGATION (rolga qarab)
// ============================================================
const NAV_ITEMS = [
  // Hamma uchun birinchi — bugungi vazifalar
  { view: 'bugun',     icon: '🎯', label: 'Bugun',         roles: ['ceo', 'coordinator', 'lead', 'editor', 'smm', 'sales'] },
  { view: 'ombor',     icon: '📚', label: 'Qo\'llanma',     roles: ['ceo', 'coordinator', 'lead', 'editor', 'smm', 'sales'] },
  // Montajchi uchun
  { view: 'cabinet',   icon: '★', label: 'Mening kabinetim', roles: ['editor'], notNames: ['Hakima'] },
  // Montaj ham qiladigan rahbar (Shodiya) — o'z montaj kabineti
  { view: 'cabinet',   icon: '★', label: 'Montaj kabinetim', roles: ['lead'], names: ['Shodiya'] },
  { view: 'myvideos',  icon: '►', label: 'Videolarim',    roles: ['editor'], notNames: ['Hakima'] },
  // Mijoz uchun (birinchi)
  { view: 'client',    icon: '▦', label: 'Loyihalarim',   roles: ['client'] },
  { view: 'cscripts',  icon: '✎', label: 'Ssenariylar',   roles: ['client'] },
  { view: 'cvideos',   icon: '►', label: 'Videolar',      roles: ['client'] },
  // SMM (Aisha) — faqat joylash
  { view: 'joylash',   icon: '📷', label: 'Joylash',      roles: ['smm'] },
  // Jamoa
  { view: 'dashboard', icon: '▦', label: 'Boshqaruv',     roles: ['ceo', 'coordinator', 'lead'] },
  { view: 'control',   icon: '🧭', label: 'Nazorat markazi', roles: ['ceo', 'coordinator', 'lead'] },
  // Jamoaning 3D virtual ofisi — alohida sahifa (/ofis/)
  { view: 'ofis',      icon: '🏢', label: 'Ofis',          roles: ['ceo', 'coordinator', 'lead', 'editor', 'smm', 'sales'], url: '/ofis/' },
  { view: 'advisor',   icon: '💼', label: 'Moliyachi',     roles: ['ceo'] },
  { view: 'projects',  icon: '▣', label: 'Loyihalar',     roles: ['ceo', 'coordinator', 'lead'] },
  { view: 'scripts',   icon: '✎', label: 'Ssenariylar',   roles: ['ceo', 'coordinator', 'lead'] },
  { view: 'videos',    icon: '►', label: 'Montaj',        roles: ['ceo', 'coordinator', 'lead'] },
  { view: 'qc',        icon: '🔎', label: 'Sifat nazorati', roles: ['ceo', 'coordinator', 'lead'], names: ['Dilshod Khamraev', 'Samandar'] },
  { view: 'shoots',    icon: '📹', label: 'Kadr Media',     roles: ['ceo', 'coordinator', 'lead'] },
  { view: 'studio',    icon: '🎥', label: 'Kadr Studio',   roles: ['ceo', 'coordinator', 'lead'], names: ['Dilshod Khamraev', 'Gulmira', 'Xonzoda', 'Samandar'] },
  { view: 'myscripts', icon: '✍️', label: 'Ssenariylarim', roles: ['coordinator', 'editor', 'lead'], names: ['Xonzoda', 'Hakima'] },
  // Kreativ strateg (Shodiya) g'oyalari + qabul qiluvchilar (CEO, koordinator, loyiha rahbarlari)
  { view: 'safariwallet', icon: '💼', label: 'Safari kashelyok', roles: ['ceo'], names: ['Dilshod Khamraev'] },
  { view: 'goals',     icon: '🎯', label: 'Mening shartim', roles: ['ceo', 'coordinator', 'lead', 'editor', 'sales'], names: ['Dilshod Khamraev', 'Xonzoda', 'Gulmira', 'Shodiya', 'Samandar', 'Umid', 'Sardor', 'Oygul', 'Xayrulloh'] },
  { view: 'creative',  icon: '💡', label: 'G\'oyalar',     roles: ['ceo', 'coordinator', 'lead'], names: ['Dilshod Khamraev', 'Xonzoda', 'Gulmira', 'Samandar', 'Shodiya'] },
  { view: 'editors',   icon: '◍', label: 'Montajchilar',  roles: ['ceo'] },
  { view: 'finance',   icon: '₿', label: 'Moliya',        roles: ['ceo'] },
  { view: 'cashflow',  icon: '💵', label: 'Pul oqimi',     roles: ['ceo'] },
  { view: 'crm', icon: '📋', label: 'CRM (Lidlar)', roles: ['ceo', 'sales'], orFlag: 'crmUser' },
  { view: 'kassa',     icon: '💰', label: 'Kassa',         roles: ['ceo', 'lead'], names: ['Dilshod Khamraev', 'Gulmira'] },
  { view: 'late',      icon: '⏰', label: 'Kechikkanlar',   roles: ['ceo'] },
  { view: 'penalties', icon: '⚖️', label: 'Jarima',         roles: ['ceo'] },
  { view: 'reports',   icon: '📊', label: 'Mijoz hisoboti', roles: ['ceo', 'coordinator', 'lead'] },
  { view: 'archive',   icon: '🗄', label: 'Oylik arxiv',    roles: ['ceo'] },
  { view: 'income',    icon: '💳', label: 'To\'lovlar',      roles: ['ceo'] },
  { view: 'budget',    icon: '💳', label: 'Budjet',        roles: ['ceo', 'coordinator', 'lead', 'editor'], flag: 'budgetUser' },
  { view: 'team',      icon: '◐', label: 'Jamoa',         roles: ['ceo'] },
  { view: 'audit',     icon: '≡', label: 'Audit',         roles: ['ceo'] },
  { view: 'salary',    icon: '💵', label: 'Maosh',         roles: ['ceo', 'coordinator', 'lead', 'editor', 'sales'], names: ['Dilshod Khamraev', 'Gulmira', 'Samandar', 'Xonzoda', 'Sardor', 'Umid', 'Shodiya', 'Xayrulloh', 'Fazliddin', 'Muhammadyusuf', 'Gulro', 'Abdulloh', 'Hakima'] },
  { view: 'daily',     icon: '🌙', label: 'Kun yopish',    roles: ['ceo', 'coordinator', 'lead', 'editor', 'sales'], names: ['Dilshod Khamraev', 'Samandar', 'Gulmira', 'Xonzoda', 'Shodiya', 'Umid', 'Nodira', 'Gulro', 'Abdulloh', 'Hakima'] },
  { view: 'stats',     icon: '📈', label: 'Oylik statistika', roles: ['ceo', 'coordinator', 'lead'] },
  { view: 'reyting',   icon: '🏆', label: 'Reyting',        roles: ['ceo', 'coordinator', 'lead'] },
  { view: 'shootstat', icon: '⏱', label: 'Syomka soatlari', roles: ['ceo', 'coordinator', 'lead'] },
  { view: 'charity',   icon: '🤲', label: 'Xayriya fondi',  roles: ['ceo', 'lead'], names: ['Dilshod Khamraev', 'Gulmira'] },
];
const UZ_MONTH_FULL = ['Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun', 'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr'];
const NAV_FOR = (role) => NAV_ITEMS.filter((n) =>
  (n.roles.includes(role) || (n.orFlag && ME && ME[n.orFlag]))
  && !(n.notNames && ME && n.notNames.includes(ME.name))
  && (!n.names || (ME && n.names.includes(ME.name)))
  && (!n.flag || role === 'ceo' || (ME && ME[n.flag])));

const navMBtn = (n) => `<button class="m-btn" data-view="${n.view}"><span>${n.icon}</span>${n.label}</button>`;

// Alohida sahifali bo'lim (masalan Ofis) bosilsa — o'sha sahifa ochiladi
function openNavUrl(view) {
  const n = NAV_ITEMS.find((x) => x.view === view && x.url);
  if (n) window.location.href = n.url;
  return !!n;
}

function buildNav() {
  const items = NAV_FOR(ME.role);
  $('#navMenu').innerHTML = items.map((n) =>
    `<button class="nav-btn" data-view="${n.view}"><span class="ic">${n.icon}</span> ${n.label}</button>`
  ).join('');
  // mobil pastki menyu: 5 tadan ko'p bo'lsa — 4 ta + "Ko'proq" (qolgan bo'limlar shu yerda)
  $('#mobileNav').innerHTML = items.length <= 5
    ? items.map(navMBtn).join('')
    : items.slice(0, 4).map(navMBtn).join('') + `<button class="m-btn" data-more="1"><span>⋯</span>Ko'proq</button>`;
  document.querySelectorAll('.nav-btn, .m-btn[data-view]').forEach((b) =>
    b.addEventListener('click', () => { if (openNavUrl(b.dataset.view)) return; VIEW = b.dataset.view; FILTER = 'all'; SEARCH = ''; render(); })
  );
  const moreBtn = document.querySelector('#mobileNav .m-btn[data-more]');
  if (moreBtn) moreBtn.addEventListener('click', openMoreMenu);
}
function openMoreMenu() {
  const items = NAV_FOR(ME.role);
  const list = items.map((n) =>
    `<button class="more-item${VIEW === n.view ? ' active' : ''}" data-view="${n.view}"><span class="ic">${n.icon}</span> ${n.label}</button>`
  ).join('');
  openModal('Menyu', `<div class="more-menu">${list}</div>`, () => {
    $('#modalBody').querySelectorAll('.more-item').forEach((b) => b.addEventListener('click', () => {
      if (openNavUrl(b.dataset.view)) return;
      VIEW = b.dataset.view; FILTER = 'all'; SEARCH = ''; closeModal(); render();
    }));
  });
}
function setActiveNav() {
  document.querySelectorAll('.nav-btn, .m-btn').forEach((b) => b.classList.toggle('active', b.dataset.view === VIEW));
  const more = document.querySelector('#mobileNav .m-btn[data-more]');
  if (more) {
    const visible = Array.from(document.querySelectorAll('#mobileNav .m-btn[data-view]')).some((b) => b.dataset.view === VIEW);
    more.classList.toggle('active', !visible);
  }
}

// ============================================================
//  RENDER ROUTER
// ============================================================
const TITLES = {
  safariwallet: ['Safari kashelyok', 'Sayohat uchun alohida yig\'iladigan pul (faqat CEO)'],
  goals:     ['Mening shartim', 'Safari tanlovi — shartlar va natijalar'],
  creative:  ['G\'oyalar', 'Kreativ strategiya — taklif, qabul, ishlatilgan'],
  dashboard: ['Boshqaruv paneli', 'Bugungi holat — bir qarashda'],
  projects:  ['Loyihalar', 'Barcha loyihalar'],
  scripts:   ['Ssenariylar', 'Yozish, tasdiqlash, versiyalar'],
  videos:    ['Montaj — videolar', 'Biriktirish va qabul qilish'],
  qc:        ['Sifat nazorati', 'Montaj qilingan, tasdiq kutayotgan videolar'],
  shoots:    ['Kadr Media', 'Loyiha syomkalari — operator, vaqt va pul'],
  reports: ['Mijoz hisoboti', 'Oylik kelishuv va bajarilgan ishlar — har mijozga'],
  penalties: ['Jarima', 'Xodimga jarima yozish — daromaddan ayriladi'],
  myscripts: ['Ssenariylarim', 'Tasdiqlangan ssenariylar va hisoblangan pul'],
  salary:    ['Maosh', 'Fiksa, rahbarlik va daromadlar'],
  daily:     ['Kun yopish', 'Kunlik sarhisob va KPI intizomi'],
  stats:     ['Oylik statistika', 'Har oy noldan; o\'tgan oylar faqat ko\'rish'],
  reyting:   ['Reyting', 'Jamoa reytingi va oylik trend'],
  shootstat: ['Syomka soatlari', 'Kadr Studio + Kadr Media — jami soat, kim, qaysi vaqt'],
  budget:    ['Budjet', 'Oylik xarajatlar budjeti va mas\'ullar'],
  bugun:     ['Bugun', 'Bugungi vazifalaringiz va muddatlar'],
  ombor:     ['Qo\'llanma (Ombor)', 'Rol bo\'yicha ish qo\'llanmasi va kirish yo\'li'],
  charity:   ['Xayriya fondi', 'Sof foydaning 5% — Alloh yo\'lida'],
  studio:    ['Kadr Studio', 'Syomka xonalari bandligi va bronlar'],
  joylash:   ['Joylash (SMM)', 'Tayyor videolarni Instagram\'ga joylash'],
  editors:   ['Montajchilar', 'Kabinetlar va hisob-kitob'],
  control:   ['Nazorat markazi', 'Hozir nima qotib qolgan — kechikkan, xavfli va jim ishlar'],
  advisor:   ['Moliyachi', 'Kunlik moliyaviy holat, ogohlantirishlar va prognoz'],
  finance:   ['Moliya', 'Montaj xarajatlari va to\'lovlar'],
  cashflow:  ['Pul oqimi', 'Mijoz to\'lovlari va umumiy kirim-chiqim'],
  crm:       ['CRM — Lidlar', 'Sotuv jarayoni: bog\'lanishdan mijozgacha'],
  kassa:     ['Kassa', 'Kunlik tushum-xarajat, balans va kun moliya yopish (rasm dalil)'],
  late:      ['Kechikkanlar', 'Deadline o\'tib puli kamaygan videolar — pulni tiklash'],
  archive:   ['Oylik arxiv', 'Har oyni muzlatib saqlash — o\'tgan oylar o\'zgarmaydi'],
  income:    ['To\'lovlar', 'Kelib tushgan pullar — kim qabul qildi, naqt/plastik'],
  team:      ['Jamoa yuklamasi', 'Rahbarlar yuklamasi'],
  audit:     ['Audit log', 'Barcha harakatlar tarixi'],
  cabinet:   ['Mening kabinetim', 'Ishlagan, to\'langan, qolgan'],
  myvideos:  ['Videolarim', 'Topshirgan videolarim'],
  client:    ['Loyihalarim', 'Sizning loyihalaringiz holati'],
  cscripts:  ['Ssenariylar', 'Loyihangiz ssenariylari'],
  cvideos:   ['Videolar', 'Tayyor videolaringiz'],
};

async function render() {
  setActiveNav();
  $('#viewTitle').textContent = (TITLES[VIEW] || ['—', ''])[0];
  $('#viewSub').textContent = (TITLES[VIEW] || ['', ''])[1];
  $('#content').innerHTML = '<div class="empty"><div class="em-ic">⏳</div>Yuklanmoqda...</div>';
  buildTopbarActions();
  try {
    if (VIEW === 'bugun') await viewToday();
    else if (VIEW === 'ombor') await viewPlaybooks();
    else if (VIEW === 'dashboard') await viewDashboard();
    else if (VIEW === 'projects') await viewProjects();
    else if (VIEW === 'scripts' || VIEW === 'cscripts') await viewScripts();
    else if (VIEW === 'videos') await viewVideos();
    else if (VIEW === 'myvideos' || VIEW === 'cvideos' || VIEW === 'joylash') await viewVideos();
    else if (VIEW === 'qc') await viewQC();
    else if (VIEW === 'shoots') await viewShoots();
    else if (VIEW === 'myscripts') await viewScenarist();
    else if (VIEW === 'salary') await viewSalary();
    else if (VIEW === 'creative') await viewCreative();
    else if (VIEW === 'goals') await viewGoals();
    else if (VIEW === 'safariwallet') await viewSafariWallet();
    else if (VIEW === 'daily') await viewDaily();
    else if (VIEW === 'stats') await viewStats();
    else if (VIEW === 'reyting') await viewLeaderboard();
    else if (VIEW === 'shootstat') await viewShootStats();
    else if (VIEW === 'budget') await viewBudget();
    else if (VIEW === 'charity') await viewCharity();
    else if (VIEW === 'studio') await viewStudio();
    else if (VIEW === 'editors') await viewEditors();
    else if (VIEW === 'control') await viewControlCenter();
    else if (VIEW === 'advisor') await viewAdvisor();
    else if (VIEW === 'finance') await viewFinance();
    else if (VIEW === 'cashflow') await viewCashflow();
    else if (VIEW === 'crm') await viewCrm();
    else if (VIEW === 'kassa') await viewCash();
    else if (VIEW === 'late') await viewLate();
    else if (VIEW === 'archive') await viewArchive();
    else if (VIEW === 'income') await viewIncome();
    else if (VIEW === 'team') await viewTeam();
    else if (VIEW === 'audit') await viewAudit();
    else if (VIEW === 'penalties') await viewPenalties();
    else if (VIEW === 'reports') await viewReports();
    else if (VIEW === 'cabinet') await viewCabinet();
    else if (VIEW === 'client') await viewProjects();
  } catch (e) {
    if (e.message !== '401') $('#content').innerHTML = '<div class="empty"><div class="em-ic">⚠️</div>Xatolik yuz berdi</div>';
  }
}

function buildTopbarActions() {
  const a = $('#topbarActions');
  let html = '';
  const canSearch = ['projects', 'scripts', 'videos', 'qc', 'shoots', 'salary', 'budget', 'joylash', 'editors', 'client', 'cscripts', 'cvideos', 'myvideos'].includes(VIEW);
  if (canSearch) html += `<div class="search-box"><span>⌕</span><input id="searchInput" placeholder="Qidirish..." value="${esc(SEARCH)}" /></div>`;
  const role = ME.role;
  if (VIEW === 'projects' && role === 'ceo') html += `<button class="btn-ghost" data-act="reset-stats">🔄 Oyni yangilash</button>`;
  if ((VIEW === 'projects') && ['ceo', 'coordinator', 'lead'].includes(role)) html += `<button class="btn-primary" data-act="add-project">+ Loyiha</button>`;
  if ((VIEW === 'scripts') && role !== 'client') html += `<button class="btn-primary" data-act="add-script">+ Ssenariy</button>`;
  if (VIEW === 'videos' && ['ceo', 'coordinator', 'lead'].includes(role)) html += `<button class="btn-primary" data-act="add-video">+ Video biriktirish</button>`;
  if (VIEW === 'shoots' && ['ceo', 'coordinator', 'lead'].includes(role)) html += `<button class="btn-primary" data-act="add-shoot">+ Syomka</button>`;
  if (VIEW === 'myscripts') html += `<button class="btn-primary" data-act="add-scenarist">+ Ssenariy</button>`;
  if (VIEW === 'finance') html += `<button class="btn-primary" data-act="add-payment">+ To'lov</button>`;
  if (VIEW === 'crm') html += `<button class="btn-primary" data-act="add-lead">+ Lid qo'shish</button>`;
  if (VIEW === 'studio') {
    if (studioCanEdit()) html += `<button class="btn-ghost" data-act="studio-expenses">🧾 Xarajatlar</button>`;
    if (studioCanEdit()) html += `<button class="btn-ghost" data-act="studio-finance">💰 Pul hisoboti</button>`;
    if (studioCanEdit()) html += `<button class="btn-primary" data-act="add-booking">+ Bron qilish</button>`;
  }
  a.innerHTML = html;
  if (canSearch) $('#searchInput').addEventListener('input', (e) => { SEARCH = e.target.value.toLowerCase(); render(); });
  a.querySelectorAll('[data-act]').forEach((b) => b.addEventListener('click', () => {
    const act = b.dataset.act;
    if (act === 'add-project') openProjectModal(null);
    if (act === 'add-script') openScriptModal(null);
    if (act === 'add-video') openVideoModal();
    if (act === 'add-shoot') openShootModal();
    if (act === 'add-scenarist') openScenaristModal();
    if (act === 'add-payment') openPaymentModal();
    if (act === 'add-lead') openLeadModal(null);
    if (act === 'add-booking') openStudioBookingModal();
    if (act === 'studio-finance') openStudioFinanceModal();
    if (act === 'studio-expenses') openStudioExpensesModal();
    if (act === 'reset-stats') resetProjectStats();
  }));
}

// ============================================================
//  Helpers: badges, cards
// ============================================================
function statTile(ic, val, label, accent) {
  return `<div class="stat-card accent-${accent}"><div class="stat-ic">${ic}</div><div class="stat-val">${val}</div><div class="stat-label">${label}</div></div>`;
}
function emptyState(msg) { return `<div class="empty"><div class="em-ic">📭</div>${msg || 'Hozircha bo\'sh'}</div>`; }
function matchSearch(text) { return !SEARCH || (text || '').toLowerCase().includes(SEARCH); }

// ============================================================
//  BUGUN — shaxsiy vazifalar
// ============================================================
function taskVideoItem(v) {
  const acts = videoActions(v);
  const who = v.editor ? `👤 ${esc(v.editor)} · ` : '';
  const late = v.overdue || v.is_late;
  return `<div class="task-item${late ? ' overdue' : ''}">
    <div class="task-main"><div class="task-title">${late ? '🔴 ' : ''}${esc(v.title)}</div>
      <div class="task-sub">${who}📁 ${esc(v.project) || '—'} · 🎞 ${esc(VIDEO_TYPE_LABEL[v.vtype] || 'Reels')} ${rankChip(v)} ${deadlineChip(v)}</div></div>
    ${acts ? `<div class="task-act">${acts}</div>` : ''}</div>`;
}

async function viewToday() {
  const [t, att, dc, fa, brief] = await Promise.all([
    api('/api/my-tasks'), api('/api/attendance').catch(() => ({})), api('/api/daily').catch(() => ({})),
    api('/api/file-archive/today').catch(() => ({})),
    api('/api/brief/today').catch(() => ({})),
  ]);
  DATA.brief = brief;
  DATA.myTasks = t;
  const tk = t.tasks || {};
  // Kuchli Bugun — montaj vazifalari: kechikkan/muddati yaqin eng tepada
  if (Array.isArray(tk.montaj)) {
    tk.montaj.sort((a, b) => {
      const ha = a.hours_left == null ? 9999 : a.hours_left;
      const hb = b.hours_left == null ? 9999 : b.hours_left;
      return ha - hb;
    });
  }
  // videoActionUI uchun barcha task-videolarni cache'ga
  DATA.videos = [].concat(tk.montaj || [], tk.qc || [], tk.accept || [], tk.post || []);
  let html = `<div class="today-hi">Assalomu alaykum, <b>${esc(t.name)}</b>! ${t.total ? `Bugun <b>${t.total}</b> ta vazifangiz bor 👇` : 'Bugun ochiq vazifa yo\'q — zo\'r ish! 🎉'}</div>`;

  // Eslatmalar (kelish / kun yopish)
  const rem = [];
  const ob = t.onboarding || {};
  if (ob.total > 0 && (ob.done || 0) < ob.total) {
    rem.push(`<div class="today-rem"><span>🎓 Kirish qo'llanmangizni o'rganing — ${ob.done || 0}/${ob.total} bajarildi</span><button class="mini-btn blue" id="t_ombor">Qo'llanma</button></div>`);
  }
  if (att.amAttend && att.me && !att.me.todayIn) {
    rem.push(`<div class="today-rem"><span>⏰ Bugun hali "ish vaqti" guruhiga dumaloq video (kruzhok) tashlamagansiz</span></div>`);
  }
  if (dc.amDaily && !dc.closedToday) {
    rem.push(`<div class="today-rem"><span>🌙 Bugun kun sarhisobini yopmagansiz</span><button class="mini-btn blue" id="t_close">Kunni yopish</button></div>`);
  }
  if (fa && !fa.error && !fa.marked) {
    rem.push(`<div class="today-rem"><span>📁 Bugungi syomka fayllari hali belgilanmagan</span><button class="mini-btn green" id="t_filearchive">📁 Fayllar joylandi</button></div>`);
  }
  if (brief && !brief.error && !brief.submitted) {
    rem.push(`<div class="today-rem"><span>📋 Ertangi kun ish rejangizni hali yozmadingiz — soat ${esc(brief.deadline || '20:00')}gacha yuboring</span><button class="mini-btn blue" id="t_brief">📋 Reja yozish</button></div>`);
  }
  if (rem.length) html += `<div class="panel today-rems">${rem.join('')}</div>`;

  // Biriktirilgan vazifalar (Dilshod/Xonzoda) — majburiy, kun yopishga bog'liq
  const at = dc.assignedTasks || [];
  if (at.length) {
    html += `<div class="panel"><h3>📌 Sizga biriktirilgan vazifalar <span class="muted">(majburiy)</span></h3><div class="task-list">` +
      at.map((a) => `<div class="task-item"><div class="task-main">
        <div class="task-title">${a.done ? '✅' : '⬜'} ${esc(a.text)}</div>
        <div class="task-sub">👮 ${esc(a.assigned_by || '')}${a.note ? ' · 📝 ' + esc(a.note) : ''}</div></div></div>`).join('') +
      `</div><p class="muted" style="margin-top:8px">Belgilash va yopish — "🌙 Kun yopish" bo'limida.</p></div>`;
  }

  const section = (title, icon, arr) => (arr && arr.length)
    ? `<div class="panel"><h3>${icon} ${title} <span class="muted">(${arr.length})</span></h3><div class="task-list">${arr.map(taskVideoItem).join('')}</div></div>` : '';
  html += section('Montaj qilishim kerak', '🎬', tk.montaj);
  html += section('Sifat nazorati kutmoqda', '🔎', tk.qc);
  html += section('Qabul qilish', '✓', tk.accept);
  html += section('Joylash kutmoqda', '📷', tk.post);
  if (tk.shoots && tk.shoots.length) {
    html += `<div class="panel"><h3>🎥 Bugungi syomkalar <span class="muted">(${tk.shoots.length})</span></h3><div class="task-list">` +
      tk.shoots.map((s) => `<div class="task-item"><div class="task-main"><div class="task-title">${esc(s.client_name || s.project || 'Syomka')}</div>
        <div class="task-sub">🎬 ${esc(SHOOT_TYPE_LABEL[s.shoot_type] || '')} ${s.start_time ? '· ⏱ ' + esc((s.start_time || '').slice(0, 5)) + '–' + esc((s.end_time || '').slice(0, 5)) : ''}</div></div></div>`).join('') +
      `</div></div>`;
  }
  $('#content').innerHTML = html;
  const fab = $('#t_filearchive');
  if (fab) fab.addEventListener('click', async () => { await api('/api/file-archive/mark', { method: 'POST', body: '{}' }); toast('📁 Belgilandi'); render(); });
  const cl = $('#t_close');
  if (cl) cl.addEventListener('click', () => { VIEW = 'daily'; render(); });
  const ob2 = $('#t_ombor');
  if (ob2) ob2.addEventListener('click', () => { VIEW = 'ombor'; render(); });
  const bb = $('#t_brief');
  if (bb) bb.addEventListener('click', () => openBriefModal(brief));
  $('#content').querySelectorAll('[data-vact]').forEach((b) => b.addEventListener('click', (e) => {
    e.stopPropagation(); videoActionUI(b.dataset.id, b.dataset.vact);
  }));
}

function openBriefModal(brief) {
  const forDate = (brief && brief.forDate) ? fmtDate(brief.forDate) : 'ertaga';
  openModal(`📋 Ertangi kun (${forDate}) rejasi`, `
    <div class="field"><label>Nima qilmoqchisiz?</label>
      <textarea id="bf_text" rows="5" placeholder="masalan: 10:00 — Namuna Mebel syomkasi, 14:00 — 3 ta reels montaj...">${esc((brief && brief.text) || '')}</textarea></div>
    <div class="modal-actions"><button class="btn-save" id="bf_save">📋 Yuborish</button></div>`,
  () => {
    $('#bf_save').addEventListener('click', async () => {
      const text = $('#bf_text').value.trim();
      if (!text) { toast('Reja matnini yozing'); return; }
      const res = await api('/api/brief/submit', { method: 'POST', body: JSON.stringify({ text }) });
      if (res && res.error) { toast(res.error); return; }
      closeModal(); toast('📋 Reja yuborildi'); render();
    });
  });
}

// ---------- OMBOR (rol qo'llanmalari + onboarding) ----------
const pbNl2br = (s) => esc(s || '').replace(/\n/g, '<br>');
const pbSectionsHTML = (p) => (p.sections || []).map((s) =>
  `<div class="pb-sec"><div class="pb-h">${esc(s.h)}</div><div class="pb-b">${pbNl2br(s.b)}</div></div>`).join('');

async function viewPlaybooks() {
  const d = await api('/api/playbooks');
  DATA.playbooks = d;
  const canEdit = d.canEdit;
  const mine = d.playbooks.filter((p) => p.mine);
  const others = d.playbooks.filter((p) => !p.mine);

  const checklistHTML = (p) => {
    if (!(p.checklist || []).length) return '';
    const doneN = (p.obDone || []).length;
    const items = p.checklist.map((c, i) => {
      const done = (p.obDone || []).includes(i);
      return `<label class="pb-onb-item${done ? ' done' : ''}"><input type="checkbox" data-obkey="${esc(p.roleKey)}" data-obstep="${i}" ${done ? 'checked' : ''}/> <span>${esc(c)}</span></label>`;
    }).join('');
    return `<div class="pb-onb"><div class="pb-onb-top">🎓 Kirish checklisti <b>${doneN}/${p.checklist.length}</b></div>${items}</div>`;
  };
  const mineCards = mine.map((p) => `
    <div class="panel pb-card mine" style="margin-bottom:14px">
      <div class="pb-card-top"><h3>${esc(p.title)} <span class="pill blue">Sizning rolingiz</span></h3>
        ${canEdit ? `<button class="btn-ghost pb-edit" data-key="${esc(p.roleKey)}">✏️ Tahrirlash</button>` : ''}</div>
      ${checklistHTML(p)}
      <div class="pb-secs">${pbSectionsHTML(p)}</div>
    </div>`).join('');
  const otherCards = others.map((p) => `
    <button class="pb-mini" data-open="${esc(p.roleKey)}">
      <span class="pb-mini-t">${esc(p.title)}</span>
      <span class="muted">${(p.sections || []).length} bo'lim ›</span>
    </button>`).join('');

  $('#content').innerHTML = `
    <p class="muted" style="margin-bottom:14px">📚 Har rol uchun ish qo'llanmasi va kirish yo'li. Yangi xodim shu yerdan tez o'rganadi.${canEdit ? ' Tahrirlab, o\'z jamoangizga moslang.' : ''}</p>
    ${mine.length ? `<div class="sec-label" style="margin-bottom:10px">📌 Sizning qo'llanmangiz</div>${mineCards}` : ''}
    <div class="sec-label" style="margin:18px 0 10px">📖 Barcha rollar</div>
    <div class="pb-list">${otherCards || emptyState('Qo\'llanma yo\'q')}</div>`;

  $('#content').querySelectorAll('[data-obstep]').forEach((cb) => cb.addEventListener('change', async () => {
    await api('/api/onboarding', { method: 'POST', body: JSON.stringify({ roleKey: cb.dataset.obkey, step: parseInt(cb.dataset.obstep, 10) }) });
    render();
  }));
  $('#content').querySelectorAll('[data-open]').forEach((b) => b.addEventListener('click', () => {
    const p = d.playbooks.find((x) => x.roleKey === b.dataset.open);
    if (p) openPlaybookRead(p, canEdit);
  }));
  $('#content').querySelectorAll('.pb-edit').forEach((b) => b.addEventListener('click', () => {
    const p = d.playbooks.find((x) => x.roleKey === b.dataset.key);
    if (p) openPlaybookEdit(p);
  }));
}

function openPlaybookRead(p, canEdit) {
  openModal(p.title, `
    <div class="pb-secs">${pbSectionsHTML(p)}</div>
    ${(p.checklist || []).length ? `<div class="sec-label" style="margin-top:14px">🎓 Kirish checklisti</div><ul class="pb-chk-read">${p.checklist.map((c) => `<li>${esc(c)}</li>`).join('')}</ul>` : ''}
    ${canEdit ? `<div class="modal-actions"><button class="btn-save" id="pb_edit2">✏️ Tahrirlash</button></div>` : ''}`,
  () => {
    const e = $('#pb_edit2');
    if (e) e.addEventListener('click', () => { closeModal(); openPlaybookEdit(p); });
  });
}

function openPlaybookEdit(p) {
  const draft = { roleKey: p.roleKey, title: p.title, sections: JSON.parse(JSON.stringify(p.sections || [])), checklist: [...(p.checklist || [])] };
  const sync = () => {
    $('#modalBody').querySelectorAll('.pb-sh').forEach((el) => { draft.sections[+el.dataset.i].h = el.value; });
    $('#modalBody').querySelectorAll('.pb-sb').forEach((el) => { draft.sections[+el.dataset.i].b = el.value; });
    $('#modalBody').querySelectorAll('.pb-ci').forEach((el) => { draft.checklist[+el.dataset.i] = el.value; });
    const t = $('#pb_title'); if (t) draft.title = t.value;
  };
  const draw = () => {
    const secRows = draft.sections.map((s, i) => `
      <div class="pb-edit-sec">
        <input class="pb-sh" data-i="${i}" value="${esc(s.h)}" placeholder="Bo'lim sarlavhasi" />
        <textarea class="pb-sb" data-i="${i}" placeholder="Matn...">${esc(s.b)}</textarea>
        <button class="mini-btn red pb-srm" data-i="${i}">🗑 Bo'limni o'chirish</button>
      </div>`).join('');
    const chkRows = draft.checklist.map((c, i) => `
      <div class="pb-edit-chk"><input class="pb-ci" data-i="${i}" value="${esc(c)}" placeholder="Kirish qadami" /><button class="mini-btn red pb-crm" data-i="${i}">🗑</button></div>`).join('');
    $('#modalBody').innerHTML = `
      <div class="field"><label>Sarlavha</label><input id="pb_title" value="${esc(draft.title)}" /></div>
      <div class="sec-label" style="margin:8px 0 6px">Bo'limlar</div>
      <div>${secRows}</div>
      <button class="btn-ghost" id="pb_addsec" style="margin:4px 0 8px">+ Bo'lim qo'shish</button>
      <div class="sec-label" style="margin:10px 0 6px">🎓 Kirish checklisti</div>
      <div>${chkRows}</div>
      <button class="btn-ghost" id="pb_addchk" style="margin:4px 0">+ Qadam qo'shish</button>
      <div class="modal-actions"><button class="btn-save" id="pb_save">💾 Saqlash</button></div>`;
    $('#pb_addsec').addEventListener('click', () => { sync(); draft.sections.push({ h: '', b: '' }); draw(); });
    $('#pb_addchk').addEventListener('click', () => { sync(); draft.checklist.push(''); draw(); });
    $('#modalBody').querySelectorAll('.pb-srm').forEach((b) => b.addEventListener('click', () => { sync(); draft.sections.splice(+b.dataset.i, 1); draw(); }));
    $('#modalBody').querySelectorAll('.pb-crm').forEach((b) => b.addEventListener('click', () => { sync(); draft.checklist.splice(+b.dataset.i, 1); draw(); }));
    $('#pb_save').addEventListener('click', async () => {
      sync();
      draft.checklist = draft.checklist.filter((c) => (c || '').trim());
      draft.sections = draft.sections.filter((s) => (s.h || '').trim() || (s.b || '').trim());
      const res = await api('/api/playbooks', { method: 'POST', body: JSON.stringify(draft) });
      if (res && res.error) { toast(res.error); return; }
      closeModal(); toast('💾 Qo\'llanma saqlandi'); render();
    });
  };
  openModal('✏️ Qo\'llanmani tahrirlash', '<div></div>', draw);
}

// ---------- DASHBOARD (loyihalar + stats) ----------
async function viewDashboard() {
  const [stats, projects] = await Promise.all([api('/api/stats'), api('/api/projects')]);
  DATA.projects = projects;
  const c = $('#content');
  c.innerHTML = `
    <div class="stats-grid">
      ${statTile('▣', stats.total, 'Jami loyihalar', 'blue')}
      ${statTile('⏱', stats.overdue, 'Kechikayotgan', 'red')}
      ${statTile('✓', stats.todayTasks, 'Bugun bajarilgan', 'green')}
      ${statTile('⚠', stats.atRisk, 'Xavf ostida', 'orange')}
      ${statTile('📷', stats.readyToPost || 0, 'Joylash kutmoqda', 'orange')}
      ${statTile('✅', stats.postedCount || 0, 'Joylandi ✓', 'green')}
    </div>
    <div class="section-head"><h3>Loyihalar</h3></div>
    <div class="cards-grid">${projects.map(projectCard).join('') || emptyState()}</div>`;
  bindProjectCards();
}

// ---------- PROJECTS ----------
async function viewProjects() {
  const projects = await api('/api/projects' + '');
  DATA.projects = projects;
  let list = projects.filter((p) => matchSearch(p.name + ' ' + p.client + ' ' + p.responsible));
  if (FILTER === 'overdue') list = list.filter((p) => p.overdue);
  else if (FILTER === 'risk') list = list.filter((p) => p.atRisk);
  else if (FILTER === 'done') list = list.filter((p) => p.fullyDone);
  const chips = [['all', 'Hammasi'], ['overdue', 'Kechikkan'], ['risk', 'Xavf'], ['done', 'Yakunlangan']];
  $('#content').innerHTML = `
    <div class="filter-row">${chips.map(([k, l]) => `<button class="chip ${FILTER === k ? 'active' : ''}" data-f="${k}">${l}</button>`).join('')}</div>
    <div class="cards-grid">${list.map(projectCard).join('') || emptyState('Loyiha topilmadi')}</div>`;
  $('#content').querySelectorAll('.chip').forEach((c) => c.addEventListener('click', () => { FILTER = c.dataset.f; render(); }));
  bindProjectCards();
}

function projectCard(p) {
  const badges = [];
  if (p.frozen) badges.push('<span class="badge risk">🧊 Muzlatilgan</span>');
  else if (p.fullyDone) badges.push('<span class="badge done">✓ Tayyor</span>');
  else {
    if (p.overdue) badges.push('<span class="badge overdue">⏱ Kechikkan</span>');
    if (p.atRisk && !p.overdue) badges.push('<span class="badge risk">⚠ Xavf</span>');
    if (p.isStale) badges.push(`<span class="badge risk">😴 ${p.inactiveDays} kun jim</span>`);
  }
  const dl = !p.deadline ? 'Muddat yo\'q' : p.fullyDone ? 'Yakunlandi' : p.daysLeft < 0 ? `${Math.abs(p.daysLeft)} kun kechikdi` : p.daysLeft === 0 ? 'Bugun!' : p.daysLeft <= 2 ? `${p.daysLeft} kun qoldi` : fmtDate(p.deadline);
  const dlCls = (!p.fullyDone && p.deadline && p.daysLeft < 0) ? 'late' : (!p.fullyDone && p.daysLeft <= 2) ? 'soon' : '';
  const clickable = ['ceo', 'coordinator', 'lead'].includes(ME.role);
  return `
    <div class="project-card ${clickable ? 'clickable' : ''}" data-id="${p.id}" style="${p.frozen ? 'opacity:.6' : ''}">
      <div class="pc-top"><div class="pc-name">${esc(p.name)}</div><div class="pc-badges">${badges.join('')}</div></div>
      <div class="pc-client">📁 ${esc(p.client) || '—'}${ME.role === 'ceo' ? ` · 💵 ${p.monthly_fee ? money(p.monthly_fee) : 'to\'lov 0'}` : ''}</div>
      <div class="pc-stages">${STAGES.filter((s) => !(p.selfPost && s.key === 'joylash')).map((s) => `<div class="stage-dot ${p[s.key]}">${s.label}</div>`).join('')}${p.selfPost ? '<div class="stage-dot self-post" title="Mijoz o\'zi joylaydi">🙅 Joylash</div>' : ''}</div>
      ${p.plan ? `
      <div class="plan-box">
        <div class="plan-head"><span>📅 Oylik reja (${p.plan} ta/oy)</span><b>${p.planDone}/${p.planTotal} · ${p.planPct}%</b></div>
        <div class="plan-grid">${STAGES.filter((s) => !(p.selfPost && s.key === 'joylash')).map((s) => {
          // Faqat JORIY davr ko'rinadi (yangi davr 0 dan). Eski davrlar — loyiha ichida
          // "Oldingi davrlar" va Arxiv bo'limida.
          const curV = p['cur_done_' + s.key] || 0;
          const curPct = p.plan ? Math.min(Math.round(curV / p.plan * 100), 100) : 0;
          const full = curV >= p.plan;
          return `<div class="plan-stage"><div class="pl-top"><span>${s.label}</span><b class="${full ? 'full' : ''}">${curV}/${p.plan}</b></div>
            <div class="pl-bar"><div class="pl-fill ${full ? 'done' : ''}" style="width:${curPct}%"></div></div></div>`;
        }).join('')}</div>
      </div>` : `
      <div class="pc-progress"><div class="progress-bar"><div class="progress-fill" style="width:${p.progress}%"></div></div>
        <div class="pc-progress-label"><span>${p.doneCount}/5 bosqich</span><span>${p.progress}%</span></div></div>`}
      ${p.muammo ? `<div class="pc-problem">⚠ ${esc(p.muammo)}</div>` : ''}
      ${(p.scriptDebt > 0) ? `<div class="pc-problem soft" style="display:flex;justify-content:space-between;align-items:center;gap:8px">
          <span>✍️ Ssenariy qarzi: <b>${money(p.scriptDebt)}</b></span>
          ${ME.role === 'ceo' ? `<button class="mini-btn green script-debt-pay" data-project="${esc(p.name)}" data-debt="${p.scriptDebt}">💸 To'ladi</button>` : ''}
        </div>` : ''}
      <div class="pc-foot"><div class="pc-resp"><div class="mini-av" style="background:${colorFor(p.responsible)}">${initials(p.responsible)}</div><span>${esc(p.responsible) || '—'}</span></div>
        <div class="pc-deadline ${dlCls}">📅 ${dl}</div></div>
      ${(ME.role === 'ceo' && !p.frozen) ? `<button class="mini-btn blue proj-reset" data-resetproj="${p.id}" data-name="${esc(p.name)}" style="margin-top:8px;width:100%">🔄 Shu loyihani yangilash (yangi davr)</button>` : ''}
      ${(ME.role === 'ceo' && !p.fullyDone) ? `<button class="mini-btn ${p.frozen ? 'green' : 'gray'} proj-freeze" data-freezeproj="${p.id}" data-name="${esc(p.name)}" data-frozen="${p.frozen ? 1 : 0}" style="margin-top:8px;width:100%">${p.frozen ? '🔥 Muzlatishdan tiklash' : '🧊 Muzlatish (mijoz to\'xtatdi)'}</button>` : ''}
    </div>`;
}
function bindProjectCards() {
  if (['ceo', 'coordinator', 'lead'].includes(ME.role)) {
    document.querySelectorAll('.project-card.clickable').forEach((el) =>
      el.addEventListener('click', () => openProjectModal((DATA.projects || []).find((p) => p.id == el.dataset.id))));
  }
  document.querySelectorAll('.proj-reset').forEach((b) => b.addEventListener('click', async (e) => {
    e.stopPropagation();
    if (!confirm(`«${b.dataset.name}» loyihasini yangilaysizmi?\n\nJoriy sonlar arxivga yoziladi (Oldingi davrlar), yangi davr 0 dan boshlanadi.`)) return;
    const r = await api(`/api/projects/${b.dataset.resetproj}/reset`, { method: 'POST', body: '{}' });
    if (r && r.error) { toast(r.error); return; }
    toast('🔄 Loyiha yangilandi'); render();
  }));
  document.querySelectorAll('.proj-freeze').forEach((b) => b.addEventListener('click', async (e) => {
    e.stopPropagation();
    const isFrozen = b.dataset.frozen === '1';
    const msg = isFrozen
      ? `«${b.dataset.name}» loyihasini muzlatishdan tiklaysizmi?\n\nLoyiha toza holatdan davom etadi (muzlagan davr uchun jarima bo'lmaydi).`
      : `«${b.dataset.name}» loyihasini muzlaysizmi?\n\nMuzlatilgan loyihada hech qanday pul, jarima yoki deadline hisoblanmaydi — mijoz ishni to'xtatgan holatlar uchun.`;
    if (!confirm(msg)) return;
    const r = await api(`/api/projects/${b.dataset.freezeproj}/freeze`, { method: 'POST', body: '{}' });
    if (r && r.error) { toast(r.error); return; }
    toast(isFrozen ? '🔥 Loyiha tiklandi' : '🧊 Loyiha muzlatildi'); render();
  }));
  document.querySelectorAll('.script-debt-pay').forEach((b) => b.addEventListener('click', (e) => {
    e.stopPropagation();
    openScriptDebtPayModal(b.dataset.project, parseInt(b.dataset.debt, 10) || 0);
  }));
}
function openScriptDebtPayModal(project, debt) {
  openModal(`✍️ ${esc(project)} — ssenariy qarzini yopish`, `
    <p class="muted" style="margin-bottom:10px">Mijoz to'lagan ssenariy qarzi: <b>${money(debt)}</b></p>
    ${paySplitFields(debt)}
    <div class="modal-actions"><button class="btn-save" id="sdp_save">💾 Qarzni yopish</button></div>`,
  () => {
    bindPaySplit();
    $('#sdp_save').addEventListener('click', async () => {
      const split = readPaySplit();
      if (split.amount <= 0) { toast('Summani kiriting'); return; }
      const r = await api('/api/scripts/pay-debt', { method: 'POST', body: JSON.stringify({ project, received_by: split.received_by, naqt: split.naqt, plastik: split.plastik }) });
      if (r && r.error) { toast(r.error); return; }
      closeModal(); toast('✍️ Ssenariy qarzi yopildi'); render();
    });
  });
}

// ============================================================
//  SSENARIYLAR
// ============================================================
async function viewScripts() {
  const [scripts, stats] = await Promise.all([api('/api/scripts' + ''), (ME.role !== 'client' ? api('/api/script-stats') : Promise.resolve([]))]);
  DATA.scripts = scripts;
  let list = scripts.filter((s) => matchSearch(s.title + ' ' + s.project + ' ' + s.author));
  if (['yozilmoqda', 'tasdiq_kutilmoqda', 'tasdiqlandi', 'qaytarildi'].includes(FILTER)) list = list.filter((s) => s.status === FILTER);
  const chips = [['all', 'Hammasi'], ['tasdiq_kutilmoqda', '🟠 Tasdiq kutmoqda'], ['tasdiqlandi', '🟢 Tasdiqlangan'], ['qaytarildi', '🔴 Qaytgan']];
  let statsHtml = '';
  if (ME.role !== 'client' && stats.length) {
    statsHtml = `<div class="section-head"><h3>Ssenaristlar</h3></div><div class="mini-stat-row">` +
      stats.map((s) => `<div class="mini-stat"><div class="mini-stat-av" style="background:${colorFor(s.author)}">${initials(s.author)}</div>
        <div><b>${esc(s.author)}</b><div class="muted">${s.total} yozgan · ${s.approved} tasdiq · ${s.rate}%</div></div></div>`).join('') + `</div>`;
  }
  $('#content').innerHTML = `
    ${statsHtml}
    <div class="filter-row">${chips.map(([k, l]) => `<button class="chip ${FILTER === k ? 'active' : ''}" data-f="${k}">${l}</button>`).join('')}</div>
    <div class="cards-grid">${list.map(scriptCard).join('') || emptyState('Ssenariy yo\'q')}</div>`;
  $('#content').querySelectorAll('.chip').forEach((c) => c.addEventListener('click', () => { FILTER = c.dataset.f; render(); }));
  $('#content').querySelectorAll('.script-card').forEach((el) => el.addEventListener('click', (e) => {
    if (e.target.closest('button')) return;
    openScriptModal((DATA.scripts || []).find((s) => s.id == el.dataset.id));
  }));
  $('#content').querySelectorAll('[data-sact]').forEach((b) => b.addEventListener('click', async (e) => {
    e.stopPropagation();
    await scriptAction(b.dataset.id, b.dataset.sact);
  }));
}

function scriptCard(s) {
  const st = SCRIPT_ST[s.status] || SCRIPT_ST.yozilmoqda;
  const isApprover = ['ceo', 'coordinator', 'lead'].includes(ME.role);
  let actions = '';
  if (ME.role !== 'client') {
    if (s.status === 'yozilmoqda' || s.status === 'qaytarildi') actions += `<button class="mini-btn blue" data-sact="submit" data-id="${s.id}">Tasdiqqa</button>`;
    if (isApprover && s.status === 'tasdiq_kutilmoqda') {
      actions += `<button class="mini-btn green" data-sact="approve" data-id="${s.id}">✓ Tasdiq</button>`;
      actions += `<button class="mini-btn red" data-sact="return" data-id="${s.id}">↩ Qaytar</button>`;
    }
  }
  return `
    <div class="script-card" data-id="${s.id}">
      <div class="pc-top"><div class="pc-name">${esc(s.title)}</div><span class="pill ${st.cls}">${st.dot} ${st.label}</span></div>
      <div class="pc-client">📁 ${esc(s.project) || '—'} · ✍ ${esc(s.author)}</div>
      ${s.hook ? `<div class="script-prev">${esc((s.hook || '').slice(0, 90))}${(s.hook || '').length > 90 ? '…' : ''}</div>` : ''}
      <div class="pc-foot">
        <div class="muted">${s.approved_by ? '✓ ' + esc(s.approved_by) : ''}${s.expert_ok ? ' · 🎓 ekspert' : ''}</div>
        <div class="card-actions">${actions}</div>
      </div>
    </div>`;
}
async function scriptAction(id, action) {
  await api(`/api/scripts/${id}/action`, { method: 'POST', body: JSON.stringify({ action }) });
  toast(action === 'approve' ? '✓ Tasdiqlandi' : action === 'return' ? '↩ Qaytarildi' : 'Tasdiqqa yuborildi');
  render();
}

// ============================================================
//  VIDEOLAR (montaj)
// ============================================================
async function viewVideos() {
  const videos = await api('/api/videos' + (VIEW === 'videos' ? '' : ''));
  DATA.videos = videos;
  let list = videos.filter((v) => matchSearch(v.title + ' ' + v.project + ' ' + v.editor));
  if (Object.keys(VIDEO_ST).includes(FILTER)) list = list.filter((v) => v.status === FILTER);
  const lateDone = videos.filter((v) => v.is_late && ['qabul_qilindi', 'joylandi'].includes(v.status));
  if (FILTER === 'late') list = list.filter((v) => lateDone.includes(v));
  const chips = (VIEW === 'joylash')
    ? [['all', 'Hammasi'], ['qabul_qilindi', 'Joylash kerak'], ['joylandi', 'Joylandi']]
    : [['all', 'Hammasi'], ['biriktirildi', 'Montaj kerak'], ['montaj_qilindi', 'Sifatda'], ['sifat_ok', 'Qabulda'], ['qabul_qilindi', 'Qabul qilingan'], ['qaytarildi', 'Qaytgan']];
  if (VIEW === 'videos' && ME.role === 'ceo' && lateDone.length) chips.push(['late', `⏰ Kechikkan (${lateDone.length})`]);
  $('#content').innerHTML = `
    ${(VIEW === 'videos' && ME.role === 'ceo' && lateDone.length) ? `<div class="pc-problem soft" style="margin-bottom:12px">⏰ Deadline o'tib puli kamaygan/0 bo'lgan <b>${lateDone.length} ta</b> video bor — <a href="#" id="goLate" style="text-decoration:underline">«Kechikkanlar» sahifasida pulini tiklash</a></div>` : ''}
    <div class="filter-row">${chips.map(([k, l]) => `<button class="chip ${FILTER === k ? 'active' : ''}" data-f="${k}">${l}</button>`).join('')}</div>
    <div class="cards-grid">${list.map(videoCard).join('') || emptyState('Video yo\'q')}</div>`;
  bindVideoCards();
  const gl = $('#goLate');
  if (gl) gl.addEventListener('click', (e) => { e.preventDefault(); VIEW = 'late'; FILTER = 'all'; render(); });
}

async function viewQC() {
  const videos = await api('/api/qc');
  DATA.videos = videos;
  const list = videos.filter((v) => matchSearch(v.title + ' ' + v.project + ' ' + v.editor));
  $('#content').innerHTML = `
    <p class="muted" style="margin-bottom:16px">🔎 Montaj qilingan, sifat nazorati kutayotgan videolar. Ko'rib, tasdiqlang yoki qaytaring.</p>
    <div class="cards-grid">${list.map(videoCard).join('') || emptyState('Tekshirish uchun video yo\'q ✓')}</div>`;
  bindVideoCards();
}

function bindVideoCards() {
  $('#content').querySelectorAll('.chip').forEach((c) => c.addEventListener('click', () => { FILTER = c.dataset.f; render(); }));
  $('#content').querySelectorAll('[data-vact]').forEach((b) => b.addEventListener('click', (e) => {
    e.stopPropagation();
    videoActionUI(b.dataset.id, b.dataset.vact);
  }));
  $('#content').querySelectorAll('[data-vedit]').forEach((b) => b.addEventListener('click', (e) => {
    e.stopPropagation();
    const v = (DATA.videos || []).find((x) => x.id == b.dataset.vedit);
    if (v) openVideoModal(v);
  }));
  if (['ceo', 'coordinator', 'lead', 'smm'].includes(ME.role)) {
    $('#content').querySelectorAll('.video-card.clickable').forEach((card) => {
      card.addEventListener('click', () => {
        const v = (DATA.videos || []).find((x) => x.id == card.dataset.vid);
        if (v) openVideoDetailModal(v);
      });
    });
  }
}

function videoActions(v) {
  const role = ME.role;
  const isApprover = ['ceo', 'coordinator', 'lead'].includes(role);
  // Sifat nazorati (tasdiq/qabul) — faqat Samandar va CEO
  const isQc = ME.name === 'Samandar' || role === 'ceo';
  const b = [];
  if ((v.editor === ME.name || ['ceo', 'coordinator'].includes(role)) && (v.status === 'biriktirildi' || v.status === 'qaytarildi'))
    b.push(`<button class="mini-btn blue" data-vact="montaj_done" data-id="${v.id}">✓ Montaj qildim</button>`);
  if (isApprover && (v.status === 'biriktirildi' || v.status === 'qaytarildi'))
    b.push(`<button class="mini-btn blue" data-vedit="${v.id}">✏️ Tahrirlash</button>`);
  if (role === 'ceo' && (v.status === 'biriktirildi' || v.status === 'qaytarildi'))   // bekor qilish — faqat CEO
    b.push(`<button class="mini-btn gray" data-vact="cancel" data-id="${v.id}">🚫 Bekor qilish</button>`);
  if (isQc && v.status === 'montaj_qilindi') {
    b.push(`<button class="mini-btn green" data-vact="qc_ok" data-id="${v.id}">✓ Sifat OK</button>`);
    b.push(`<button class="mini-btn red" data-vact="qc_return" data-id="${v.id}">↩ Qaytar</button>`);
  }
  if (isQc && v.status === 'sifat_ok') {
    b.push(`<button class="mini-btn green" data-vact="accept" data-id="${v.id}">✓ Qabul (pul)</button>`);
    b.push(`<button class="mini-btn red" data-vact="return" data-id="${v.id}">↩ Qaytar</button>`);
  }
  if (['smm', 'ceo', 'coordinator'].includes(role) && v.status === 'qabul_qilindi' && !v.self_post)
    b.push(`<button class="mini-btn blue" data-vact="posted" data-id="${v.id}">📷 Joyladim</button>`);
  return b.join('');
}

function videoCard(v) {
  const st = VIDEO_ST[v.status] || VIDEO_ST.biriktirildi;
  const who = [];
  if (v.assigned_by) who.push('🎬 ' + esc(v.assigned_by));
  if (v.qc_by) who.push('🔎 ' + esc(v.qc_by));
  if (v.approved_by) who.push('✓ ' + esc(v.approved_by));
  if (v.posted_by) who.push('📷 ' + esc(v.posted_by));
  const isClickable = ['ceo', 'coordinator', 'lead', 'smm'].includes(ME.role);
  return `
    <div class="video-card${isClickable ? ' clickable' : ''}" data-vid="${v.id}">
      <div class="pc-top"><div class="pc-name">${esc(v.title)}</div><span class="pill ${st.cls}">${st.label}</span></div>
      <div class="pc-client">📁 ${esc(v.project) || '—'} · 🎬 ${esc(v.editor) || '—'}</div>
      <div class="video-meta">
        <span class="link-chip">🎞 ${esc(VIDEO_TYPE_LABEL[v.vtype] || 'Reels')}</span>
        ${rankChip(v)}
        ${deadlineChip(v)}
        ${(v.pay_visible && v.amount) ? `<span class="money-chip">💰 ${money(v.amount)}</span>` : ''}
        ${v.drive_link ? `<span class="link-chip">🔗 Drive</span>` : ''}
        ${v.instagram_link ? `<span class="link-chip">📷 Instagram</span>` : ''}
      </div>
      ${v.note ? `<div class="pc-problem soft">📝 ${esc(v.note)}</div>` : ''}
      <div class="pc-foot"><div class="muted">📅 ${fmtDate(v.vdate)}${who.length ? ' · ' + who.join(' ') : ''}</div>
        <div class="card-actions">${videoActions(v)}</div></div>
    </div>`;
}

async function doVideoAction(id, body, msg) {
  await api(`/api/videos/${id}/action`, { method: 'POST', body: JSON.stringify(body) });
  closeModal(); toast(msg); render();
}

function videoActionUI(id, action) {
  if (action === 'accept') {
    const v = (DATA.videos || []).find((x) => x.id == id) || {};
    const vtype = v.vtype || 'reels';
    const rankLine = v.editor_rank_label
      ? `<div class="mrow"><span>🎖 Montajyor lavozimi</span><b>${v.editor_rank_icon || ''} ${esc(v.editor_rank_label)}</b></div>` : '';
    const payLine = (v.pay_visible && v.amount)
      ? `<div class="mrow"><span>💰 Hisoblanadigan haq</span><b>${money(v.amount)}</b></div>`
      : `<div class="muted" style="margin:8px 0">Pul montajyor lavozimiga qarab avtomatik hisoblanadi.</div>`;
    openModal('Videoni qabul qilish', `
      <p class="muted" style="margin-bottom:12px">Tasdiqlasangiz, pul montajyorga avtomatik yoziladi.</p>
      <div class="money-rows" style="margin-bottom:14px">
        <div class="mrow"><span>🎬 Montajchi</span><b>${esc(v.editor || '—')}</b></div>
        <div class="mrow"><span>🎞 Video turi</span><b>${esc(VIDEO_TYPE_LABEL[vtype] || 'Reels')}</b></div>
        ${rankLine}
        ${payLine}
      </div>
      <button class="btn-save" id="vaccept" style="background:var(--green)">✓ Qabul qilish</button>`, () => {
      $('#vaccept').addEventListener('click', () => doVideoAction(id, { action: 'accept' }, '✅ Qabul qilindi — pul hisoblandi'));
    });
  } else if (action === 'cancel') {
    openModal('Biriktirishni bekor qilish', `<p class="muted" style="margin-bottom:12px">Bu video "Bekor qilindi" deb belgilanadi (yozuv tarixda qoladi).</p><div class="field"><label>Sabab (ixtiyoriy)</label><textarea id="vcnote" placeholder="Nega bekor qilinmoqda..."></textarea></div><button class="btn-save" id="vcbtn" style="background:var(--red)">🚫 Bekor qilish</button>`, () => {
      $('#vcbtn').addEventListener('click', () => doVideoAction(id, { action: 'cancel', note: $('#vcnote').value }, '🚫 Bekor qilindi'));
    });
  } else if (action === 'montaj_done') {
    openModal('Montajni topshirish', `<div class="field"><label>Drive link (tayyor video)</label><input id="vdl" placeholder="https://drive.google..." /></div><div class="field"><label>Izoh (ixtiyoriy)</label><textarea id="vdn"></textarea></div><button class="btn-save" id="vdb">✓ Montaj qildim · sifatga yuborish</button>`, () => {
      $('#vdb').addEventListener('click', () => doVideoAction(id, { action: 'montaj_done', drive_link: $('#vdl').value, note: $('#vdn').value }, '🎞 Sifat nazoratiga yuborildi'));
    });
  } else if (action === 'qc_ok') {
    api(`/api/videos/${id}/action`, { method: 'POST', body: JSON.stringify({ action: 'qc_ok' }) }).then(() => { toast('✓ Sifat tasdiqlandi'); render(); });
  } else if (action === 'qc_return' || action === 'return') {
    openModal('Videoni qaytarish', `<div class="field"><label>Qaytarish sababi</label><textarea id="vrnote" placeholder="Nima tuzatish kerak..."></textarea></div><button class="btn-save" id="vrbtn">Qaytarish</button>`, () => {
      $('#vrbtn').addEventListener('click', () => doVideoAction(id, { action, note: $('#vrnote').value }, '↩ Qaytarildi'));
    });
  } else if (action === 'posted') {
    openModal('Instagram\'ga joylash', `<div class="field"><label>Instagram post linki</label><input id="iglink" placeholder="https://instagram.com/..." /></div><button class="btn-save" id="igbtn">✓ Joyladim</button>`, () => {
      $('#igbtn').addEventListener('click', () => doVideoAction(id, { action: 'posted', instagram_link: $('#iglink').value }, '📷 Instagram\'ga joylandi'));
    });
  }
}

function openVideoDetailModal(v) {
  const st = VIDEO_ST[v.status] || VIDEO_ST.biriktirildi;
  const chain = [];
  if (v.assigned_by) chain.push(`<div class="mrow"><span>🎬 Biriktirgan</span><b>${esc(v.assigned_by)}</b></div>`);
  if (v.qc_by) chain.push(`<div class="mrow"><span>🔎 Sifat nazorat</span><b>${esc(v.qc_by)}</b></div>`);
  if (v.approved_by) chain.push(`<div class="mrow"><span>✓ Qabul qilgan</span><b>${esc(v.approved_by)}</b></div>`);
  if (v.posted_by) chain.push(`<div class="mrow"><span>📷 Joylagan</span><b>${esc(v.posted_by)}</b></div>`);
  const driveBtn = v.drive_link
    ? `<a href="${esc(v.drive_link)}" target="_blank" rel="noopener" class="btn-drive">🎞 Videoni ko'rish (Drive)</a>`
    : '<div class="muted" style="margin:10px 0">Drive link hali kiritilmagan</div>';
  const actions = videoActions(v);
  openModal(v.title, `
    <div style="margin-bottom:10px"><span class="pill ${st.cls}">${st.label}</span></div>
    <div class="money-rows" style="margin-bottom:12px">
      <div class="mrow"><span>📁 Loyiha</span><b>${esc(v.project || '—')}</b></div>
      <div class="mrow"><span>🎞 Video turi</span><b>${esc(VIDEO_TYPE_LABEL[v.vtype] || 'Reels')} · ${v.deadline_hours || 24}s muddat</b></div>
      ${v.is_late ? `<div class="mrow"><span>⏰ Holat</span><b style="color:var(--red)">Kechikkan (pul kamaytirilgan)</b></div>` : ''}
      ${(!v.is_late && v.deadline_at && ['biriktirildi', 'montaj_qilindi', 'sifat_ok', 'qaytarildi'].includes(v.status)) ? `<div class="mrow"><span>⏱ Muddat</span><b style="color:${v.overdue ? 'var(--red)' : 'var(--text)'}">${v.overdue ? 'o\'tib ketdi' : (Math.round(v.hours_left) + ' soat qoldi')}</b></div>` : ''}
      <div class="mrow"><span>🎬 Montajchi</span><b>${esc(v.editor || '—')}${v.editor_rank_label ? ` · ${v.editor_rank_icon || ''} ${esc(v.editor_rank_label)}` : ''}</b></div>
      <div class="mrow"><span>📅 Sana</span><b>${fmtDate(v.vdate)}</b></div>
      ${(v.pay_visible && v.amount) ? `<div class="mrow"><span>💰 Haq (lavozim bo'yicha)</span><b>${money(v.amount)}</b></div>` : ''}
      ${chain.join('')}
    </div>
    ${v.note ? `<div class="pc-problem soft" style="margin-bottom:12px">📝 ${esc(v.note)}</div>` : ''}
    ${driveBtn}
    ${v.instagram_link ? `<a href="${esc(v.instagram_link)}" target="_blank" rel="noopener" class="link-chip" style="display:inline-block;margin-bottom:12px">📷 Instagram post</a>` : ''}
    ${actions ? `<div class="modal-actions">${actions}</div>` : ''}
    ${(ME.role === 'ceo' && v.is_late && ['qabul_qilindi', 'joylandi'].includes(v.status)) ? `<button class="btn-save" id="v_restore_pay" style="margin-top:10px;width:100%">💰 Pulini to'liq tiklash</button>` : ''}
  `, () => {
    const rp = $('#v_restore_pay');
    if (rp) rp.addEventListener('click', async () => {
      if (!confirm('Bu videoning to\'liq puli hisoblansinmi?')) return;
      rp.disabled = true;
      const r = await api(`/api/videos/${v.id}/restore-pay`, { method: 'POST', body: '{}' });
      if (r && r.error) { rp.disabled = false; toast('⚠️ ' + r.error); return; }
      toast(`💰 ${money(r.amount)} hisoblandi`); closeModal(); render();
    });
    $('#modalBody').querySelectorAll('[data-vact]').forEach((b) =>
      b.addEventListener('click', () => { closeModal(); videoActionUI(b.dataset.id, b.dataset.vact); })
    );
    $('#modalBody').querySelectorAll('[data-vedit]').forEach((b) =>
      b.addEventListener('click', () => { closeModal(); openVideoModal(v); })
    );
  });
}

// ============================================================
//  KADR STUDIO — syomka bronlari (kalendar)
// ============================================================
let STUDIO_MONTH = null;

function studioHours(start, end) {
  if (!start || !end) return 0;
  const [sh, sm] = start.split(':').map(Number);
  const [eh, em] = end.split(':').map(Number);
  let mins = (eh * 60 + em) - (sh * 60 + sm);
  if (mins <= 0) mins += 1440;
  return Math.round(mins / 60 * 100) / 100;
}

async function viewStudio() {
  const data = await api('/api/studio');
  DATA.studio = data;
  const rooms = data.rooms || STUDIO_ROOMS_DEFAULT;
  if (!STUDIO_MONTH) { const t = new Date(); STUDIO_MONTH = { y: t.getFullYear(), m: t.getMonth() }; }
  const { y, m } = STUDIO_MONTH;
  const UZ_MONTH_FULL = ['Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun', 'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr'];
  const legend = `<span class="room-tag"><i style="background:${SOURCE_COLOR.studio}"></i>Kadr Studio</span>`
    + `<span class="room-tag"><i style="background:${SOURCE_COLOR.media}"></i>Kadr Media</span>`;
  const pillFn = (b) => {
    const src = b.source || 'studio';
    const cancelled = b.status === 'bekor_qilindi';
    const col = cancelled ? '#6b6b72' : SOURCE_COLOR[src];
    const roomShort = (rooms[b.room] ? rooms[b.room].label.split('·')[0].trim() : '');
    return `<div class="cal-ev${(src === 'studio' && !b.paid) ? ' unpaid' : ''}${cancelled ? ' cancelled' : ''}" data-bk="${b.id}" data-src="${src}" style="background:${col}" title="${esc(b.client_name || '')}${roomShort ? ' · ' + roomShort : ''}">${esc((b.start_time || '').slice(0, 5))} ${esc(b.client_name || '')}</div>`;
  };
  const cells = calMonthCells(data.bookings, y, m, pillFn);
  $('#content').innerHTML = `
    <div class="cal-toolbar">
      <button class="btn-ghost" data-cal="prev">‹</button>
      <h3 class="cal-title">${UZ_MONTH_FULL[m]} ${y}</h3>
      <button class="btn-ghost" data-cal="next">›</button>
      <button class="btn-ghost" data-cal="today">Bugun</button>
      <div class="cal-legend">${legend}</div>
    </div>
    <div class="cal-grid">${cells}</div>
    <p class="muted" style="margin-top:12px">📌 Kun ustiga bossangiz — o'sha kundagi bronlar ro'yxati ochiladi. Bron ustiga bossangiz — tafsiloti.</p>`;
  $('#content').querySelectorAll('[data-cal]').forEach((b) => b.addEventListener('click', () => {
    const a = b.dataset.cal;
    if (a === 'prev') { STUDIO_MONTH.m--; if (STUDIO_MONTH.m < 0) { STUDIO_MONTH.m = 11; STUDIO_MONTH.y--; } }
    else if (a === 'next') { STUDIO_MONTH.m++; if (STUDIO_MONTH.m > 11) { STUDIO_MONTH.m = 0; STUDIO_MONTH.y++; } }
    else if (a === 'today') { const t = new Date(); STUDIO_MONTH = { y: t.getFullYear(), m: t.getMonth() }; }
    render();
  }));
  $('#content').querySelectorAll('.cal-cell[data-day]').forEach((c) => c.addEventListener('click', (e) => {
    if (e.target.closest('.cal-ev')) return;
    openStudioDayModal(c.dataset.day);
  }));
  $('#content').querySelectorAll('.cal-ev').forEach((ev) => ev.addEventListener('click', (e) => {
    e.stopPropagation();
    const src = ev.dataset.src || 'studio';
    const b = data.bookings.find((x) => x.id == ev.dataset.bk && (x.source || 'studio') === src);
    if (!b) return;
    if (src === 'media') openShootDetailModal(b); else openStudioDetailModal(b);
  }));
}

// Kun ustiga bosilganda — o'sha kundagi bronlar ro'yxati
function openStudioDayModal(iso) {
  const data = DATA.studio || { bookings: [], rooms: STUDIO_ROOMS_DEFAULT };
  const rooms = data.rooms || STUDIO_ROOMS_DEFAULT;
  const list = (data.bookings || []).filter((b) => b.bdate === iso)
    .sort((a, b) => (a.start_time || '').localeCompare(b.start_time || ''));
  const rows = list.map((b) => {
    const src = b.source || 'studio';
    const cancelled = b.status === 'bekor_qilindi';
    const st = SHOOT_TYPE_LABEL[b.shoot_type] || '';
    const roomShort = rooms[b.room] ? rooms[b.room].label.split('·')[0].trim() : '';
    const badge = cancelled ? ['red', 'bekor']
      : (src === 'media' ? ['blue', 'Kadr Media']
      : (b.paid ? ['green', "to'landi"] : ['orange', 'qarz']));
    return `<button class="day-row${cancelled ? ' cancelled' : ''}" data-bk="${b.id}" data-src="${src}">
      <span class="dr-time">${esc((b.start_time || '').slice(0, 5))}–${esc((b.end_time || '').slice(0, 5))}</span>
      <span class="dr-dot" style="background:${cancelled ? '#6b6b72' : SOURCE_COLOR[src]}"></span>
      <span class="dr-main"><b>${esc(b.client_name || '')}</b><span class="muted"> · ${esc(st)}${roomShort ? ' · ' + roomShort : ''}${b.operator ? ' · 👤 ' + esc(b.operator) : ''}</span></span>
      <span class="pill ${badge[0]}">${badge[1]}</span>
    </button>`;
  }).join('') || '<div class="muted" style="padding:10px 0">Bu kunda bron yo\'q</div>';
  const addBtn = studioCanEdit() ? `<button class="btn-save" id="day_add" style="margin-top:14px">+ Yangi bron</button>` : '';
  openModal(`📅 ${fmtDate(iso)} — bronlar (${list.length})`, `<div class="day-list">${rows}</div>${addBtn}`, () => {
    $('#modalBody').querySelectorAll('.day-row').forEach((r) => r.addEventListener('click', () => {
      const src = r.dataset.src || 'studio';
      const b = (data.bookings || []).find((x) => x.id == r.dataset.bk && (x.source || 'studio') === src);
      if (!b) return;
      if (src === 'media') openShootDetailModal(b); else openStudioDetailModal(b);
    }));
    const add = $('#day_add');
    if (add) add.addEventListener('click', () => openStudioBookingModal(iso));
  });
}

// To'lov shaffofligi — kim qabul qildi + usul (naqt/plastik)
const INCOME_RECEIVERS = ['Dilshod Khamraev', 'Gulmira'];
const INCOME_METHODS = [['naqt', 'Naqt'], ['plastik', 'Plastik']];
// To'lov: kim qabul qildi + naqt/plastik BO'LIB kiritish (yarmi naqt, yarmi plastik ham bo'ladi)
function paySplitFields(dfltNaqt) {
  return `<div class="field"><label>💰 Kim qabul qildi</label><select id="pm_recv">${INCOME_RECEIVERS.map((r) => `<option>${esc(r)}</option>`).join('')}</select></div>
    <div class="field-row">
      <div class="field"><label>💵 Naqt (so'm)</label><input id="pm_naqt" type="number" inputmode="numeric" placeholder="0" value="${dfltNaqt != null ? dfltNaqt : ''}" /></div>
      <div class="field"><label>💳 Plastik (so'm)</label><input id="pm_plastik" type="number" inputmode="numeric" placeholder="0" value="" /></div>
    </div>
    <div id="pm_total" class="calc-line"></div>`;
}
function readPaySplit() {
  const naqt = parseInt(($('#pm_naqt') || {}).value || '0', 10) || 0;
  const plastik = parseInt(($('#pm_plastik') || {}).value || '0', 10) || 0;
  return { received_by: $('#pm_recv') ? $('#pm_recv').value : '', naqt, plastik, amount: naqt + plastik };
}
function bindPaySplit() {
  const upd = () => { const s = readPaySplit(); const t = $('#pm_total'); if (t) t.innerHTML = `Jami to'lov: <b>${money(s.amount)}</b>`; };
  ['pm_naqt', 'pm_plastik'].forEach((id) => { const el = $('#' + id); if (el) el.addEventListener('input', upd); });
  upd();
}
// Xarajat uchun: qayerdan pul chiqdi — kim to'ladi (Dilshod/Gulmira) + naqt/plastik
function expenseMetaFields(method, paidBy) {
  return `<div class="field-row">
    <div class="field"><label>💰 Kim to'ladi</label><select id="ex_paidby">${INCOME_RECEIVERS.map((r) => `<option${r === paidBy ? ' selected' : ''}>${esc(r)}</option>`).join('')}</select></div>
    <div class="field"><label>To'lov usuli</label><select id="ex_method">${INCOME_METHODS.map(([k, l]) => `<option value="${k}"${k === (method || 'naqt') ? ' selected' : ''}>${l}</option>`).join('')}</select></div>
  </div>`;
}
function readExpenseMeta() {
  return { paid_by: $('#ex_paidby') ? $('#ex_paidby').value : '', method: $('#ex_method') ? $('#ex_method').value : 'naqt' };
}
function methodLabel(m) { return m === 'plastik' ? '💳 Plastik' : '💵 Naqt'; }

function openStudioBookingModal(presetDate, edit) {
  const data = DATA.studio || {};
  const rooms = data.rooms || STUDIO_ROOMS_DEFAULT;
  const operators = data.operators || ['Samandar', 'Umid', 'Shodiya'];
  const shootTypes = data.shootTypes || SHOOT_TYPE_LABEL;
  const opPay = data.operatorPay || { reels: 50000, podcast: 100000, youtube: 50000, vebinar: 100000, tadbir: 80000 };
  const opRates = data.operatorRates || {};
  const opRate = (op, t) => (opRates[op] && opRates[op][t] != null) ? opRates[op][t] : (opPay[t] || 0);
  const e = edit || {};
  const sel = (v, cur) => (v === cur ? ' selected' : '');
  const roomOpts = Object.entries(rooms).map(([k, r]) => `<option value="${k}"${sel(k, e.room)}>${esc(r.label)}</option>`).join('');
  const typeOpts = Object.entries(shootTypes).map(([k, l]) => `<option value="${k}"${sel(k, e.shoot_type)}>${esc(l)}</option>`).join('');
  const opOpts = `<option value=""${sel('', e.operator || '')}>— operator yo'q —</option>` + operators.map((o) => `<option${sel(o, e.operator)}>${esc(o)}</option>`).join('');
  openModal(edit ? '✏️ Bronni tahrirlash' : 'Kadr Studio — bron qilish', `
    <div class="field"><label>Mijoz ismi</label><input id="sb_name" placeholder="Mijoz ismi" value="${esc(e.client_name || '')}" /></div>
    <div class="field-row">
      <div class="field"><label>Telefon</label><input id="sb_phone" placeholder="+998 90 123 45 67" value="${esc(e.phone || '')}" /></div>
      <div class="field"><label>Xona</label><select id="sb_room">${roomOpts}</select></div>
    </div>
    <div class="field-row">
      <div class="field"><label>Syomka turi</label><select id="sb_type">${typeOpts}</select></div>
      <div class="field"><label>Operator</label><select id="sb_op">${opOpts}</select></div>
    </div>
    <div id="sb_oppay" class="calc-line"></div>
    <div class="field"><label>Sana</label><input id="sb_date" type="date" value="${e.bdate || presetDate || ''}" /></div>
    <div class="field-row">
      <div class="field"><label>Boshlanish</label><input id="sb_start" type="time" value="${esc((e.start_time || '10:00').slice(0, 5))}" /></div>
      <div class="field"><label>Tugash</label><input id="sb_end" type="time" value="${esc((e.end_time || '12:00').slice(0, 5))}" /></div>
    </div>
    <div id="sb_hours" class="calc-line"></div>
    <div id="sb_kmnote" class="calc-line" style="display:none;color:var(--amber)">🎬 Kadr Media (ichki) — studio tushumiga pul hisoblanmaydi, faqat xona/vaqt band bo'ladi${edit ? '' : ' (operator puli beriladi)'}.</div>
    <div id="sb_paysec">
      <div class="field"><label>Umumiy to'lov (so'm)</label><input id="sb_amount" type="number" inputmode="numeric" placeholder="masalan: 900000" value="${e.amount || ''}" /></div>
      ${edit ? `<p class="muted" style="margin:-4px 0 8px">💡 To'lovni bu yerda emas, bron ochilganda "+ To'lov qo'shish" orqali kiritasiz (shaffof daftar).</p>`
        : `<div class="sec-label" style="margin:8px 0 4px">💳 Avans / to'langan (naqt + plastik bo'lib ham)</div>${paySplitFields(0)}`}
    </div>
    <div class="field"><label>Izoh</label><textarea id="sb_note" placeholder="masalan: 2 kishi, rekvizit kerak">${esc(e.note || '')}</textarea></div>
    <div class="modal-actions"><button class="btn-save" id="sb_save">${edit ? '💾 Saqlash' : '🎥 Bron qilish'}</button></div>`,
  () => {
    const showHours = () => {
      const h = studioHours($('#sb_start').value, $('#sb_end').value);
      $('#sb_hours').innerHTML = h > 0 ? `⏱ Soati — <b>${h} soat</b>` : `<span class="muted">Vaqtni to'g'ri kiriting</span>`;
    };
    const showOpPay = () => {
      const op = $('#sb_op').value; const t = $('#sb_type').value;
      $('#sb_oppay').innerHTML = op
        ? `👤 ${esc(op)} operatorga hisoblanadi: <b>${money(opRate(op, t))}</b>${opRates[op] ? ' <span class="muted">(shogird stavkasi)</span>' : ''}`
        : `<span class="muted">Operator tanlanmasa — operator puli hisoblanmaydi</span>`;
    };
    const showKM = () => {
      const km = $('#sb_type').value === 'kadr_media';
      $('#sb_kmnote').style.display = km ? '' : 'none';
      $('#sb_paysec').style.display = km ? 'none' : '';
    };
    ['sb_start', 'sb_end'].forEach((id) => $('#' + id).addEventListener('input', showHours));
    ['sb_op', 'sb_type'].forEach((id) => $('#' + id).addEventListener('change', showOpPay));
    $('#sb_type').addEventListener('change', showKM);
    showHours(); showOpPay(); showKM();
    if (!edit) bindPaySplit();
    $('#sb_save').addEventListener('click', async () => {
      const name = $('#sb_name').value.trim();
      if (!name) { toast('Mijoz ismini kiriting'); return; }
      const bdate = $('#sb_date').value;
      if (!bdate) { toast('Sanani tanlang'); return; }
      const body = {
        client_name: name, phone: $('#sb_phone').value, room: $('#sb_room').value,
        shoot_type: $('#sb_type').value, operator: $('#sb_op').value,
        bdate, start_time: $('#sb_start').value, end_time: $('#sb_end').value,
        amount: parseInt($('#sb_amount').value || '0', 10),
        note: $('#sb_note').value,
      };
      if (!edit) {
        const split = readPaySplit();
        body.naqt = split.naqt; body.plastik = split.plastik; body.received_by = split.received_by;
      }
      const res = edit
        ? await api(`/api/studio/${edit.id}`, { method: 'PUT', body: JSON.stringify(body) })
        : await api('/api/studio', { method: 'POST', body: JSON.stringify(body) });
      if (res && res.error) { toast(res.error); return; }
      closeModal(); toast(edit ? '💾 Saqlandi' : '🎥 Bron saqlandi'); render();
    });
  });
}

function openStudioDetailModal(b) {
  const data = DATA.studio || {};
  const rooms = data.rooms || STUDIO_ROOMS_DEFAULT;
  const room = rooms[b.room] || { label: b.room };
  const cancelled = b.status === 'bekor_qilindi';
  const total = b.amount || 0; const paid = b.paid_amount || 0; const rem = Math.max(total - paid, 0);
  const st = (data.shootTypes && data.shootTypes[b.shoot_type]) || SHOOT_TYPE_LABEL[b.shoot_type] || '—';
  const canEdit = studioCanEdit();
  const canBackstage = !cancelled && (ME.role === 'ceo' || ME.name === 'Gulmira');
  const backstageBtn = (canBackstage && !b.backstage_ready)
    ? `<button class="btn-save" id="sb_backstage" style="margin:2px 0 12px">✅ Backstage tayyor</button>` : '';
  const canService = !cancelled && (ME.role === 'ceo' || ME.name === 'Gulmira');
  const serviceBtn = (canService && !b.service_ready)
    ? `<button class="btn-save" id="sb_service" style="margin:2px 0 12px">☕️ Servis berildi</button>` : '';
  let actions = '';
  if (canEdit && cancelled) {
    actions = `<button class="mini-btn blue" id="sb_editbtn">✏️ Tahrirlash</button>
      <button class="mini-btn red" id="sb_delbtn">🗑 O'chirish</button>`;
  } else if (canEdit) {
    actions = `<button class="mini-btn blue" id="sb_editbtn">✏️ Tahrirlash</button>
      <button class="mini-btn green" id="sb_paybtn">${rem > 0 ? '+ To\'lov qo\'shish' : '+ Qo\'shimcha to\'lov'}</button>
      <button class="mini-btn gray" id="sb_cancelbtn">🚫 Bekor qilish</button>
      <button class="mini-btn red" id="sb_delbtn">🗑 O'chirish</button>`;
  }
  openModal(`Bron · ${esc(b.client_name || '')}`, `
    ${cancelled ? `<div class="pill st-red" style="display:inline-block;margin-bottom:10px">🚫 Bekor qilindi</div>` : ''}
    <div class="money-rows" style="margin-bottom:12px">
      <div class="mrow"><span>🏠 Xona</span><b>${esc(room.label)}</b></div>
      <div class="mrow"><span>🎬 Syomka turi</span><b>${esc(st)}</b></div>
      ${b.operator ? `<div class="mrow"><span>👤 Operator</span><b>${esc(b.operator)}${cancelled ? '' : ` · ${money(b.operator_pay)}`}</b></div>` : ''}
      <div class="mrow"><span>📅 Sana</span><b>${fmtDate(b.bdate)}</b></div>
      <div class="mrow"><span>⏱ Vaqt</span><b>${esc((b.start_time || '').slice(0, 5))}–${esc((b.end_time || '').slice(0, 5))} · ${b.hours} soat</b></div>
      <div class="mrow"><span>📞 Telefon</span><b>${esc(b.phone || '—')}</b></div>
      <div class="mrow" style="border-top:1px solid var(--border);padding-top:6px"><span>💰 Umumiy</span><b>${money(total)}</b></div>
      <div class="mrow"><span style="color:var(--green)">To'langan</span><b style="color:var(--green)">${money(paid)}</b></div>
      <div class="mrow"><span style="color:var(--orange)">Qolgan</span><b style="color:var(--orange)">${money(rem)}</b></div>
      <div class="mrow"><span>👮 Bron qildi</span><b>${esc(b.created_by || '—')}</b></div>
      ${!cancelled ? `<div class="mrow"><span>🎬 Backstage</span><b>${b.backstage_ready ? `✅ Tayyor (${esc(b.backstage_by || '')})` : '⏳ Kutilmoqda'}</b></div>` : ''}
      ${!cancelled ? `<div class="mrow"><span>☕️ Servis</span><b>${b.service_ready ? `✅ Berildi (${esc(b.service_by || '')})` : '⏳ Kutilmoqda'}</b></div>` : ''}
    </div>
    ${backstageBtn}
    ${serviceBtn}
    ${(b.ledger && b.ledger.length) ? `<div class="sec-label" style="margin:4px 0 6px">💳 To'lovlar (shaffof daftar)</div>
      <div class="ldg-list">${b.ledger.map((p) => `<div class="ldg-row">
        <span>${money(p.amount)} · <b>${esc(p.received_by || '')}</b> · ${p.method === 'plastik' ? '💳 Plastik' : '💵 Naqt'} <span class="muted">· ${fmtDate(p.pdate)}</span></span>
        ${canEdit ? `<button class="mini-btn red ldg-del" data-lid="${p.id}">🗑</button>` : ''}</div>`).join('')}</div>` : ''}
    ${b.note ? `<div class="pc-problem soft" style="margin:12px 0">📝 ${esc(b.note)}</div>` : ''}
    ${actions ? `<div class="modal-actions">${actions}</div>` : ''}`,
  () => {
    $$('.ldg-del').forEach((x) => x.addEventListener('click', async () => {
      if (!confirm('Bu to\'lov yozuvini o\'chirasizmi? (bronning to\'langani qayta hisoblanadi)')) return;
      const r = await api(`/api/income/${x.dataset.lid}`, { method: 'DELETE' });
      if (r && r.error) { toast('⚠️ ' + r.error); return; }
      closeModal(); toast('🗑 To\'lov o\'chirildi'); render();
    }));
    const ed = $('#sb_editbtn');
    if (ed) ed.addEventListener('click', () => openStudioBookingModal(null, b));
    const bs = $('#sb_backstage');
    if (bs) bs.addEventListener('click', async () => {
      const res = await api(`/api/studio/${b.id}/backstage`, { method: 'POST', body: '{}' });
      if (res && res.error) { toast('⚠️ ' + res.error); return; }
      closeModal(); toast('✅ Backstage tayyor deb belgilandi'); render();
    });
    const sv = $('#sb_service');
    if (sv) sv.addEventListener('click', async () => {
      const res = await api(`/api/studio/${b.id}/service`, { method: 'POST', body: '{}' });
      if (res && res.error) { toast('⚠️ ' + res.error); return; }
      closeModal(); toast('☕️ Servis berildi deb belgilandi'); render();
    });
    const pay = $('#sb_paybtn');
    if (pay) pay.addEventListener('click', () => openStudioPayModal(b, rem));
    const cn = $('#sb_cancelbtn');
    if (cn) cn.addEventListener('click', async () => {
      if (!confirm('Syomkani bekor qilasizmi? Operatorga pul hisoblanmaydi.')) return;
      await api(`/api/studio/${b.id}/cancel`, { method: 'POST', body: '{}' });
      closeModal(); toast('🚫 Bekor qilindi'); render();
    });
    const del = $('#sb_delbtn');
    if (del) del.addEventListener('click', async () => {
      if (!confirm('Butunlay o\'chirasizmi?')) return;
      await api(`/api/studio/${b.id}`, { method: 'DELETE' });
      closeModal(); toast('O\'chirildi'); render();
    });
  });
}

function openStudioPayModal(b, rem) {
  openModal('To\'lov qo\'shish', `
    <p class="muted" style="margin-bottom:10px">Qolgan summa: <b>${money(rem)}</b> — naqt va plastikka bo'lib ham kiritishingiz mumkin.</p>
    ${paySplitFields(rem)}
    <button class="btn-save" id="pay_ok">✅ To'lovni qo'shish</button>`, () => {
    bindPaySplit();
    $('#pay_ok').addEventListener('click', async () => {
      const s = readPaySplit();
      if (s.amount <= 0) { toast('Summani kiriting'); return; }
      await api(`/api/studio/${b.id}/pay`, { method: 'POST', body: JSON.stringify(s) });
      closeModal(); toast('💰 To\'lov qo\'shildi'); render();
    });
  });
}

async function openStudioFinanceModal() {
  const f = await api('/api/studio/finance');
  const rooms = f.rooms || STUDIO_ROOMS_DEFAULT;
  const rows = f.months.map((mo, idx) => {
    const bk = (mo.bookings || []).map((x) => `
      <div class="fm-item"><span>${esc(x.client) || '—'} · ${esc(SHOOT_TYPE_LABEL[x.shoot_type] || '')}${x.operator ? ' · 👤 ' + esc(x.operator) : ''} <span class="muted">(${fmtDate(x.bdate)})</span></span>
        <span>${money(x.amount)} ${x.debt > 0 ? `· <span style="color:var(--orange)">qarz ${money(x.debt)}</span>` : `· <span style="color:var(--green)">to'landi</span>`}</span></div>`).join('');
    const ex = (mo.expensesList || []).map((x) => `
      <div class="fm-item"><span>🧾 ${esc(x.name)}${x.note ? ` — <span style="color:var(--text-2,#ccc)">${esc(x.note)}</span>` : ''} <span class="muted">(${fmtDate(x.edate)}${x.paid_by ? ' · ' + esc(x.paid_by) + ' · ' + methodLabel(x.method) : ''})</span></span><span style="color:var(--pink)">−${money(x.amount)}</span></div>`).join('');
    const ts = (mo.teamSalaryList || []).map((x) => `
      <div class="fm-item"><span>💸 ${esc(x.name)} <span class="muted">· ${methodLabel(x.method)}</span></span><span style="color:var(--pink)">−${money(x.amount)}</span></div>`).join('');
    return `
    <div class="fin-month">
      <button class="fm-head fm-toggle" data-idx="${idx}">
        <span><b>${esc(mo.month)}</b> <span class="muted">· ${mo.count} bron</span></span>
        <span><b>${money(mo.total)}</b> ${mo.debt > 0 ? `<span class="pill orange">qarz ${money(mo.debt)}</span>` : ''} <span class="fm-caret">▸</span></span>
      </button>
      <div class="fm-body" data-body="${idx}" hidden>
        <div class="mrow"><span>${esc(rooms.white.label)}</span><b>${money(mo.white)}</b></div>
        <div class="mrow"><span>${esc(rooms.black.label)}</span><b>${money(mo.black)}</b></div>
        <div class="mrow" style="border-top:1px solid var(--border);padding-top:6px"><span>💰 Tushum</span><b>${money(mo.total)}</b></div>
        <div class="mrow"><span style="color:var(--pink)">👤 Operator puli</span><b style="color:var(--pink)">−${money(mo.operatorPay)}</b></div>
        <div class="mrow"><span style="color:var(--pink)">🧾 Xarajatlar</span><b style="color:var(--pink)">−${money(mo.expenses)}</b></div>
        <div class="mrow"><span>📈 Sof foyda</span><b>${money(mo.net)}</b></div>
        <div class="mrow"><span style="color:var(--green)">✅ To'langan (tushgan)</span><b style="color:var(--green)">${money(mo.paid)}</b></div>
        <div class="mrow"><span style="color:var(--orange)">⏳ Qarz</span><b style="color:var(--orange)">${money(mo.debt)}</b></div>
        ${mo.teamSalary ? `<div class="mrow"><span style="color:var(--pink)">💸 Kadr Media jamoa maoshi (studio hisobidan)</span><b style="color:var(--pink)">−${money(mo.teamSalary)}</b></div>` : ''}
        <div class="mrow" style="border-top:1px solid var(--border);padding-top:6px"><span>🏦 Studio naqd qoldiq</span><b style="color:${mo.cash >= 0 ? 'var(--green)' : 'var(--red)'}">${money(mo.cash)}</b></div>
        ${bk ? `<div class="fm-sub">📋 Bronlar (${mo.count})</div>${bk}` : ''}
        ${ex ? `<div class="fm-sub">🧾 Xarajatlar</div>${ex}` : ''}
        ${ts ? `<div class="fm-sub">💸 Jamoa maoshi (Gulmira studio pulidan)</div>${ts}` : ''}
      </div>
    </div>`;
  }).join('') || '<div class="muted">Hali bron yo\'q</div>';
  openModal('🎥 Kadr Studio — pul hisoboti', `
    <div class="stats-grid" style="margin-bottom:14px">
      ${statTile('💰', money(f.totalAll), 'Jami tushum', 'blue')}
      ${statTile('👤', money(f.operatorPayAll), 'Operator puli', 'purple')}
      ${statTile('🧾', money(f.expensesAll || 0), 'Xarajatlar', 'orange')}
      ${statTile('📈', money(f.netAll), 'Sof foyda', 'green')}
    </div>
    <p class="muted" style="margin-bottom:8px">📌 Oy ustiga bossangiz — ichidagi barcha bronlar, to'lov va qarzlar ochiladi.</p>
    <div class="fin-months">${rows}</div>`, () => {
    $$('.fm-toggle').forEach((btn) => btn.addEventListener('click', () => {
      const body = $(`[data-body="${btn.dataset.idx}"]`);
      if (!body) return;
      body.hidden = !body.hidden;
      btn.classList.toggle('open', !body.hidden);
    }));
  });
}

async function openStudioExpensesModal() {
  const f = await api('/api/studio/expenses');
  const names = f.names || [];
  const nameSuggest = names.map((n) => `<option value="${esc(n)}"></option>`).join('');
  const list = (f.expenses || []).map((e) => `
    <div class="day-row" style="cursor:default">
      <span class="dr-main"><b>${esc(e.name)}</b>${e.note ? `<span class="muted"> · ${esc(e.note)}</span>` : ''}<div class="muted" style="font-size:12px">📅 ${fmtDate(e.edate)}${e.paid_by ? ' · 💰 ' + esc(e.paid_by) + ' · ' + methodLabel(e.method) : ''}</div></span>
      <b style="color:var(--pink)">−${money(e.amount)}</b>
      <button class="mini-btn red" data-expdel="${e.id}">🗑</button>
    </div>`).join('') || '<div class="muted" style="padding:8px 0">Hali xarajat yo\'q</div>';
  openModal('🧾 Kadr Studio — xarajatlar', `
    <div class="stats-grid" style="margin-bottom:14px">
      ${statTile('🧾', money(f.totalAll), 'Jami xarajat', 'orange')}
    </div>
    <div class="panel" style="margin-bottom:14px">
      <div class="field"><label>Xarajat nomi</label>
        <input id="ex_name" list="ex_names" placeholder="masalan: Studio ijarasi" autocomplete="off" />
        <datalist id="ex_names">${nameSuggest}</datalist></div>
      <div class="field-row">
        <div class="field"><label>Summa (so'm)</label><input id="ex_amt" type="number" inputmode="numeric" placeholder="masalan: 200000" /></div>
        <div class="field"><label>Sana</label><input id="ex_date" type="date" /></div>
      </div>
      ${expenseMetaFields()}
      <div class="field"><label>Izoh (ixtiyoriy)</label><input id="ex_note" /></div>
      <button class="btn-save" id="ex_save">+ Xarajat qo'shish</button>
    </div>
    <div class="day-list">${list}</div>`,
  () => {
    $('#ex_save').addEventListener('click', async () => {
      const name = $('#ex_name').value.trim();
      if (!name) { toast('Xarajat nomini kiriting'); return; }
      const amount = parseInt($('#ex_amt').value || '0', 10);
      if (amount <= 0) { toast('Summani kiriting'); return; }
      await api('/api/studio/expenses', { method: 'POST', body: JSON.stringify({ name, amount, edate: $('#ex_date').value || null, note: $('#ex_note').value, ...readExpenseMeta() }) });
      toast('🧾 Xarajat qo\'shildi'); openStudioExpensesModal();
    });
    $('#modalBody').querySelectorAll('[data-expdel]').forEach((b) => b.addEventListener('click', async () => {
      if (!confirm('Xarajatni o\'chirasizmi?')) return;
      await api(`/api/studio/expenses/${b.dataset.expdel}`, { method: 'DELETE' });
      toast('O\'chirildi'); openStudioExpensesModal();
    }));
  });
}

// ============================================================
//  KADR MEDIA SYOMKALARI (loyiha syomkalari)
// ============================================================
async function viewShoots() {
  const data = await api('/api/shoots');
  DATA.shoots = data;
  const rooms = data.rooms || STUDIO_ROOMS_DEFAULT;
  if (!STUDIO_MONTH) { const t = new Date(); STUDIO_MONTH = { y: t.getFullYear(), m: t.getMonth() }; }
  const { y, m } = STUDIO_MONTH;
  const UZ_MONTH_FULL = ['Yanvar', 'Fevral', 'Mart', 'Aprel', 'May', 'Iyun', 'Iyul', 'Avgust', 'Sentabr', 'Oktabr', 'Noyabr', 'Dekabr'];
  // Statistikalar ko'rsatilayotgan OYGA bog'liq (o'tgan oylarga o'tilsa — o'sha oy arxivi,
  // bugungi/joriy oyga qaytilsa — 0 dan boshlab, eski oylar qo'shilmaydi).
  const ymPrefix = `${y}-${String(m + 1).padStart(2, '0')}`;
  const monthShoots = (data.shoots || []).filter((s) => (s.sdate || '').startsWith(ymPrefix));
  const activeCount = monthShoots.filter((s) => (s.status || 'active') !== 'bekor_qilindi').length;
  const opTotalsMonth = {};
  monthShoots.forEach((s) => {
    if ((s.status || 'active') !== 'bekor_qilindi' && s.operator) {
      opTotalsMonth[s.operator] = (opTotalsMonth[s.operator] || 0) + (s.operator_pay || 0);
    }
  });
  const todayYm = (() => { const t = new Date(); return `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}`; })();
  const isPastMonth = ymPrefix < todayYm;
  const opStats = Object.entries(opTotalsMonth).map(([n, v]) => statTile('👤', money(v), n + ' — operator puli (shu oy)', 'purple')).join('');
  const mediaEvents = (data.shoots || []).map((s) => ({ ...s, bdate: s.sdate, client_name: s.project, source: 'media' }));
  const events = mediaEvents.concat(data.studioBookings || []);
  DATA.mediaCal = events;
  const legend = `<span class="room-tag"><i style="background:${SOURCE_COLOR.media}"></i>Kadr Media</span>`
    + `<span class="room-tag"><i style="background:${SOURCE_COLOR.studio}"></i>Kadr Studio</span>`;
  const pillFn = (b) => {
    const src = b.source || 'media';
    const cancelled = (b.status || 'active') === 'bekor_qilindi';
    const col = cancelled ? '#6b6b72' : SOURCE_COLOR[src];
    const loc = b.room === 'white' ? '1-xona' : (b.room === 'black' ? '2-xona' : 'Tashqi');
    // Yakunlanmagan tashqi REELS syomka (video soni kiritilmagan) — ogohlantirish.
    // Faqat yangi tizim sanasidan (PERVIDEO_START) boshlab; eskilariga/boshqa turlarga tegmaydi.
    const pending = src === 'media' && !cancelled && (b.room === 'tashqi' || !b.room) && b.shoot_type === 'reels'
      && !(b.video_count > 0) && (b.sdate || b.bdate || '').slice(0, 10) >= PERVIDEO_START;
    return `<div class="cal-ev${cancelled ? ' cancelled' : ''}" data-sid="${b.id}" data-src="${src}" style="background:${col}" title="${esc(b.project || b.client_name || '')} · ${loc}${pending ? ' · video soni kiritilmagan' : ''}">${pending ? '⚠️ ' : ''}${esc((b.start_time || '').slice(0, 5))} ${esc(b.project || b.client_name || '')}</div>`;
  };
  const cells = calMonthCells(events, y, m, pillFn);
  $('#content').innerHTML = `
    <div class="stats-grid">
      ${statTile('🎬', activeCount, `Aktiv syomkalar (${UZ_MONTH_FULL[m]})`, 'blue')}
      ${opStats}
    </div>
    <div class="cal-toolbar">
      <button class="btn-ghost" data-cal="prev">‹</button>
      <h3 class="cal-title">${UZ_MONTH_FULL[m]} ${y}${isPastMonth ? ' · arxiv' : ''}</h3>
      <button class="btn-ghost" data-cal="next">›</button>
      <button class="btn-ghost" data-cal="today">Bugun</button>
      <div class="cal-legend">${legend}</div>
    </div>
    <div class="cal-grid">${cells}</div>
    <p class="muted" style="margin-top:12px">📌 Kun ustiga bossangiz — o'sha kunga syomka qo'shasiz. Syomka ustiga bossangiz — tafsiloti. Xona (1/2-xona) tanlangan syomka Kadr Studio kalendarida ham 🔵 ko'k bo'lib chiqadi.</p>`;
  $('#content').querySelectorAll('[data-cal]').forEach((b) => b.addEventListener('click', () => {
    const a = b.dataset.cal;
    if (a === 'prev') { STUDIO_MONTH.m--; if (STUDIO_MONTH.m < 0) { STUDIO_MONTH.m = 11; STUDIO_MONTH.y--; } }
    else if (a === 'next') { STUDIO_MONTH.m++; if (STUDIO_MONTH.m > 11) { STUDIO_MONTH.m = 0; STUDIO_MONTH.y++; } }
    else if (a === 'today') { const t = new Date(); STUDIO_MONTH = { y: t.getFullYear(), m: t.getMonth() }; }
    render();
  }));
  $('#content').querySelectorAll('.cal-cell[data-day]').forEach((c) => c.addEventListener('click', (e) => {
    if (e.target.closest('.cal-ev')) return;
    openMediaDayModal(c.dataset.day);
  }));
  $('#content').querySelectorAll('.cal-ev').forEach((ev) => ev.addEventListener('click', (e) => {
    e.stopPropagation();
    openMediaEvent(ev.dataset.sid, ev.dataset.src);
  }));
}

// Kadr Media kalendarida event ustiga bosilganda — manbaga qarab tafsilot
function openMediaEvent(id, src) {
  const ev = (DATA.mediaCal || []).find((x) => x.id == id && (x.source || 'media') === src);
  if (!ev) return;
  if (src === 'studio') { openStudioDetailModal(ev); return; }
  const s = (DATA.shoots && DATA.shoots.shoots || []).find((x) => x.id == id);
  openShootDetailModal(s || ev);
}

// Kadr Media — kun ustiga bosilganda o'sha kundagi syomkalar ro'yxati (studio + media)
function openMediaDayModal(iso) {
  const list = (DATA.mediaCal || []).filter((b) => (b.bdate || b.sdate) === iso)
    .sort((a, b) => (a.start_time || '').localeCompare(b.start_time || ''));
  const rows = list.map((b) => {
    const src = b.source || 'media';
    const cancelled = (b.status || 'active') === 'bekor_qilindi';
    const st = SHOOT_TYPE_LABEL[b.shoot_type] || b.shoot_type || '';
    const loc = b.room === 'white' ? '1-xona' : (b.room === 'black' ? '2-xona' : 'Tashqi');
    const badge = cancelled ? ['red', 'bekor'] : (src === 'studio' ? ['orange', 'Kadr Studio'] : ['blue', 'Kadr Media']);
    return `<button class="day-row${cancelled ? ' cancelled' : ''}" data-sid="${b.id}" data-src="${src}">
      <span class="dr-time">${esc((b.start_time || '').slice(0, 5))}–${esc((b.end_time || '').slice(0, 5))}</span>
      <span class="dr-dot" style="background:${cancelled ? '#6b6b72' : SOURCE_COLOR[src]}"></span>
      <span class="dr-main"><b>${esc(b.project || b.client_name || '')}</b><span class="muted"> · ${esc(st)} · ${loc}${b.operator ? ' · 👤 ' + esc(b.operator) : ''}</span></span>
      <span class="pill ${badge[0]}">${badge[1]}</span>
    </button>`;
  }).join('') || '<div class="muted" style="padding:10px 0">Bu kunda syomka yo\'q</div>';
  const addBtn = ['ceo', 'coordinator', 'lead'].includes(ME.role)
    ? `<button class="btn-save" id="mday_add" style="margin-top:14px">+ Yangi syomka</button>` : '';
  openModal(`📅 ${fmtDate(iso)} — syomkalar (${list.length})`, `<div class="day-list">${rows}</div>${addBtn}`, () => {
    $('#modalBody').querySelectorAll('.day-row').forEach((r) => r.addEventListener('click', () => {
      closeModal(); openMediaEvent(r.dataset.sid, r.dataset.src);
    }));
    const add = $('#mday_add');
    if (add) add.addEventListener('click', () => { closeModal(); openShootModal(iso); });
  });
}

function shootCard(s) {
  const cancelled = (s.status || 'active') === 'bekor_qilindi';
  const st = SHOOT_TYPE_LABEL[s.shoot_type] || s.shoot_type;
  const bsBadge = (!cancelled && !s.backstage_ready)
    ? `<span class="badge risk">🎬 Backstage kutilmoqda</span>`
    : (!cancelled && s.backstage_ready ? `<span class="badge">✅ Backstage tayyor</span>` : '');
  return `
    <div class="video-card clickable shoot-card${cancelled ? ' shoot-cancelled' : ''}" data-sid="${s.id}">
      <div class="pc-top"><div class="pc-name">📁 ${esc(s.project || '—')}</div>
        <span class="pill ${cancelled ? 'st-red' : 'st-blue'}">${cancelled ? 'Bekor qilindi' : 'Aktiv'}</span></div>
      <div class="video-meta">
        <span class="link-chip">🎥 ${esc(st)}</span>
        ${s.operator ? `<span class="link-chip">👤 ${esc(s.operator)}</span>` : ''}
        ${(s.operator && !cancelled) ? `<span class="money-chip">💰 ${money(s.operator_pay)}</span>` : ''}
        ${bsBadge}
      </div>
      ${s.note ? `<div class="pc-problem soft">📝 ${esc(s.note)}</div>` : ''}
      <div class="pc-foot"><div class="muted">📅 ${fmtDate(s.sdate)}${s.start_time ? ' · ⏱ ' + esc(s.start_time) + (s.end_time ? '–' + esc(s.end_time) : '') : ''} · 👮 ${esc(s.created_by || '')}</div></div>
    </div>`;
}

async function openShootModal(presetDate) {
  const data = DATA.shoots || {};
  if (!DATA.projects) DATA.projects = await api('/api/projects');
  const operators = data.operators || ['Samandar', 'Umid', 'Shodiya'];
  const shootTypes = data.shootTypes || SHOOT_TYPE_LABEL;
  const rooms = data.rooms || STUDIO_ROOMS_DEFAULT;
  const opPay = data.operatorPay || { reels: 50000, podcast: 100000, youtube: 50000, vebinar: 100000, tadbir: 80000 };
  const opRates = data.operatorRates || {};
  const opRate = (op, t) => (opRates[op] && opRates[op][t] != null) ? opRates[op][t] : (opPay[t] || 0);
  const extRate = (op) => (opRates[op] ? 10000 : 20000);  // tashqi: har video (shogird yarim)
  const projOpts = (DATA.projects || []).map((p) => `<option value="${esc(p.name)}" data-id="${p.id}">${esc(p.name)}</option>`).join('');
  // Kadr media ichki (kadr_media) turi ko'rsatilmaydi — bu yer o'zi ichki syomka
  const typeOpts = Object.entries(shootTypes).filter(([k]) => k !== 'kadr_media').map(([k, l]) => `<option value="${k}">${esc(l)}</option>`).join('');
  const locOpts = `<option value="tashqi">Boshqa joy (tashqi)</option>` + Object.entries(rooms).map(([k, r]) => `<option value="${k}">${esc(r.label)}</option>`).join('');
  const opOpts = `<option value="">— operator yo'q —</option>` + operators.map((o) => `<option>${esc(o)}</option>`).join('');
  openModal('Kadr Media — syomka belgilash', `
    <div class="field"><label>Loyiha</label><select id="sh_proj">${projOpts}</select></div>
    <div class="field-row">
      <div class="field"><label>Lokatsiya</label><select id="sh_room">${locOpts}</select></div>
      <div class="field"><label>Syomka turi</label><select id="sh_type">${typeOpts}</select></div>
    </div>
    <div class="field"><label>Operator</label><select id="sh_op">${opOpts}</select></div>
    <div id="sh_oppay" class="calc-line"></div>
    <div class="field"><label>Sana</label><input id="sh_date" type="date" value="${presetDate || ''}" /></div>
    <div class="field-row">
      <div class="field"><label>Boshlanish</label><input id="sh_start" type="time" value="10:00" /></div>
      <div class="field"><label>Tugash</label><input id="sh_end" type="time" value="12:00" /></div>
    </div>
    <div id="sh_hours" class="calc-line"></div>
    <div class="field"><label>Izoh</label><textarea id="sh_note" placeholder="masalan: 2 kishi, rekvizit kerak"></textarea></div>
    <div class="modal-actions"><button class="btn-save" id="sh_save">🎬 Belgilash</button></div>`,
  () => {
    const showPay = () => {
      const op = $('#sh_op').value; const t = $('#sh_type').value; const room = $('#sh_room').value;
      if (!op) { $('#sh_oppay').innerHTML = `<span class="muted">Operator tanlanmasa — operator puli hisoblanmaydi</span>`; return; }
      if (room === 'tashqi' && t === 'reels') {
        $('#sh_oppay').innerHTML = `🎥 ${esc(op)}: har video <b>${money(extRate(op))}</b>${opRates[op] ? ' <span class="muted">(shogird)</span>' : ''} <span class="muted">— video soni syomkadan keyin kiritiladi</span>`;
      } else {
        $('#sh_oppay').innerHTML = `👤 ${esc(op)} operatorga hisoblanadi: <b>${money(opRate(op, t))}</b>${opRates[op] ? ' <span class="muted">(shogird stavkasi)</span>' : ''}`;
      }
    };
    const showHours = () => {
      const h = studioHours($('#sh_start').value, $('#sh_end').value);
      $('#sh_hours').innerHTML = h > 0 ? `⏱ Soati — <b>${h} soat</b>` : `<span class="muted">Vaqtni to'g'ri kiriting</span>`;
    };
    ['sh_op', 'sh_type', 'sh_room'].forEach((id) => $('#' + id).addEventListener('change', showPay));
    ['sh_start', 'sh_end'].forEach((id) => $('#' + id).addEventListener('change', showHours));
    showPay(); showHours();
    $('#sh_save').addEventListener('click', async () => {
      const sel = $('#sh_proj'); const opt = sel.options[sel.selectedIndex];
      if (!sel.value) { toast('Loyihani tanlang'); return; }
      const body = {
        project: sel.value, project_id: opt ? opt.dataset.id : null,
        shoot_type: $('#sh_type').value, operator: $('#sh_op').value, room: $('#sh_room').value,
        sdate: $('#sh_date').value || null, note: $('#sh_note').value,
        start_time: $('#sh_start').value || '', end_time: $('#sh_end').value || '',
      };
      const res = await api('/api/shoots', { method: 'POST', body: JSON.stringify(body) });
      if (res && res.error) { toast(res.error); return; }
      closeModal(); toast('🎬 Syomka belgilandi'); render();
    });
  });
}

function openShootDetailModal(s) {
  const cancelled = (s.status || 'active') === 'bekor_qilindi';
  const st = SHOOT_TYPE_LABEL[s.shoot_type] || s.shoot_type;
  const isExternal = s.room === 'tashqi' || !s.room;
  const canCount = ['ceo', 'coordinator', 'lead'].includes(ME.role);
  const opRatesD = (DATA.shoots && DATA.shoots.operatorRates) || {};
  const extRateD = (op) => (opRatesD[op] ? 10000 : 20000);
  const perVideo = (s.sdate || '').slice(0, 10) >= PERVIDEO_START && s.shoot_type === 'reels';  // per-video: faqat reels + shu sanadan
  const extBlock = (isExternal && !cancelled && s.operator && perVideo) ? `
    <div class="field" style="margin-top:4px"><label>🎬 Olingan video soni ${canCount ? '' : '<span class="muted">(rahbar kiritadi)</span>'}</label>
      <input id="sh_vcount" type="number" inputmode="numeric" min="0" value="${s.video_count || 0}" ${canCount ? '' : 'disabled'} /></div>
    <div id="sh_vpay" class="calc-line"></div>
    ${canCount ? `<button class="btn-save" id="sh_vsave" style="margin:2px 0 12px">💾 Video sonini saqlash</button>` : ''}` : '';
  const actions = cancelled
    ? `<button class="mini-btn red" id="sh_del">🗑 O'chirish</button>`
    : `<button class="mini-btn gray" id="sh_cancel">🚫 Bekor qilish</button><button class="mini-btn red" id="sh_del">🗑 O'chirish</button>`;
  const canBackstage = !cancelled && (ME.role === 'ceo' || ME.name === 'Gulmira');
  const backstageBlock = cancelled ? '' : `
    <div class="mrow"><span>🎬 Backstage</span><b>${s.backstage_ready ? `✅ Tayyor (${esc(s.backstage_by || '')})` : '⏳ Kutilmoqda'}</b></div>`;
  const backstageBtn = (canBackstage && !s.backstage_ready)
    ? `<button class="btn-save" id="sh_backstage" style="margin:2px 0 12px">✅ Backstage tayyor</button>` : '';
  openModal(`Syomka · ${esc(s.project || '')}`, `
    ${cancelled ? `<div class="pill st-red" style="display:inline-block;margin-bottom:10px">🚫 Bekor qilindi</div>` : ''}
    <div class="money-rows" style="margin-bottom:12px">
      <div class="mrow"><span>📁 Loyiha</span><b>${esc(s.project || '—')}</b></div>
      <div class="mrow"><span>📍 Lokatsiya</span><b>${esc(LOC_LABEL[s.room] || 'Boshqa joy')}</b></div>
      <div class="mrow"><span>🎥 Syomka turi</span><b>${esc(st)}</b></div>
      ${s.operator ? `<div class="mrow"><span>👤 Operator</span><b>${esc(s.operator)}${cancelled ? '' : ` · ${money(s.operator_pay)}`}</b></div>` : ''}
      <div class="mrow"><span>📅 Sana</span><b>${fmtDate(s.sdate)}</b></div>
      ${s.start_time ? `<div class="mrow"><span>⏱ Vaqt</span><b>${esc(s.start_time)}${s.end_time ? '–' + esc(s.end_time) : ''}</b></div>` : ''}
      <div class="mrow"><span>👮 Belgiladi</span><b>${esc(s.created_by || '—')}</b></div>
      ${backstageBlock}
    </div>
    ${s.note ? `<div class="pc-problem soft" style="margin-bottom:12px">📝 ${esc(s.note)}</div>` : ''}
    ${extBlock}
    ${backstageBtn}
    <div class="modal-actions">${actions}</div>`,
  () => {
    const bs = $('#sh_backstage');
    if (bs) bs.addEventListener('click', async () => {
      const res = await api(`/api/shoots/${s.id}/backstage`, { method: 'POST', body: '{}' });
      if (res && res.error) { toast(res.error); return; }
      closeModal(); toast('✅ Backstage tayyor deb belgilandi'); render();
    });
    const vc = $('#sh_vcount');
    if (vc) {
      const vpay = () => {
        const n = parseInt(vc.value || '0', 10) || 0;
        $('#sh_vpay').innerHTML = n > 0
          ? `👤 ${esc(s.operator)}: ${n} × ${money(extRateD(s.operator))} = <b>${money(n * extRateD(s.operator))}</b>`
          : `<span class="muted">Video soni kiritilsa — operator puli avtomatik hisoblanadi</span>`;
      };
      vc.addEventListener('input', vpay); vpay();
    }
    const vs = $('#sh_vsave');
    if (vs) vs.addEventListener('click', async () => {
      const n = parseInt($('#sh_vcount').value || '0', 10) || 0;
      const res = await api(`/api/shoots/${s.id}/videos`, { method: 'POST', body: JSON.stringify({ video_count: n }) });
      if (res && res.error) { toast(res.error); return; }
      closeModal(); toast(`💾 ${n} video · ${money(res.operator_pay || 0)} saqlandi`); render();
    });
    const cn = $('#sh_cancel');
    if (cn) cn.addEventListener('click', async () => {
      if (!confirm('Syomkani bekor qilasizmi? Operatorga pul hisoblanmaydi.')) return;
      await api(`/api/shoots/${s.id}/cancel`, { method: 'POST', body: '{}' });
      closeModal(); toast('🚫 Bekor qilindi'); render();
    });
    const del = $('#sh_del');
    if (del) del.addEventListener('click', async () => {
      if (!confirm('Butunlay o\'chirasizmi?')) return;
      await api(`/api/shoots/${s.id}`, { method: 'DELETE' });
      closeModal(); toast('O\'chirildi'); render();
    });
  });
}

// ============================================================
//  SSENARIST KABINETI
// ============================================================
async function viewScenarist() {
  const data = await api('/api/scenarist');
  DATA.scenarist = data;
  const list = (data.scripts || []).filter((s) => matchSearch((s.title || '') + ' ' + (s.project || '')));
  const rows = list.map((s) => {
    const cancelled = (s.status || 'active') === 'bekor_qilindi';
    return `
      <div class="video-card scenarist-card${cancelled ? ' shoot-cancelled' : ''}" data-scid="${s.id}">
        <div class="pc-top"><div class="pc-name">✍️ ${esc(s.title || 'Nomsiz')}</div>
          <span class="pill ${cancelled ? 'st-red' : 'st-green'}">${cancelled ? 'Bekor · minus' : money(s.amount)}</span></div>
        <div class="pc-client">📁 ${esc(s.project || '—')}${s.client ? ' · ' + esc(s.client) : ''}</div>
        ${s.note ? `<div class="pc-problem soft">📝 ${esc(s.note)}</div>` : ''}
        <div class="pc-foot"><div class="muted">📅 ${fmtDate(s.sdate)}</div>
          <div class="card-actions">${cancelled ? '' : `<button class="mini-btn gray" data-sccancel="${s.id}">🚫 Bekor</button>`}
            <button class="mini-btn red" data-scdel="${s.id}">🗑</button></div></div>
      </div>`;
  }).join('') || emptyState('Hali ssenariy kiritilmagan');
  $('#content').innerHTML = `
    <div class="stats-grid">
      ${statTile('✅', data.count, 'Tasdiqlangan ssenariy', 'green')}
      ${statTile('💰', money(data.earned), 'Hisoblangan pul', 'blue')}
      ${statTile('✍️', money(data.rate), 'Har ssenariy uchun', 'purple')}
    </div>
    <div class="cards-grid">${rows}</div>`;
  $('#content').querySelectorAll('[data-sccancel]').forEach((b) => b.addEventListener('click', async (e) => {
    e.stopPropagation();
    if (!confirm('Mijoz bekor qildimi? Pul kabinetdan minus bo\'ladi.')) return;
    await api(`/api/scenarist/${b.dataset.sccancel}/cancel`, { method: 'POST', body: '{}' });
    toast('🚫 Bekor qilindi — pul minus'); render();
  }));
  $('#content').querySelectorAll('[data-scdel]').forEach((b) => b.addEventListener('click', async (e) => {
    e.stopPropagation();
    if (!confirm('Butunlay o\'chirasizmi?')) return;
    await api(`/api/scenarist/${b.dataset.scdel}`, { method: 'DELETE' });
    toast('O\'chirildi'); render();
  }));
}

function openScenaristModal() {
  const rate = (DATA.scenarist || {}).rate || 0;
  let separate = false;
  openModal('Tasdiqlangan ssenariy kiritish', `
    <p class="muted" style="margin-bottom:12px">Mijoz tasdiqlagan ssenariyni kiriting — sizga ${money(rate)} avtomatik hisoblanadi.</p>
    <div class="field"><label>Ssenariy nomi</label><input id="sc_title" placeholder="masalan: Nova reels #12 — hook" /></div>
    <div class="field-row">
      <div class="field"><label>Loyiha</label><input id="sc_proj" placeholder="Loyiha nomi" /></div>
      <div class="field"><label>Sana</label><input id="sc_date" type="date" /></div>
    </div>
    <div class="field"><label>Bu ssenariy qanday hisoblanadi?</label>
      <div class="seg"><button id="sc_inner" class="on-k">📁 Ichki loyiha</button><button id="sc_outer">💰 Mijozdan alohida to'lov</button></div>
      <p class="muted" style="font-size:12px;margin-top:4px">Loyiha oylik to'loviga kirgan bo'lsa — "Ichki loyiha" (odatdagi holat). Mijoz aynan shu ssenariy uchun alohida to'lagan bo'lsa — "Mijozdan alohida to'lov".</p>
    </div>
    <div id="sc_outer_fields" class="hidden">
      <div class="field"><label>Mijozdan olinadigan summa (so'm)</label><input id="sc_camt" type="number" inputmode="numeric" placeholder="150000" /></div>
      <p class="muted" style="font-size:12px">💡 Sizga baribir ${money(rate)} hisoblanadi. Bu summa mijoz HALI TO'LAMAGAN — loyihaning "ssenariy qarzi" sifatida qayd etiladi, kompaniya kirimiga esa mijoz haqiqatan to'laganda (Loyihalar sahifasida "To'ladi" tugmasi bosilganda) tushadi.</p>
    </div>
    <div class="field"><label>Izoh (ixtiyoriy)</label><textarea id="sc_note"></textarea></div>
    <div class="modal-actions"><button class="btn-save" id="sc_save">✍️ Kiritish</button></div>`,
  () => {
    const bi = $('#sc_inner'), bo = $('#sc_outer'), of = $('#sc_outer_fields');
    bi.addEventListener('click', () => { separate = false; bi.className = 'on-k'; bo.className = ''; of.classList.add('hidden'); });
    bo.addEventListener('click', () => { separate = true; bo.className = 'on-k'; bi.className = ''; of.classList.remove('hidden'); });
    $('#sc_save').addEventListener('click', async () => {
      const title = $('#sc_title').value.trim();
      if (!title) { toast('Ssenariy nomini kiriting'); return; }
      const body = { title, project: $('#sc_proj').value, sdate: $('#sc_date').value || null, note: $('#sc_note').value };
      if (separate) {
        const camt = parseInt($('#sc_camt').value || '0', 10);
        if (camt <= 0) { toast('Mijozdan olinadigan summani kiriting'); return; }
        body.client_amount = camt;
      }
      await api('/api/scenarist', { method: 'POST', body: JSON.stringify(body) });
      closeModal(); toast('✍️ Ssenariy kiritildi — pul hisoblandi'); render();
    });
  });
}

// ============================================================
//  MAOSH (payroll)
// ============================================================
function salaryCard(p) {
  const rows = p.components.map((c) => {
    const cls = (c.kind === 'auto' || c.kind === 'bonus') ? 'sal-auto' : ((c.kind === 'lead' || c.kind === 'creative') ? 'sal-lead' : (c.kind === 'penalty' ? 'sal-penalty' : ''));
    const val = c.kind === 'penalty' && c.amount < 0 ? `<span style="color:var(--red)">${money(c.amount)}</span>` : money(c.amount);
    let html = `<div class="mrow ${cls}"><span>${esc(c.label)}</span><b>${val}</b></div>`;
    if (c.kind === 'creative' && c.detail && c.detail.length) {
      html += c.detail.map((d) => {
        if (d.frozen) return `<div class="mrow sal-sub"><span>↳ ${esc(d.project)} · 🧊 muzlatilgan</span><b class="muted">$0</b></div>`;
        return `<div class="mrow sal-sub"><span>↳ ${esc(d.project)} · ${d.accepted}/${d.need} g'oya qabul · ${d.pct}%</span><b class="muted">$${d.usd}/${d.rate}</b></div>`;
      }).join('');
    }
    if (c.kind === 'lead' && c.detail && c.detail.length) {
      html += c.detail.map((d) => {
        if (d.frozen) return `<div class="mrow sal-sub"><span>↳ ${esc(d.matched || d.project)} · 🧊 muzlatilgan</span><b class="muted">$0</b></div>`;
        const info = d.byPlan ? `reja ${d.pct}%` : (d.full ? 'to\'liq' : 'yarim');
        return `<div class="mrow sal-sub"><span>↳ ${esc(d.matched || d.project)} · ${info}</span><b class="muted">$${d.usd}</b></div>`;
      }).join('');
    }
    if (c.kind === 'penalty' && c.detail && c.detail.items && c.detail.items.length) {
      html += c.detail.items.map((d) => {
        if (d.type === 'pace') {
          return `<div class="mrow sal-sub"><span>↳ ⏱️ Reja ortda: ${esc(d.name)} · ${d.behind} video</span><b class="muted">−${money(d.amount)}</b></div>`;
        }
        if (d.type === 'ssenariy_deadline') {
          const role = d.role === 'rahbar' ? '👤 rahbar' : '✍️ ssenarist';
          return `<div class="mrow sal-sub"><span>↳ ✍️ Ssenariy 10-sanagacha tayyor emas (${role}): ${esc(d.name)} · ${d.days} kun</span><b class="muted">−${money(d.amount)}</b></div>`;
        }
        const tp = d.type === 'qc' ? '🔎 Sifat kech' : '📁 Loyiha kech';
        return `<div class="mrow sal-sub"><span>↳ ${tp}: ${esc(d.name)} · ${d.days} kun</span><b class="muted">−${money(d.amount)}</b></div>`;
      }).join('');
      if (c.detail.cap && c.detail.raw > c.detail.cap) {
        html += `<div class="mrow sal-sub"><span class="muted">↳ cap qo'llandi (fiksaning 20%i)</span><b class="muted"></b></div>`;
      }
    }
    return html;
  }).join('');
  const paid = p.paid || 0;
  const rem = (p.remaining != null) ? p.remaining : p.total;
  const isCeo = ME.role === 'ceo';
  const pen = p.components.find((c) => c.kind === 'penalty' && !c.manual && !c.label.includes('reels normasi'));
  const reelsPen = p.components.find((c) => c.kind === 'penalty' && !c.manual && c.label.includes('reels normasi'));
  return `
    <div class="team-card">
      <div class="team-head"><div class="team-av" style="background:${colorFor(p.name)}">${initials(p.name)}</div>
        <div><div class="team-name">${esc(p.name)}</div><div class="team-role">${esc(p.title || '')}</div></div></div>
      <div class="money-rows">${rows}
        <div class="mrow big" style="border-top:1px solid var(--border);padding-top:8px;margin-top:4px"><span>Jami ishlagan (1 oy)</span><b style="color:var(--green)">${money(p.total)}</b></div>
        <div class="mrow"><span style="color:var(--green)">✅ To'langan</span><b style="color:var(--green)">${money(paid)}</b></div>
        <div class="mrow"><span style="color:var(--orange)">⏳ Qolgan</span><b style="color:var(--orange)">${money(rem)}</b></div>
      </div>
      ${isCeo && pen ? `<button class="btn-ghost waive-pen" data-person="${esc(p.name)}" style="margin-top:8px;width:100%">${pen.waived ? '↩️ Jarimani qaytarish' : '🤝 Jarimani kechirish'}</button>` : ''}
      ${isCeo && reelsPen ? `<button class="btn-ghost" data-forgive-reels="${esc(p.name)}" style="margin-top:8px;width:100%">🤝 Reels normasi jarimasini kechirish</button>` : ''}
      ${isCeo ? `<button class="btn-ghost pay-team" data-person="${esc(p.name)}" data-rem="${rem}" style="margin-top:8px;width:100%">💸 To'lov kiritish</button>` : ''}
    </div>`;
}

async function openTeamPayModal(person, rem, defaultDate, ymLabel) {
  const all = await api('/api/payments').catch(() => []);
  const mine = (all || []).filter((p) => p.editor === person);
  const canDel = ME.role === 'ceo';
  const hist = mine.map((p) => `<div class="ldg-row">
      <span>${money(p.amount)}${p.paid_from ? ' · 🏦 ' + esc(p.paid_from) : ''} · ${p.method === 'plastik' ? '💳' : '💵'} <span class="muted">· ${fmtDate(p.pdate)}${p.note ? ' · ' + esc(p.note) : ''}</span></span>
      <span style="display:flex;gap:6px">
        ${canDel ? `<button class="mini-btn gray pay-edit" data-id="${p.id}" data-amt="${p.amount}" data-date="${p.pdate}" data-note="${esc(p.note || '')}">✏️</button>` : ''}
        ${canDel ? `<button class="mini-btn red pay-del" data-id="${p.id}">🗑</button>` : ''}
      </span></div>`).join('')
    || '<div class="muted" style="padding:6px 0">To\'lov tarixi yo\'q</div>';
  const todayIso = new Date().toISOString().slice(0, 10);
  openModal(`💸 ${esc(person)} — to'lov kiritish`, `
    <p class="muted" style="margin-bottom:10px">Qolgan (${ymLabel ? esc(ymLabel) : 'bu oy'}): <b>${money(rem)}</b></p>
    <div class="field"><label>Berilgan summa (so'm)</label><input id="tp_amt" type="number" inputmode="numeric" value="${rem > 0 ? rem : ''}" /></div>
    <div class="field"><label>${ymLabel ? `Qaysi oyning maoshi (${esc(ymLabel)})` : 'Sana (bo\'sh qoldirsa — bugun)'}</label><input id="tp_date" type="date" value="${defaultDate || ''}" /></div>
    ${defaultDate ? `<div class="field"><label>Pul qachon qo'ldan chiqdi (naqd/kassa sanasi)</label><input id="tp_cash_date" type="date" value="${todayIso}" /></div>
    <p class="muted" style="font-size:12px;margin:-2px 0 4px">💡 ${esc(ymLabel)} maoshi endi to'lansa ham, pul BUGUN kassadan chiqadi — shuning uchun bu ikki sana alohida: yuqoridagisi qaysi oyning maoshi ekanini, bu esa naqd qachon chiqqanini belgilaydi (joriy oy kassasidan ayiriladi).</p>` : ''}
    ${expenseMetaFields()}
    <div class="field"><label>Izoh (ixtiyoriy)</label><input id="tp_note" placeholder="masalan: avans / to'liq / o'tgan oy qolgani" /></div>
    <p class="muted" style="font-size:12px;margin:-2px 0 4px">💡 Gulmira hisobidan to'lansa — Kadr Studio hisobiga "jamoa maoshi" bo'lib yoziladi.</p>
    <div class="modal-actions"><button class="btn-save" id="tp_ok">✅ To'lovni saqlash</button></div>
    <div class="divider"></div>
    <div class="sec-label" style="margin-bottom:8px">💳 To'lovlar tarixi</div>
    <div class="ldg-list">${hist}</div>`, () => {
    $('#tp_ok').addEventListener('click', async () => {
      const a = parseInt($('#tp_amt').value || '0', 10);
      if (a <= 0) { toast('Summani kiriting'); return; }
      const cashDateEl = $('#tp_cash_date');
      const r = await api('/api/payments', { method: 'POST', body: JSON.stringify({ editor: person, amount: a, pdate: $('#tp_date').value, cash_date: cashDateEl ? cashDateEl.value : null, note: $('#tp_note').value, ...readExpenseMeta() }) });
      if (r && r.error) { toast('⚠️ ' + r.error); return; }
      closeModal(); toast('💸 To\'lov kiritildi'); render();
    });
    $$('.pay-del').forEach((b) => b.addEventListener('click', async () => {
      if (!confirm('Bu to\'lovni o\'chirasizmi? (xato kiritilgan bo\'lsa)')) return;
      const r = await api('/api/payments/' + b.dataset.id, { method: 'DELETE' });
      if (r && r.error) { toast('⚠️ ' + r.error); return; }
      toast('🗑 To\'lov o\'chirildi'); openTeamPayModal(person, rem);
    }));
    $$('.pay-edit').forEach((b) => b.addEventListener('click', () => {
      openEditPaymentModal(b.dataset.id, b.dataset.amt, b.dataset.date, b.dataset.note, () => openTeamPayModal(person, rem, defaultDate, ymLabel));
    }));
  });
}
function openEditPaymentModal(id, amt, date, note, onDone) {
  openModal('✏️ To\'lovni tuzatish', `
    <p class="muted" style="margin-bottom:10px">Masalan sana xato oyga (avgustga) yozilib qolgan bo'lsa — shu yerdan to'g'irlang.</p>
    <div class="field"><label>Summa (so'm)</label><input id="ep_amt" type="number" inputmode="numeric" value="${amt}" /></div>
    <div class="field"><label>Sana</label><input id="ep_date" type="date" value="${date}" /></div>
    <div class="field"><label>Izoh</label><input id="ep_note" value="${esc(note || '')}" /></div>
    <div class="modal-actions"><button class="btn-save" id="ep_save">💾 Saqlash</button></div>`, () => {
    $('#ep_save').addEventListener('click', async () => {
      const a = parseInt($('#ep_amt').value || '0', 10);
      if (a <= 0) { toast('Summani kiriting'); return; }
      const r = await api('/api/payments/' + id, { method: 'PUT', body: JSON.stringify({ amount: a, pdate: $('#ep_date').value, note: $('#ep_note').value }) });
      if (r && r.error) { toast('⚠️ ' + r.error); return; }
      toast('✏️ To\'lov tuzatildi'); onDone();
    });
  });
}

// ============================================================
//  KREATIV STRATEG — g'oyalar (taklif → qabul/rad → ishlatildi)
// ============================================================
const IDEA_STATUS = {
  taklif: ['⏳ Kutilmoqda', 'st-orange'], qabul: ['✅ Qabul qilindi', 'st-green'],
  ishlatildi: ['🚀 Ishlatildi', 'st-blue'], rad: ['❌ Rad etildi', 'st-red'],
};
async function viewSafariWallet() {
  const d = await api('/api/safari-wallet');
  if (!d || d.error) { $('#content').innerHTML = emptyState(esc((d && d.error) || 'Xatolik')); return; }
  const rows = d.ledger.map((r) => `<div class="ceo-item" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
      <div style="flex:1;min-width:160px"><div class="ci-name">${r.kind === 'in' ? '➕ Kashelyokka qo\'shildi' : '➖ Kashelyokdan sarflandi'}</div>
        <div class="ci-sub">${fmtDate(r.wdate)}${r.note ? ' · ' + esc(r.note) : ''}</div></div>
      <b style="color:${r.kind === 'in' ? 'var(--green)' : 'var(--red)'}">${r.kind === 'in' ? '+' : '−'}${money(r.amount)}</b>
      <button class="mini-btn gray" data-wdel="${r.id}">🗑</button></div>`).join('');
  $('#content').innerHTML = `
    <div class="stats-grid">
      ${statTile('💼', money(d.balance), 'Kashelyok balansi', 'green')}
      ${statTile('➕', money(d.deposited), 'Jami qo\'shilgan', 'blue')}
      ${statTile('➖', money(d.spent), 'Jami sarflangan', 'orange')}
    </div>
    <div class="panel"><h3>Pul surish</h3>
      <div class="muted" style="margin-bottom:8px">«Qo'shish» — pul Kassada oddiy xarajat bo'lib yoziladi (xayriya hisobiga ta'sir qilmaydi), shu summa kashelyokda alohida turadi. «Sarflash» — kashelyokdan olingan pul (qo'shimcha xarajat yozilmaydi).</div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <input id="sw_amount" type="number" inputmode="numeric" min="1" placeholder="Summa (so'm)" style="width:160px">
        <input id="sw_date" type="date" value="${esc(d.today)}">
        <input id="sw_note" placeholder="Izoh (ixtiyoriy)" style="flex:1;min-width:160px">
        <button class="btn-save" id="sw_in">➕ Qo'shish</button>
        <button class="mini-btn orange" id="sw_out">➖ Sarflash</button>
      </div></div>
    <div class="panel"><h3>Tarix</h3><div class="ceo-list">${rows || '<div class="muted">Hali yozuv yo\'q</div>'}</div></div>`;
  const send = async (kind) => {
    const amount = parseInt($('#sw_amount').value || '0', 10);
    if (!amount || amount <= 0) { toast('Summani kiriting'); return; }
    const r = await api('/api/safari-wallet', { method: 'POST', body: JSON.stringify({ kind, amount, date: $('#sw_date').value, note: $('#sw_note').value }) });
    if (r && r.error) { toast(r.error); return; }
    toast(kind === 'in' ? '✅ Kashelyokka qo\'shildi' : '✅ Sarflandi'); render();
  };
  $('#sw_in').addEventListener('click', () => send('in'));
  $('#sw_out').addEventListener('click', () => send('out'));
  document.querySelectorAll('[data-wdel]').forEach((b) => b.addEventListener('click', async () => {
    if (!confirm('Bu yozuv o\'chirilsinmi? (Kirim bo\'lsa Kassadagi xarajat ham o\'chadi)')) return;
    const r = await api(`/api/safari-wallet/${b.dataset.wdel}/delete`, { method: 'POST', body: '{}' });
    if (r && r.error) { toast(r.error); return; }
    toast('O\'chirildi'); render();
  }));
}

async function viewGoals() {
  let d;
  try { d = await api('/api/promo'); } catch (e) {
    if (e.message === '401') throw e;
    $('#content').innerHTML = emptyState('Shartlarni yuklab bo\'lmadi: ' + esc(e.message)); return;
  }
  if (!d || d.error) { $('#content').innerHTML = emptyState(esc((d && d.error) || 'Xatolik')); return; }
  const fmtV = (c, v) => (c.unit === "so'm" ? money(v) : `${(v || 0).toLocaleString('ru-RU').replace(/,/g, ' ')} ${c.unit || ''}`);
  const bar = (c) => `<div class="rank-meter" style="margin:6px 0"><div class="rank-fill" style="width:${c.pct}%"></div></div>`;
  const stBadge = (c, p) => c.ok ? '<span class="pill st-green">✅ Bajarildi</span>'
    : (p.finished ? '<span class="pill st-red">❌ Bajarilmadi</span>'
      : (c.behind ? '<span class="pill st-orange">⚠️ Orqada</span>' : '<span class="pill st-gray">⏳ Jarayonda</span>'));
  const blocksHtml = (c) => (c.blocks && c.blocks.length) ? `<div class="ec-stats" style="flex-wrap:wrap;margin-top:4px">${c.blocks.map((x) =>
    `<span title="${fmtDate(x.start)} → ${fmtDate(x.end)}">${esc(x.label)}: ${c.unit === "so'm" ? money(x.current) : x.current}/${c.unit === "so'm" ? money(x.target) : x.target}${x.pending ? ` (+${x.pending} kutilmoqda)` : ''}</span>`).join('')}</div>` : '';
  const condHtml = (c, p) => {
    let extra = '';
    if (c.warn) extra += `<div class="muted" style="color:var(--orange,#c80);margin-top:4px">⚠️ ${esc(c.warn)}</div>`;
    if (c.missing) extra += '<div class="muted" style="margin-top:4px">⚠️ Loyiha dashboardda topilmadi — nomini tekshiring</div>';
    if (c.items && c.kind === 'lead_projects') extra += c.items.map((i) => `<div class="ci-sub" style="padding:2px 0">${i.ok ? '✅' : '▫️'} ${esc(i.name)} · ${i.current}/${i.target}</div>`).join('') || '<div class="muted">Faol rahbarlik loyihasi topilmadi</div>';
    if (c.kind === 'credits') {
      extra += (c.items || []).map((i) => `<div class="ci-sub" style="padding:2px 0;display:flex;gap:6px;flex-wrap:wrap;align-items:center">
        ${i.ok ? '✅' : '⏳'} <b>${esc(i.label)}</b> · ${fmtDate(i.date)} · ${money(i.paid)}/${money(i.price)}
        ${d.isCeo ? `<button class="mini-btn blue" data-cpaid="${i.id}" data-cprice="${i.price}">To'lov kiritish</button><button class="mini-btn gray" data-cdelp="${i.id}">🗑</button>` : ''}</div>`).join('');
      if (d.isCeo) extra += `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">
        <input placeholder="Mijoz/paket nomi" data-crl="${p.person}|${c.key}" style="flex:1;min-width:140px">
        <input type="number" placeholder="Narx (so'm)" data-crp="${p.person}|${c.key}" style="width:120px">
        <input type="date" data-crd="${p.person}|${c.key}" value="${esc(d.today)}">
        <button class="mini-btn green" data-cradd="${p.person}|${c.key}" data-ckind="${c.key}">＋ Kredit</button></div>`;
    }
    if (c.kind === 'newclient') {
      extra += (c.clients || []).map((b, i) => `<div style="margin-top:6px"><b>${i + 1}-blok · ${fmtDate(b.start)} → ${fmtDate(b.end)}</b> · ${b.points}/${b.need} ball${b.pending ? ` (kutilayotgan ${b.pending})` : ''}
        ${b.items.map((it) => `<div class="ci-sub" style="padding:2px 0">${it.counted ? '✅' : (it.points ? '⏳' : '▫️')} ${esc(it.name)} · ${money(it.fee)}/oy · ${esc(it.size)} (${it.points} ball) · ${it.frozen ? '🧊 muzlatilgan' : (it.paidOk ? "to'langan" : `to'lov kutilmoqda (${money(it.paid)})`)}</div>`).join('')}</div>`).join('');
      extra += `<div class="muted" style="margin-top:4px">Katta mijoz (oyiga ≥ ${money(c.bigFee)}) = 2 ball, kichik (≥ ${money(c.minFee)}) = 1 ball. Mijoz birinchi oylik to'lovini to'liq to'lagach sanaladi. Kredit CEO tomonidan beriladi.</div>`;
    }
    if (c.manual) {
      extra += (c.entries || []).map((e) => `<div class="ci-sub" style="padding:2px 0;display:flex;gap:6px;flex-wrap:wrap;align-items:center">
        ${e.status === 'tasdiqlandi' ? '✅' : (e.status === 'rad' ? '❌' : '⏳')} ${e.month + 1}-oy: <b>${e.value}</b> · ${esc(e.note)}
        ${d.isCeo && e.status === 'kutilmoqda' ? `<button class="mini-btn green" data-mdec="accept" data-id="${e.id}">Tasdiq</button><button class="mini-btn red" data-mdec="reject" data-id="${e.id}">Rad</button>` : ''}</div>`).join('');
      extra += `<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">
        <select data-mm="${p.person}|${c.key}">${c.blocks.map((x, i) => `<option value="${i}">${esc(x.label)}</option>`).join('')}</select>
        <input type="number" placeholder="Sof o'sish" data-mv="${p.person}|${c.key}" style="width:110px">
        <input placeholder="Dalil: Insights skrinshot havolasi/izoh" data-mn="${p.person}|${c.key}" style="flex:1;min-width:160px">
        <button class="mini-btn blue" data-msub="${p.person}|${c.key}" data-gk="${c.key}">Yuborish</button></div>`;
    }
    return `<div class="team-card"><div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap">
        <div class="team-name">${esc(c.label)}</div>${stBadge(c, p)}</div>
      ${bar(c)}<div class="ec-stats"><span>${fmtV(c, c.current)} / ${fmtV(c, c.target)}</span><span>${c.pct}%</span></div>
      ${blocksHtml(c)}${extra}</div>`;
  };
  const personHtml = (p) => {
    if (p.error) return `<div class="panel"><h3>🎯 ${esc(p.person)} — Safari tanlovi</h3><div class="muted">⚠️ Hisoblashda xato: ${esc(p.error)}</div></div>`;
    const head = `<h3>🎯 ${esc(p.person)} — Safari tanlovi ${p.allOk ? '· 🏆 HAMMA SHART BAJARILDI' : `· ${p.okCount}/${p.conditions.length} shart`}</h3>`;
    const info = `<div class="muted" style="line-height:1.6;margin-bottom:8px">Davr: <b>${fmtDate(p.start)} — ${fmtDate(p.end)}</b> (${p.started ? `${Math.min(p.dayNo, p.totalDays)}-kun, qolgan ${p.daysLeft} kun` : 'hali boshlanmagan'}). Hisob 3 oylik JAMI bo'yicha, har shart 100% bajarilganda yutiladi.</div>`;
    return `<div class="panel">${head}${info}<div class="cards-grid">${p.conditions.map((c) => condHtml(c, p)).join('')}</div></div>`;
  };
  let summary = '';
  if (d.isCeo) {
    summary = `<div class="panel"><h3>🏁 Umumiy holat (faqat CEO)</h3><div class="ceo-list">${d.people.map((p) =>
      `<div class="ceo-item" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center"><div style="flex:1;min-width:120px"><div class="ci-name">${esc(p.person)}</div></div>
        <div class="ci-sub">${p.error ? '⚠️ xato: ' + esc(p.error) : ''}${p.allOk ? '🏆 ' : ''}${p.error ? '' : p.okCount + '/' + p.conditions.length} shart bajarilgan · o'rtacha ${Math.round(p.conditions.reduce((a, c) => a + c.pct, 0) / (p.conditions.length || 1))}%${p.conditions.some((c) => c.behind) ? ' · ⚠️ orqada: ' + p.conditions.filter((c) => c.behind).map((c) => esc(c.label.split(' — ').slice(0, 2).join(' — '))).join(', ') : ''}</div></div>`).join('')}</div></div>`;
  }
  let credit = '';
  if (d.isCeo) {
    const opt = (v, cur) => `<option value="${esc(v)}" ${v === cur ? 'selected' : ''}>${esc(v || '—')}</option>`;
    credit = `<div class="panel"><h3>🧾 Yangi mijoz kreditini belgilash (Shodiya)</h3>
      <div class="muted" style="margin-bottom:8px">Yangi mijozni kim jalb qilgan bo'lsa tanlang va sana qo'ying (sana = kredit boshlanishi).</div>
      <div class="ceo-list">${d.projects.map((p) => `<div class="ceo-item" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <div style="flex:1;min-width:160px"><div class="ci-name">${esc(p.name)}</div><div class="ci-sub">${money(p.fee)}/oy</div></div>
        <select data-gp="${p.id}" class="gsel">${opt('', p.sourced_by)}${d.creditPeople.map((x) => opt(x, p.sourced_by)).join('')}</select>
        <input type="date" data-gd="${p.id}" value="${esc(p.sourced_at || d.today)}">
        <button class="mini-btn blue" data-gsave="${p.id}">Saqlash</button></div>`).join('')}</div></div>`;
  }
  let html;
  try { html = summary + d.people.map(personHtml).join('') + credit; } catch (e) {
    html = emptyState('Ko\'rsatishda xato: ' + esc(e.message));
  }
  if (d.ceoError) html = `<div class="panel"><div class="muted">⚠️ CEO ma'lumotlari: ${esc(d.ceoError)}</div></div>` + html;
  $('#content').innerHTML = html;
  const post = async (url, body, ok) => {
    const r = await api(url, { method: 'POST', body: JSON.stringify(body || {}) });
    if (r && r.error) { toast(r.error); return false; }
    toast(ok); render(); return true;
  };
  document.querySelectorAll('[data-gsave]').forEach((b) => b.addEventListener('click', async () => {
    const id = b.dataset.gsave;
    await post(`/api/goals/credit/${id}`, { person: document.querySelector(`[data-gp="${id}"]`).value, date: document.querySelector(`[data-gd="${id}"]`).value }, 'Saqlandi');
  }));
  document.querySelectorAll('[data-msub]').forEach((b) => b.addEventListener('click', async () => {
    const k = b.dataset.msub, person = k.split('|')[0];
    await post('/api/promo/manual', { person, goal_key: b.dataset.gk,
      month_idx: document.querySelector(`[data-mm="${k}"]`).value, value: document.querySelector(`[data-mv="${k}"]`).value,
      note: document.querySelector(`[data-mn="${k}"]`).value }, 'Yuborildi');
  }));
  document.querySelectorAll('[data-mdec]').forEach((b) => b.addEventListener('click', async () => {
    await post(`/api/promo/manual/${b.dataset.id}`, { action: b.dataset.mdec }, b.dataset.mdec === 'accept' ? '✅ Tasdiqlandi' : '❌ Rad etildi');
  }));
  document.querySelectorAll('[data-cradd]').forEach((b) => b.addEventListener('click', async () => {
    const k = b.dataset.cradd, person = k.split('|')[0];
    await post('/api/promo/credit', { person, kind: b.dataset.ckind,
      label: document.querySelector(`[data-crl="${k}"]`).value, price: document.querySelector(`[data-crp="${k}"]`).value,
      date: document.querySelector(`[data-crd="${k}"]`).value }, 'Kredit berildi');
  }));
  document.querySelectorAll('[data-cpaid]').forEach((b) => b.addEventListener('click', async () => {
    const v = prompt(`Haqiqatan kelgan to'lov summasi (so'm). Narx: ${b.dataset.cprice}`);
    if (v === null) return;
    await post(`/api/promo/credit/${b.dataset.cpaid}`, { action: 'paid', amount: v }, "To'lov kiritildi");
  }));
  document.querySelectorAll('[data-cdelp]').forEach((b) => b.addEventListener('click', async () => {
    if (!confirm('Kreditni bekor qilasizmi?')) return;
    await post(`/api/promo/credit/${b.dataset.cdelp}`, { action: 'delete' }, 'Bekor qilindi');
  }));
}

async function viewCreative() {
  const d = await api('/api/creative');
  if (!d || d.error) { $('#content').innerHTML = emptyState(esc((d && d.error) || 'Xatolik')); return; }
  const showPay = d.payTotal != null;
  const prog = d.progress.map((p) => {
    const pct = Math.min(100, Math.round(100 * p.accepted / (p.need || 1)));
    const pay = showPay ? `<div class="muted" style="margin-top:4px">${p.frozen ? '🧊 muzlatilgan — $0' : `$${p.usd}/${p.rate} · ${p.pct}%`}</div>` : '';
    return `<div class="team-card">
      <div class="team-name">${esc(p.project)}${p.frozen ? ' 🧊' : ''}${p.missing ? ' ⚠️' : ''}</div>
      <div class="muted">Rahbar: ${esc(p.responsible || '—')}</div>
      <div class="rank-meter" style="margin:8px 0"><div class="rank-fill" style="width:${pct}%"></div></div>
      <div class="ec-stats"><span>✅ ${p.accepted}/${p.need}</span><span>🚀 ${p.used}</span><span>⏳ ${p.pending}</span><span>❌ ${p.rejected}</span></div>
      ${pay}
    </div>`;
  }).join('');
  const ideaCard = (i) => {
    const st = IDEA_STATUS[i.status] || [i.status, 'st-gray'];
    const fields = d.template.map((t) => `<div><b>${esc(t.label)}:</b> ${esc(i[t.key])}</div>`).join('');
    const btns = [];
    if (i.canDecide) btns.push(`<button class="mini-btn green" data-cdec="accept" data-id="${i.id}">✅ Qabul</button><button class="mini-btn red" data-cdec="reject" data-id="${i.id}">❌ Rad</button>`);
    if (i.canUse) btns.push(`<button class="mini-btn blue" data-cused="${i.id}">🚀 Ishlatildi</button>`);
    if (i.canDelete) btns.push(`<button class="mini-btn gray" data-cdel="${i.id}">🗑 O'chirish</button>`);
    return `<div class="ceo-item" style="display:block">
      <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap">
        <div><div class="ci-name">${esc(i.title)}</div><div class="ci-sub">${esc(i.project)} · ${esc(i.created_by)} · ${fmtDate(i.created_at)}</div></div>
        <span class="pill ${st[1]}" style="align-self:flex-start">${st[0]}</span></div>
      <details style="margin-top:6px"><summary class="muted">Tafsilot</summary>
        <div style="padding:6px 0;line-height:1.55">${fields}${i.reason ? `<div><b>Izoh:</b> ${esc(i.reason)}</div>` : ''}${i.used_link ? `<div><b>Havola:</b> ${esc(i.used_link)}</div>` : ''}</div></details>
      ${btns.length ? `<div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap">${btns.join('')}</div>` : ''}
    </div>`;
  };
  const pend = d.ideas.filter((i) => i.status === 'taklif');
  const rest = d.ideas.filter((i) => i.status !== 'taklif');
  const accTotal = d.progress.reduce((a, p) => a + p.accepted, 0);
  const needTotal = d.progress.reduce((a, p) => a + p.need, 0);
  $('#content').innerHTML = `
    <div class="stats-grid">
      ${statTile('💡', `${accTotal}/${needTotal}`, 'Qabul qilingan g\'oyalar (bu oy)', 'green')}
      ${statTile('⏳', pend.length, 'Ko\'rib chiqilmoqda', 'orange')}
      ${showPay ? statTile('💵', money(d.payTotal), `Hisoblangan haq (maks $${d.payMaxUsd})`, 'blue') : ''}
      ${showPay && d.closedDays != null ? statTile('🌙', `${d.closedDays}/${d.workdays}`, 'Yopilgan kunlar (haqqa ta\'sir qiladi)', 'purple') : ''}
    </div>
    ${d.isStrategist ? `<div class="panel"><button class="btn-save" id="idea_new">＋ Yangi g'oya taklif qilish</button>
      <div class="muted" style="margin-top:6px">G'oya faqat loyiha rahbari/koordinator/CEO qabul qilgandan keyin hisobga o'tadi. Shablonning barcha maydoni to'ldirilishi shart. Haq faqat qabul qilingan g'oyalar bo'yicha hisoblanadi (har loyihada 4 ta g'oya = to'liq stavka).</div></div>` : ''}
    <div class="cards-grid">${prog || emptyState()}</div>
    <div class="panel"><h3>⏳ Ko'rib chiqish kutilmoqda (${pend.length})</h3><div class="ceo-list">${pend.map(ideaCard).join('') || '<div class="muted">Yo\'q ✓</div>'}</div></div>
    <div class="panel"><h3>📚 G'oyalar tarixi</h3><div class="ceo-list">${rest.map(ideaCard).join('') || '<div class="muted">Hozircha yo\'q</div>'}</div></div>`;
  const act = async (url, body, okMsg) => {
    const r = await api(url, { method: 'POST', body: JSON.stringify(body || {}) });
    if (r && r.error) { toast(r.error); return; }
    toast(okMsg); render();
  };
  document.querySelectorAll('[data-cdec]').forEach((b) => b.addEventListener('click', async () => {
    const accept = b.dataset.cdec === 'accept';
    let reason = '';
    if (!accept) { reason = prompt('Rad etish sababi (muallif ko\'radi):') || ''; if (reason.trim().length < 5) { toast('Sabab kamida 5 belgi bo\'lsin'); return; } }
    await act(`/api/creative/ideas/${b.dataset.id}/decide`, { action: b.dataset.cdec, reason }, accept ? '✅ Qabul qilindi' : '❌ Rad etildi');
  }));
  document.querySelectorAll('[data-cused]').forEach((b) => b.addEventListener('click', async () => {
    const link = prompt('Joylangan post/video havolasi (ixtiyoriy):') || '';
    await act(`/api/creative/ideas/${b.dataset.cused}/used`, { link }, '🚀 Ishlatildi deb belgilandi');
  }));
  document.querySelectorAll('[data-cdel]').forEach((b) => b.addEventListener('click', async () => {
    if (!confirm('G\'oya o\'chirilsinmi?')) return;
    await act(`/api/creative/ideas/${b.dataset.cdel}/delete`, {}, '🗑 O\'chirildi');
  }));
  const nb = $('#idea_new');
  if (nb) nb.addEventListener('click', () => {
    openModal('Yangi g\'oya', `
      <div class="field"><label>Loyiha</label><select id="ci_project">${d.projects.map((p) => `<option>${esc(p)}</option>`).join('')}</select></div>
      <div class="field"><label>G'oya nomi</label><input id="ci_title" placeholder="Qisqa, aniq nom" /></div>
      ${d.template.map((t) => `<div class="field"><label>${esc(t.label)}</label><textarea id="ci_${t.key}" rows="2"></textarea></div>`).join('')}
      <div class="modal-actions"><button class="btn-save" id="ci_save">Yuborish</button></div>`, () => {
      $('#ci_save').addEventListener('click', async () => {
        const body = { project: $('#ci_project').value, title: $('#ci_title').value };
        d.template.forEach((t) => { body[t.key] = $('#ci_' + t.key).value; });
        const r = await api('/api/creative/ideas', { method: 'POST', body: JSON.stringify(body) });
        if (r && r.error) { toast(r.error); return; }
        closeModal(); toast('💡 G\'oya yuborildi'); render();
      });
    });
  });
}

async function viewSalary() {
  const q = PAYROLL_YM ? ('?ym=' + PAYROLL_YM) : '';
  const d = await api('/api/payroll' + q);
  DATA.payroll = d;
  if (!d.isCeo) {
    const me = d.me;
    const h = await api('/api/payroll/my-history').catch(() => null);
    const histRows = (h && h.history || []).map((x) => `
      <div class="mrow"><span>${esc(UZ_YM(x.ym))}</span>
        <b>${money(x.total)} <span class="muted" style="font-weight:400">· to'langan ${money(x.paid)}</span></b></div>`).join('')
      || '<div class="muted" style="padding:6px 0">Hali arxivlangan oy yo\'q</div>';
    $('#content').innerHTML = me
      ? `<div class="cards-grid" style="max-width:520px">${salaryCard(me)}</div>
         <p class="muted" style="margin-top:14px">💡 Intizom va KPI keyingi bosqichlarda (kelish nazorati, kunlik yopish) aniqlashadi.</p>
         ${h ? `<div class="panel" style="margin-top:16px;max-width:520px">
           ${statTile('🏆', money(h.lifetimePaid), 'Umrbod olgan maoshingiz', 'green')}
           <div class="sec-label" style="margin:14px 0 8px">📅 Oylar bo'yicha tarixim</div>
           <div class="money-rows">${histRows}</div>
         </div>` : ''}`
      : emptyState('Maosh ma\'lumoti yo\'q');
    return;
  }
  const people = d.people.filter((p) => matchSearch(p.name));
  const nowYm = new Date().toISOString().slice(0, 7);
  const isPast = d.ym && d.ym !== nowYm;
  $('#content').innerHTML = `
    <div class="panel" style="margin-bottom:16px">
      <div class="field-row" style="align-items:end">
        <div class="field" style="margin:0;max-width:200px"><label>Oy</label><input id="payroll_ym" type="month" value="${esc(d.ym)}" max="${nowYm}" /></div>
        ${isPast ? `<button class="btn-ghost" id="payroll_ym_reset" style="max-width:160px">↩️ Joriy oyga qaytish</button>` : ''}
      </div>
      ${isPast ? `<p class="muted" style="margin-top:8px">⏳ <b>${esc(UZ_YM(d.ym))}</b> — o'tgan oy ko'rsatilmoqda. Bu oyga hali to'lov kiritish mumkin (masalan qolgan maosh).</p>` : ''}
    </div>
    <div class="stats-grid">
      ${statTile('💵', money(d.grandTotal), 'Jami oylik jamoa xarajati', 'blue')}
      ${statTile('👥', d.people.length, 'Xodimlar', 'purple')}
      ${statTile('💱', '1$ = ' + money(d.rate), 'USD kursi', 'orange')}
    </div>
    ${isPast ? '' : `<div class="panel" style="margin-bottom:16px">
      <div class="field-row" style="align-items:end">
        <div class="field" style="margin:0"><label>USD kursi (1$ = ... so'm)</label><input id="usd_rate" type="number" inputmode="numeric" value="${d.rate}" /></div>
        <button class="btn-save" id="usd_save" style="max-width:180px">💱 Kursni saqlash</button>
      </div>
      <p class="muted" style="margin-top:8px">Kursni o'zgartirsangiz — barcha dollarli to'lovlar shu yangi kurs bo'yicha qayta hisoblanadi.</p>
    </div>`}
    <div class="cards-grid">${people.map(salaryCard).join('') || emptyState()}</div>`;
  $('#payroll_ym').addEventListener('change', (e) => { PAYROLL_YM = e.target.value; render(); });
  if (isPast) $('#payroll_ym_reset').addEventListener('click', () => { PAYROLL_YM = ''; render(); });
  const usdSave = $('#usd_save');
  if (usdSave) usdSave.addEventListener('click', async () => {
    const rate = parseInt($('#usd_rate').value || '0', 10);
    if (rate <= 0) { toast('To\'g\'ri kurs kiriting'); return; }
    const res = await api('/api/settings/usd-rate', { method: 'POST', body: JSON.stringify({ rate }) });
    if (res.error) { toast(res.error); return; }
    toast('💱 Kurs yangilandi — qayta hisoblandi'); render();
  });
  $$('.pay-team').forEach((b) => b.addEventListener('click', () =>
    openTeamPayModal(b.dataset.person, parseInt(b.dataset.rem, 10) || 0, isPast ? (d.ym + '-28') : null, isPast ? UZ_YM(d.ym) : null)));
  $$('.waive-pen').forEach((b) => b.addEventListener('click', async () => {
    const r = await api('/api/penalty/waive', { method: 'POST', body: JSON.stringify({ person: b.dataset.person }) });
    if (r && r.error) { toast('⚠️ ' + r.error); return; }
    toast(r.waived ? '🤝 Jarima kechirildi' : '↩️ Jarima qaytarildi'); render();
  }));
}

// ============================================================
//  KUN YOPISH (kunlik sarhisob + KPI)
// ============================================================
function evidenceHTML(ev) {
  if (!ev || !ev.length) return '';
  const chips = ev.map((e) => `<span class="ev-chip ${e.count > 0 ? 'has' : ''}">${e.label}: <b>${e.count}</b></span>`).join('');
  const total = ev.reduce((s, e) => s + (e.count || 0), 0);
  return `<div class="ev-box ${total > 0 ? '' : 'ev-empty'}">
    <div class="ev-title">📊 Bugun tizimda qayd etilgan${total > 0 ? '' : ' — hali hech narsa yo\'q'}:</div>
    <div class="ev-chips">${chips}</div></div>`;
}

async function viewDaily() {
  const [d, att, smm] = await Promise.all([
    api('/api/daily'), api('/api/attendance').catch(() => ({})), api('/api/smm').catch(() => ({})),
  ]);
  DATA.daily = d; DATA.attend = att; DATA.smm = smm;
  if (att.overview && ME.role === 'ceo') {
    const op = await api('/api/otpusk').catch(() => ({}));
    DATA.otpuskAll = op.requests || [];
    DATA.otpuskPending = DATA.otpuskAll.filter((r) => r.status === 'pending');
    const os = await api('/api/offsite').catch(() => ({}));
    DATA.offsiteAll = os.requests || [];
    DATA.offsitePending = DATA.offsiteAll.filter((r) => r.status === 'pending');
  }
  let html = '';
  // --- Vazifa biriktirish (Dilshod / Xonzoda) ---
  if (d.canAssign) {
    html += `<div class="panel" style="margin-bottom:16px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
      <div><b>📌 Kunlik vazifa biriktirish</b><div class="muted" style="font-size:13px">Jamoaga (kun yopadigan 4 kishiga) vazifa bering — bajarmasa kunini yopolmaydi.</div></div>
      <button class="btn-primary" id="assign_task">➕ Vazifa biriktirish</button></div>`;
  }
  // --- SMM loyihalari (Umida) ---
  if (smm && smm.projects) {
    const items = smm.projects.map((p) => `
      <button class="smm-item ${p.done ? 'done' : ''}" data-smmproj="${esc(p.name)}">
        <span class="smm-check">${p.done ? '✅' : '⬜'}</span> ${esc(p.name)}</button>`).join('');
    const doneN = smm.projects.filter((p) => p.done).length;
    html += `<div class="panel" style="margin-bottom:16px"><h3>📱 SMM loyihalari (${doneN}/${smm.projects.length} bajarildi)</h3>
      <p class="muted" style="margin-bottom:10px">Oy davomida SMM'ini (persona, caption, oblojka, joylash) tugatgan loyihalarni belgilang — SMM daromadingiz shunga qarab hisoblanadi.</p>
      <div class="smm-list">${items}</div></div>`;
  }
  // --- Planyorka (Dushanba/Juma, Gulmira mas'ul) ---
  if (ME.name === 'Gulmira' || ME.role === 'ceo') {
    const pl = await api('/api/planyorka').catch(() => ({}));
    if (pl.isPlanyorkaDay) {
      if (pl.confirmedToday) {
        html += `<div class="panel" style="margin-bottom:16px;background:rgba(48,209,88,.08);border-color:var(--green)">
          <b>✅ Bugungi planyorka tasdiqlangan</b></div>`;
      } else if (ME.name === 'Gulmira') {
        html += `<div class="panel" style="margin-bottom:16px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
          <div><b>📋 Bugun planyorka kuni</b><div class="muted" style="font-size:13px">Soat ${pl.deadline}gacha tasdiqlanmasa jarima yoziladi.</div></div>
          <button class="btn-primary" id="planyorka_confirm_btn">✅ Bugungi planyorka o'tkazildi</button></div>`;
      } else {
        html += `<div class="panel" style="margin-bottom:16px;background:rgba(255,159,10,.08);border-color:var(--orange)">
          <b>⏳ Bugungi planyorka hali tasdiqlanmagan</b><div class="muted" style="font-size:13px">Gulmira soat ${pl.deadline}gacha tasdiqlashi kerak.</div></div>`;
      }
    }
  }
  // --- Kelish (ertalabki kruzhok — Telegram video_note orqali avtomatik) ---
  if (att.amAttend && att.me) {
    html += await attendanceCardHTML();
  }
  if (att.overview) {
    const pendingOtpusk = (DATA.otpuskPending || []).length;
    const pendingOffsite = (DATA.offsitePending || []).length;
    html += `<div class="panel" style="margin-bottom:16px"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
        <h3 style="margin:0">Kelish (bugun) — davomat hisoboti</h3>
        <div style="display:flex;gap:8px">${pendingOffsite ? `<button class="btn-ghost" id="offsite_review_btn">📍 Tashqarida so'rovlari (${pendingOffsite})</button>` : ''}${pendingOtpusk ? `<button class="btn-ghost" id="otpusk_review_btn">🏖 Otpusk so'rovlari (${pendingOtpusk})</button>` : ''}<button class="btn-ghost" id="hook_btn">🤖 Botni ulash</button></div></div><div class="ceo-list">` +
      att.overview.map((o) => `
        <div class="ceo-item"><div class="ci-left"><div class="mini-av" style="background:${colorFor(o.name)}">${initials(o.name)}</div>
          <div><div class="ci-name">${esc(o.name)}</div><div class="ci-sub">Shu oy: ${o.onTimeDays} vaqtida · ${o.lateDays} kech · ${o.absentDays} kelmadi · ${o.pct}% davomat${o.hasIntizom ? ' · ' + money(o.intizom) : ''}${o.attendancePenalty ? ` · <span style="color:var(--red)">−${money(o.attendancePenalty)} jarima</span>` : ''}</div></div></div>
          <div style="display:flex;align-items:center;gap:6px">
          ${o.attendancePenalty ? `<button class="mini-btn" data-forgive-attend="${esc(o.name)}" title="Shu vaqtgacha to'plangan davomat jarimasini kechirish (bundan keyingisiga ta'sir qilmaydi)">🤝 Kechirish</button>` : ''}
          <span class="pill ${o.todayIn ? (o.todayOnTime ? 'green' : 'orange') : 'red'}">${o.todayIn ? (o.todayOnTime ? '🌅 ' + o.todayTime : '🟡 ' + o.todayTime) : '⏳ yo\'q'}</span></div></div>`).join('') +
      `</div></div>`;
  }
  if (d.amDaily) {
    const done = d.closedToday;
    const streak = d.streak || 0;
    const streakBadge = streak >= 2 ? `<div class="streak-badge">🔥 ${streak} kun ketma-ket!</div>` : '';
    const cl = d.checklist || [];
    const checkedN = cl.filter((i) => i.done).length;
    const items = cl.map((i) => `
      <div class="cl-item ${i.done ? 'done' : ''}" data-clrow="${i.id}">
        <label class="cl-top">
          <input type="checkbox" class="cl-check" data-clid="${i.id}" ${i.done ? 'checked' : ''}>
          <span class="cl-text">${esc(i.text)}</span></label>
        <input class="cl-note" data-clid="${i.id}" placeholder="Aniqrog'i: nechta / qaysi holat..." value="${esc(i.note || '')}">
      </div>`).join('')
      || '<div class="muted" style="padding:4px 0">Vazifa yo\'q — "Vazifalarni tahrirlash"dan qo\'shing.</div>';
    // Biriktirilgan vazifalar (Dilshod/Xonzoda) — majburiy
    const at = d.assignedTasks || [];
    const atItems = at.map((a) => `
      <div class="cl-item at-item ${a.done ? 'done' : ''}" data-atrow="${a.id}">
        <label class="cl-top">
          <input type="checkbox" class="at-check" data-atid="${a.id}" ${a.done ? 'checked' : ''}>
          <span class="cl-text">${esc(a.text)}</span></label>
        <input class="cl-note at-note" data-atid="${a.id}" placeholder="Izoh (ixtiyoriy)..." value="${esc(a.note || '')}">
        ${a.assigned_by ? `<div class="at-by">👮 ${esc(a.assigned_by)}</div>` : ''}
      </div>`).join('');
    const atSection = at.length ? `
      <div class="at-box">
        <div class="at-title">📌 Sizga biriktirilgan vazifalar <span class="muted">(majburiy — bajarmasa kun yopilmaydi)</span></div>
        <div class="cl-list">${atItems}</div>
      </div>` : '';
    // Kadr Studio qarzdorligi (Gulmira) — kun yopishga to'siq
    const debts = d.studioDebt || [];
    const debtPanel = debts.length ? `
      <div class="panel debt-panel" style="margin-top:16px">
        <h3 style="margin:0 0 4px;color:var(--red)">⚠️ Kadr Studio qarzdorligi</h3>
        <p class="muted" style="margin-bottom:10px">Bugungi bronlarda to'lanmagan summa bor. Kun yopilishi uchun avval to'lovni kiriting.</p>
        <div class="debt-list">${debts.map((x) => `
          <div class="debt-row">
            <div><b>${esc(x.client) || '—'}</b><div class="muted" style="font-size:12px">To'langan ${money(x.paid)} / ${money(x.amount)}</div></div>
            <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
              <span class="pill red">Qarz ${money(x.debt)}</span>
              <button class="btn-primary debt-pay" data-id="${x.id}" data-rem="${x.debt}">💰 To'lov</button></div>
          </div>`).join('')}</div>
      </div>` : '';
    html += `
      <div class="rank-hero ${done ? 'rank-elite' : ''}" style="margin-bottom:16px">
        <div class="rh-left"><div class="rh-icon">${done ? '✅' : '🌙'}</div>
          <div><div class="rh-label">${done ? 'Bugun yopildi' : 'Kun ochiq'}</div>
            <div class="rh-sub">${fmtDate(d.today)}${d.isWorkday ? '' : ' · dam kuni'}</div></div></div>
        <div class="rh-prog">
          ${streakBadge}
          <div class="muted">Shu oy: <b>${d.closedCount}</b> kun yopilgan · yopilmagan ish kuni: <b style="color:var(--orange)">${d.missed}</b></div>
          ${d.missed
            ? `<div class="rh-next" style="color:var(--orange)">⚠️ Har yopilmagan ish kuni uchun daromadingizdan −20 000 ayiriladi</div>`
            : `<div class="rh-next" style="color:var(--green)">👍 Barcha ish kunlari yopilgan</div>`}
        </div>
      </div>
      ${debtPanel}
      <div class="panel" style="margin-top:16px">
        <div class="cl-head"><h3 style="margin:0">📋 Bugungi vazifalar <span class="muted">(${checkedN}/${cl.length})</span></h3>
          <button class="btn-ghost" id="cl_manage">⚙️ Vazifalarni tahrirlash</button></div>
        ${evidenceHTML(d.evidence)}
        ${atSection}
        <p class="muted" style="margin:6px 0 12px">Bugun bajargan ishlaringizni belgilang va <b>har biriga nima qilganingizni yozing</b> — keyin kunni yoping.</p>
        <div class="cl-list">${items}</div>
        <div style="text-align:center;margin-top:16px">
          <button class="btn-save" id="close_day" style="max-width:300px;margin:0 auto">${done ? '💾 Saqlash' : '🌙 Kunni yopish'}</button>
          ${done ? `<div class="muted" style="margin-top:8px">✅ Bugun yopilgan — belgilarni o'zgartirib qayta saqlashingiz mumkin</div>` : ''}
        </div>
      </div>`;
  }
  if (d.overview) {
    html += `<div class="panel" style="margin-top:16px"><h3>Bugun kim yopdi</h3><div class="ceo-list">` +
      d.overview.map((o) => {
        const cl = o.checklist || [];
        const cn = cl.filter((i) => i.done).length;
        const oat = o.assignedTasks || [];
        const atLines = oat.map((a) =>
          `<div class="cl-report"><span>📌 ${a.done ? '✅' : '⬜'} ${esc(a.text)}</span>${a.note ? `<b>${esc(a.note)}</b>` : ''}</div>`).join('');
        const detail = atLines
          + cl.filter((i) => i.done || i.note).map((i) =>
          `<div class="cl-report"><span>${i.done ? '✅' : '▫️'} ${esc(i.text)}</span>${i.note ? `<b>${esc(i.note)}</b>` : ''}</div>`).join('')
          + ((o.evidence && o.evidence.length) ? `<div class="cl-report ev-line">📊 Tizim: ${o.evidence.map((e) => esc(e.label) + ' ' + e.count).join(' · ')}</div>` : '');
        return `
        <div class="ceo-item ceo-item-col">
          <div class="ceo-item-main">
            <div class="ci-left"><div class="mini-av" style="background:${colorFor(o.name)}">${initials(o.name)}</div>
              <div><div class="ci-name">${esc(o.name)}${o.streak >= 2 ? ` <span style="color:var(--orange)">🔥${o.streak}</span>` : ''}</div>
                <div class="ci-sub">Shu oy ${o.closedCount} kun · yopilmagan ${o.missed}${cl.length ? ` · bugun ✓ ${cn}/${cl.length}` : ''}</div></div></div>
            <div class="ci-right" style="display:flex;gap:8px;align-items:center">
              <span class="pill ${o.closedToday ? 'green' : 'red'}">${o.closedToday ? '✅ yopdi' : '⏳ yopmadi'}</span>
              ${o.closedToday ? `<button class="btn-ghost cl-reopen" data-person="${esc(o.name)}" title="Kunni qayta ochish">↩</button>` : ''}
              <button class="btn-ghost cl-manage-ceo" data-person="${esc(o.name)}" title="Vazifalarini tahrirlash">⚙️</button></div>
          </div>
          ${detail ? `<div class="cl-report-list">${detail}</div>` : ''}
        </div>`;
      }).join('') +
      `</div></div>`;
  }
  $('#content').innerHTML = html || emptyState();
  // checkbox belgilanganda kartani vizual yangilash
  $$('.cl-item').forEach((row) => {
    const chk = row.querySelector('.cl-check, .at-check');
    if (chk) chk.addEventListener('change', () => row.classList.toggle('done', chk.checked));
  });
  const cb = $('#close_day');
  if (cb) cb.addEventListener('click', async () => {
    const rows = $$('.cl-item[data-clrow]');
    const items = rows.map((row) => ({
      id: parseInt(row.dataset.clrow, 10),
      done: row.querySelector('.cl-check').checked,
      note: (row.querySelector('.cl-note').value || '').trim(),
    }));
    // Kadr Studio qarzi (Gulmira) — avval to'lov
    if ((d.studioDebt || []).length) { toast('⚠️ Kadr Studio qarzini avval to\'lang'); return; }
    const atRows = $$('.cl-item[data-atrow]');
    const assigned = atRows.map((row) => ({
      id: parseInt(row.dataset.atrow, 10),
      done: row.querySelector('.at-check').checked,
      note: (row.querySelector('.at-note').value || '').trim(),
    }));
    // Frontend tekshiruv: barcha biriktirilgan vazifa bajarilishi shart
    const undone = atRows.find((row) => !row.querySelector('.at-check').checked);
    if (undone) {
      undone.classList.add('cl-need-note');
      toast('⚠️ Sizga biriktirilgan vazifani bajarib belgilang');
      undone.scrollIntoView({ block: 'center' });
      return;
    }
    // kamida 1 ish (cheklist yoki biriktirilgan) + belgilangan cheklistga izoh
    const ticked = items.filter((i) => i.done);
    if (!ticked.length && !assigned.length) { toast('⚠️ Kamida bitta bajarilgan vazifani belgilang'); return; }
    const missingNote = rows.find((row) => row.querySelector('.cl-check').checked
      && (row.querySelector('.cl-note').value || '').trim().length < 3);
    if (missingNote) {
      const note = missingNote.querySelector('.cl-note');
      missingNote.classList.add('cl-need-note');
      note.focus();
      toast('⚠️ Belgilangan vazifaga nima qilganingizni yozing');
      return;
    }
    const wasClosed = d.closedToday;
    const res = await api('/api/daily/close', { method: 'POST', body: JSON.stringify({ items, assigned }) });
    if (res && res.error) { toast('⚠️ ' + res.error); return; }
    toast(wasClosed ? '💾 Saqlandi' : '🌙 Kun yopildi — rahmat!'); render();
  });
  const at = $('#assign_task');
  if (at) at.addEventListener('click', () => openAssignTaskModal());
  $$('.debt-pay').forEach((b) => b.addEventListener('click', () =>
    openStudioPayModal({ id: parseInt(b.dataset.id, 10) }, parseInt(b.dataset.rem, 10))));
  // izoh yozilganda ogohlantirishni olib tashlash
  $$('.cl-note').forEach((n) => n.addEventListener('input', () => n.closest('.cl-item').classList.remove('cl-need-note')));
  const clm = $('#cl_manage');
  if (clm) clm.addEventListener('click', () => openChecklistModal(ME.name));
  $$('.cl-manage-ceo').forEach((b) => b.addEventListener('click', () => openChecklistModal(b.dataset.person)));
  $$('.cl-reopen').forEach((b) => b.addEventListener('click', async () => {
    if (!confirm(b.dataset.person + ' — bugungi kunni qayta ochasizmi? (belgilar tozalanadi)')) return;
    const r = await api('/api/daily/reopen', { method: 'POST', body: JSON.stringify({ person: b.dataset.person }) });
    if (r.error) { toast(r.error); return; }
    toast('↩ Kun qayta ochildi'); render();
  }));
  $('#content').querySelectorAll('[data-smmproj]').forEach((b) => b.addEventListener('click', async () => {
    const res = await api('/api/smm/toggle', { method: 'POST', body: JSON.stringify({ project: b.dataset.smmproj }) });
    if (res.error) { toast(res.error); return; }
    toast(res.done ? '✅ Bajarildi deb belgilandi' : 'Belgi olib tashlandi'); render();
  }));
  const hb = $('#hook_btn');
  if (hb) hb.addEventListener('click', async () => {
    toast('Bot ulanmoqda...');
    const res = await api('/api/telegram/setup-webhook', { method: 'POST', body: '{}' });
    if (res.ok) { toast('🤖 Webhook ulandi!'); }
    else { alert('Xatolik: ' + (res.error || JSON.stringify(res.telegram || res))); }
  });
  bindOtpusk();
  const orb = $('#otpusk_review_btn');
  if (orb) orb.addEventListener('click', () => openOtpuskReviewModal());
  bindOffsite();
  const osrb = $('#offsite_review_btn');
  if (osrb) osrb.addEventListener('click', () => openOffsiteReviewModal());
  $$('[data-forgive-attend]').forEach((b) => b.addEventListener('click', async () => {
    const person = b.dataset.forgiveAttend;
    if (!confirm(`${person}ning shu vaqtgacha to'plangan davomat jarimasi kechirilsinmi? (Bundan keyingi kechikish/kelmasliklarga ta'sir qilmaydi)`)) return;
    const res = await api('/api/attendance/forgive', { method: 'POST', body: JSON.stringify({ person }) });
    if (res && res.ok) { toast('🤝 Jarima kechirildi'); render(); }
    else { toast('⚠️ ' + (res && res.error || 'Xatolik')); }
  }));
  const plb = $('#planyorka_confirm_btn');
  if (plb) plb.addEventListener('click', async () => {
    const res = await api('/api/planyorka/confirm', { method: 'POST', body: '{}' });
    if (res && res.ok) { toast('✅ Planyorka tasdiqlandi'); render(); }
    else { toast('⚠️ ' + (res && res.error || 'Xatolik')); }
  });
}

function openOtpuskReviewModal() {
  const rows = (DATA.otpuskPending || []).map((r) => `
    <div class="ceo-item"><div class="ci-left"><div class="mini-av" style="background:${colorFor(r.person)}">${initials(r.person)}</div>
      <div><div class="ci-name">${esc(r.person)}</div><div class="ci-sub">${fmtDate(r.start_date)} — ${fmtDate(r.end_date)}${r.note ? ' · ' + esc(r.note) : ''}</div></div></div>
      <div style="display:flex;gap:6px">
        <button class="mini-btn green" data-otdec="${r.id}" data-decision="approved">✅ Tasdiqlash</button>
        <button class="mini-btn red" data-otdec="${r.id}" data-decision="rejected">❌ Rad etish</button>
      </div></div>`).join('') || '<div class="muted">Ko\'rib chiqilayotgan so\'rov yo\'q</div>';
  openModal('🏖 Otpusk so\'rovlari', `<div class="ceo-list">${rows}</div>`, () => {
    $('#modalBody').querySelectorAll('[data-otdec]').forEach((b) => b.addEventListener('click', async () => {
      const res = await api('/api/otpusk/decide', { method: 'POST', body: JSON.stringify({ id: parseInt(b.dataset.otdec, 10), decision: b.dataset.decision }) });
      if (res && res.ok) { toast(b.dataset.decision === 'approved' ? '✅ Tasdiqlandi' : '❌ Rad etildi'); closeModal(); render(); }
      else { toast('⚠️ ' + (res && res.error || 'Xatolik')); }
    }));
  });
}

function openOffsiteReviewModal() {
  const rows = (DATA.offsitePending || []).map((r) => `
    <div class="ceo-item"><div class="ci-left"><div class="mini-av" style="background:${colorFor(r.person)}">${initials(r.person)}</div>
      <div><div class="ci-name">${esc(r.person)}</div><div class="ci-sub">${fmtDate(r.odate)}${r.note ? ' · ' + esc(r.note) : ''}</div></div></div>
      <div style="display:flex;gap:6px">
        <button class="mini-btn green" data-osdec="${r.id}" data-decision="approved">✅ Tasdiqlash</button>
        <button class="mini-btn red" data-osdec="${r.id}" data-decision="rejected">❌ Rad etish</button>
      </div></div>`).join('') || '<div class="muted">Ko\'rib chiqilayotgan so\'rov yo\'q</div>';
  openModal('📍 Tashqarida so\'rovlari', `<div class="ceo-list">${rows}</div>`, () => {
    $('#modalBody').querySelectorAll('[data-osdec]').forEach((b) => b.addEventListener('click', async () => {
      const res = await api('/api/offsite/decide', { method: 'POST', body: JSON.stringify({ id: parseInt(b.dataset.osdec, 10), decision: b.dataset.decision }) });
      if (res && res.ok) { toast(b.dataset.decision === 'approved' ? '✅ Tasdiqlandi' : '❌ Rad etildi'); closeModal(); render(); }
      else { toast('⚠️ ' + (res && res.error || 'Xatolik')); }
    }));
  });
}

// Kun yopish cheklistini tahrirlash (o'zi yoki CEO boshqalarникini)
const STORIES_PREFIX = 'Stories: ';
const STORIES_PERSONS = ['Shodiya', 'Hakima'];
async function openChecklistModal(person) {
  const data = await api('/api/checklist?person=' + encodeURIComponent(person));
  if (data.error) { toast(data.error); return; }
  const isStoriesPerson = STORIES_PERSONS.includes(person);
  const allProjects = isStoriesPerson ? (await api('/api/projects')).map((p) => p.name) : [];
  const render = (items) => {
    const assignedProjects = items.filter((i) => i.text.startsWith(STORIES_PREFIX)).map((i) => i.text.slice(STORIES_PREFIX.length));
    const rows = items.map((i) => {
      const isStories = i.text.startsWith(STORIES_PREFIX);
      return `
      <div class="clm-row" data-id="${i.id}">
        ${isStories ? '<span title="Stories loyihasi">🎬</span>' : ''}
        <input class="clm-text" value="${esc(i.text)}" ${isStories ? 'disabled' : ''} />
        ${isStories ? '' : '<button class="mini-btn green clm-save">💾</button>'}
        <button class="mini-btn red clm-del">🗑</button>
      </div>`;
    }).join('') || '<div class="muted">Hozircha vazifa yo\'q.</div>';
    const availableProjects = allProjects.filter((p) => !assignedProjects.includes(p));
    const storiesSection = isStoriesPerson ? `
      <div class="divider"></div>
      <div class="sec-label">🎬 Stories loyihalari (har biri 1 000 000 so'm/oy, kuniga to'g'ri kelgan ulush)</div>
      <div class="cl-add" style="margin-top:8px">
        <select id="clm_story_project">${availableProjects.length ? availableProjects.map((p) => `<option>${esc(p)}</option>`).join('') : '<option disabled>Barcha loyihalar allaqachon biriktirilgan</option>'}</select>
        <button class="btn-save" id="clm_story_add" style="max-width:150px" ${availableProjects.length ? '' : 'disabled'}>🎬 Biriktirish</button>
      </div>` : '';
    openModal(`📋 ${esc(person)} — kunlik vazifalar`, `
      <p class="muted" style="margin-bottom:10px">Vazifalarni tahrirlang, o'chiring yoki yangi qo'shing. Har kuni shu ro'yxatdan belgilaydi.</p>
      <div class="clm-list">${rows}</div>
      <div class="cl-add" style="margin-top:12px">
        <input id="clm_new" placeholder="+ yangi vazifa (masalan: Amarkets — ssenariy)" />
        <button class="btn-save" id="clm_add" style="max-width:130px">Qo'shish</button>
      </div>
      ${storiesSection}`, () => {
      $('#clm_add').addEventListener('click', async () => {
        const t = $('#clm_new').value.trim();
        if (!t) { toast('Matn kiriting'); return; }
        const r = await api('/api/checklist/add', { method: 'POST', body: JSON.stringify({ person, text: t }) });
        if (r.error) { toast(r.error); return; }
        reopen();
      });
      const sa = $('#clm_story_add');
      if (sa) sa.addEventListener('click', async () => {
        const proj = $('#clm_story_project').value;
        if (!proj) { toast('Loyihani tanlang'); return; }
        const r = await api('/api/checklist/add', { method: 'POST', body: JSON.stringify({ person, text: STORIES_PREFIX + proj }) });
        if (r.error) { toast(r.error); return; }
        toast(`🎬 ${proj} biriktirildi`);
        reopen();
      });
      $$('.clm-row').forEach((row) => {
        const id = row.dataset.id;
        const saveBtn = row.querySelector('.clm-save');
        if (saveBtn) saveBtn.addEventListener('click', async () => {
          const t = row.querySelector('.clm-text').value.trim();
          if (!t) { toast('Matn bo\'sh'); return; }
          const r = await api('/api/checklist/update', { method: 'POST', body: JSON.stringify({ id: parseInt(id, 10), text: t }) });
          toast(r.error || '💾 Saqlandi');
        });
        row.querySelector('.clm-del').addEventListener('click', async () => {
          if (!confirm('Bu vazifani o\'chirasizmi?')) return;
          const r = await api('/api/checklist/delete', { method: 'POST', body: JSON.stringify({ id: parseInt(id, 10) }) });
          if (r.error) { toast(r.error); return; }
          reopen();
        });
      });
    });
  };
  const reopen = async () => {
    const fresh = await api('/api/checklist?person=' + encodeURIComponent(person));
    render(fresh.items || []);
  };
  render(data.items || []);
}

// Kunlik vazifa biriktirish (Dilshod / Xonzoda)
async function openAssignTaskModal() {
  const load = (date) => api('/api/tasks' + (date ? '?date=' + date : ''));
  const first = await load('');
  if (first.error) { toast(first.error); return; }
  const people = first.people || ['Samandar', 'Gulmira', 'Xonzoda', 'Shodiya'];
  const draw = (st) => {
    const listHtml = (st.people || []).map((p) => {
      const tasks = st.tasks[p] || [];
      if (!tasks.length) return '';
      return `<div class="at-manage-grp"><b>${esc(p)}</b>` + tasks.map((t) =>
        `<div class="at-manage-row"><span>${t.done ? '✅' : '⬜'} ${esc(t.text)}</span>
          <button class="mini-btn red at-del" data-id="${t.id}">🗑</button></div>`).join('') + `</div>`;
    }).join('') || '<div class="muted">Bu kunga vazifa yo\'q</div>';
    openModal('📌 Kunlik vazifa biriktirish', `
      <div class="field-row">
        <div class="field"><label>Kimga</label><select id="at_person">${people.map((p) => `<option>${esc(p)}</option>`).join('')}</select></div>
        <div class="field"><label>Sana</label><input id="at_date" type="date" value="${st.date}"></div>
      </div>
      <div class="field"><label>Vazifa (qo'lda yozing)</label><textarea id="at_text" placeholder="masalan: AMARKETS storyboardni tayyorla"></textarea></div>
      <div class="modal-actions"><button class="btn-save" id="at_add">➕ Biriktirish</button></div>
      <div class="divider"></div>
      <div class="sec-label">📅 ${fmtDate(st.date)} — biriktirilgan vazifalar</div>
      <div class="at-manage-list">${listHtml}</div>`, () => {
      $('#at_date').addEventListener('change', async () => { draw(await load($('#at_date').value)); });
      $('#at_add').addEventListener('click', async () => {
        const text = $('#at_text').value.trim();
        if (!text) { toast('Vazifa matnini yozing'); return; }
        const r = await api('/api/tasks/assign', { method: 'POST', body: JSON.stringify({ assignee: $('#at_person').value, text, tdate: $('#at_date').value }) });
        if (r.error) { toast('⚠️ ' + r.error); return; }
        toast('📌 Biriktirildi'); draw(await load($('#at_date').value));
      });
      $$('.at-del').forEach((b) => b.addEventListener('click', async () => {
        if (!confirm('Vazifa o\'chirilsinmi?')) return;
        const r = await api('/api/tasks/' + b.dataset.id, { method: 'DELETE' });
        if (r.error) { toast(r.error); return; }
        draw(await load($('#at_date').value));
      }));
    });
  };
  draw(first);
}

// ============================================================
//  BUDJET
// ============================================================
async function viewBudget() {
  const d = await api('/api/budget');
  DATA.budget = d;
  const cats = d.categories.filter((c) => matchSearch(c.category + ' ' + (c.responsible || '')));
  const cards = cats.map((c) => budgetCard(c, d.isCeo)).join('') || emptyState('Kategoriya yo\'q');
  $('#content').innerHTML = `
    <div class="stats-grid">
      ${statTile('💳', money(d.totalBudget), 'Jami oylik budjet', 'blue')}
      ${statTile('💸', money(d.totalSpent), 'Sarflandi', 'orange')}
      ${statTile('✅', money(Math.max(d.totalBudget - d.totalSpent, 0)), 'Qolgan', 'green')}
    </div>
    ${d.isCeo ? `<div style="margin:14px 0"><button class="btn-primary" id="bud_add">+ Kategoriya / Budjet</button></div>` : ''}
    <div class="cards-grid">${cards}</div>`;
  const ba = $('#bud_add');
  if (ba) ba.addEventListener('click', () => openBudgetSetModal(null));
  $('#content').querySelectorAll('[data-budspend]').forEach((b) => b.addEventListener('click', () => openBudgetSpendModal(b.dataset.budspend)));
  $('#content').querySelectorAll('[data-budedit]').forEach((b) => b.addEventListener('click', () => {
    const c = d.categories.find((x) => x.category === b.dataset.budedit); openBudgetSetModal(c);
  }));
}

function budgetCard(c, isCeo) {
  const over = c.monthly && c.spent > c.monthly;
  const pct = Math.min(c.pct || 0, 100);
  const barCls = over ? 'over' : ((c.pct || 0) >= 80 ? 'warn' : 'ok');
  return `
    <div class="team-card">
      <div class="team-head"><div style="flex:1"><div class="team-name">${esc(c.category)}</div>
        <div class="team-role">${c.responsible ? '👤 ' + esc(c.responsible) : 'mas\'ul biriktirilmagan'}</div></div>
        ${isCeo ? `<button class="mini-btn gray" data-budedit="${esc(c.category)}">⚙</button>` : ''}</div>
      <div class="money-rows">
        <div class="mrow"><span>Oylik budjet</span><b>${money(c.monthly)}</b></div>
        <div class="mrow"><span>Sarflandi</span><b>${money(c.spent)}</b></div>
        <div class="mrow big" style="border-top:1px solid var(--border);padding-top:6px"><span>Qolgan</span><b style="color:${over ? 'var(--red)' : 'var(--green)'}">${money(c.remaining)}</b></div>
      </div>
      <div class="bud-bar"><div class="bud-fill ${barCls}" style="width:${pct}%"></div></div>
      ${over ? `<div class="muted" style="color:var(--red);margin-top:6px">⚠️ Budjetdan ${money(c.spent - c.monthly)} oshib ketdi!</div>` : ''}
      ${c.canSpend ? `<button class="btn-save sm" data-budspend="${esc(c.category)}" style="margin-top:10px">+ Xarajat yozish</button>` : ''}
    </div>`;
}

async function openBudgetSetModal(c) {
  if (!DATA.team) DATA.team = await api('/api/team');
  const opts = `<option value="">— mas'ul biriktirilmagan —</option>` +
    DATA.team.map((u) => `<option ${c && c.responsible === u.name ? 'selected' : ''}>${esc(u.name)}</option>`).join('');
  openModal(c ? 'Budjetni tahrirlash' : 'Yangi kategoriya / budjet', `
    <div class="field"><label>Kategoriya nomi</label><input id="bud_cat" value="${c ? esc(c.category) : ''}" ${c ? 'readonly' : ''} placeholder="masalan: Kunlik tushlik" /></div>
    <div class="field"><label>Oylik budjet (so'm)</label><input id="bud_mon" type="number" inputmode="numeric" value="${c ? c.monthly : ''}" placeholder="masalan: 4000000" /></div>
    <div class="field"><label>Mas'ul kishi (u xarajat yozadi)</label><select id="bud_resp">${opts}</select></div>
    <div class="modal-actions"><button class="btn-save" id="bud_save">💾 Saqlash</button>
      ${c ? `<button class="btn-del" id="bud_del">🗑 O'chirish</button>` : ''}</div>`,
  () => {
    $('#bud_save').addEventListener('click', async () => {
      const category = $('#bud_cat').value.trim();
      if (!category) { toast('Kategoriya nomini kiriting'); return; }
      await api('/api/budget/set', { method: 'POST', body: JSON.stringify({ category, monthly: parseInt($('#bud_mon').value || '0', 10), responsible: $('#bud_resp').value }) });
      closeModal(); toast('💾 Saqlandi'); render();
    });
    const del = $('#bud_del');
    if (del) del.addEventListener('click', async () => {
      if (!confirm('Budjet o\'chirilsinmi? (yozilgan xarajatlar qoladi)')) return;
      await api('/api/budget/delete', { method: 'POST', body: JSON.stringify({ category: c.category }) });
      closeModal(); toast('O\'chirildi'); render();
    });
  });
}

function openBudgetSpendModal(category) {
  openModal(`💸 Xarajat — ${esc(category)}`, `
    <div class="field-row">
      <div class="field"><label>Summa (so'm)</label><input id="sp_amt" type="number" inputmode="numeric" placeholder="masalan: 180000" /></div>
      <div class="field"><label>Sana</label><input id="sp_date" type="date" /></div>
    </div>
    ${expenseMetaFields()}
    <div class="field"><label>Izoh (ixtiyoriy)</label><input id="sp_note" placeholder="masalan: 6 kishiga tushlik" /></div>
    <button class="btn-save" id="sp_ok">+ Yozish</button>`,
  () => {
    $('#sp_ok').addEventListener('click', async () => {
      const amount = parseInt($('#sp_amt').value || '0', 10);
      if (amount <= 0) { toast('Summani kiriting'); return; }
      const res = await api('/api/budget/spend', { method: 'POST', body: JSON.stringify({ category, amount, edate: $('#sp_date').value || null, note: $('#sp_note').value, ...readExpenseMeta() }) });
      if (res.error) { toast(res.error); return; }
      closeModal(); toast('💸 Xarajat yozildi'); render();
    });
  });
}

// ============================================================
//  OYLIK STATISTIKA
// ============================================================
let STATS_YM = null;
async function viewStats() {
  if (!STATS_YM) { const t = new Date(); STATS_YM = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}`; }
  const d = await api('/api/month-stats?ym=' + STATS_YM);
  DATA.monthStats = d;
  STATS_YM = d.month; // server chegaralaydi (kelajak yo'q)
  const [y, m] = d.month.split('-').map(Number);
  const t = d.totals;
  const teamRows = (arr, icon, unit) => arr.map((x) =>
    `<div class="mrow"><span>${icon} ${esc(x.name)}</span><b>${x.count} ${unit}</b></div>`).join('') || '<div class="muted">—</div>';
  $('#content').innerHTML = `
    <div class="cal-toolbar">
      <button class="btn-ghost" data-sm="prev">‹</button>
      <h3 class="cal-title">${UZ_MONTH_FULL[m - 1]} ${y}</h3>
      <button class="btn-ghost" data-sm="next"${d.isPast ? '' : ' disabled style="opacity:.4;cursor:default"'}>›</button>
      ${d.isPast ? '<span class="pill st-gray">🔒 faqat ko\'rish</span>' : '<span class="pill green">● joriy oy</span>'}
    </div>
    <div class="stats-grid">
      ${statTile('✍️', t.ssenariy, 'Ssenariy', 'purple')}
      ${statTile('📹', t.syomka, 'Syomka', 'blue')}
      ${statTile('►', t.montaj, 'Montaj qilindi', 'orange')}
      ${statTile('✓', t.tasdiq, 'Tasdiqlangan', 'green')}
      ${statTile('📷', t.joylash, 'Joylangan', 'red')}
    </div>
    <div class="ceo-grid">
      <div class="panel"><h3>✍️ Ssenaristlar</h3><div class="money-rows">${teamRows(d.scenarists, '✍️', 'ssenariy')}</div></div>
      <div class="panel"><h3>📹 Operatorlar</h3><div class="money-rows">${teamRows(d.operators, '📹', 'syomka')}</div></div>
    </div>
    <div class="panel"><h3>► Montajchilar (tasdiqlangan videolar)</h3><div class="money-rows">${teamRows(d.editors, '►', 'video')}</div></div>
    ${d.isPast ? '<p class="muted" style="margin-top:12px">🔒 O\'tgan oy — faqat ko\'rish uchun. Bu oydagi ma\'lumotlar o\'zgartirilmaydi.</p>' : ''}`;
  $('#content').querySelectorAll('[data-sm]').forEach((b) => b.addEventListener('click', () => {
    if (b.disabled) return;
    const [yy, mm] = STATS_YM.split('-').map(Number);
    const dt = new Date(yy, mm - 1, 1);
    dt.setMonth(dt.getMonth() + (b.dataset.sm === 'prev' ? -1 : 1));
    STATS_YM = `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}`;
    render();
  }));
}

// ============================================================
//  XAYRIYA FONDI
// ============================================================
async function viewCharity() {
  const d = await api('/api/charity');
  DATA.charity = d;
  const ledger = (d.ledger || []).map((l) => {
    const isW = l.kind === 'withdrawal';
    return `<div class="pay-row"><div><b style="color:${isW ? 'var(--orange)' : 'var(--green)'}">${isW ? '−' : '+'} ${money(l.amount)}</b>
      <div class="muted">${fmtDate(l.cdate)} · ${esc(l.note) || (isW ? 'xayriya berildi' : 'fondga qo\'shildi')}</div></div>
      <div class="muted">${esc(l.created_by || '')}</div></div>`;
  }).join('') || '<div class="muted">Hali yozuv yo\'q</div>';

  const hero = `
    <div class="rank-hero rank-legenda" style="margin-bottom:16px">
      <div class="rh-left"><div class="rh-icon">🤲</div>
        <div><div class="rh-label">${money(d.balance)}</div>
          <div class="rh-sub">Xayriya fondi jamg'armasi · Alloh yo'lida</div></div></div>
      <div class="rh-prog">
        <div class="muted">Jami qo'shilgan: <b style="color:var(--green)">${money(d.contributed)}</b> · berilgan: <b style="color:var(--orange)">${money(d.withdrawn)}</b></div>
      </div>
    </div>`;

  // Gulmira — faqat umumiy fond va tarix (Media daromadi/foyda ko'rinmaydi)
  if (!d.isCeo) {
    $('#content').innerHTML = `${hero}
      <div class="panel"><h3>📜 Fond tarixi</h3>${ledger}</div>`;
    return;
  }

  // CEO — to'liq hisob-kitob + loyihalar daromadi
  const projIncome = (d.projectIncome || []).map((p) =>
    `<div class="mrow"><span>${esc(p.name)}</span><b>${money(p.fee)}</b></div>`).join('') || '<div class="muted">Loyihalarga oylik to\'lov kiritilmagan</div>';
  $('#content').innerHTML = `
    ${hero}
    <div class="stats-grid">
      ${statTile('📥', money(d.totalIncome), 'Jami tushum (Media+Studio)', 'blue')}
      ${statTile('📤', money(d.totalExpense), 'Jami xarajat (maosh+studio)', 'orange')}
      ${statTile('📈', money(d.profit), 'Sof foyda', d.profit >= 0 ? 'green' : 'red')}
      ${statTile('🤲', money(d.charityShare), d.pct + '% xayriya ulushi', 'purple')}
    </div>
    <div class="ceo-grid" style="margin-top:6px">
      <div>
        <div class="panel"><h3>💰 Hisob-kitob</h3><div class="money-rows">
          <div class="mrow"><span>Kadr Media daromadi</span><b>${money(d.mediaIncome)}</b></div>
          <div class="mrow"><span>Kadr Studio daromadi</span><b>${money(d.studioIncome)}</b></div>
          <div class="mrow"><span style="color:var(--pink)">Maosh (payroll)</span><b style="color:var(--pink)">−${money(d.payroll)}</b></div>
          <div class="mrow"><span style="color:var(--pink)">Studio xarajatlari</span><b style="color:var(--pink)">−${money(d.studioExpenses)}</b></div>
          <div class="mrow big" style="border-top:1px solid var(--border);padding-top:6px"><span>Sof foyda</span><b>${money(d.profit)}</b></div>
        </div>
        <div style="display:flex;gap:8px;margin-top:12px">
          <button class="btn-save" id="ch_add">+ Fondga qo'shish</button>
          <button class="btn-del" id="ch_give">🤲 Xayriya berildi</button>
        </div></div>
        <div class="panel"><h3>📁 Loyihalar oylik to'lovi (Media daromadi)</h3><div class="money-rows">${projIncome}</div>
          <p class="muted" style="margin-top:8px">O'zgartirish: Loyihalar → loyihani oching → "💵 Oylik to'lov".</p></div>
      </div>
      <div class="panel"><h3>📜 Fond tarixi</h3>${ledger}</div>
    </div>`;
  $('#ch_add').addEventListener('click', () => openCharityModal('contribution', d.charityShare));
  $('#ch_give').addEventListener('click', () => openCharityModal('withdrawal', 0));
}

function openCharityModal(kind, preset) {
  const isW = kind === 'withdrawal';
  openModal(isW ? 'Xayriya berildi' : 'Fondga qo\'shish', `
    <p class="muted" style="margin-bottom:10px">${isW ? 'Xayriya qilingan summani yozing.' : 'Fondga qo\'shiladigan summa (odatda bu oy 5% ulushi).'}</p>
    <div class="field"><label>Summa (so'm)</label><input id="ch_amt" type="number" inputmode="numeric" value="${preset || ''}" /></div>
    <div class="field"><label>Izoh</label><input id="ch_note" placeholder="${isW ? 'masalan: masjid qurilishiga' : 'masalan: iyul oyi 5%'}" /></div>
    <button class="btn-save" id="ch_ok" ${isW ? 'style="background:var(--orange)"' : ''}>${isW ? '🤲 Berildi' : '+ Qo\'shish'}</button>`,
  () => {
    $('#ch_ok').addEventListener('click', async () => {
      const amount = parseInt($('#ch_amt').value || '0', 10);
      if (amount <= 0) { toast('Summani kiriting'); return; }
      const res = await api('/api/charity', { method: 'POST', body: JSON.stringify({ kind, amount, note: $('#ch_note').value }) });
      if (res.error) { toast(res.error); return; }
      closeModal(); toast(isW ? '🤲 Xayriya yozildi' : '✓ Fondga qo\'shildi'); render();
    });
  });
}

// ============================================================
//  MONTAJCHILAR (kabinetlar)
// ============================================================
async function viewEditors() {
  const editors = await api('/api/editors');
  DATA.editors = editors;
  let list = editors.filter((e) => matchSearch(e.name));
  const totalEarned = editors.reduce((a, e) => a + e.earned, 0);
  const totalRemaining = editors.reduce((a, e) => a + e.remaining, 0);
  const totalVideos = editors.reduce((a, e) => a + e.accepted, 0);
  $('#content').innerHTML = `
    <div class="stats-grid">
      ${statTile('🎬', totalVideos, 'Qabul qilingan video', 'blue')}
      ${statTile('💰', money(totalEarned), 'Jami hisoblangan', 'green')}
      ${statTile('⏳', money(totalRemaining), 'Qolgan to\'lov', 'orange')}
      ${statTile('👥', editors.length, 'Montajchilar', 'red')}
    </div>
    <div class="cards-grid">${list.map(editorCard).join('') || emptyState()}</div>`;
}
function rankProgressBar(e) {
  const nextTxt = e.next_label
    ? `Keyingi: ${esc(e.next_label)} — yana <b>${e.to_next}</b> qabul`
    : 'Eng yuqori lavozim! 🔱';
  return `
    <div class="rank-box">
      <div class="rank-top"><span class="rank-chip rank-${esc(e.rank_key)}">${e.rank_icon || '🎖'} ${esc(e.rank_label)}</span>
        <span class="muted">${e.accepted} qabul</span></div>
      <div class="rank-meter"><div class="rank-fill" style="width:${e.rank_pct || 0}%"></div></div>
      <div class="rank-next">${nextTxt}</div>
    </div>`;
}
function volumeBonusBar(e) {
  const target = e.monthlyVolumeTarget || 60;
  const count = e.monthlyVolumeCount || 0;
  const amount = e.monthlyVolumeBonusAmount || 0;
  const pct = Math.min(100, Math.round(100 * count / target));
  const done = e.monthlyVolumeBonus > 0;
  return `
    <div class="rank-box" style="margin-top:6px">
      <div class="rank-top"><span class="rank-chip" style="${done ? 'background:var(--green)' : ''}">🎯 Oylik hajm bonusi</span>
        <span class="muted">${count}/${target}</span></div>
      <div class="rank-meter"><div class="rank-fill" style="width:${pct}%${done ? ';background:var(--green)' : ''}"></div></div>
      <div class="rank-next">${done
        ? `✅ Bonus qo'lga kiritildi: +${money(amount)}`
        : `Yana <b>${Math.max(target - count, 0)}</b> ta video — +${money(amount)} bonus (bu oy)`}</div>
    </div>`;
}
function editorCard(e) {
  const proj = e.byProject.slice(0, 3).map((p) => `${esc(p.project)}: ${p.count}`).join(' · ');
  return `
    <div class="team-card">
      <div class="team-head">${avatarEl(e.name, e.color, e.avatar, 'team-av')}
        <div><div class="team-name">${esc(e.name)}</div><div class="team-role">${e.accepted} video · ${proj || 'hozircha yo\'q'}</div></div></div>
      ${rankProgressBar(e)}
      ${volumeBonusBar(e)}
      <div class="money-rows">
        <div class="mrow"><span>Hisoblangan</span><b>${money(e.earned)}</b></div>
        ${e.reelsQuotaPenalty ? `<div class="mrow"><span style="color:var(--red)">Kunlik 2 reels normasi jarimasi</span><b style="color:var(--red)">−${money(e.reelsQuotaPenalty)}</b></div>` : ''}
        ${e.montajLatePenalty ? `<div class="mrow"><span style="color:var(--red)">Montaj 3 kunda tugatilmadi (jarima)</span><b style="color:var(--red)">−${money(e.montajLatePenalty)}</b></div>` : ''}
        ${(e.manualPenalties || []).map((m) => `<div class="mrow"><span style="color:var(--red)">Jarima (CEO, ${esc((m.pdate || '').slice(5))}): ${esc(m.reason)}</span><b style="color:var(--red)">−${money(m.amount)}</b></div>`).join('')}
        <div class="mrow"><span>To'langan</span><b style="color:var(--green)">${money(e.paid)}</b></div>
        <div class="mrow big"><span>Qolgan</span><b style="color:var(--orange)">${money(e.remaining)}</b></div>
      </div>
      <div class="ec-stats"><span>${e.accepted} qabul</span><span>${e.pending} kutmoqda</span><span>${e.returned} qaytgan</span><span>~${money(e.avg)}</span></div>
      ${['ceo', 'coordinator'].includes(ME.role) ? `<button class="btn-save sm" data-pay="${esc(e.name)}">💸 To'lov qilish</button>` : ''}
      ${ME.role === 'ceo' && e.reelsQuotaPenalty ? `<button class="btn-ghost sm" data-forgive-reels="${esc(e.name)}" style="margin-top:6px">🤝 Reels normasi jarimasini kechirish</button>` : ''}
    </div>`;
}

// ============================================================
//  CABINET (montajchining o'zi)
// ============================================================
// Kelish kartasi (Telegram kruzhok video orqali avtomatik) — kabinetlarda ishlatiladi
async function attendanceCardHTML() {
  const att = await api('/api/attendance').catch(() => ({}));
  if (!att.amAttend || !att.me) return '';
  const m = att.me; const inn = m.todayIn;
  const op = await api('/api/otpusk').catch(() => ({}));
  const pending = (op.requests || []).find((r) => r.status === 'pending');
  let otpuskLine;
  if (pending) {
    otpuskLine = `<div class="muted">🏖 Otpusk so'rovi yuborilgan (${fmtDate(pending.start_date)} — ${fmtDate(pending.end_date)}) · ko'rib chiqilmoqda</div>`;
  } else if (op.eligible) {
    otpuskLine = `<button class="mini-btn" id="otpusk_req_btn" style="margin-top:8px">🏖 Otpusk so'rash (${OTPUSK_DAYS_CONST} kun)</button>`;
  } else if (op.nextEligible) {
    otpuskLine = `<div class="muted">🏖 Keyingi otpusk imkoniyati: ${fmtDate(op.nextEligible)}</div>`;
  } else {
    otpuskLine = '';
  }
  const os = await api('/api/offsite').catch(() => ({}));
  const todayIso = new Date().toLocaleDateString('sv-SE');
  const osToday = (os.requests || []).find((r) => r.odate === todayIso && r.status !== 'rejected');
  let offsiteLine;
  if (osToday) {
    offsiteLine = `<div class="muted">📍 Bugun tashqarida so'rovi ${osToday.status === 'approved' ? 'tasdiqlangan ✅' : "yuborilgan — ko'rib chiqilmoqda"}</div>`;
  } else if (!inn) {
    offsiteLine = `<button class="mini-btn" id="offsite_req_btn" style="margin-top:8px">📍 Bugun tashqaridaman (syomka/boshqa sabab)</button>`;
  } else {
    offsiteLine = '';
  }
  const warnColorMap = { '🟡': 'var(--yellow)', '🟠': 'var(--orange)', '🔴': 'var(--red)', '⚫️': '#fff' };
  const warnBgMap = { '🟡': 'rgba(255,214,10,.12)', '🟠': 'rgba(255,159,10,.12)', '🔴': 'rgba(255,69,58,.12)', '⚫️': 'rgba(0,0,0,.6)' };
  const warnBox = m.warnText ? `
    <div style="margin-top:8px;padding:10px 12px;border-radius:10px;background:${warnBgMap[m.warnColor] || 'rgba(255,255,255,.06)'};border:1px solid ${warnColorMap[m.warnColor] || 'var(--border)'}">
      <span style="color:${warnColorMap[m.warnColor] || 'inherit'};font-weight:600">${m.warnColor || ''} ${esc(m.warnText)}</span>
    </div>` : '';
  return `<div class="rank-hero ${inn && m.todayOnTime ? 'rank-elite' : ''}" style="margin-bottom:16px">
    <div class="rh-left"><div class="rh-icon">${inn ? (m.todayOnTime ? '🌅' : '🟡') : '⏰'}</div>
      <div><div class="rh-label">${inn ? (m.todayOnTime ? "O'z vaqtida keldingiz" : 'Kech keldingiz') : 'Bugun belgilanmagan'}</div>
        <div class="rh-sub">${inn ? ('Bugun ' + m.todayTime + ' da') : (att.limit + ' gacha kelsangiz — o\'z vaqtida')}</div></div></div>
    <div class="rh-prog">
      <div class="muted">Shu oy o'z vaqtida: <b style="color:var(--green)">${m.onTimeDays}</b> · kech: <b style="color:var(--orange)">${m.lateDays}</b> · kelmadi: <b style="color:var(--red)">${m.absentDays}</b>${m.otpuskDays ? ` · otpuskda: <b>${m.otpuskDays}</b>` : ''} · davomat: <b>${m.pct}%</b></div>
      <div class="muted">${m.hasIntizom ? `Intizom: <b>${money(m.intizom)}</b>` : ''}${m.attendancePenalty ? `${m.hasIntizom ? ' · ' : ''}<span style="color:var(--red)">davomat jarimasi: −${money(m.attendancePenalty)}</span>` : ''}</div>
      ${warnBox}
      ${!inn ? `<div class="muted" style="margin-top:6px">📹 "ish vaqti" guruhiga dumaloq video (kruzhok) tashlang — davomat shundan avtomatik belgilanadi</div>` : ''}
      ${offsiteLine}
      ${otpuskLine}
    </div></div>`;
}
const OTPUSK_DAYS_CONST = 2;
function openOtpuskRequestModal() {
  openModal('🏖 Otpusk so\'rash', `
    <p class="muted" style="margin-bottom:10px">${OTPUSK_DAYS_CONST} kunlik otpusk — boshlanish sanasini tanlang. Bu kunlar jarimasiz hisoblanadi.</p>
    <div class="field"><label>Boshlanish sanasi</label><input id="ov_start" type="date" /></div>
    <div class="field"><label>Izoh (ixtiyoriy)</label><input id="ov_note" placeholder="Masalan: oilaviy sabab" /></div>
    <div class="modal-actions"><button class="btn-save" id="ov_send">✅ So'rov yuborish</button></div>`, () => {
    $('#ov_send').addEventListener('click', async () => {
      const start = $('#ov_start').value;
      if (!start) { toast('Sanani tanlang'); return; }
      const res = await api('/api/otpusk/request', { method: 'POST', body: JSON.stringify({ start_date: start, note: $('#ov_note').value }) });
      if (res && res.ok) { closeModal(); toast('🏖 Otpusk so\'rovi yuborildi'); render(); }
      else { toast('⚠️ ' + (res && res.error || 'Xatolik')); }
    });
  });
}
function bindOtpusk() {
  const b = $('#otpusk_req_btn');
  if (b) b.addEventListener('click', openOtpuskRequestModal);
}
function openOffsiteRequestModal() {
  openModal('📍 Bugun tashqaridaman', `
    <p class="muted" style="margin-bottom:10px">Studiyaga kelmasdan tashqarida (syomka yoki boshqa sabab bilan) ishlaganingizni bildiring — CEO tasdiqlasa, bu kun jarimasiz va to'liq hisoblanadi.</p>
    <div class="field"><label>Sabab</label><input id="osv_note" placeholder="Masalan: mijozda syomka" /></div>
    <div class="modal-actions"><button class="btn-save" id="osv_send">✅ So'rov yuborish</button></div>`, () => {
    $('#osv_send').addEventListener('click', async () => {
      const res = await api('/api/offsite/request', { method: 'POST', body: JSON.stringify({ note: $('#osv_note').value }) });
      if (res && res.ok) { closeModal(); toast('📍 So\'rov yuborildi'); render(); }
      else { toast('⚠️ ' + (res && res.error || 'Xatolik')); }
    });
  });
}
function bindOffsite() {
  const b = $('#offsite_req_btn');
  if (b) b.addEventListener('click', openOffsiteRequestModal);
}

async function viewCabinet() {
  const c = await api('/api/cabinet');
  DATA.cabinet = c;
  const attCard = await attendanceCardHTML();
  const grouped = c.byProject.map((p) => `<div class="mrow"><span>${esc(p.project)}</span><b>${p.count} video</b></div>`).join('') || '<div class="muted">Hozircha tasdiqlangan video yo\'q</div>';
  const pays = c.payments.map((p) => `<div class="pay-row"><div><b>${money(p.amount)}</b><div class="muted">${fmtDate(p.pdate)} · ${esc(p.note) || '—'}</div></div><div class="muted">${esc(p.paid_by)}</div></div>`).join('') || '<div class="muted">To\'lov tarixi yo\'q</div>';
  const todo = (c.videosList || []).filter((v) => v.status === 'biriktirildi' || v.status === 'qaytarildi');
  const todoHtml = todo.map((v) => `
    <div class="ceo-item">
      <div class="ci-left"><div><div class="ci-name">${esc(v.title)}</div><div class="ci-sub">${esc(v.project)}${v.status === 'qaytarildi' ? ' · ↩ qaytarilgan' : ''}</div></div></div>
      <button class="mini-btn blue" data-vact="montaj_done" data-id="${v.id}">✓ Montaj qildim</button>
    </div>`).join('') || '<div class="muted">Yangi topshiriq yo\'q ✓</div>';
  const nextTxt = c.next_label
    ? `<b>${esc(c.next_label)}</b> lavozimiga yana <b>${c.to_next}</b> ta qabul qilingan video kerak`
    : 'Tabriklaymiz — eng yuqori lavozimga yetdingiz! 🔱';
  const rankHero = `
    <div class="rank-hero rank-${esc(c.rank_key)}">
      <div class="rh-left">
        <div class="rh-icon">${c.rank_icon || '🎖'}</div>
        <div><div class="rh-label">${esc(c.rank_label)}</div>
          <div class="rh-sub">${c.accepted} ta muvaffaqiyatli montaj</div></div>
      </div>
      <div class="rh-prog">
        <div class="rank-meter big"><div class="rank-fill" style="width:${c.rank_pct || 0}%"></div></div>
        <div class="rh-next">${nextTxt}</div>
      </div>
    </div>`;
  $('#content').innerHTML = `
    ${attCard}
    ${rankHero}
    ${volumeBonusBar(c)}
    <div class="stats-grid">
      ${statTile('🎬', c.toDo, 'Montaj qilish kerak', 'orange')}
      ${statTile('💰', money(c.earned), 'Bu oy ishlangan', 'green')}
      ${statTile('✅', money(c.paid || 0), 'Bu oy to\'langan', 'blue')}
      ${statTile('₿', money(c.remaining), 'Bu oy qolgan', 'purple')}
    </div>
    <div class="panel"><h3>🎬 Montaj qilishim kerak (${todo.length})</h3><div class="ceo-list">${todoHtml}</div></div>
    <div class="ceo-grid">
      <div class="panel"><h3>📁 Bu oy tasdiqlanganlar (loyiha bo'yicha)</h3><div class="money-rows">${grouped}</div>
        <div class="ec-stats" style="margin-top:14px"><span>${c.videos} jami</span><span>${c.acceptedMonth != null ? c.acceptedMonth : c.accepted} bu oy · ${c.accepted} kariyera</span><span>${c.returned} qaytgan</span></div></div>
      <div class="panel"><h3>💸 To'lov tarixim</h3>${pays}</div>
    </div>`;
  bindVideoCards();
  bindOtpusk();
  bindOffsite();
}

// ============================================================
//  FINANCE (CEO)
// ============================================================
async function viewFinance() {
  const f = await api('/api/finance');
  DATA.finance = f;
  const proj = f.byProject.map((p) => `<div class="proj-cost">
      <div class="mrow"><span><b>${esc(p.project)}</b></span><b>${money(p.cost)}</b></div>
      ${(p.editors || []).map((e) => `<div class="pc-editor"><span>👤 ${esc(e.name)} <span class="muted">· ${e.count} video</span></span><span>${money(e.amount)}</span></div>`).join('')}
    </div>`).join('') || '<div class="muted">Ma\'lumot yo\'q</div>';
  const eds = f.editors.map((e) => `<div class="ceo-item"><div class="ci-left">${avatarEl(e.name, e.color, e.avatar, 'mini-av')}
    <div><div class="ci-name">${esc(e.name)}</div><div class="ci-sub">${e.accepted} video · qolgan ${money(e.remaining)}</div></div></div>
    <span class="pill green">${money(e.earned)}</span></div>`).join('');
  const projInc = (f.projectIncome || []).map((p) => `<div class="mrow"><span>${esc(p.name)}</span><b>${money(p.fee)}</b></div>`).join('') || '<div class="muted">Loyihalarga oylik to\'lov kiritilmagan</div>';
  $('#content').innerHTML = `
    <div class="sec-label" style="margin-bottom:10px">💵 Kadr Media moliyasi</div>
    <div class="stats-grid">
      ${statTile('📥', money(f.mediaIncome || 0), 'Loyiha daromadi (oylik)', 'blue')}
      ${statTile('📤', money(f.payrollTotal || 0), 'Jamoa maoshi (payroll)', 'orange')}
      ${statTile((f.mediaNet || 0) >= 0 ? '📈' : '📉', money(f.mediaNet || 0), 'Kadr Media sof foyda', (f.mediaNet || 0) >= 0 ? 'green' : 'red')}
    </div>
    <div class="panel" style="margin:12px 0"><h3>📁 Loyihalar oylik daromadi</h3><div class="money-rows">${projInc}</div>
      <p class="muted" style="margin-top:8px">O'zgartirish: Loyihalar → loyihani oching → "💵 Oylik to'lov".</p></div>
    <div class="divider"></div>
    <div class="sec-label" style="margin:14px 0 10px">🎬 Montajchilar — maosh holati (bu oy)</div>
    <div class="stats-grid">
      ${statTile('📅', money(f.monthCost), 'Bu oy montaj ish haqqi', 'blue')}
      ${statTile('💰', money(f.totalEarned), 'Jami maosh (bu oy)', 'green')}
      ${statTile('✓', money(f.totalPaid), 'Bu oy to\'langan', 'purple')}
      ${statTile('⏳', money(f.totalRemaining), 'Bu oy qolgan', 'orange')}
    </div>
    <div class="ceo-grid">
      <div><div class="panel"><h3>👥 Montajchilar maoshi (bu oy)</h3><div class="ceo-list">${eds || emptyState()}</div></div></div>
      <div>
        <div class="panel"><h3>🏆 Eng faol montajchi</h3><div style="font-size:22px;font-weight:800">${esc(f.topEditor) || '—'}</div><div class="muted">${f.topEditorVideos} ta qabul qilingan video</div></div>
        <div class="panel"><h3>📁 Loyiha bo'yicha montaj xarajati</h3><div class="money-rows">${proj}</div></div>
      </div>
    </div>`;
}

// ============================================================
//  CASHFLOW (Pul oqimi) — mijoz to'lovlari + umumiy kirim/chiqim
// ============================================================
async function viewControlCenter() {
  const cc = await api('/api/control-center');
  const t = cc.totals || {};
  const goVideos = ' data-goview="videos"';
  const goProjects = ' data-goview="projects"';

  const hoursTxt = (h) => h < 0 ? `${Math.abs(Math.round(h))} soat kechikdi` : (h < 1 ? `${Math.round(h * 60)} daq qoldi` : `${Math.round(h)} soat qoldi`);
  const montajRow = (m, cls) => `<div class="cc-row ${cls}"${goVideos}>
    <div class="cc-main"><div class="cc-t">${esc(m.title)}</div>
      <div class="cc-sub">👤 ${esc(m.editor)} · 📁 ${esc(m.project)} · 🎞 ${esc(VIDEO_TYPE_LABEL[m.vtype] || 'Reels')}</div></div>
    <span class="cc-badge ${cls}">${hoursTxt(m.hours)}</span></div>`;
  const projRow = (p, cls, extra) => `<div class="cc-row ${cls}"${goProjects}>
    <div class="cc-main"><div class="cc-t">${esc(p.name)}</div>
      <div class="cc-sub">👤 ${esc(p.responsible)}${p.stage ? ' · ⏳ ' + esc(p.stage) : ''}</div></div>
    <span class="cc-badge ${cls}">${extra}</span></div>`;

  const sect = (icon, title, rows) => rows.length
    ? `<div class="panel" style="margin:14px 0"><h3>${icon} ${title} <span class="muted">(${rows.length})</span></h3><div class="cc-list">${rows.join('')}</div></div>` : '';

  const overdueM = (cc.overdueMontaj || []).map((m) => montajRow(m, 'red'));
  const soonM = (cc.soonMontaj || []).map((m) => montajRow(m, 'orange'));
  const overdueP = (cc.overdueProjects || []).map((p) => projRow(p, 'red', `${Math.abs(p.daysLeft || 0)} kun kechikdi`));
  const riskP = (cc.atRiskProjects || []).map((p) => projRow(p, 'orange', p.daysLeft === 0 ? 'Bugun!' : `${p.daysLeft} kun qoldi`));
  const silentP = (cc.silentProjects || []).map((p) => projRow(p, 'gray', `${p.silentDays} kun jim`));
  const qcB = (cc.qcBacklog || []).map((q) => `<div class="cc-row gray"${goVideos}><div class="cc-main"><div class="cc-t">${esc(q.title)}</div><div class="cc-sub">👤 ${esc(q.editor || '—')} · 📁 ${esc(q.project || '—')}</div></div><span class="cc-badge gray">Said kutmoqda</span></div>`);
  const people = (cc.byPerson || []).map((p) => `<div class="cc-row ${p.total > 0 ? 'red' : ''}">
    <div class="cc-main"><div class="cc-t">${esc(p.name)}</div>
      <div class="cc-sub">${p.overdueMontaj ? `🎬 ${p.overdueMontaj} montaj` : ''}${p.overdueMontaj && p.overdueProjects ? ' · ' : ''}${p.overdueProjects ? `📁 ${p.overdueProjects} loyiha` : ''}</div></div>
    <span class="cc-badge red">${p.total} kechikkan</span></div>`);

  const allClear = !overdueM.length && !soonM.length && !overdueP.length && !riskP.length && !silentP.length && !qcB.length;

  $('#content').innerHTML = `
    <div class="stats-grid" style="margin-bottom:6px">
      ${statTile('🔴', String(t.overdueMontaj || 0), 'Kechikkan montaj', (t.overdueMontaj ? 'red' : 'green'))}
      ${statTile('🔴', String(t.overdueProjects || 0), 'Kechikkan loyiha', (t.overdueProjects ? 'red' : 'green'))}
      ${statTile('🟠', String((t.soonMontaj || 0) + (t.atRisk || 0)), 'Xavf ostida (yaqin)', ((t.soonMontaj || 0) + (t.atRisk || 0) ? 'orange' : 'green'))}
      ${statTile('😴', String(t.silent || 0), 'Jim qolgan loyiha', (t.silent ? 'orange' : 'green'))}
    </div>
    ${allClear ? `<div class="panel" style="margin:14px 0;text-align:center"><div style="font-size:40px">✅</div><h3 style="margin:6px 0">Hammasi joyida!</h3><p class="muted">Hozir kechikkan yoki qotib qolgan ish yo'q. Zo'r boshqaruv! 🎉</p></div>` : ''}
    ${sect('🔴', 'Kechikkan montaj', overdueM)}
    ${sect('🟠', 'Muddati yaqin montaj', soonM)}
    ${sect('🔴', 'Kechikkan loyihalar', overdueP)}
    ${sect('🟠', 'Xavf ostidagi loyihalar', riskP)}
    ${sect('😴', 'Jim qolgan loyihalar (3+ kun harakatsiz)', silentP)}
    ${sect('🔎', 'Sifat nazorati navbati', qcB)}
    ${cc.byPerson && cc.byPerson.length ? `<div class="panel" style="margin:14px 0"><h3>👤 Kim orqada qolyapti</h3><div class="cc-list">${people.join('')}</div></div>` : ''}`;

  $('#content').querySelectorAll('.cc-row[data-goview]').forEach((r) =>
    r.addEventListener('click', () => { VIEW = r.dataset.goview; FILTER = 'all'; SEARCH = ''; render(); }));
}

async function viewAdvisor() {
  const a = await api('/api/advisor');
  DATA.advisor = a;
  const statusMap = {
    minus:  { cls: 'st-minus', ic: '🔴', txt: 'Kompaniya hozir minusда — chora ko\'ring' },
    xavf:   { cls: 'st-warn',  ic: '🟡', txt: 'Ehtiyot bo\'ling — e\'tibor talab qiladigan holatlar bor' },
    musbat: { cls: 'st-ok',    ic: '🟢', txt: 'Moliyaviy holat barqaror' },
  };
  const st = statusMap[a.status] || statusMap.musbat;
  const alerts = (a.alerts || []).map((x) => `
    <div class="adv-alert ${x.level}">
      <div class="adv-ic">${x.icon}</div>
      <div class="adv-body"><div class="adv-t">${esc(x.title)}</div><div class="adv-x">${esc(x.text)}</div></div>
    </div>`).join('') || emptyState('Ogohlantirish yo\'q');

  const trendHtml = a.trend ? `
    <div class="panel" style="margin:14px 0">
      <h3>📉 O'tган oy bilan taqqoslash (${esc(a.trend.prevYm)})</h3>
      <div class="money-rows">
        <div class="mrow"><span>Kompaniya sof foyda</span><b>${money(a.trend.prevNet)} → <span style="color:${a.companyNet >= a.trend.prevNet ? 'var(--green)' : 'var(--red)'}">${money(a.companyNet)}</span></b></div>
        <div class="mrow"><span>Maosh fondi</span><b>${money(a.trend.prevPayroll)} → <span style="color:${(a.payrollTotal || 0) > a.trend.prevPayroll ? 'var(--orange)' : 'var(--text)'}">${money(a.payrollTotal || 0)}</span></b></div>
      </div>
    </div>` : `<div class="cash-alert" style="margin:14px 0">ℹ️ Taqqoslash uchun o'tган oy arxivi yo'q. <b>Oylik arxiv</b>да oyni muzlatsangiz, keyingi oy trend ko'rinadi.</div>`;

  // Pul bo'limlariga yagona kirish (chalkashlikni kamaytirish uchun)
  const hub = [
    ['cashflow', '💵', 'Pul oqimi', 'Naqd holat, P&L, break-even'],
    ['salary', '💰', 'Maosh', 'Fiksa, rahbarlik, to\'lovlar'],
    ['finance', '₿', 'Moliya', 'Montaj xarajatlari'],
    ['income', '💳', 'To\'lovlar', 'Kelib tushgan pullar'],
    ['budget', '🧾', 'Budjet', 'Oylik xarajatlar'],
    ['late', '⏰', 'Kechikkanlar', 'Puli kamaygan videolar'],
    ['archive', '🗄', 'Oylik arxiv', 'Oyni muzlatish'],
  ].map(([v, ic, lab, sub]) => `<button class="adv-hub-btn" data-goview="${v}"><span class="hb-ic">${ic}</span><span class="hb-lab">${lab}</span><span class="hb-sub">${sub}</span></button>`).join('');

  $('#content').innerHTML = `
    <div class="adv-status ${st.cls}">
      <div class="adv-st-ic">${st.ic}</div>
      <div><div class="adv-st-t">${esc(a.statusLabel)}</div><div class="adv-st-x">${esc(st.txt)}</div></div>
      <div class="adv-st-day">${a.day}/${a.daysInMonth} kun · ${esc(a.month)}</div>
    </div>

    <div class="stats-grid" style="margin:12px 0">
      ${statTile((a.companyNet || 0) >= 0 ? '📈' : '📉', money(a.companyNet || 0), 'Kompaniya sof foyda (hozir)', (a.companyNet || 0) >= 0 ? 'green' : 'red')}
      ${statTile('🔮', money(a.forecastNet || 0), 'Oy oxiri prognoz (hammasi yig\'ilsa)', 'blue')}
      ${statTile('💵', money(a.cashNow || 0), 'Hozir qo\'lда naqd', (a.cashNow || 0) >= 0 ? 'green' : 'red')}
      ${statTile('💸', money(a.needForSalary || 0), 'Maoshга yetishi uchun yig\'ilsin', (a.needForSalary || 0) > 0 ? 'orange' : 'green')}
    </div>

    <div class="panel" style="margin:14px 0">
      <h3>🔔 Moliyachi ogohlantirishlari</h3>
      <div class="adv-alerts">${alerts}</div>
    </div>

    ${trendHtml}

    <div class="panel" style="margin:14px 0">
      <h3>📂 Pul bo'limlari (batafsil)</h3>
      <p class="muted" style="margin:4px 0 10px">Barcha moliyaviy bo'limlarга shu yerдан o'ting.</p>
      <div class="adv-hub">${hub}</div>
    </div>`;

  document.querySelectorAll('.adv-hub-btn[data-goview]').forEach((b) =>
    b.addEventListener('click', () => { VIEW = b.dataset.goview; FILTER = 'all'; SEARCH = ''; render(); }));
}

// ---------- KASSA (kunlik moliya + rasm dalil + AI) ----------
function resizeImage(file, cb) {
  const reader = new FileReader();
  reader.onload = (e) => {
    const img = new Image();
    img.onload = () => {
      const max = 1200; let { width, height } = img;
      if (width > max || height > max) {
        if (width > height) { height = Math.round(height * max / width); width = max; }
        else { width = Math.round(width * max / height); height = max; }
      }
      const c = document.createElement('canvas'); c.width = width; c.height = height;
      c.getContext('2d').drawImage(img, 0, 0, width, height);
      cb(c.toDataURL('image/jpeg', 0.7));
    };
    img.src = e.target.result;
  };
  reader.readAsDataURL(file);
}
async function viewFinImage(id) {
  const r = await api('/api/finance/image?id=' + id);
  if (!r || !r.data) { toast('Rasm topilmadi'); return; }
  openModal('🖼 Dalil rasm', `<img src="${r.data}" style="width:100%;border-radius:10px" />`, () => {});
}

async function viewCash() {
  const [d, h] = await Promise.all([api('/api/cash/today'), api('/api/cash/history')]);
  DATA.cash = d;
  const br = d.breakdown || {};
  const cl = d.closed;
  const expenses = (d.todayExpenses || []).map((e) => `
    <div class="ldg-row">
      <span>${money(e.amount)} · <b>${esc(e.category || '—')}</b> ${e.method === 'plastik' ? '💳' : '💵'}${e.paid_by ? ' · ' + esc(e.paid_by) : ''}${e.paid_to ? ' → ' + esc(e.paid_to) : ''}
        ${e.ai_note ? `<div class="muted" style="font-size:12px">${esc(e.ai_note)}</div>` : ''}</span>
      <span style="display:flex;gap:6px">
        ${e.img ? `<button class="mini-btn gray fin-img" data-img="${e.img}">🖼</button>` : ''}
        <button class="mini-btn gray ke-edit" data-id="${e.id}">✏️</button>
        <button class="mini-btn red ke-del" data-id="${e.id}">🗑</button>
      </span>
    </div>`).join('') || '<div class="muted" style="padding:8px 0">Bugun xarajat kiritilmagan</div>';

  const histRows = (h.days || []).map((x) => `
    <div class="mrow"><span>${fmtDate(x.fdate)} <span class="muted">· ${esc(x.closed_by || '')}</span>${x.stale ? ' <span class="pill red" style="font-size:11px">⚠️ qayta yopish kerak</span>' : ''}</span>
      <span style="display:flex;align-items:center;gap:8px">
        <b>📥${money(x.income).replace(" so'm", '')} 📤${money(x.expense).replace(" so'm", '')} · <span style="color:${x.diff === 0 ? 'var(--green)' : 'var(--red)'}">${x.diff === 0 ? '✅ mos' : 'farq ' + money(x.diff)}</span></b>
        <button class="mini-btn gray hist-reclose" data-date="${x.fdate}">✏️</button>
      </span></div>`).join('') || '<div class="muted">Tarix yo\'q</div>';

  const todayNet = d.income - d.expense;
  $('#content').innerHTML = `
    <div class="stats-grid">
      ${statTile('📥', money(d.income), 'Bugungi tushum', 'green')}
      ${statTile('📤', money(d.expense), 'Bugungi xarajat', 'orange')}
      ${statTile('📊', money(todayNet), 'Bugungi qoldiq', (todayNet >= 0 ? 'blue' : 'red'))}
      ${statTile('🏦', money(d.expected), 'Umumiy kassa', (d.expected >= 0 ? 'purple' : 'red'))}
    </div>
    <div class="panel" style="margin:14px 0">
      <div class="pb-card-top"><h3>💰 Bugun (${esc(d.date)})</h3>
        <div style="display:flex;gap:8px">
          <button class="btn-ghost" id="k_exp">＋ Xarajat (rasm bilan)</button>
          ${cl ? `<span class="pill ${cl.diff === 0 ? 'green' : 'red'}">${cl.diff === 0 ? '✅ Yopilgan' : '⚠️ Farq ' + money(cl.diff)}</span><button class="btn-ghost" id="k_reclose">🔄 Qayta yopish</button>` : `<button class="btn-save" id="k_close" style="max-width:200px">🌙 Kun moliya yopish</button>`}
          <button class="btn-ghost" id="k_otherday">📅 Boshqa sanani yopish</button>
        </div></div>
      <div class="money-rows" style="margin-top:6px">
        <div class="mrow"><span>🎥 Studio xarajati</span><b>${money(br.studio || 0)}</b></div>
        <div class="mrow"><span>💸 Maosh to'lovlari</span><b>${money(br.salary || 0)}</b></div>
        <div class="mrow"><span>🧾 Kassa xarajatlari</span><b>${money(br.cash || 0)}</b></div>
      </div>
      ${cl ? `<div class="cash-alert ${cl.diff === 0 ? 'ok' : 'warn'}" style="margin-top:10px">Naqt ${money(cl.cash_counted)} + Karta ${money(cl.card_balance)} = <b>${money(cl.actual)}</b> · Kutilgan <b>${money(cl.expected)}</b> · ${cl.diff === 0 ? '✅ mos keldi' : '⚠️ FARQ: ' + money(cl.diff)}${cl.note ? '<br>' + esc(cl.note) : ''}</div>` : ''}
      ${d.staleClose ? `<div class="cash-alert warn" style="margin-top:10px">⚠️ Bu kun yopilgandan keyin yangi pul harakati kirdi (tushum/xarajat o'zgardi) — "🔄 Qayta yopish" tugmasi bilan yangilang, aks holda Umumiy kassa eski raqamda qolib ketadi.</div>` : ''}
      ${!d.aiOn ? `<p class="muted" style="margin-top:8px;font-size:12px">🤖 AI rasm-tekshiruvi o'chiq (OPENAI_API_KEY o'rnatilmagan). Sanoq + hisob + rasm-dalil baribir ishlaydi.</p>` : ''}
    </div>
    <div class="panel" style="margin:14px 0"><h3>🧾 Bugungi xarajatlar</h3><div class="ldg-list">${expenses}</div></div>
    <div class="panel"><h3>📅 Kunlik yopishlar tarixi</h3><div class="money-rows">${histRows}</div></div>`;

  const be = $('#k_exp'); if (be) be.addEventListener('click', openCashExpenseModal);
  const bc = $('#k_close'); if (bc) bc.addEventListener('click', () => openCashCloseModal(d));
  const br2 = $('#k_reclose'); if (br2) br2.addEventListener('click', () => openCashCloseModal(d, cl));
  const bod = $('#k_otherday'); if (bod) bod.addEventListener('click', openOtherDayCloseModal);
  $$('.fin-img').forEach((b) => b.addEventListener('click', () => viewFinImage(b.dataset.img)));
  $$('.hist-reclose').forEach((b) => b.addEventListener('click', async () => {
    const day = await api('/api/cash/day?date=' + b.dataset.date);
    if (day && day.error) { toast(day.error); return; }
    openCashCloseModal(day, day.closed);
  }));
  $$('.ke-edit').forEach((b) => b.addEventListener('click', () => {
    const exp = (d.todayExpenses || []).find((x) => String(x.id) === b.dataset.id);
    if (exp) openCashExpenseModal(exp);
  }));
  $$('.ke-del').forEach((b) => b.addEventListener('click', async () => {
    if (!confirm('Bu xarajatni o\'chirasizmi?')) return;
    const r = await api('/api/cash/expense/' + b.dataset.id, { method: 'DELETE' });
    if (r && r.error) { toast(r.error); return; }
    toast('🗑 Xarajat o\'chirildi'); render();
  }));
}

function openOtherDayCloseModal() {
  openModal('📅 Boshqa sanani yopish', `
    <p class="muted" style="margin-bottom:10px">Hali umuman yopilmagan (yoki qayta tekshirmoqchi bo'lgan) o'tgan kunni tanlang.</p>
    <div class="field"><label>Sana</label><input id="od_date" type="date" /></div>
    <div class="modal-actions"><button class="btn-save" id="od_go">➡️ Davom etish</button></div>`, () => {
    $('#od_go').addEventListener('click', async () => {
      const date = $('#od_date').value;
      if (!date) { toast('Sanani tanlang'); return; }
      const day = await api('/api/cash/day?date=' + date);
      if (day && day.error) { toast(day.error); return; }
      openCashCloseModal(day, day.closed);
    });
  });
}

function openCashExpenseModal(exp) {
  let imgData = '';
  const edit = !!exp;
  openModal(edit ? '✏️ Kassa xarajatini tahrirlash' : '💸 Kassa xarajati (rasm majburiy)', `
    <div class="field"><label>Summa (so'm)</label><input id="ke_amt" type="number" inputmode="numeric" placeholder="150000" value="${edit ? exp.amount : ''}" /></div>
    <div class="field-row">
      <div class="field"><label>Nimaga (kategoriya)</label><input id="ke_cat" placeholder="masalan: Tushlik / Taksi / Rekvizit" value="${edit ? esc(exp.category || '') : ''}" /></div>
      <div class="field"><label>Kimga berildi (ixtiyoriy)</label><input id="ke_to" placeholder="masalan: Sardor" value="${edit ? esc(exp.paid_to || '') : ''}" /></div>
    </div>
    <div class="field-row">
      <div class="field"><label>Usul</label><select id="ke_method"><option value="naqt" ${edit && exp.method === 'naqt' ? 'selected' : ''}>💵 Naqt</option><option value="plastik" ${edit && exp.method === 'plastik' ? 'selected' : ''}>💳 Plastik</option></select></div>
      <div class="field"><label>Qaysi hisobdan</label><select id="ke_by"><option ${edit && exp.paid_by === 'Dilshod Khamraev' ? 'selected' : ''}>Dilshod Khamraev</option><option ${edit ? (exp.paid_by === 'Gulmira' ? 'selected' : '') : (ME.name === 'Gulmira' ? 'selected' : '')}>Gulmira</option></select></div>
    </div>
    <div class="field"><label>📷 Chek / naqt pul rasmi ${edit ? '(ixtiyoriy — bo\'sh qoldirsa eskisi qoladi)' : '(majburiy)'}</label><input id="ke_file" type="file" accept="image/*" capture="environment" /></div>
    <div id="ke_prev"></div>
    <div class="field"><label>Izoh</label><input id="ke_note" placeholder="ixtiyoriy" value="${edit ? esc(exp.note || '') : ''}" /></div>
    <div class="modal-actions"><button class="btn-save" id="ke_save">💾 Saqlash</button></div>`,
  () => {
    $('#ke_file').addEventListener('change', (e) => {
      const f = e.target.files[0]; if (!f) return;
      resizeImage(f, (data) => { imgData = data; $('#ke_prev').innerHTML = `<img src="${data}" style="max-width:100%;border-radius:8px;margin-bottom:8px" />`; });
    });
    $('#ke_save').addEventListener('click', async () => {
      const amt = parseInt($('#ke_amt').value || '0', 10);
      if (amt <= 0) { toast('Summani kiriting'); return; }
      if (!edit && !imgData) { toast('📷 Chek/naqt rasmini yuklang'); return; }
      const body = { amount: amt, category: $('#ke_cat').value, paid_to: $('#ke_to').value, method: $('#ke_method').value, paid_by: $('#ke_by').value, note: $('#ke_note').value, image: imgData };
      const r = edit
        ? await api('/api/cash/expense/' + exp.id, { method: 'PUT', body: JSON.stringify(body) })
        : await api('/api/cash/expense', { method: 'POST', body: JSON.stringify(body) });
      if (r && r.error) { toast(r.error); return; }
      closeModal(); toast(edit ? '✏️ Xarajat yangilandi' : '💸 Xarajat saqlandi'); render();
    });
  });
}

function openCashCloseModal(d, prev) {
  let cashImg = '', cardImg = '';
  const upd = () => {
    const cash = parseInt($('#kc_cash').value || '0', 10) || 0;
    const card = parseInt($('#kc_card').value || '0', 10) || 0;
    const actual = cash + card; const diff = actual - d.expected;
    $('#kc_calc').innerHTML = `Haqiqiy: <b>${money(actual)}</b> · Umumiy kassa (kutilgan): <b>${money(d.expected)}</b> · <span style="color:${diff === 0 ? 'var(--green)' : 'var(--red)'}">${diff === 0 ? '✅ mos keladi' : '⚠️ FARQ: ' + money(diff)}</span>`;
  };
  openModal(prev ? '🔄 Kunni qayta yopish' : '🌙 Kun moliya yopish', `
    ${prev ? `<p class="muted" style="margin-bottom:10px">Bu kun avval <b>${money(prev.cash_counted)}</b> naqt + <b>${money(prev.card_balance)}</b> karta bilan yopilgan edi. Agar shundan keyin yana pul kirgan/chiqqan bo'lsa (masalan kechqurun mijoz to'lovi) — yangi UMUMIY summani (eskisi + qo'shilgani) kiriting, tizim qayta solishtiradi.</p>` : ''}
    <p class="muted" style="margin-bottom:10px">Umumiy kassa (kutilgan): <b>${money(d.expected)}</b> (kecha ${money(d.opening)} + tushum ${money(d.income)} − xarajat ${money(d.expense)})</p>
    <div class="field"><label>💵 Naqt pul (sanaldi)</label><input id="kc_cash" type="number" inputmode="numeric" placeholder="0" value="${prev ? prev.cash_counted : ''}" /></div>
    <div class="field"><label>💳 Karta balansi</label><input id="kc_card" type="number" inputmode="numeric" placeholder="0" value="${prev ? prev.card_balance : ''}" /></div>
    <div id="kc_calc" class="calc-line"></div>
    <div class="field"><label>📷 Naqt pul rasmi (yangi)</label><input id="kc_cashfile" type="file" accept="image/*" capture="environment" /></div>
    <div id="kc_cashprev"></div>
    <div class="field"><label>📷 Karta balansi skrini (yangi)</label><input id="kc_cardfile" type="file" accept="image/*" /></div>
    <div id="kc_cardprev"></div>
    <div class="field"><label>Izoh</label><input id="kc_note" placeholder="masalan: kechqurun qo'shimcha mijoz to'lovi kirdi" value="${prev ? (prev.note || '') : ''}" /></div>
    <div class="modal-actions"><button class="btn-save" id="kc_save">✅ ${prev ? 'Qayta yopish' : 'Yopish va solishtirish'}</button></div>`,
  () => {
    ['kc_cash', 'kc_card'].forEach((id) => $('#' + id).addEventListener('input', upd)); upd();
    $('#kc_cashfile').addEventListener('change', (e) => { const f = e.target.files[0]; if (f) resizeImage(f, (x) => { cashImg = x; $('#kc_cashprev').innerHTML = `<img src="${x}" style="max-width:100%;border-radius:8px;margin-bottom:8px" />`; }); });
    $('#kc_cardfile').addEventListener('change', (e) => { const f = e.target.files[0]; if (f) resizeImage(f, (x) => { cardImg = x; $('#kc_cardprev').innerHTML = `<img src="${x}" style="max-width:100%;border-radius:8px;margin-bottom:8px" />`; }); });
    $('#kc_save').addEventListener('click', async () => {
      if (!cashImg && !cardImg) { toast('📷 Kamida bitta dalil rasm yuklang (yangi holat uchun)'); return; }
      if (prev && !confirm('Bu kunning avvalgi yopilgan holati YANGI raqamlar bilan almashtiriladi. Davom etasizmi?')) return;
      const body = { date: d.date, cash_counted: parseInt($('#kc_cash').value || '0', 10), card_balance: parseInt($('#kc_card').value || '0', 10), cash_img: cashImg, card_img: cardImg, note: $('#kc_note').value };
      const r = await api('/api/cash/close', { method: 'POST', body: JSON.stringify(body) });
      if (r && r.error) { toast(r.error); return; }
      closeModal();
      toast(r.diff === 0 ? '✅ Mos keldi — kun yopildi' : `⚠️ FARQ: ${money(r.diff)}`);
      render();
    });
  });
}

async function viewCrm() {
  const leads = await api('/api/crm/leads');
  DATA.leads = leads;
  let stats = null;
  if (ME.role === 'ceo') stats = await api('/api/crm/stats');
  const byStage = {};
  LEAD_STAGE_ORDER.forEach((s) => { byStage[s] = []; });
  leads.forEach((l) => { (byStage[l.stage] || byStage.yangi).push(l); });

  const statsHtml = stats ? `
    <div class="stats-grid" style="margin-bottom:14px">
      ${statTile('📋', stats.total, 'Jami lidlar', 'blue')}
      ${statTile('✅', stats.won, 'Mijozga aylandi', 'green')}
      ${statTile('📈', stats.total ? Math.round(stats.won / stats.total * 100) + '%' : '0%', 'Konversiya', 'orange')}
    </div>` : '';

  const cols = LEAD_STAGE_ORDER.map((stage) => `
    <div class="crm-col">
      <div class="crm-col-h">${LEAD_STAGES[stage]} <span class="muted">(${byStage[stage].length})</span></div>
      ${byStage[stage].map((l) => `
        <div class="crm-card" data-lid="${l.id}">
          <div class="crm-card-name">${esc(l.name)}</div>
          <div class="crm-card-sub muted">${esc(LEAD_SOURCES[l.source] || l.source)}${l.value_estimate ? ' · ' + money(l.value_estimate) : ''}</div>
        </div>`).join('') || '<div class="muted crm-empty">—</div>'}
    </div>`).join('');

  $('#content').innerHTML = `${statsHtml}<div class="crm-board">${cols}</div>`;
  $$('.crm-card').forEach((c) => c.addEventListener('click', () => openLeadDetailModal(parseInt(c.dataset.lid, 10))));
}

function openLeadModal(lead) {
  const assigneeField = ME.role === 'ceo'
    ? `<div class="field"><label>Kimga biriktirilsin</label><select id="ld_assignee">${CRM_USERS.map((u) => `<option value="${esc(u)}">${esc(u)}</option>`).join('')}</select></div>`
    : '';
  openModal('+ Yangi lid', `
    <div class="field"><label>Ism/kompaniya</label><input id="ld_name" placeholder="Masalan: Kafe Lola" /></div>
    <div class="field"><label>Telefon</label><input id="ld_phone" placeholder="90 123 45 67" /></div>
    <div class="field"><label>Manba</label><select id="ld_source">${Object.entries(LEAD_SOURCES).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join('')}</select></div>
    <div class="field"><label>Taxminiy oylik to'lov (so'm, ixtiyoriy)</label><input id="ld_value" type="number" placeholder="1500000" /></div>
    ${assigneeField}
    <div class="modal-actions"><button class="btn-save" id="ld_save">Saqlash</button></div>`, () => {
    $('#ld_save').addEventListener('click', async () => {
      const name = $('#ld_name').value.trim();
      if (!name) { toast('Ism/kompaniya kerak'); return; }
      const body = {
        name, phone: $('#ld_phone').value.trim(), source: $('#ld_source').value,
        value_estimate: parseInt($('#ld_value').value || '0', 10) || 0,
      };
      const assigneeSel = $('#ld_assignee');
      if (assigneeSel) body.assigned_to = assigneeSel.value;
      const res = await api('/api/crm/leads', { method: 'POST', body: JSON.stringify(body) });
      if (res && res.error) { toast('⚠️ ' + res.error); return; }
      closeModal(); toast('✅ Lid qo\'shildi'); render();
    });
  });
}

async function openLeadDetailModal(lid) {
  const lead = await api('/api/crm/leads/' + lid);
  if (!lead || lead.error) { toast('⚠️ ' + ((lead && lead.error) || 'Topilmadi')); return; }
  const canDelete = ME.role === 'ceo';
  const stageOptions = LEAD_STAGE_ORDER.map((s) => `<option value="${s}" ${s === lead.stage ? 'selected' : ''}>${esc(LEAD_STAGES[s])}</option>`).join('');
  const notesHtml = lead.notes.length ? lead.notes.map((n) => `
    <div class="ldg-row" style="display:block">
      <div><b>${n.kind === 'ai_call' ? '🤖 AI' : esc(n.created_by)}</b> <span class="muted">· ${fmtDate(n.created_at)}</span></div>
      <div style="white-space:pre-wrap;margin-top:4px">${esc(n.text)}</div>
    </div>`).join('') : '<div class="muted">Hali yozuv yo\'q</div>';
  const followupsHtml = lead.followups.length ? lead.followups.map((f) => `
    <div class="ldg-row">
      <span>${f.done ? '✅' : '⏳'} ${esc(f.due_at)} — ${esc(f.note || '')}</span>
      ${!f.done ? `<button class="mini-btn blue fu-done" data-fid="${f.id}">Bajarildi</button>` : ''}
    </div>`).join('') : '<div class="muted">Hali follow-up yo\'q</div>';

  openModal(`Lid · ${esc(lead.name)}`, `
    <div class="money-rows" style="margin-bottom:12px">
      <div class="mrow"><span>📞 Telefon</span><b>${esc(lead.phone || '—')}</b></div>
      <div class="mrow"><span>📍 Manba</span><b>${esc(LEAD_SOURCES[lead.source] || lead.source)}</b></div>
      <div class="mrow"><span>💰 Taxminiy summa</span><b>${money(lead.value_estimate || 0)}</b></div>
      <div class="mrow"><span>📶 Bosqich</span><b><select id="ld_stage">${stageOptions}</select></b></div>
      <div class="mrow"><span>👤 Mas'ul</span><b>${ME.role === 'ceo'
        ? `<select id="ld_assignee">${CRM_USERS.map((u) => `<option value="${esc(u)}" ${u === lead.assigned_to ? 'selected' : ''}>${esc(u)}</option>`).join('')}</select>`
        : esc(lead.assigned_to || '—')}</b></div>
      ${lead.converted_project ? `<div class="mrow"><span>✅ Loyiha</span><b>${esc(lead.converted_project)}</b></div>` : ''}
    </div>

    <div class="sec-label" style="margin:4px 0 6px">📝 Yozuvlar tarixi</div>
    <div class="ldg-list" style="margin-bottom:10px">${notesHtml}</div>
    <div class="field-row" style="margin-bottom:14px">
      <input id="ld_note_text" placeholder="Yangi yozuv..." style="flex:1" />
      <button class="mini-btn blue" id="ld_note_add">Qo'shish</button>
    </div>

    <div class="sec-label" style="margin:4px 0 6px">⏰ Follow-up</div>
    <div class="ldg-list" style="margin-bottom:10px">${followupsHtml}</div>
    <div style="display:flex; gap:12px; flex-wrap:wrap; margin-bottom:14px">
      <input id="ld_fu_due" type="datetime-local" />
      <input id="ld_fu_note" placeholder="Nima haqida..." style="flex:1" />
      <button class="mini-btn blue" id="ld_fu_add">Reja qo'shish</button>
    </div>

    <div class="sec-label" style="margin:4px 0 6px">🎙 Qo'ng'iroq audio (AI tahlili uchun)</div>
    <input id="ld_audio_file" type="file" accept="audio/*" style="margin-bottom:14px" />

    <div class="modal-actions">
      ${canDelete ? `<button class="mini-btn red" id="ld_delete">🗑 O'chirish</button>` : ''}
    </div>`, () => {

    $('#ld_stage').addEventListener('change', async (e) => {
      const res = await api('/api/crm/leads/' + lid, { method: 'PUT', body: JSON.stringify({ stage: e.target.value }) });
      if (res && res.error) { toast('⚠️ ' + res.error); return; }
      if (res && res.convertError) toast('⚠️ ' + res.convertError);
      else toast('✅ Bosqich yangilandi');
      closeModal(); render();
    });

    const assigneeSel = $('#ld_assignee');
    if (assigneeSel) assigneeSel.addEventListener('change', async (e) => {
      const res = await api('/api/crm/leads/' + lid, { method: 'PUT', body: JSON.stringify({ assigned_to: e.target.value }) });
      if (res && res.error) { toast('⚠️ ' + res.error); return; }
      toast('✅ Mas\'ul yangilandi'); closeModal(); render();
    });

    $('#ld_note_add').addEventListener('click', async () => {
      const text = $('#ld_note_text').value.trim();
      if (!text) return;
      const res = await api('/api/crm/leads/' + lid + '/notes', { method: 'POST', body: JSON.stringify({ text }) });
      if (res && res.error) { toast('⚠️ ' + res.error); return; }
      closeModal(); openLeadDetailModal(lid);
    });

    $('#ld_fu_add').addEventListener('click', async () => {
      const dueRaw = $('#ld_fu_due').value; // "YYYY-MM-DDTHH:MM"
      if (!dueRaw) { toast('Sana/vaqt tanlang'); return; }
      const due_at = dueRaw.replace('T', ' ') + ':00';
      const note = $('#ld_fu_note').value.trim();
      const res = await api('/api/crm/leads/' + lid + '/followups', { method: 'POST', body: JSON.stringify({ due_at, note }) });
      if (res && res.error) { toast('⚠️ ' + res.error); return; }
      closeModal(); openLeadDetailModal(lid);
    });

    $$('.fu-done').forEach((b) => b.addEventListener('click', async () => {
      await api('/api/crm/leads/' + lid + '/followups/' + b.dataset.fid + '/done', { method: 'POST', body: '{}' });
      closeModal(); openLeadDetailModal(lid);
    }));

    const audioInput = $('#ld_audio_file');
    if (audioInput) audioInput.addEventListener('change', () => {
      const file = audioInput.files[0];
      if (!file) return;
      toast('🎙 Yuklanmoqda, tahlil fon rejimida bajariladi...');
      const reader = new FileReader();
      reader.onload = async () => {
        const res = await api('/api/crm/leads/' + lid + '/call', { method: 'POST', body: JSON.stringify({ audio: reader.result }) });
        if (res && res.error) toast('⚠️ ' + res.error);
        else toast('✅ Yuklandi — tahlil tayyor bo\'lgach yozuvlar tarixida ko\'rinadi');
      };
      reader.readAsDataURL(file);
    });

    const del = $('#ld_delete');
    if (del) del.addEventListener('click', async () => {
      if (!confirm('Bu lidni butunlay o\'chirasizmi?')) return;
      await api('/api/crm/leads/' + lid, { method: 'DELETE' });
      closeModal(); toast('🗑 O\'chirildi'); render();
    });
  });
}

async function viewCashflow() {
  const f = await api('/api/cashflow');
  DATA.cashflow = f;
  const clients = (f.clients || []).map((c) => {
    const badge = c.paid
      ? '<span class="pill green">✓ To\'landi</span>'
      : (c.received > 0
          ? `<span class="pill orange">Qisman ${money(c.received)}</span>`
          : '<span class="pill red">Kutilmoqda</span>');
    return `<div class="cf-row">
      <div class="cf-cl"><div class="cf-name">${esc(c.project)}</div>
        <div class="cf-sub">${c.responsible ? '👤 ' + esc(c.responsible) + ' · ' : ''}${money(c.fee)}/oy</div></div>
      <div class="cf-right">${badge}
        <button class="btn-ghost cf-toggle" data-payproj="${esc(c.project)}" data-paid="${c.paid ? 1 : 0}" data-fee="${c.fee || 0}">${c.paid ? 'Bekor' : 'To\'landi'}</button></div>
    </div>`;
  }).join('') || emptyState('Loyihalarga oylik to\'lov kiritilmagan');

  const netR = f.netReceived || 0;
  $('#content').innerHTML = `
    <div class="sec-label" style="margin-bottom:10px">💵 Bu oy pul oqimi (${esc(f.month)})</div>
    <div class="stats-grid">
      ${statTile('📥', money(f.incomeReceived || 0), 'Kirim (qo\'lga tushgan)', 'green')}
      ${statTile('📤', money(f.expensesTotal || 0), 'Chiqim (maosh + xarajat)', 'orange')}
      ${statTile(netR >= 0 ? '📈' : '📉', money(netR), 'Sof (qo\'lga tushgan − chiqim)', netR >= 0 ? 'green' : 'red')}
      ${statTile('⏳', money(f.mediaOutstanding || 0), 'Mijozlardan kutilayotgan', 'blue')}
    </div>

    <div class="panel cash-panel" style="margin:14px 0">
      <h3>💵 Naqd holat (cash-flow)</h3>
      <div class="cash-grid">
        <div class="cash-cell"><div class="lab">Hozir qo'lда</div><div class="val" style="color:${(f.cashNow || 0) >= 0 ? 'var(--green)' : 'var(--red)'}">${money(f.cashNow || 0)}</div><div class="sub">kirim − xarajat − to'langan maosh</div></div>
        <div class="cash-cell"><div class="lab">📥 Yig'ilishi kerak</div><div class="val" style="color:var(--blue)">${money(f.toCollect || 0)}</div><div class="sub">mijoz qarzi + studio qarzi</div></div>
        <div class="cash-cell"><div class="lab">📤 To'lanadigan maosh</div><div class="val" style="color:var(--orange)">${money(f.payrollRemaining || 0)}</div><div class="sub">to'langan: ${money(f.payrollPaid || 0)}</div></div>
      </div>
      ${(f.needForSalary || 0) > 0
        ? `<div class="cash-alert warn">⚠️ Maoshni to'liq to'lash uchun kamida <b>${money(f.needForSalary)}</b> qarzdan yig'ilishi kerak (hozirgi naqd yetmaydi).</div>`
        : `<div class="cash-alert ok">✅ Hozirgi naqd maoshni qoplashga yetadi.</div>`}
    </div>

    <div class="ceo-grid" style="margin:14px 0">
      <div class="panel"><h3>🎥 Kadr Studio — P&L</h3><div class="money-rows">
        <div class="mrow"><span>Tushum (bronlar)</span><b>${money((f.studioPL || {}).income || 0)}</b></div>
        <div class="mrow"><span style="color:var(--pink)">− Operator puli</span><b style="color:var(--pink)">−${money((f.studioPL || {}).operator || 0)}</b></div>
        <div class="mrow"><span style="color:var(--pink)">− Xarajatlar (ijara/tushlik...)</span><b style="color:var(--pink)">−${money((f.studioPL || {}).expenses || 0)}</b></div>
        <div class="mrow big"><span>Studio sof foyda</span><b style="color:${((f.studioPL || {}).net || 0) >= 0 ? 'var(--green)' : 'var(--red)'}">${money((f.studioPL || {}).net || 0)}</b></div>
        <div class="mrow"><span class="muted">⚖️ Break-even (qoplash uchun)</span><b class="muted">${money((f.studioPL || {}).breakeven || 0)}</b></div>
        <div class="be-note ${((f.studioPL || {}).net || 0) >= 0 ? 'ok' : 'warn'}">${((f.studioPL || {}).net || 0) >= 0 ? `✓ Xarajatlar qoplandi (${money((f.studioPL || {}).income || 0)} ≥ ${money((f.studioPL || {}).breakeven || 0)})` : `⚠️ Qoplash uchun yana ${money(((f.studioPL || {}).breakeven || 0) - ((f.studioPL || {}).income || 0))} tushum kerak`}</div>
      </div></div>
      <div class="panel"><h3>📺 Kadr Media — P&L</h3><div class="money-rows">
        <div class="mrow"><span>Loyiha daromadi (oylik)</span><b>${money((f.mediaPL || {}).income || 0)}</b></div>
        <div class="mrow"><span style="color:var(--pink)">− Jamoa maoshi</span><b style="color:var(--pink)">−${money((f.mediaPL || {}).cost || 0)}</b></div>
        <div class="mrow big"><span>Media sof foyda</span><b style="color:${((f.mediaPL || {}).net || 0) >= 0 ? 'var(--green)' : 'var(--red)'}">${money((f.mediaPL || {}).net || 0)}</b></div>
        <div class="mrow" style="border-top:1px solid var(--border);padding-top:8px;margin-top:6px"><span><b>🏢 Kompaniya sof foyda</b></span><b style="color:${(f.companyNet || 0) >= 0 ? 'var(--green)' : 'var(--red)'}">${money(f.companyNet || 0)}</b></div>
      </div></div>
    </div>

    <div class="panel" style="margin:14px 0">
      <h3>🧾 Mijoz to'lovlari holati</h3>
      <div class="cf-list">${clients}</div>
      <div class="cf-tot">
        <span>Kutilgan: <b>${money(f.mediaExpected || 0)}</b></span>
        <span>Tushdi: <b style="color:var(--green)">${money(f.mediaReceived || 0)}</b></span>
        <span>Qoldi: <b style="color:var(--orange)">${money(f.mediaOutstanding || 0)}</b></span>
      </div>
    </div>

    <div class="ceo-grid">
      <div class="panel"><h3>📊 Kirim manbalari</h3><div class="money-rows">
        <div class="mrow"><span>Mijoz to'lovlari (tushdi)</span><b>${money(f.mediaReceived || 0)}</b></div>
        <div class="mrow"><span>Kadr Studio (to'langan bron)</span><b>${money(f.studioPaid || 0)}</b></div>
        <div class="mrow"><span>Studio kutilayotgan</span><b class="muted">${money(f.studioUnpaid || 0)}</b></div>
      </div></div>
      <div class="panel"><h3>📉 Chiqim manbalari</h3><div class="money-rows">
        <div class="mrow"><span>Jamoa maoshi (payroll)</span><b>${money(f.payrollTotal || 0)}</b></div>
        <div class="mrow"><span>Studio xarajatlari</span><b>${money(f.studioExpenses || 0)}</b></div>
        <div class="mrow"><span>Jami chiqim</span><b style="color:var(--orange)">${money(f.expensesTotal || 0)}</b></div>
      </div></div>
    </div>
    <p class="muted" style="margin-top:10px">💡 Oylik to'lovni o'zgartirish: Loyihalar → loyihani oching → "💵 Oylik to'lov".</p>`;

  $$('.cf-toggle').forEach((b) => b.addEventListener('click', async (e) => {
    e.stopPropagation();
    if (b.dataset.paid === '1') {
      // to'lovni bekor qilish (to'g'ridan-to'g'ri)
      b.disabled = true;
      const res = await api('/api/cashflow/pay', { method: 'POST', body: JSON.stringify({ project: b.dataset.payproj }) });
      if (res && res.ok) { toast('Bekor qilindi'); render(); } else { b.disabled = false; toast('Xatolik'); }
    } else {
      openClientPayModal(b.dataset.payproj, parseInt(b.dataset.fee, 10) || 0, f.rate || 0);
    }
  }));
}

async function openClientPayModal(project, fee, rate) {
  let curr = 'som';
  const hist = await api(`/api/cashflow/payments?project=${encodeURIComponent(project)}`);
  const payments = (hist && hist.payments) || [];
  const histHtml = payments.length ? `
    <div class="sec-label" style="margin:4px 0 6px">🧾 Bu oy kiritilgan to'lovlar</div>
    <div class="ldg-list" style="margin-bottom:12px">${payments.map((p) => `<div class="ldg-row">
      <span>${money(p.amount)} · <b>${esc(p.created_by || '')}</b> <span class="muted">· ${fmtDate(p.pdate)}${p.note ? ' · ' + esc(p.note) : ''}</span></span>
      <button class="mini-btn red cp-del" data-cpid="${p.id}">🗑</button></div>`).join('')}</div>` : '';
  openModal(`💵 ${esc(project)} — to'lov qabul qilindi`, `
    <p class="muted" style="margin-bottom:10px">Oylik summa: <b>${money(fee)}</b></p>
    ${histHtml}
    <div class="seg" style="margin-bottom:10px"><button id="cp_som" class="on-k">🇺🇿 So'm</button><button id="cp_usd">💵 Dollar</button></div>
    <div id="cp_som_fields">
      <p class="muted" style="margin-bottom:8px">Naqt va plastikka bo'lib ham kiritishingiz mumkin.</p>
      ${paySplitFields(fee)}
    </div>
    <div id="cp_usd_fields" class="hidden">
      <div class="field"><label>💰 Kim qabul qildi</label><select id="cp_urecv">${INCOME_RECEIVERS.map((r) => `<option>${esc(r)}</option>`).join('')}</select></div>
      <div class="field-row">
        <div class="field"><label>Summa ($)</label><input id="cp_uamt" type="number" inputmode="decimal" placeholder="500" /></div>
        <div class="field"><label>Usul</label><select id="cp_umethod"><option value="naqt">💵 Naqt</option><option value="plastik">💳 Plastik</option></select></div>
      </div>
      <div id="cp_ucalc" class="calc-line">Kurs: 1$ = ${money(rate)}</div>
    </div>
    <div class="modal-actions"><button class="btn-save" id="cp_ok">✅ To'landi deb belgilash</button></div>`, () => {
    bindPaySplit();
    $$('.cp-del').forEach((x) => x.addEventListener('click', async () => {
      if (!confirm('Bu to\'lov yozuvini o\'chirasizmi? (xato kiritilgan bo\'lsa)')) return;
      const r = await api(`/api/client-payments/${x.dataset.cpid}`, { method: 'DELETE' });
      if (r && r.error) { toast('⚠️ ' + r.error); return; }
      closeModal(); toast('🗑 To\'lov o\'chirildi'); render();
    }));
    const bs = $('#cp_som'), bu = $('#cp_usd'), sf = $('#cp_som_fields'), uf = $('#cp_usd_fields');
    bs.addEventListener('click', () => { curr = 'som'; bs.className = 'on-k'; bu.className = ''; sf.classList.remove('hidden'); uf.classList.add('hidden'); });
    bu.addEventListener('click', () => { curr = 'usd'; bu.className = 'on-k'; bs.className = ''; sf.classList.add('hidden'); uf.classList.remove('hidden'); });
    const uAmt = $('#cp_uamt');
    if (uAmt) uAmt.addEventListener('input', () => {
      const usd = parseFloat(uAmt.value || '0') || 0;
      $('#cp_ucalc').innerHTML = `Kurs: 1$ = ${money(rate)} · = <b>${money(Math.round(usd * rate))}</b>`;
    });
    $('#cp_ok').addEventListener('click', async () => {
      let body;
      if (curr === 'usd') {
        const usd = parseFloat(($('#cp_uamt') || {}).value || '0') || 0;
        if (usd <= 0) { toast('Summani kiriting'); return; }
        body = { project, usd_amount: usd, method: $('#cp_umethod').value, received_by: $('#cp_urecv').value };
      } else {
        const s = readPaySplit();
        if (s.amount <= 0) { toast('Summani kiriting'); return; }
        body = { project, ...s };
      }
      const res = await api('/api/cashflow/pay', { method: 'POST', body: JSON.stringify(body) });
      if (res && res.ok) { closeModal(); toast('✓ To\'landi deb belgilandi'); render(); }
      else { toast('⚠️ ' + (res && res.error || 'Xatolik')); }
    });
  });
}

// ============================================================
//  KECHIKKANLAR (deadline o'tgan videolar — pulni tiklash, CEO)
// ============================================================
async function viewLate() {
  const list = await api('/api/late-videos');
  DATA.late = list;
  const rows = (list || []).map((v) => `
    <div class="late-row" data-lid="${v.id}">
      <div class="late-main">
        <div class="late-title">${esc(v.title) || '—'}</div>
        <div class="late-sub">👤 ${esc(v.editor) || '—'} · 📁 ${esc(v.project) || '—'} · 🎞 ${esc(VIDEO_TYPE_LABEL[v.vtype] || 'Reels')}</div>
      </div>
      <div class="late-pay">
        <div class="late-amt"><s>${money(v.amount)}</s> → <b>${money(v.full)}</b></div>
        <button class="btn-primary late-restore" data-id="${v.id}" data-full="${v.full}">💰 Pulni hisobla</button>
      </div>
    </div>`).join('');
  $('#content').innerHTML = `
    <div class="panel">
      <p class="muted" style="margin-bottom:12px">Deadline o'tib puli kamaygan (yoki hisoblanmagan) videolar. Jamoa hali o'rganayotgani uchun — kerak bo'lsa pulini to'liq tiklang.</p>
      ${list && list.length ? `<div class="late-list">${rows}</div>` : emptyState('Kechikkan video yo\'q ✓')}
    </div>`;
  $$('.late-restore').forEach((b) => b.addEventListener('click', async () => {
    if (!confirm('Bu videoning to\'liq puli hisoblansinmi?')) return;
    b.disabled = true;
    const r = await api(`/api/videos/${b.dataset.id}/restore-pay`, { method: 'POST', body: '{}' });
    if (r && r.error) { b.disabled = false; toast('⚠️ ' + r.error); return; }
    toast(`💰 ${money(r.amount)} hisoblandi`); render();
  }));
}

// ============================================================
//  OYLIK ARXIV — har oyni muzlatib saqlash (CEO)
// ============================================================
const UZ_YM = (ym) => { const [y, m] = (ym || '').split('-'); return (UZ_MONTH_FULL[parseInt(m, 10) - 1] || m) + ' ' + y; };
function lastDayOfYm(ym) {
  if (!ym) return '';
  const [y, m] = ym.split('-').map((x) => parseInt(x, 10));
  const d = new Date(y, m, 0);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
function snapCard(s) {
  const isCeo = ME.role === 'ceo';
  return `<div class="stats-grid" style="margin-bottom:10px">
    ${statTile('📥', money(s.mediaIncome || 0), 'Media daromadi', 'blue')}
    ${statTile('🎥', money((s.studio || {}).net || 0), 'Studio sof', 'purple')}
    ${statTile('📤', money(s.payrollTotal || 0), 'Jamoa maoshi', 'orange')}
    ${statTile((s.companyNet || 0) >= 0 ? '📈' : '📉', money(s.companyNet || 0), 'Kompaniya sof', (s.companyNet || 0) >= 0 ? 'green' : 'red')}
  </div>
  <div class="panel"><h3>👥 Maoshlar</h3><div class="money-rows">
    ${(s.salaries || []).map((p) => `<div class="mrow"><span>${esc(p.name)}</span>
      <span style="display:flex;align-items:center;gap:8px">
        <b>${money(p.total)}</b> <span class="muted">· to'landi ${money(p.paid)} · qoldi ${money(p.remaining)}</span>
        ${isCeo && p.remaining > 0 ? `<button class="mini-btn green snap-pay" data-person="${esc(p.name)}" data-rem="${p.remaining}" data-ym="${esc(s.ym || '')}">💸</button>` : ''}
      </span></div>`).join('')}
  </div></div>
  <div class="panel"><h3>🎥 Kadr Studio</h3><div class="money-rows">
    <div class="mrow"><span>Tushum</span><b>${money((s.studio || {}).total || 0)}</b></div>
    <div class="mrow"><span>Operator puli</span><b style="color:var(--pink)">−${money((s.studio || {}).operatorPay || 0)}</b></div>
    <div class="mrow"><span>Xarajatlar</span><b style="color:var(--pink)">−${money((s.studio || {}).expenses || 0)}</b></div>
    <div class="mrow"><span>To'langan / Qarz</span><b>${money((s.studio || {}).paid || 0)} / <span style="color:var(--orange)">${money((s.studio || {}).debt || 0)}</span></b></div>
  </div></div>`;
}
function bindSnapCard() {
  $$('.snap-pay').forEach((b) => b.addEventListener('click', (e) => {
    e.stopPropagation();
    openTeamPayModal(b.dataset.person, parseInt(b.dataset.rem, 10) || 0, lastDayOfYm(b.dataset.ym), b.dataset.ym);
  }));
}
async function viewArchive() {
  const d = await api('/api/archives');
  DATA.archives = d;
  const cur = d.current || {};
  const archList = (d.archived || []).map((a) => `
    <div class="fin-month">
      <button class="fm-head arc-toggle" data-ym="${a.ym}">
        <span><b>${esc(UZ_YM(a.ym))}</b> <span class="muted">· ${a.by || ''} ${a.at ? '· ' + esc((a.at || '').slice(5, 16)) : ''}</span></span>
        <span><b style="color:${a.net >= 0 ? 'var(--green)' : 'var(--red)'}">${money(a.net)}</b> <span class="fm-caret">▸</span></span>
      </button>
      <div class="fm-body arc-body" data-body="${a.ym}" hidden><div class="muted" style="padding:8px">Yuklanmoqda...</div></div>
    </div>`).join('') || '<div class="muted">Hali arxivlangan oy yo\'q</div>';
  $('#content').innerHTML = `
    <div class="panel" style="margin-bottom:16px">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:12px">
        <div><b>📅 Joriy oy: ${esc(UZ_YM(cur.ym))}</b> <span class="pill ${d.currentArchived ? 'green' : 'orange'}">${d.currentArchived ? '✅ arxivlangan' : '⏳ jonli (hali muzlamagan)'}</span></div>
        <button class="btn-primary" id="arc_save">🗄 ${d.currentArchived ? 'Qayta arxivlash' : 'Oyni arxivlash (muzlatish)'}</button>
      </div>
      <p class="muted" style="margin-bottom:10px">Arxivlansa — shu oyning maoshi va moliyasi muzlaydi. Keyin ma'lumot o'zgarsa ham, arxiv o'zgarmaydi.</p>
      ${snapCard(cur)}
    </div>
    ${d.prevYm && !d.prevArchived ? `<div class="panel" style="margin-bottom:16px;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
      <div><b>⚠️ ${esc(UZ_YM(d.prevYm))}</b> <span class="pill orange">hali arxivlanmagan</span></div>
      <button class="btn-primary" id="arc_save_prev">🗄 ${esc(UZ_YM(d.prevYm))} oyini arxivlash</button>
    </div>` : ''}
    <div class="sec-label" style="margin-bottom:10px">🗄 Muzlatilgan oylar</div>
    <div class="fin-months">${archList}</div>
    <div class="sec-label" style="margin:16px 0 10px">📁 Loyiha davrlari (har yangilashda yopilgan)</div>
    <div class="panel" id="arc_periods"><div class="muted">Yuklanmoqda...</div></div>`;
  bindSnapCard();
  api('/api/project-periods').then((r) => {
    const el = $('#arc_periods');
    if (!el) return;
    if (!r || !r.periods) { el.innerHTML = '<div class="muted">Ko\'rib bo\'lmadi</div>'; return; }
    const groups = {};
    r.periods.forEach((x) => { const ym = (x.to || '').slice(0, 7); (groups[ym] = groups[ym] || []).push(x); });
    const yms = Object.keys(groups).sort().reverse();
    el.innerHTML = yms.length ? yms.map((ym) => `<div style="margin-bottom:10px"><b>${esc(UZ_YM(ym))}</b> <span class="muted">· ${groups[ym].length} ta davr</span>${periodsHtml(groups[ym], true)}</div>`).join('') : '<div class="muted">Hali yopilgan davr yo\'q</div>';
  }).catch(() => {});
  $('#arc_save').addEventListener('click', async () => {
    if (!confirm(`${UZ_YM(cur.ym)} oyini arxivlaysizmi? (hozirgi holat muzlatiladi)`)) return;
    const r = await api('/api/archive', { method: 'POST', body: '{}' });
    if (r && r.error) { toast('⚠️ ' + r.error); return; }
    toast('🗄 Oy arxivlandi'); render();
  });
  const arcPrev = $('#arc_save_prev');
  if (arcPrev) arcPrev.addEventListener('click', async () => {
    if (!confirm(`${UZ_YM(d.prevYm)} oyini arxivlaysizmi? (oyning oxirgi holati muzlatiladi)`)) return;
    const r = await api('/api/archive', { method: 'POST', body: JSON.stringify({ ym: d.prevYm }) });
    if (r && r.error) { toast('⚠️ ' + r.error); return; }
    toast('🗄 Oy arxivlandi'); render();
  });
  $$('.arc-toggle').forEach((btn) => btn.addEventListener('click', async () => {
    const body = $(`.arc-body[data-body="${btn.dataset.ym}"]`);
    if (!body) return;
    body.hidden = !body.hidden;
    btn.classList.toggle('open', !body.hidden);
    if (!body.hidden && !body.dataset.loaded) {
      const snap = await api('/api/archive?ym=' + btn.dataset.ym);
      body.dataset.loaded = '1';
      body.innerHTML = snap.error ? `<div class="muted" style="padding:8px">${esc(snap.error)}</div>` : snapCard(snap);
      bindSnapCard();
    }
  }));
}

// ============================================================
//  TO'LOVLAR — kelib tushgan pullar shaffofligi (CEO)
// ============================================================
async function viewIncome() {
  const d = await api('/api/income-ledger');
  DATA.income = d;
  const SRC = { studio: '🎥 Kadr Studio', client: '📁 Mijoz to\'lovi' };
  const rows = (d.rows || []).map((r) => `
    <div class="inc-row">
      <div class="inc-main">
        <div class="inc-src">${SRC[r.source_type] || r.source_type} · <b>${esc(r.source_label) || '—'}</b></div>
        <div class="inc-sub">📅 ${fmtDate(r.pdate)}${r.note ? ' · ' + esc(r.note) : ''} · 👮 ${esc(r.created_by || '')}</div>
      </div>
      <div class="inc-meta">
        <span class="pill ${r.method === 'plastik' ? 'blue' : 'green'}">${r.method === 'plastik' ? '💳 Plastik' : '💵 Naqt'}</span>
        <span class="inc-recv">${esc(r.received_by)}</span>
        <b>${money(r.amount)}</b>
      </div>
    </div>`).join('') || emptyState('Hali to\'lov qayd etilmagan');
  const recv = (d.receivers || []).map((n) => `${statTile('👤', money((d.byReceiver || {})[n] || 0), n + ' (bu oy)', 'blue')}`).join('');
  const meth = `${statTile('💵', money((d.byMethod || {}).naqt || 0), 'Naqt (bu oy)', 'green')}${statTile('💳', money((d.byMethod || {}).plastik || 0), 'Plastik (bu oy)', 'purple')}`;
  $('#content').innerHTML = `
    <div class="sec-label" style="margin-bottom:10px">💳 Bu oy kelib tushgan: ${money(d.monthTotal || 0)}</div>
    <div class="stats-grid" style="margin-bottom:14px">${recv}${meth}</div>
    <div class="panel"><h3>🧾 Barcha to'lovlar (kim qabul qildi · usul)</h3>
      <div class="inc-list">${rows}</div></div>`;
}

// ============================================================
//  REYTING + TREND (leaderboard)
// ============================================================
const UZ_MONTHS_FULL = ['Yan', 'Fev', 'Mar', 'Apr', 'May', 'Iyn', 'Iyl', 'Avg', 'Sen', 'Okt', 'Noy', 'Dek'];
function medal(i) { return ['🥇', '🥈', '🥉'][i] || `<span class="lb-num">${i + 1}</span>`; }

function lbRows(list, valFn, subFn) {
  if (!list.length || list.every((x) => (x.month || 0) === 0 && (x.allTime || 0) === 0))
    return emptyState('Bu oy uchun ma\'lumot yo\'q');
  return list.map((x, i) => `<div class="lb-row${i === 0 && (x.month || 0) > 0 ? ' lb-top' : ''}">
    <div class="lb-rank">${medal(i)}</div>
    <div class="lb-name">${esc(x.name)}${subFn ? `<span class="lb-sub">${subFn(x)}</span>` : ''}</div>
    <div class="lb-val">${valFn(x)}</div></div>`).join('');
}

async function viewLeaderboard() {
  const d = await api('/api/leaderboard');
  DATA.leaderboard = d;
  const trend = d.trend || [];
  const max = Math.max(1, ...trend.map((t) => Math.max(t.accepted || 0, t.posted || 0)));
  const bars = trend.map((t) => {
    const mIdx = parseInt(t.ym.slice(5, 7), 10) - 1;
    const ah = Math.round((t.accepted || 0) / max * 100);
    const ph = Math.round((t.posted || 0) / max * 100);
    return `<div class="tr-col">
      <div class="tr-bars">
        <div class="tr-bar acc" style="height:${ah}%" title="Qabul: ${t.accepted}"><span>${t.accepted || ''}</span></div>
        <div class="tr-bar post" style="height:${ph}%" title="Joylandi: ${t.posted}"></div>
      </div>
      <div class="tr-lbl">${UZ_MONTHS_FULL[mIdx]}</div></div>`;
  }).join('');

  $('#content').innerHTML = `
    <div class="panel">
      <h3>📊 Oylik trend — qabul qilingan videolar (oxirgi 6 oy)</h3>
      <div class="trend-chart">${bars}</div>
      <div class="tr-legend"><span><i class="dot acc"></i> Qabul qilingan</span><span><i class="dot post"></i> Joylangan</span></div>
    </div>
    <div class="lb-grid">
      <div class="panel"><h3>🎬 Montajchilar (bu oy)</h3><div class="lb-list">
        ${lbRows(d.montaj || [], (x) => `<b>${x.month}</b> ta`, (x) => `${x.rankIcon || ''} ${x.rankLabel || ''} · jami ${x.allTime}`)}
      </div></div>
      <div class="panel"><h3>✍️ Ssenaristlar (bu oy)</h3><div class="lb-list">
        ${lbRows(d.scenarists || [], (x) => `<b>${x.month}</b> ta`)}
      </div></div>
      <div class="panel"><h3>📹 Operatorlar (bu oy)</h3><div class="lb-list">
        ${lbRows(d.operators || [], (x) => `<b>${x.month}</b> ta`)}
      </div></div>
      <div class="panel"><h3>🎯 Davomat (bu oy)</h3><div class="lb-list">
        ${(d.attendance || []).map((x, i) => `<div class="lb-row${i === 0 && x.pct === 100 ? ' lb-top' : ''}">
          <div class="lb-rank">${medal(i)}</div>
          <div class="lb-name">${esc(x.name)}<span class="lb-sub">${x.onTimeDays} vaqtida · ${x.lateDays} kech · ${x.absentDays} kelmadi</span></div>
          <div class="lb-val"><b>${x.pct}%</b></div></div>`).join('') || emptyState('Ma\'lumot yo\'q')}
      </div></div>
    </div>`;
}

// ============================================================
//  SYOMKA SOATLARI (studio + media — soat/vaqt/kim/xona)
// ============================================================
let SHOOTSTAT_YM = null;
async function viewShootStats() {
  if (!SHOOTSTAT_YM) { const t = new Date(); SHOOTSTAT_YM = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, '0')}`; }
  const d = await api('/api/shoot-stats?ym=' + SHOOTSTAT_YM);
  SHOOTSTAT_YM = d.month;
  const rooms = d.rooms || {};
  const [y, m] = d.month.split('-').map(Number);
  const canNext = d.month < d.current;
  const byOp = (d.byOperator || []).map((o) => `<div class="mrow"><span>👤 <b>${esc(o.name)}</b> <span class="muted">· ${o.count} syomka</span></span><b>${o.hours} soat</b></div>`).join('') || '<div class="muted">Ma\'lumot yo\'q</div>';
  const items = (d.items || []).map((x) => `<div class="ss-item">
      <span class="ss-when">${fmtDate(x.date)} · ${esc(x.start)}–${esc(x.end)}</span>
      <span class="ss-mid">${x.source === 'studio' ? '🎥 ' + (rooms[x.room] ? esc(rooms[x.room].label) : 'Studio') : '📹 Kadr Media'} · ${esc(SHOOT_TYPE_LABEL[x.shoot_type] || x.shoot_type || '')}${x.who ? ' · ' + esc(x.who) : ''}${x.operator && x.operator !== '—' ? ' · 👤 ' + esc(x.operator) : ''}</span>
      <b class="ss-h">${x.hours} soat</b></div>`).join('') || '<div class="muted" style="padding:10px">Bu oyда syomka yo\'q</div>';
  $('#content').innerHTML = `
    <div class="ss-nav">
      <button class="btn-ghost" data-ssm="prev">‹ Oldingi</button>
      <b>${UZ_MONTH_FULL[m - 1]} ${y}${d.isPast ? ' · arxiv' : ''}</b>
      <button class="btn-ghost" data-ssm="next"${canNext ? '' : ' disabled'}>Keyingi ›</button>
    </div>
    <div class="stats-grid">
      ${statTile('⏱', d.totalHours + ' soat', 'Jami syomka soati', 'blue')}
      ${statTile('🎥', d.studioHours + ' soat', 'Kadr Studio', 'purple')}
      ${statTile('📹', d.mediaHours + ' soat', 'Kadr Media', 'green')}
      ${statTile('📊', d.count, 'Jami syomkalar', 'orange')}
    </div>
    <div class="panel"><h3>👥 Operator bo'yicha (soat)</h3><div class="money-rows">${byOp}</div></div>
    <div class="panel"><h3>📋 Barcha syomkalar (${d.count})</h3><div class="ss-list">${items}</div></div>`;
  $$('[data-ssm]').forEach((b) => b.addEventListener('click', () => {
    if (b.disabled) return;
    let [yy, mm] = SHOOTSTAT_YM.split('-').map(Number);
    if (b.dataset.ssm === 'prev') { mm--; if (mm < 1) { mm = 12; yy--; } } else { mm++; if (mm > 12) { mm = 1; yy++; } }
    SHOOTSTAT_YM = `${yy}-${String(mm).padStart(2, '0')}`; render();
  }));
}

// ============================================================
//  TEAM (workload)
// ============================================================
async function viewTeam() {
  const stats = await api('/api/stats');
  const max = Math.max(...stats.workload.map((w) => w.total), 1);
  $('#content').innerHTML = `<div class="team-grid">${stats.workload.map((w) => `
    <div class="team-card"><div class="team-head"><div class="team-av" style="background:${colorFor(w.name)}">${initials(w.name)}</div>
      <div><div class="team-name">${esc(w.name)}</div><div class="team-role">Loyiha rahbari</div></div></div>
      <div class="wl-bars"><div><div class="wl-row"><span class="lbl">Jami loyiha</span><span class="val">${w.total}</span></div>
        <div class="wl-meter"><div class="wl-meter-fill" style="width:${Math.round(w.total / max * 100)}%;background:${colorFor(w.name)}"></div></div></div>
        <div class="wl-row"><span class="lbl">Faol</span><span class="val" style="color:var(--blue)">${w.active}</span></div>
        <div class="wl-row"><span class="lbl">Kechikkan</span><span class="val" style="color:var(--red)">${w.overdue}</span></div>
        <div class="wl-row"><span class="lbl">Xavf ostida</span><span class="val" style="color:var(--orange)">${w.atRisk}</span></div></div>
    </div>`).join('')}</div>`;
}

// ============================================================
//  AUDIT
// ============================================================
// ============================================================
//  MIJOZ OYLIK HISOBOTI — kelishuv vs qilingan ish
// ============================================================
let REP_YM = '';
let REP_CLIENT = '';
const REP_YELLOW = '#F5B301', REP_GREEN = '#22C55E', REP_GRAY = '#E3DED5';

const fmtNum = (n) => String(Math.abs(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const fmtGrowth = (n) => (n > 0 ? '+' : n < 0 ? '−' : '') + fmtNum(n);

function followersFormHTML(r) {
  const rows = (r.followers || []).map((f) => `
    <div class="fol-row" data-platform="${f.platform}">
      <b class="fol-name">${esc(f.label)}</b>
      <label>Oy boshida<input class="rep-input fol-start" type="number" inputmode="numeric" min="0" value="${f.start === null ? '' : f.start}" ${f.startLocked ? 'disabled title="O\'tgan oy oxiridagi sondan olinadi"' : ''} /></label>
      <label>Oy oxirida<input class="rep-input fol-end" type="number" inputmode="numeric" min="0" value="${f.end === null ? '' : f.end}" /></label>
      <span class="fol-growth" style="color:${f.growth > 0 ? REP_GREEN : 'inherit'}">${f.growth === null ? '<span class="muted">—</span>' : `<b>${fmtGrowth(f.growth)}</b>`}</span>
    </div>
    ${f.history.length > 1 ? `<div class="muted fol-hist">${f.history.map((h) => `${esc(UZ_YM(h.ym).split(' ')[0])}: <b>${fmtGrowth(h.growth)}</b>`).join(' · ')}</div>` : ''}`).join('');
  return `<div class="sec-label" style="margin:18px 0 4px">📈 Obunachilar (shu oyda qancha obunachi keldi)</div>
    <p class="muted" style="margin-bottom:6px">Oy oxiridagi obunachilar sonini yozing. Birinchi marta «Oy boshida»gi sonni ham yozing, keyingi oylarda u o'tgan oy oxiridan o'zi olinadi. Mijozda yo'q tarmoqni bo'sh qoldiring.</p>
    <div>${rows}</div>`;
}

function repBarHTML(i) {
  const max = Math.max(i.target, i.done, 1);
  const inPlan = Math.min(i.done, i.target);
  const w1 = (inPlan / max * 100).toFixed(1);
  const w2 = (i.extra / max * 100).toFixed(1);
  const tick = (i.target / max * 100).toFixed(1);
  return `<div class="rep-bar"><div class="rep-fill" style="width:${w1}%;background:${REP_YELLOW}"></div>`
    + `<div class="rep-fill" style="left:${w1}%;width:${w2}%;background:${REP_GREEN}"></div>`
    + (i.extra > 0 ? `<div class="rep-tick" style="left:${tick}%"></div>` : '') + `</div>`;
}

async function viewReports() {
  const ym = REP_YM || new Date().toISOString().slice(0, 7);
  if (REP_CLIENT) return viewReportClient(ym);
  const d = await api('/api/reports/overview?ym=' + ym);
  if (d.error) { $('#content').innerHTML = emptyState(d.error); return; }
  const isCeo = ME.role === 'ceo';
  const cards = d.clients.map((c) => c.hasAgreement ? `
    <div class="team-card rep-card" data-client="${esc(c.client)}" style="cursor:pointer">
      <div class="team-name">${esc(c.client)}</div>
      ${c.clientName ? `<div class="muted" style="font-size:12px">📁 ${esc(c.clientName)}</div>` : ''}
      <div class="rep-bar" style="margin:10px 0 6px"><div class="rep-fill" style="width:${Math.min(c.planPct, 100)}%;background:${REP_YELLOW}"></div></div>
      <div class="mrow"><span>Reja bajarilishi</span><b>${c.totalDone} / ${c.totalTarget} · ${c.planPct}%</b></div>
      ${c.totalExtra ? `<div class="mrow"><span style="color:${REP_GREEN}">Ortiqcha ish</span><b style="color:${REP_GREEN}">+${c.totalExtra}</b></div>` : ''}
      ${c.totalShort ? `<div class="mrow"><span class="muted">Qolgan (keyingi oyga ko'chadi)</span><b>${c.totalShort}</b></div>` : ''}
      ${c.followersGrowth !== null && c.followersGrowth !== undefined ? `<div class="mrow"><span>👥 Obunachi o'sishi</span><b style="color:${c.followersGrowth > 0 ? REP_GREEN : 'inherit'}">${fmtGrowth(c.followersGrowth)}</b></div>` : ''}
      ${c.behind && c.behind.length ? `<div class="pc-problem soft" style="margin-top:8px">⚠️ Orqada: ${esc(c.behind.join(', '))}</div>` : ''}
    </div>` : `
    <div class="team-card rep-card" data-client="${esc(c.client)}" style="cursor:pointer;opacity:.75">
      <div class="team-name">${esc(c.client)}</div>
      ${c.clientName ? `<div class="muted" style="font-size:12px">📁 ${esc(c.clientName)}</div>` : ''}
      <div class="muted" style="margin:8px 0">Kelishuv kiritilmagan</div>
      ${c.followersGrowth !== null && c.followersGrowth !== undefined ? `<div class="mrow"><span>👥 Obunachi o'sishi</span><b style="color:${c.followersGrowth > 0 ? REP_GREEN : 'inherit'}">${fmtGrowth(c.followersGrowth)}</b></div>` : ''}
      ${isCeo ? `<button class="btn-ghost sm rep-setup" data-client="${esc(c.client)}">⚙️ Kelishuvni kiritish</button>` : ''}
    </div>`).join('');
  $('#content').innerHTML = `
    <div class="panel" style="margin-bottom:16px">
      <div class="field-row" style="align-items:end">
        <div class="field" style="margin:0;max-width:200px"><label>Oy</label><input id="rep_ym" type="month" value="${esc(ym)}" /></div>
        ${isCeo ? `<button class="btn-ghost" id="rep_new" style="max-width:220px">➕ Yangi kelishuv</button>` : ''}
      </div>
      <p class="muted" style="margin-top:8px">Sariq — kelishuv bo'yicha bajarilgani, yashil — kelishuvdan ortiqcha. Bajarilmagan ish keyingi oyga ko'chadi.</p>
    </div>
    <div class="cards-grid">${cards || emptyState('Mijozlar yo\'q')}</div>`;
  $('#rep_ym').addEventListener('change', (e) => { REP_YM = e.target.value; render(); });
  $$('.rep-card').forEach((el) => el.addEventListener('click', () => { REP_CLIENT = el.dataset.client; render(); }));
  $$('.rep-setup').forEach((b) => b.addEventListener('click', (e) => { e.stopPropagation(); openAgreementModal(b.dataset.client); }));
  const nb = $('#rep_new');
  if (nb) nb.addEventListener('click', () => openAgreementModal(''));
}

async function viewReportClient(ym) {
  const r = await api('/api/reports/month?client=' + encodeURIComponent(REP_CLIENT) + '&ym=' + ym);
  if (r.error) { $('#content').innerHTML = emptyState(r.error); return; }
  const isCeo = ME.role === 'ceo';
  const all = [...r.items, ...(r.unplanned || [])];
  const formRows = all.map((i) => `
    <div class="rep-row">
      <div class="rep-head"><b>${esc(i.label)}${(i.unplanned || (i.plan === 0 && !i.carry)) ? ' <span class="muted" style="font-weight:400">(kelishuvda yo\'q)</span>' : ''}</b>
        <span class="muted">reja: ${i.plan || 0}${i.carry ? ` + o'tgan oydan ${i.carry}` : ''}</span></div>
      ${(i.target > 0 || i.done > 0) ? repBarHTML(i) : ''}
      <div class="rep-foot" style="margin-top:6px">
        <span>${i.extra ? `<b style="color:${REP_GREEN}">+${i.extra} ortiqcha</b>` : (i.short ? `<span class="muted">qoldi ${i.short} — keyingi oyga ko'chadi</span>` : '')}</span>
        <label style="display:flex;align-items:center;gap:6px">Shu oy qilindi:
          <input class="rep-input" type="number" inputmode="numeric" min="0" data-id="${i.id}" value="${i.manual || 0}" style="width:80px" />${i.source ? `<span class="muted">+ avto ${i.auto}</span>` : ''}</label>
      </div>
    </div>`).join('');
  $('#content').innerHTML = `
    <div class="panel" style="margin-bottom:16px;max-width:640px">
      <div class="field-row" style="align-items:center">
        <button class="btn-ghost sm" id="rep_back" style="max-width:120px">← Orqaga</button>
        <div style="flex:1"><b style="font-size:18px">${esc(r.client)}</b><div class="muted">${esc(UZ_YM(ym))}</div></div>
      </div>
      <div class="stats-grid" style="margin-top:12px">
        ${statTile('🎯', r.planPct + '%', 'Reja bajarilishi', 'orange')}
        ${statTile('✅', r.totalExtra ? '+' + r.totalExtra : '0', 'Ortiqcha ish', 'green')}
        ${statTile('⏳', r.totalShort, 'Keyingi oyga ko\'chadi', 'purple')}
      </div>
      <div class="sec-label" style="margin:14px 0 4px">✏️ Shu oyda nima qancha qilindi</div>
      <p class="muted" style="margin-bottom:6px">Har ish turi uchun shu oyda <b>jami</b> nechta ish qilinganini yozing, so'ng «Saqlash»ni bosing. Hisobot avtomatik yangilanadi.</p>
      <div>${formRows || emptyState('Kelishuv kiritilmagan' + (isCeo ? '' : ' — CEO kiritishi kerak'))}</div>
      ${followersFormHTML(r)}
      <div class="field-row" style="margin-top:12px;gap:8px;flex-wrap:wrap">
        <button class="btn-save" id="rep_save">💾 Saqlash</button>
        <button class="btn-ghost" id="rep_dl">📥 Rasm yuklab olish</button>
        <button class="btn-primary" id="rep_send">📤 Guruhga yuborish</button>
        ${isCeo ? `<button class="btn-ghost" id="rep_edit">⚙️ Kelishuv</button>` : ''}
      </div>
    </div>`;
  $('#rep_back').addEventListener('click', () => { REP_CLIENT = ''; render(); });
  const sv = $('#rep_save');
  if (sv) sv.addEventListener('click', async () => {
    sv.disabled = true;
    const values = $$('.rep-input[data-id]').map((el) => ({ item_id: parseInt(el.dataset.id, 10), qty: Math.max(parseInt(el.value || '0', 10) || 0, 0) }));
    const followers = $$('.fol-row').map((row) => ({ platform: row.dataset.platform,
      start: row.querySelector('.fol-start').value, end: row.querySelector('.fol-end').value }));
    let x = await api('/api/reports/followers', { method: 'POST', body: JSON.stringify({ client: r.client, ym, values: followers }) });
    if (!(x && x.error) && values.length) x = await api('/api/reports/done', { method: 'POST', body: JSON.stringify({ client: r.client, ym, values }) });
    sv.disabled = false;
    if (x && x.error) { toast('⚠️ ' + x.error); return; }
    toast('✅ Saqlandi'); render();
  });
  $('#rep_dl').addEventListener('click', () => {
    const cv = drawReportCanvas(r);
    const a = document.createElement('a');
    a.href = cv.toDataURL('image/png');
    a.download = `hisobot-${r.client.replace(/[^a-zA-Z0-9]+/g, '_')}-${ym}.png`;
    a.click();
  });
  const sb = $('#rep_send');
  if (sb) sb.addEventListener('click', async () => {
    if (!confirm(`${r.client} hisobotini jamoa guruhiga rasm qilib yuboraylikmi?`)) return;
    sb.disabled = true;
    const cv = drawReportCanvas(r);
    const res = await api('/api/reports/send-image', { method: 'POST', body: JSON.stringify({ client: r.client, ym: UZ_YM(ym), image: cv.toDataURL('image/jpeg', 0.92) }) });
    sb.disabled = false;
    if (res && res.error) { toast('⚠️ ' + res.error); return; }
    toast('📤 Guruhga yuborildi');
  });
  const eb = $('#rep_edit');
  if (eb) eb.addEventListener('click', () => openAgreementModal(r.client));
}

async function openAgreementModal(client) {
  const meta = await api('/api/reports/overview');
  const kinds = meta.kinds || [], sources = meta.sources || {};
  const existing = client ? (await api('/api/reports/agreement?client=' + encodeURIComponent(client))).items || [] : [];
    const rowHTML = (it) => `
    <div class="ag-row" data-id="${it.id || ''}">
      <select class="ag-kind">${kinds.map(([k, l]) => `<option value="${k}" ${it.kind === k ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select>
      <input class="ag-label" type="text" value="${esc(it.label || '')}" placeholder="Nomi (masalan: Reels video)" />
      <input class="ag-qty" type="number" inputmode="numeric" min="0" value="${it.qty === undefined ? '' : it.qty}" placeholder="Soni" title="Oylik son. 0 = kelishuvda yo'q (qilinsa ortiqcha bo'lib chiqadi)" />
      <select class="ag-src">${Object.entries(sources).map(([k, l]) => `<option value="${k}" ${(it.source || '') === k ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select>
      <button class="mini-btn red ag-rm" type="button">✕</button>
    </div>`;
  openModal(client ? '⚙️ Kelishuv — ' + client : '➕ Yangi kelishuv', `
    <div class="field"><label>Loyiha («Loyihalar» bo'limidagi nom)</label>
      ${client ? `<input id="ag_client" type="text" value="${esc(client)}" readonly />`
        : `<select id="ag_client"><option value="">— loyihani tanlang —</option>${(meta.clients || []).filter((c) => !c.hasAgreement).map((c) => `<option value="${esc(c.client)}">${esc(c.client)}${c.clientName ? ' · ' + esc(c.clientName) : ''}</option>`).join('')}</select>`}</div>
    <p class="muted" style="margin-bottom:8px">Har oy loyiha bo'yicha qilinadigan ishlar va oylik soni (kelishuv). Kelishuvda bo'lmagan ish uchun <b>0</b> yozing yoki bo'sh qoldiring: hisobotda ko'rinmaydi, lekin qilinsa «ortiqcha» (yashil) bo'lib chiqadi. Loyiha rahbarlari har oy shu ro'yxat bo'yicha nima qancha qilinganini kiritadi.</p>
    <div id="ag_rows">${(existing.length ? existing : [
      { kind: 'reels', label: 'Reels video' }, { kind: 'podcast', label: 'Podcast' }, { kind: 'youtube', label: 'YouTube video' },
      { kind: 'karusel', label: 'Karusel post' }, { kind: 'story', label: 'Stories' }, { kind: 'ssenariy', label: 'Ssenariy' },
    ]).map(rowHTML).join('')}</div>
    <button class="btn-ghost sm" id="ag_add" type="button">+ Ish turi qo'shish</button>
    <button class="btn-save" id="ag_save" style="margin-top:12px">💾 Saqlash</button>`, () => {
    const bind = () => $$('.ag-rm').forEach((b) => { b.onclick = () => b.closest('.ag-row').remove(); });
    // tur tanlanganda nom bo'sh bo'lsa avtomatik to'ldiriladi
    const bindKind = () => $$('.ag-kind').forEach((s) => { s.onchange = () => {
      const lab = s.closest('.ag-row').querySelector('.ag-label');
      if (!lab.value.trim()) lab.value = (kinds.find(([k]) => k === s.value) || [, ''])[1];
    }; });
    bind(); bindKind();
    $('#ag_add').onclick = () => { $('#ag_rows').insertAdjacentHTML('beforeend', rowHTML({})); bind(); bindKind(); };
    $('#ag_save').onclick = async () => {
      const cl = $('#ag_client').value.trim();
      if (!cl) { toast('Loyihani tanlang'); return; }
      const items = $$('.ag-row').map((r) => ({
        id: r.dataset.id ? parseInt(r.dataset.id, 10) : null,
        kind: r.querySelector('.ag-kind').value, label: r.querySelector('.ag-label').value.trim(),
        qty: Math.max(parseInt(r.querySelector('.ag-qty').value || '0', 10) || 0, 0), source: r.querySelector('.ag-src').value,
      })).filter((i) => i.label);
      if (!items.length) { toast('Kamida bitta ish turini kiriting'); return; }
      const x = await api('/api/reports/agreement', { method: 'POST', body: JSON.stringify({ client: cl, items }) });
      if (x && x.error) { toast('⚠️ ' + x.error); return; }
      closeModal(); toast('✅ Kelishuv saqlandi'); if (VIEW === 'reports') REP_CLIENT = cl; render();
    };
  });
}

function drawReportCanvas(r) {
  const W = 1080, PAD = 56;
  const FONT = '-apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';
  const BG = '#0E1117', CARD = '#171B24', TRACK = '#2A3040', MUTED = '#8B93A7';
  const GREEN = '#22C55E', GREEN2 = '#4ADE80', YEL = REP_YELLOW;
  const rows = r.items;
  const hasExtra = r.totalExtra > 0;
  const fol = (r.followers || []).filter((f) => f.growth !== null);
  const folHist = fol.slice().sort((a, b) => b.history.length - a.history.length)[0];
  const showHist = !!(folHist && folHist.history.length > 1);
  const folH = fol.length ? 100 + fol.length * 124 + (showHist ? 270 : 0) : 0;
  const folUp = fol.some((f) => f.growth > 0);
  const rowH = 176, gap = 18, heroH = rows.length ? (hasExtra ? 380 : 290) : 0;
  const H = 190 + 24 + (heroH ? heroH + 36 : 0) + rows.length * (rowH + gap) + (folH ? folH + gap : 0) + 150;
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const g = cv.getContext('2d');
  g.fillStyle = BG; g.fillRect(0, 0, W, H);

  // ---- sarlavha
  g.fillStyle = '#090B10'; g.fillRect(0, 0, W, 190);
  g.fillStyle = '#fff'; g.font = `800 28px ${FONT}`; g.fillText('KADR MEDIA', PAD, 64);
  g.fillStyle = MUTED; g.font = `500 24px ${FONT}`; g.fillText('Oylik ish hisoboti', PAD, 98);
  g.textAlign = 'right'; g.fillStyle = YEL; g.font = `700 30px ${FONT}`; g.fillText(UZ_YM(r.ym), W - PAD, 64); g.textAlign = 'left';
  g.fillStyle = '#fff'; g.font = `800 50px ${FONT}`;
  let t = r.client; while (g.measureText(t).width > W - 2 * PAD && t.length > 4) t = t.slice(0, -2);
  g.fillText(t === r.client ? t : t + '…', PAD, 158);

  // ---- asosiy blok (hero)
  let y = 190 + 24;
  const hx = PAD, hw = W - 2 * PAD;
  if (!rows.length) {
    /* kelishuv yo'q — faqat obunachilar bloki chiziladi */
  } else if (hasExtra) {
    const gr = g.createLinearGradient(hx, y, hx + hw, y + heroH);
    gr.addColorStop(0, '#0B6B35'); gr.addColorStop(1, '#22C55E');
    g.fillStyle = gr; roundRect(g, hx, y, hw, heroH, 36); g.fill();
    // bayram nuqtalari (har safar bir xil)
    let seed = 7; const rnd = () => { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };
    for (let k = 0; k < 46; k++) {
      const px = hx + 20 + rnd() * (hw - 40), py = y + 16 + rnd() * (heroH - 32), rr = 3 + rnd() * 7;
      g.globalAlpha = 0.18 + rnd() * 0.3; g.fillStyle = rnd() > 0.5 ? '#FFF6B0' : '#fff';
      g.beginPath(); g.arc(px, py, rr, 0, Math.PI * 2); g.fill();
    }
    g.globalAlpha = 1;
    g.fillStyle = '#fff'; g.font = `900 210px ${FONT}`;
    g.shadowColor = 'rgba(0,0,0,.25)'; g.shadowBlur = 18;
    g.fillText('+' + r.totalExtra, hx + 44, y + 232); g.shadowBlur = 0;
    const bw = g.measureText('+' + r.totalExtra).width;
    g.fillStyle = '#fff'; g.font = `800 44px ${FONT}`; g.fillText('TA ORTIQCHA ISH', hx + 44 + bw + 28, y + 150);
    g.fillStyle = 'rgba(255,255,255,.92)'; g.font = `500 28px ${FONT}`;
    g.fillText('kelishuvdan tashqari, sizga sovg\'a 🎁', hx + 44 + bw + 28, y + 196);
    g.fillStyle = 'rgba(0,0,0,.22)'; roundRect(g, hx + 28, y + heroH - 104, hw - 56, 72, 20); g.fill();
    g.fillStyle = '#fff'; g.font = `700 32px ${FONT}`;
    const pctAll = r.totalTarget ? Math.round(r.totalDone / r.totalTarget * 100) : 0;
    g.fillText(`Kelishuv: ${r.totalTarget} ta`, hx + 52, y + heroH - 56);
    g.textAlign = 'center'; g.fillText(`Biz qildik: ${r.totalDone} ta`, hx + hw / 2 + 40, y + heroH - 56);
    g.textAlign = 'right'; g.fillStyle = '#FFF6B0'; g.fillText(r.totalTarget ? `${pctAll}%` : '', hx + hw - 52, y + heroH - 56); g.textAlign = 'left';
  } else {
    g.fillStyle = CARD; roundRect(g, hx, y, hw, heroH, 36); g.fill();
    g.fillStyle = YEL; g.font = `900 170px ${FONT}`; g.fillText(r.planPct + '%', hx + 44, y + 190);
    g.fillStyle = '#fff'; g.font = `800 40px ${FONT}`; g.fillText('kelishuv bajarildi', hx + 44, y + 244);
  }
  if (heroH) y += heroH + 36;

  // ---- ish turlari
  rows.forEach((i) => {
    g.fillStyle = CARD; roundRect(g, hx, y, hw, rowH, 28); g.fill();
    const ix = hx + 30, iw = hw - 60;
    g.fillStyle = '#fff'; g.font = `700 36px ${FONT}`;
    let lb = i.label; while (g.measureText(lb).width > iw * 0.55 && lb.length > 4) lb = lb.slice(0, -2);
    const lbText = lb === i.label ? lb : lb + '…';
    g.fillText(lbText, ix, y + 58);
    const lbW = g.measureText(lbText).width;
    // raqamlar (o'ngda)
    g.textAlign = 'right';
    g.fillStyle = MUTED; g.font = `600 30px ${FONT}`;
    const tgt = i.unplanned ? '' : ` / ${i.target}`;
    g.fillText(tgt, ix + iw, y + 60);
    const tw = g.measureText(tgt).width;
    g.fillStyle = i.extra ? GREEN2 : '#fff'; g.font = `900 64px ${FONT}`;
    g.fillText(String(i.done), ix + iw - tw, y + 66);
    g.textAlign = 'left';
    // chiziq
    const bx = ix, by = y + 92, bw2 = iw, bh = 34;
    const max = Math.max(i.target, i.done, 1);
    g.fillStyle = TRACK; roundRect(g, bx, by, bw2, bh, 17); g.fill();
    const w1 = bw2 * Math.min(i.done, i.target) / max;
    if (w1 > 0) {
      const yg = g.createLinearGradient(bx, 0, bx + w1, 0); yg.addColorStop(0, '#F5B301'); yg.addColorStop(1, '#FFD34D');
      g.fillStyle = yg; roundRect(g, bx, by, Math.max(w1, 18), bh, 17); g.fill();
    }
    if (i.extra > 0) {
      const w2 = Math.min(bw2 * i.extra / max, bw2 - w1);
      g.save(); g.shadowColor = GREEN; g.shadowBlur = 26;
      g.fillStyle = GREEN; roundRect(g, bx + w1 - (w1 > 0 ? 17 : 0), by, w2 + (w1 > 0 ? 17 : 0), bh, 17); g.fill(); g.restore();
      // sariq qism ustini qayta chizamiz (yashil uchi unga kirmasin)
      if (w1 > 0) {
        const yg = g.createLinearGradient(bx, 0, bx + w1, 0); yg.addColorStop(0, '#F5B301'); yg.addColorStop(1, '#FFD34D');
        g.fillStyle = yg; roundRect(g, bx, by, w1, bh, 17); g.fill();
        g.fillRect(bx + w1 - 17, by, 17, bh);
      }
      if (i.target > 0) {
        const tx = bx + bw2 * i.target / max;
        g.fillStyle = '#fff'; g.fillRect(tx - 2, by - 8, 4, bh + 16);
        g.font = `600 22px ${FONT}`; g.fillStyle = MUTED; g.textAlign = 'center';
        g.fillText(`kelishuv ${i.target}`, Math.min(Math.max(tx, bx + 60), bx + bw2 - 60), y + rowH - 20); g.textAlign = 'left';
      }
      // sovg'a belgisi (sarlavha yonida)
      const label = i.unplanned ? '🎁 kelishuvda yo\'q edi' : `🎁 +${i.extra} ortiqcha`;
      g.font = `800 26px ${FONT}`;
      const pw = g.measureText(label).width + 32;
      const px = Math.min(ix + lbW + 22, ix + iw * 0.62 - pw);
      g.fillStyle = GREEN2; roundRect(g, px, y + 24, pw, 42, 21); g.fill();
      g.fillStyle = '#052E16'; g.fillText(label, px + 16, y + 53);
    } else {
      g.font = `600 26px ${FONT}`;
      if (i.short > 0) { g.fillStyle = MUTED; g.fillText(`qoldi ${i.short} — keyingi oyga ko'chadi`, ix, y + rowH - 22); }
      else { g.fillStyle = GREEN2; g.fillText('✓ kelishuv to\'liq bajarildi', ix, y + rowH - 22); }
    }
    if (i.carry && i.extra <= 0) { g.textAlign = 'right'; g.fillStyle = MUTED; g.font = `500 24px ${FONT}`; g.fillText(`o'tgan oydan +${i.carry}`, ix + iw, y + rowH - 22); g.textAlign = 'left'; }
    y += rowH + gap;
  });

  // ---- obunachilar o'sishi
  if (folH) {
    g.fillStyle = CARD; roundRect(g, hx, y, hw, folH, 28); g.fill();
    const ix = hx + 30, iw = hw - 60;
    g.fillStyle = '#fff'; g.font = `800 34px ${FONT}`; g.fillText('📈 OBUNACHILAR O\'SISHI', ix, y + 62);
    let fy = y + 100;
    fol.forEach((f) => {
      g.fillStyle = '#fff'; g.font = `700 36px ${FONT}`; g.fillText(f.label, ix, fy + 44);
      g.fillStyle = MUTED; g.font = `600 28px ${FONT}`; g.fillText(`${fmtNum(f.start)}  →  ${fmtNum(f.end)} obunachi`, ix, fy + 88);
      g.textAlign = 'right';
      if (f.growth > 0) { g.save(); g.shadowColor = GREEN; g.shadowBlur = 22; g.fillStyle = GREEN2; }
      else { g.save(); g.fillStyle = MUTED; }
      g.font = `900 76px ${FONT}`; g.fillText(fmtGrowth(f.growth), ix + iw, fy + 80); g.restore();
      g.textAlign = 'left';
      fy += 124;
    });
    if (showHist) {
      const h = folHist.history, maxG = Math.max(...h.map((x) => x.growth), 1);
      g.fillStyle = MUTED; g.font = `600 24px ${FONT}`; g.fillText(`${folHist.label}: oyma-oy kelgan obunachilar`, ix, fy + 34);
      const slot = iw / h.length, barW = Math.min(slot * 0.6, 110), base = fy + 215;
      h.forEach((x, k) => {
        const cx = ix + slot * k + slot / 2, bh = Math.max(Math.round(120 * Math.max(x.growth, 0) / maxG), 6);
        const isCur = x.ym === r.ym;
        g.fillStyle = isCur ? GREEN : TRACK; roundRect(g, cx - barW / 2, base - bh, barW, bh, Math.min(12, bh / 2)); g.fill();
        g.textAlign = 'center';
        g.fillStyle = isCur ? GREEN2 : '#fff'; g.font = `800 26px ${FONT}`; g.fillText(fmtGrowth(x.growth), cx, base - bh - 12);
        g.fillStyle = MUTED; g.font = `600 22px ${FONT}`; g.fillText(UZ_YM(x.ym).split(' ')[0], cx, base + 32);
        g.textAlign = 'left';
      });
    }
    y += folH + gap;
  }

  // ---- pastki qism
  g.fillStyle = (hasExtra || folUp) ? GREEN2 : MUTED; g.font = `700 30px ${FONT}`; g.textAlign = 'center';
  g.fillText(hasExtra ? 'Biz va\'dadan ko\'proq qilamiz 💪' : folUp ? 'Auditoriyangiz o\'sib bormoqda 🚀' : 'Har oy sizning loyihangiz ustida', W / 2, y + 40);
  g.fillStyle = '#5B6376'; g.font = `500 22px ${FONT}`;
  g.fillText('Kadr Media · avtomatik hisobot', W / 2, y + 86); g.textAlign = 'left';
  return cv;
}
function roundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}

let PEN_YM = '';
async function viewPenalties() {
  const d = await api('/api/penalties' + (PEN_YM ? '?ym=' + PEN_YM : ''));
  if (d.error) { $('#content').innerHTML = emptyState(d.error); return; }
  const today = new Date().toISOString().slice(0, 10);
  const nowYm = today.slice(0, 7);
  const list = d.penalties.map((p) => `
    <div class="activity-item" style="${p.cancelled ? 'opacity:.5' : ''}">
      <div class="activity-dot" style="background:var(--red)"></div>
      <div style="flex:1"><b>${esc(p.person)}</b> — <span style="color:var(--red)">−${money(p.amount)}</span>
        ${p.cancelled ? '<span class="muted">(bekor qilingan)</span>' : ''}
        <div class="muted" style="font-size:13px">${esc(p.reason)} · ${esc(fmtDate(p.pdate))}</div></div>
      ${(!p.cancelled && !d.archived) ? `<button class="mini-btn red pen-cancel" data-id="${p.id}">Bekor qilish</button>` : ''}
    </div>`).join('') || emptyState('Bu oy jarima yozilmagan');
  $('#content').innerHTML = `
    <div class="panel" style="margin-bottom:16px;max-width:560px">
      <div class="sec-label" style="margin-bottom:10px">⚖️ Yangi jarima</div>
      <div class="field"><label>Xodim</label>
        <select id="pen_person"><option value="">— tanlang —</option>${d.people.map((n) => `<option value="${esc(n)}">${esc(n)}</option>`).join('')}</select></div>
      <div class="field-row">
        <div class="field"><label>Jarima summasi (so'm)</label><input id="pen_amount" type="number" inputmode="numeric" placeholder="masalan 50000" /></div>
        <div class="field"><label>Sana</label><input id="pen_date" type="date" value="${today}" max="${today}" /></div>
      </div>
      <div class="field"><label>Nima uchun jarima? (xodim o'z Maosh bo'limida shuni ko'radi)</label>
        <textarea id="pen_reason" rows="3" placeholder="masalan: Mijoz videosida xato — noto'g'ri subtitr"></textarea></div>
      <button class="btn-save" id="pen_save" style="background:var(--red)">⚖️ Jarima yozish</button>
      <p class="muted" style="margin-top:8px">Summa xodimning shu oydagi daromadidan ayriladi. Xato yozilsa — pastdan bekor qilishingiz mumkin.</p>
    </div>
    <div class="panel" style="max-width:560px">
      <div class="field-row" style="align-items:end;margin-bottom:10px">
        <div class="field" style="margin:0"><label>Oy</label><input id="pen_ym" type="month" value="${esc(d.ym)}" max="${nowYm}" /></div>
        <div><span class="muted">Jami jarima</span><div style="font-size:20px;color:var(--red)"><b>−${money(d.total)}</b></div></div>
      </div>
      ${d.archived ? '<p class="muted" style="margin-bottom:8px">🗄 Bu oy arxivlangan — o\'zgartirib bo\'lmaydi.</p>' : ''}
      ${list}
    </div>`;
  $('#pen_ym').addEventListener('change', (e) => { PEN_YM = e.target.value; render(); });
  $('#pen_save').addEventListener('click', async () => {
    const person = $('#pen_person').value;
    const amount = parseInt($('#pen_amount').value || '0', 10);
    const reason = $('#pen_reason').value.trim();
    const pdate = $('#pen_date').value;
    if (!person) { toast('Xodimni tanlang'); return; }
    if (!(amount > 0)) { toast('Summani kiriting'); return; }
    if (reason.length < 3) { toast('Jarima sababini yozing'); return; }
    if (!confirm(`${person}ga ${amount.toLocaleString('ru-RU')} so'm jarima yozilsin?\n\nSabab: ${reason}`)) return;
    const r = await api('/api/penalties', { method: 'POST', body: JSON.stringify({ person, amount, reason, pdate }) });
    if (r && r.error) { toast('⚠️ ' + r.error); return; }
    toast('⚖️ Jarima yozildi'); PEN_YM = pdate.slice(0, 7); render();
  });
  $$('.pen-cancel').forEach((b) => b.addEventListener('click', async () => {
    if (!confirm('Bu jarimani bekor qilamizmi? Summa xodim daromadiga qaytadi.')) return;
    const r = await api('/api/penalties/' + b.dataset.id + '/cancel', { method: 'POST', body: '{}' });
    if (r && r.error) { toast('⚠️ ' + r.error); return; }
    toast('↩️ Jarima bekor qilindi'); render();
  }));
}

async function viewAudit() {
  const log = await api('/api/audit');
  $('#content').innerHTML = `<div class="panel"><div class="audit-list">${log.map((a) => `
    <div class="activity-item"><div class="activity-dot" style="background:${colorFor(a.actor)}"></div>
      <div><b>${esc(a.actor)}</b> — ${esc(a.action)} ${a.detail ? `<span class="muted">${esc(a.detail)}</span>` : ''}</div>
      <div class="at-time">${esc((a.created_at || '').slice(5, 16))}</div></div>`).join('') || emptyState('Harakatlar yo\'q')}</div></div>`;
}

// ============================================================
//  MODALS
// ============================================================
function openModal(title, bodyHTML, onMount) {
  $('#modalTitle').textContent = title;
  $('#modalBody').innerHTML = bodyHTML;
  $('#modal').classList.remove('hidden');
  if (onMount) onMount();
}
function closeModal() { $('#modal').classList.add('hidden'); }
$('#modalClose').addEventListener('click', closeModal);
$('#modal').addEventListener('click', (e) => { if (e.target.id === 'modal') closeModal(); });

// ---- Project modal (mavjud) ----
let EDIT_P = null, PDRAFT = {};
// Joriy davr (done - prev_done): jamlanuvchi hisoblagich emas, "bu oy bajarilgani" ko'rinadi
const curDone = (p, k) => Math.max((p['done_' + k] || 0) - (p['prev_done_' + k] || 0), 0);
function periodsHtml(list, showProject) {
  if (!list || !list.length) return '<div class="muted">Hali yopilgan davr yo\'q</div>';
  return list.map((x) => {
    const stages = STAGES.filter((s) => !(x.selfPost && s.key === 'joylash') && !(x.selfScript && s.key === 'ssenariy'));
    return `<div class="ceo-item" style="display:block;padding:8px 0">
      <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap">
        <div>${showProject ? `<b>${esc(x.project)}</b> · ` : ''}<span class="muted">${x.from ? fmtDate(x.from) : '…'} → ${fmtDate(x.to)}</span>${x.approx ? ' <span class="pill st-gray" title="Birinchi yangilashgacha jamlangan son">taxminiy</span>' : ''}</div>
        <span class="muted">reja: ${x.plan}/oy</span></div>
      <div class="ec-stats" style="flex-wrap:wrap;margin-top:4px">${stages.map((s) => `<span>${s.label}: ${x.done[s.key] || 0}/${x.plan}</span>`).join('')}</div></div>`;
  }).join('');
}
async function openProjectModal(project) {
  if (!DATA.clients) DATA.clients = await api('/api/clients');
  if (!DATA.team) DATA.team = await api('/api/team');
  EDIT_P = project;
  PDRAFT = project ? { ...project } : { name: '', client: '', responsible: ME.name, deadline: '', muammo: '', izoh: '', ssenariy: 'kutilmoqda', syomka: 'kutilmoqda', montaj: 'kutilmoqda', tasdiq: 'kutilmoqda', joylash: 'kutilmoqda' };
  const leads = DATA.team.filter((u) => ['lead', 'coordinator'].includes(u.role));
  openModal(project ? 'Loyihani tahrirlash' : 'Yangi loyiha', `
    <div class="field"><label>Loyiha nomi</label><input id="pf_name" value="${esc(PDRAFT.name)}" /></div>
    <div class="field-row">
      <div class="field"><label>Mijoz</label><select id="pf_client"><option value="">—</option>${DATA.clients.map((c) => `<option ${PDRAFT.client === c.name ? 'selected' : ''}>${esc(c.name)}</option>`).join('')}</select></div>
      <div class="field"><label>Javobgar</label><select id="pf_resp"><option value="">—</option>${leads.map((u) => `<option ${PDRAFT.responsible === u.name ? 'selected' : ''}>${esc(u.name)}</option>`).join('')}</select></div>
    </div>
    <div class="field"><label>✍️ Ssenarist (10-sana qoidasi shu odamga ham tegishli bo'ladi)</label><select id="pf_ssenarist"><option value="">—</option>${DATA.team.filter((u) => u.isScenarist).map((u) => `<option ${PDRAFT.ssenarist === u.name ? 'selected' : ''}>${esc(u.name)}</option>`).join('')}</select></div>
    <div class="field"><label>Deadline</label><input id="pf_deadline" type="date" value="${PDRAFT.deadline || ''}" /></div>
    ${ME.role === 'ceo' ? `<div class="field-row">
      <div class="field"><label>💵 Oylik to'lov (so'm) — Media daromadi</label><input id="pf_fee" type="number" min="0" value="${PDRAFT.monthly_fee || 0}" placeholder="masalan: 10800000 (barter bo'lsa 0)" /></div>
      <div class="field"><label>▦ Loyiha rahbari to'lovi (oyiga)</label><select id="pf_leadusd">
        <option value="50" ${(+PDRAFT.lead_usd || 50) === 50 ? 'selected' : ''}>$50</option>
        <option value="30" ${(+PDRAFT.lead_usd || 50) === 30 ? 'selected' : ''}>$30</option>
        <option value="70" ${(+PDRAFT.lead_usd || 50) === 70 ? 'selected' : ''}>$70</option></select></div>
    </div>` : ''}
    <div class="divider"></div><div class="sec-label">📅 Oylik reja (mijoz bilan kelishilgan)</div>
    ${ME.role === 'ceo' ? `
    <div class="field"><label>Oyiga nechta video — har bosqich uchun shu son</label><input id="pf_plan" type="number" min="0" value="${PDRAFT.plan || 0}" placeholder="masalan: 15" /></div>` : `
    <div class="field"><label>Oyiga nechta video</label><div class="muted" style="padding:8px 0">${PDRAFT.plan || 0} (faqat CEO o'zgartira oladi)</div></div>`}
    <div class="sec-label" style="margin-top:12px">Bu oy bajarilgani (har bosqich):</div>
    ${(ME.role === 'ceo' || PDRAFT.responsible === ME.name) ? `
    <div class="plan-inputs">${STAGES.map((s) => `<div class="field"><label>${s.label}</label><input id="pf_done_${s.key}" type="number" min="0" value="${curDone(PDRAFT, s.key)}" /></div>`).join('')}</div>` : `
    <div class="plan-inputs">${STAGES.map((s) => `<div class="field"><label>${s.label}</label><div class="muted" style="padding:8px 0">${curDone(PDRAFT, s.key)}</div></div>`).join('')}</div>`}
    <div class="divider"></div><div class="sec-label">Jarayon bosqichlari (umumiy holat)</div>
    <div class="stage-editor">${STAGES.map((s) => `<div class="stage-edit-row"><span class="sname">${s.label}</span>
      <div class="seg" data-stage="${s.key}">
        <button data-v="kutilmoqda" class="${PDRAFT[s.key] === 'kutilmoqda' ? 'on-k' : ''}">Kutilmoqda</button>
        <button data-v="jarayonda" class="${PDRAFT[s.key] === 'jarayonda' ? 'on-j' : ''}">Jarayonda</button>
        <button data-v="tayyor" class="${PDRAFT[s.key] === 'tayyor' ? 'on-t' : ''}">Tayyor</button></div></div>`).join('')}</div>
    <div class="divider"></div>
    <label class="pf-check"><input type="checkbox" id="pf_selfpost" ${PDRAFT.self_post ? 'checked' : ''} />
      <span>🙅 Mijoz o'zi joylaydi — bu loyihada <b>joylash bosqichi yo'q</b> (biz Instagram'ga joylamaymiz)</span></label>
    <label class="pf-check"><input type="checkbox" id="pf_selfscript" ${PDRAFT.self_script ? 'checked' : ''} />
      <span>✍️ Mijoz o'zi ssenariy beradi — bu loyihada <b>ssenariy bosqichi/deadline yo'q</b> (biz yozmaymiz)</span></label>
    <div class="field"><label>⚠ Muammo</label><textarea id="pf_muammo">${esc(PDRAFT.muammo)}</textarea></div>
    <div class="field"><label>Izoh</label><textarea id="pf_izoh">${esc(PDRAFT.izoh)}</textarea></div>
    ${project ? '<div class="divider"></div><div class="sec-label">🕘 Oldingi davrlar</div><div id="pf_periods" class="muted">Yuklanmoqda...</div>' : ''}
    <div class="modal-actions">${project ? '<button class="btn-del" id="pf_del">O\'chirish</button>' : ''}<button class="btn-save" id="pf_save">${project ? 'Saqlash' : 'Qo\'shish'}</button></div>`,
  () => {
    $('#modalBody').querySelectorAll('.seg').forEach((seg) => seg.querySelectorAll('button').forEach((btn) => btn.addEventListener('click', () => {
      PDRAFT[seg.dataset.stage] = btn.dataset.v;
      seg.querySelectorAll('button').forEach((x) => x.className = '');
      btn.className = btn.dataset.v === 'kutilmoqda' ? 'on-k' : btn.dataset.v === 'jarayonda' ? 'on-j' : 'on-t';
    })));
    $('#pf_save').addEventListener('click', saveProject);
    if (project) $('#pf_del').addEventListener('click', deleteProject);
    if (project) api(`/api/project-periods?pid=${project.id}`).then((r) => {
      const el = $('#pf_periods');
      if (el) el.innerHTML = r && r.periods ? periodsHtml(r.periods, false) : '<div class="muted">Ko\'rib bo\'lmadi</div>';
    }).catch(() => {});
  });
}
async function saveProject() {
  const body = { name: $('#pf_name').value.trim() || 'Nomsiz', client: $('#pf_client').value, responsible: $('#pf_resp').value,
    ssenarist: $('#pf_ssenarist') ? $('#pf_ssenarist').value : '',
    deadline: $('#pf_deadline').value || null, muammo: $('#pf_muammo').value.trim(), izoh: $('#pf_izoh').value.trim(),
    ssenariy: PDRAFT.ssenariy, syomka: PDRAFT.syomka, montaj: PDRAFT.montaj, tasdiq: PDRAFT.tasdiq, joylash: PDRAFT.joylash,
    self_post: $('#pf_selfpost') && $('#pf_selfpost').checked,
    self_script: $('#pf_selfscript') && $('#pf_selfscript').checked };
  const planEl = $('#pf_plan');
  if (planEl) body.plan = parseInt(planEl.value || '0', 10);
  ['ssenariy', 'syomka', 'montaj', 'tasdiq', 'joylash'].forEach((k) => {
    const el = $('#pf_done_' + k);
    // Ekranda joriy davr ko'rsatiladi; bazada jamlanuvchi son saqlanadi (eski chegara + joriy)
    if (el) body['done_' + k] = (EDIT_P ? (EDIT_P['prev_done_' + k] || 0) : 0) + Math.max(parseInt(el.value || '0', 10) || 0, 0);
  });
  const fee = $('#pf_fee');
  if (fee) body.monthly_fee = parseInt(fee.value || '0', 10);
  const lu = $('#pf_leadusd');
  if (lu) body.lead_usd = parseInt(lu.value || '50', 10);
  if (EDIT_P) await api(`/api/projects/${EDIT_P.id}`, { method: 'PUT', body: JSON.stringify(body) });
  else await api('/api/projects', { method: 'POST', body: JSON.stringify(body) });
  closeModal(); toast('✓ Saqlandi'); render();
}
async function deleteProject() {
  if (!confirm('O\'chirilsinmi?')) return;
  await api(`/api/projects/${EDIT_P.id}`, { method: 'DELETE' }); closeModal(); toast('O\'chirildi'); render();
}
async function resetProjectStats() {
  if (!confirm('Barcha loyihalar statistikasi nolga tushiriladi (ssenariy/syomka/montaj/tasdiq/joylash — soni va holati). Yangi oy uchun. Davom etilsinmi?')) return;
  const r = await api('/api/projects/reset-stats', { method: 'POST', body: '{}' });
  if (r && r.error) { toast('⚠️ ' + r.error); return; }
  toast(`🔄 ${r.count || ''} loyiha yangilandi`); render();
}

// ---- Script modal ----
let EDIT_S = null;
async function openScriptModal(script) {
  if (!DATA.projects) DATA.projects = await api('/api/projects');
  EDIT_S = script;
  const s = script || { title: '', project: '', client: '', hook: '', story: '', cta: '', link: '', author: ME.name, status: 'yozilmoqda' };
  const projOpts = DATA.projects.map((p) => `<option value="${esc(p.name)}" data-client="${esc(p.client)}" ${s.project === p.name ? 'selected' : ''}>${esc(p.name)} (${esc(p.client)})</option>`).join('');
  const isApprover = ['ceo', 'coordinator', 'lead'].includes(ME.role);
  openModal(script ? 'Ssenariy' : 'Yangi ssenariy', `
    <div class="field"><label>Sarlavha</label><input id="sf_title" value="${esc(s.title)}" /></div>
    <div class="field"><label>Loyiha</label><select id="sf_project"><option value="">—</option>${projOpts}</select></div>
    <div class="field"><label>Hook (diqqat)</label><textarea id="sf_hook" placeholder="Boshlanish...">${esc(s.hook)}</textarea></div>
    <div class="field"><label>Story (asosiy)</label><textarea id="sf_story" placeholder="Asosiy qism...">${esc(s.story)}</textarea></div>
    <div class="field"><label>CTA (chaqiriq)</label><textarea id="sf_cta" placeholder="Obuna bo'ling...">${esc(s.cta)}</textarea></div>
    <div class="field"><label>Google Docs / link</label><input id="sf_link" value="${esc(s.link)}" placeholder="https://docs.google..." /></div>
    ${script ? `<div class="sc-status">Holat: <span class="pill ${(SCRIPT_ST[s.status] || {}).cls}">${(SCRIPT_ST[s.status] || {}).dot} ${(SCRIPT_ST[s.status] || {}).label}</span>${s.approved_by ? ' · ✓ ' + esc(s.approved_by) : ''}</div>` : ''}
    ${script && isApprover ? `<div class="field" style="margin-top:12px"><label>🎓 Ekspert tasdig'i</label>
      <div class="seg"><button id="exp_no" class="${!s.expert_ok ? 'on-k' : ''}">Yo'q</button><button id="exp_yes" class="${s.expert_ok ? 'on-t' : ''}">Ha</button></div></div>` : ''}
    <div class="modal-actions">
      ${script ? '<button class="btn-del" id="sf_ver">Versiyalar</button>' : ''}
      <button class="btn-save" id="sf_save">${script ? 'Saqlash' : 'Yaratish'}</button>
    </div>`,
  () => {
    let expOk = s.expert_ok ? 1 : 0;
    if ($('#exp_yes')) { $('#exp_yes').addEventListener('click', () => { expOk = 1; $('#exp_yes').className = 'on-t'; $('#exp_no').className = ''; }); $('#exp_no').addEventListener('click', () => { expOk = 0; $('#exp_no').className = 'on-k'; $('#exp_yes').className = ''; }); }
    $('#sf_save').addEventListener('click', async () => {
      const sel = $('#sf_project'); const client = sel.options[sel.selectedIndex] ? sel.options[sel.selectedIndex].dataset.client || '' : '';
      const body = { title: $('#sf_title').value.trim() || 'Nomsiz', project: $('#sf_project').value, client,
        hook: $('#sf_hook').value, story: $('#sf_story').value, cta: $('#sf_cta').value, link: $('#sf_link').value };
      let saved;
      if (EDIT_S) saved = await api(`/api/scripts/${EDIT_S.id}`, { method: 'PUT', body: JSON.stringify(body) });
      else saved = await api('/api/scripts', { method: 'POST', body: JSON.stringify(body) });
      if (EDIT_S && $('#exp_yes')) await api(`/api/scripts/${EDIT_S.id}/action`, { method: 'POST', body: JSON.stringify({ action: 'expert', expert_ok: expOk, expert_note: '' }) });
      closeModal(); toast('✓ Saqlandi'); render();
    });
    if (script) $('#sf_ver').addEventListener('click', () => showVersions(script.id));
  });
}
async function showVersions(sid) {
  const vers = await api(`/api/scripts/${sid}/versions`);
  openModal('Versiyalar tarixi', `<div class="ver-list">${vers.map((v) => `
    <div class="ver-item"><div class="ver-head"><b>Version ${v.version}</b><span class="muted">${esc(v.edited_by)} · ${esc((v.created_at || '').slice(5, 16))}</span></div>
      ${v.hook ? `<div class="ver-line"><b>Hook:</b> ${esc(v.hook)}</div>` : ''}
      ${v.story ? `<div class="ver-line"><b>Story:</b> ${esc(v.story)}</div>` : ''}
      ${v.cta ? `<div class="ver-line"><b>CTA:</b> ${esc(v.cta)}</div>` : ''}</div>`).join('') || emptyState('Versiya yo\'q')}</div>`);
}

// ---- Video biriktirish / tahrirlash modal (rahbar montajchiga biriktiradi) ----
async function openVideoModal(existing = null) {
  DATA.projects = await api('/api/projects');  // rahbar o'z loyihalari
  if (!DATA.scripts) DATA.scripts = await api('/api/scripts');
  const eds = await api('/api/editors');       // montajchilar (montaj qiluvchi rahbarlar ham, masalan Shodiya)
  const editing = !!existing;
  const cur = existing || {};
  // muzlatilgan (ketgan) montajchiga yangi video biriktirilmaydi
  const edNames = (Array.isArray(eds) ? eds : []).filter((e) => e.active !== 0 || e.name === cur.editor).map((e) => e.name);
  const vtypes = [['reels', 'Reels'], ['podcast', 'Podcast'], ['youtube', 'YouTube video'], ['ai_video', 'AI video'], ['ai_karusel', 'AI karusel post'], ['claude_reels', 'Claude reels montaj'], ['claude_podcast', 'Claude podcast montaj'], ['oblojka', 'Obloshka']];
  const projOpts = DATA.projects.map((p) => `<option value="${esc(p.name)}" data-client="${esc(p.client)}" ${cur.project === p.name ? 'selected' : ''}>${esc(p.name)} (${esc(p.client)})</option>`).join('');
  const scriptOpts = DATA.scripts.map((s) => `<option value="${s.id}" ${cur.script_id == s.id ? 'selected' : ''}>#${s.id} ${esc(s.title)}</option>`).join('');
  const dlVal = cur.due_at ? String(cur.due_at).replace(' ', 'T').slice(0, 16) : '';
  const canSetDue = ME.role === 'ceo';  // muddatni qo'lda o'zgartirish faqat CEO
  openModal(editing ? 'Videoni tahrirlash' : 'Videoni montajchiga biriktirish', `
    <div class="field"><label>Video nomi</label><input id="vf_title" value="${esc(cur.title || '')}" placeholder="masalan: Nova reels #12" /></div>
    <div class="field-row">
      <div class="field"><label>Video turi</label><select id="vf_vtype">${vtypes.map(([v, l]) => `<option value="${v}" ${cur.vtype === v ? 'selected' : ''}>${l}</option>`).join('')}</select></div>
      <div class="field"><label>Montajchi (kimga)</label><select id="vf_editor"><option value="">—</option>${edNames.map((n) => `<option ${cur.editor === n ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select></div>
    </div>
    <div class="field-row">
      <div class="field"><label>Loyiha (mijoz)</label><select id="vf_project"><option value="">—</option>${projOpts}</select></div>
    </div>
    <div class="field"><label>Ssenariy (ixtiyoriy — zanjir uchun)</label><select id="vf_script"><option value="">— bog'lanmagan —</option>${scriptOpts}</select></div>
    <div class="field-row">
      <div class="field"><label>Sana</label><input id="vf_date" type="date" value="${cur.vdate ? String(cur.vdate).slice(0, 10) : ''}" /></div>
      <div class="field"><label>Material/Drive link</label><input id="vf_drive" value="${esc(cur.drive_link || '')}" placeholder="https://drive..." /></div>
    </div>
    ${canSetDue ? `<div class="field"><label>🕒 Muddat (qo'lda) — bo'sh bo'lsa avtomatik</label><input id="vf_due" type="datetime-local" value="${dlVal}" /></div>` : ''}
    <div class="field"><label>Izoh / topshiriq</label><textarea id="vf_note" placeholder="Montajchiga ko'rsatma...">${esc(cur.note || '')}</textarea></div>
    ${editing ? '' : `<p class="muted" style="margin:2px 0 10px">⏰ Reels muddati avtomatik: montajchiga kuniga 3 tadan taqsimlanadi (yakshanba dam).${canSetDue ? " Kecha berilgan bo'lsa — muddatni qo'lda qo'ying." : ''}</p>`}
    <div class="modal-actions"><button class="btn-save" id="vf_save">${editing ? '💾 Saqlash' : '🎬 Biriktirish'}</button></div>`,
  () => {
    $('#vf_save').addEventListener('click', async () => {
      const sel = $('#vf_project'); const client = sel.options[sel.selectedIndex] ? sel.options[sel.selectedIndex].dataset.client || '' : '';
      if (!$('#vf_editor').value) { toast('Montajchini tanlang'); return; }
      const body = { title: $('#vf_title').value.trim() || 'Nomsiz video', project: $('#vf_project').value, client,
        vtype: $('#vf_vtype').value, editor: $('#vf_editor').value, script_id: $('#vf_script').value || null,
        vdate: $('#vf_date').value || null, drive_link: $('#vf_drive').value, note: $('#vf_note').value,
        due_at: (canSetDue && $('#vf_due')) ? ($('#vf_due').value || '') : '' };
      const res = editing
        ? await api(`/api/videos/${cur.id}`, { method: 'PUT', body: JSON.stringify(body) })
        : await api('/api/videos', { method: 'POST', body: JSON.stringify(body) });
      if (res && res.error) { toast(res.error); return; }
      closeModal();
      toast(editing ? '💾 Saqlandi' : (res && res.due_at ? `🎬 Biriktirildi · muddat ${fmtDate(res.due_at)}` : '🎬 Biriktirildi'));
      render();
    });
  });
}

// ---- Payment modal ----
async function openPaymentModal(presetEditor) {
  if (!DATA.team) DATA.team = await api('/api/team');
  const editors = DATA.team.filter((u) => u.role === 'editor');
  openModal('To\'lov qilish', `
    <div class="field"><label>Montajchi</label><select id="pmf_ed"><option value="">—</option>${editors.map((e) => `<option ${presetEditor === e.name ? 'selected' : ''}>${esc(e.name)}</option>`).join('')}</select></div>
    <div class="field"><label>Summa (so'm)</label><input id="pmf_amt" type="number" placeholder="300000" /></div>
    ${expenseMetaFields()}
    <div class="field"><label>Izoh</label><input id="pmf_note" placeholder="Nova va Aziza loyihalari uchun" /></div>
    <div class="field"><label>Sana</label><input id="pmf_date" type="date" /></div>
    <div class="modal-actions"><button class="btn-save" id="pmf_save">💸 To'lash</button></div>`,
  () => {
    $('#pmf_save').addEventListener('click', async () => {
      const editor = $('#pmf_ed').value; const amount = parseInt($('#pmf_amt').value || '0', 10);
      if (!editor || !amount) { toast('Montajchi va summa kiriting'); return; }
      await api('/api/payments', { method: 'POST', body: JSON.stringify({ editor, amount, note: $('#pmf_note').value, pdate: $('#pmf_date').value || null, ...readExpenseMeta() }) });
      closeModal(); toast('💸 To\'lov saqlandi'); render();
    });
  });
}

// pay button on editor cards (delegated)
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-pay]');
  if (b) openPaymentModal(b.dataset.pay);
});

// reels-quota forgive button on editor cards (delegated)
document.addEventListener('click', async (e) => {
  const b = e.target.closest('[data-forgive-reels]');
  if (!b) return;
  const editor = b.dataset.forgiveReels;
  if (!confirm(`${editor}ning shu vaqtgacha to'plangan reels normasi jarimasi kechirilsinmi? (Bundan keyingisiga ta'sir qilmaydi)`)) return;
  const res = await api('/api/reels-quota/forgive', { method: 'POST', body: JSON.stringify({ editor }) });
  if (res && res.ok) { toast('🤝 Jarima kechirildi'); render(); }
  else { toast('⚠️ ' + (res && res.error || 'Xatolik')); }
});

// ============================================================
//  START
// ============================================================
tryRestore();
