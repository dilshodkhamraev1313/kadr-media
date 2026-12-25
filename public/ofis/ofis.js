/* Kadr virtual ofis: xodimlar, ish joylari, yurish, voqealar, jonli ma'lumot */
/* ---- Ishlar. Loyihalar namunaviy; dashboardda ochilganda haqiqiysi keladi ---- */
const ISH = {
  montaj:   { nom: 'Montaj',    loyiha: ['Klinika reelsi, 3-video', 'Maktab reelsi, 5-video', 'Podkast, tizer', 'Salon reelsi, 2-video', 'Kurs videosi, 1-dars'], muddat: 'Bugun 18:00 gacha' },
  syomka:   { nom: 'Syomka',    loyiha: ['Podkast, 3 kamera', 'Ekspert reelslari'], muddat: 'Hozir davom etyapti' },
  ssenariy: { nom: 'Ssenariy',  loyiha: ['Maktab uchun 5 ta reels', 'Klinika uchun hooklar'], muddat: 'Ertaga 12:00 gacha' },
  reja:     { nom: 'Reja',      loyiha: ['Haftalik kontent reja', 'Mijoz bilan yig\'ilish', 'Yangi loyiha g\'oyalari'], muddat: 'Bugun' },
  sotuv:    { nom: 'Sotuv',     loyiha: ['Yangi lidlarga qo\'ng\'iroq'], muddat: 'Bugun' },
  smm:      { nom: 'SMM',       loyiha: ['Reels joylash va obloshka', 'Stories rejasi'], muddat: 'Bugun 20:00 gacha' },
  ai:       { nom: 'AI ijod',   loyiha: ['Reels uchun AI rasmlar'], muddat: 'Bugun' },
  dam:      { nom: 'Tanaffus',  loyiha: ['Hozir topshiriq yo\'q'], muddat: 'Yangi ish kutmoqda' },
};
const jamoa = [
  ['sardor', 'Sardor', 'montaj', { soch: 'qisqa', soqol: 1, kiyim: '#ffc533', quloqchin: 1 }],
  ['xayrulloh', 'Xayrulloh', 'montaj', { soch: 'jingalak', kiyim: '#1fae7a' }],
  ['fazliddin', 'Fazliddin', 'montaj', { soch: 'kepka', kiyim: '#7a5cff' }],
  ['abdulloh', 'Abdulloh', 'smm', { soch: 'qisqa', kiyim: '#ff8fb3' }],
  ['samandar', 'Samandar', 'syomka', { soch: 'kepka', kiyim: '#ff5a3c' }],
  ['gulro', 'Gulro', 'sotuv', { soch: 'uzun', kiyim: '#ffc533', quloqchin: 1 }],
  ['hakima', 'Hakima', 'ssenariy', { soch: 'romol', kozoynak: 1, kiyim: '#7a5cff' }, 1], // oxiridagi 1: uydan ishlaydi, jamoa xonasidagi ekranda ko'rinadi
  ['gulmira', 'Gulmira', 'reja', { soch: 'turmak', kiyim: '#1fae7a' }],
  ['xonzoda', 'Xonzoda', 'reja', { soch: 'dum', kiyim: '#f4efe6' }],
  ['shodiya', 'Shodiya', 'reja', { soch: 'uzun', kiyim: '#ff5a3c' }],
  ['oygul', 'Oygul', 'montaj', { soch: 'uzun', kiyim: '#22b8d8', quloqchin: 1 }, 1],
].map(([id, ism, ish, kor, on]) => ({ id, ism, ish, kor, on }));
const SOCH = { qisqa: 'Qisqa', jingalak: 'Jingalak', uzun: 'Uzun', dum: 'Dumcha', turmak: 'Turmak', romol: 'Ro\'mol', kepka: 'Kepka' }, QOSH = { soqol: 'Soqol', kozoynak: 'Ko\'zoynak', quloqchin: 'Quloqchin' };
const KIYIM = ['#ff5a3c', '#ffc533', '#1fae7a', '#22b8d8', '#7a5cff', '#ff8fb3', '#f4efe6', '#2b3560'];
try { const s = JSON.parse(localStorage.getItem('kadr-ofis-kor2') || '{}'); jamoa.forEach((d) => Object.assign(d.kor, s[d.id])); } catch (e) {}
const TERI = ['#f0b98d', '#e8a878', '#f7cba8', '#edb487'], SOCHR = ['#2b1c16', '#1d1512', '#4a2c1c', '#23150f'];

/* ---- Yo'llar: chizmadagi eshiklar orqali ---- */
const TUGUN = { a1: [403, 632], a2: [447, 632], a3: [485, 632], a4: [530, 624], d1: [562, 584], r1: [624, 584], r2: [694, 541], r3: [805, 522], r5: [752, 640], r7: [806, 590], r6: [612, 640], w1: [807, 452], w2: [772, 395], w3: [669, 398], w4: [582, 385], w5: [580, 322], k1: [874, 512], k2: [905, 420], k3: [880, 350], k4: [1023, 420], k5: [905, 540] };
const QIRRA = ['a1 a2', 'a2 a3', 'a3 a4', 'a4 d1', 'd1 r1', 'r1 r2', 'r1 r6', 'r2 r3', 'r3 r7', 'r7 r5', 'r3 w1', 'r3 k1', 'w1 w2', 'w2 w3', 'w3 w4', 'w4 w5', 'k1 k2', 'k2 k3', 'k2 k4', 'k1 k5'].map((q) => q.split(' '));
const yolTop = (a, b) => { const m = { [a]: 0 }, o = {}, k = new Set(Object.keys(TUGUN)); while (k.size) { let u; k.forEach((n) => { if (m[n] !== undefined && (u === undefined || m[n] < m[u])) u = n; }); if (u === undefined || u === b) break; k.delete(u); QIRRA.forEach(([p, q]) => { const v = p === u ? q : q === u ? p : 0; if (!v) return; const d = m[u] + Math.hypot(TUGUN[u][0] - TUGUN[v][0], TUGUN[u][1] - TUGUN[v][1]); if (m[v] === undefined || d < m[v]) { m[v] = d; o[v] = u; } }); } const y = [b]; while (y[0] !== a && o[y[0]]) y.unshift(o[y[0]]); return y.map((n) => TUGUN[n]); };
/* ---- Ish joylari: p joy, y qaragan tomoni, n eng yaqin yo'l tuguni, v oradagi nuqtalar, t turi ---- */
const JOY = {
  T0: { p: [403, 607], y: PI, n: 'a1', t: 'stol' }, T1: { p: [445, 607], y: PI, n: 'a2', t: 'stol' }, T2: { p: [485, 607], y: PI, n: 'a3', t: 'stol' },
  B0: { p: [403, 656], y: 0, n: 'a1', t: 'stol' }, B1: { p: [449, 658], y: 0, n: 'a2', t: 'stol' }, B2: { p: [485, 658], y: 0, n: 'a3', t: 'stol' },
  S0: { p: [566, 645], y: -PI / 2, n: 'a4', v: [[534, 645]], t: 'divan' }, S1: { p: [566, 684], y: -PI / 2, n: 'a4', v: [[534, 684]], t: 'divan' },
  R0: { p: [686, 509], y: .1, n: 'r2', v: [[686, 545]], t: 'divan' }, R1: { p: [716, 509], y: 0, n: 'r2', v: [[716, 545]], t: 'divan' }, R2: { p: [746, 509], y: -.1, n: 'r2', v: [[746, 545]], t: 'divan' },
  Q0: { p: [664, 692], y: PI / 2 + .02, n: 'r6', v: [[614, 690]], t: 'stol' },
  D0: { p: [726, 621], y: PI + DOSKA_B, n: 'r5', t: 'doska' }, G0: { p: [780, 652], y: PI / 2 - .1, n: 'r5', t: 'tik' },
  W0: { p: [628, 311], y: 1.06, n: 'w5', v: [[596, 318]], t: 'stul' }, W1: { p: [711, 311], y: -1.06, n: 'w2', v: [[748, 340]], t: 'stul' }, W2: { p: [628, 357], y: 2.08, n: 'w4', v: [[600, 368]], t: 'stul' }, W3: { p: [711, 357], y: -2.08, n: 'w2', v: [[742, 372]], t: 'stul' },
  C0: { p: [549, 283], y: PI / 2 + .1, n: 'w5', v: [[552, 312]], t: 'kam' }, C1: { p: [885, 308], y: PI / 2 + .1, n: 'k3', t: 'kam' },
  O0: { p: [UY[0], UY_B], y: 0, n: 'a4', t: 'stol' }, O1: { p: [UY[1], UY_B], y: 0, n: 'a4', t: 'stol' },
  K0: { p: [950, 503], y: .45, n: 'k5', v: [[950, 540]], t: 'divan' }, K1: { p: [1099, 503], y: -.45, n: 'k5', v: [[950, 545], [1099, 540]], t: 'divan' },
};
Object.values(JOY).forEach((j) => { j.p = [X_(j.p[0]), Z_(j.p[1])]; j.v = (j.v || []).map((q) => [X_(q[0]), Z_(q[1])]); });
const NAVBAT = { montaj: 'T0 T1 T2 B1 B2 B0 R0 R1 R2 K0', ai: 'B0 B2 B1 T2 T1 R1', smm: 'B2 S0 S1 B1 R2 R1', ssenariy: 'D0 R1 R0 R2 W3 K0', reja: 'W0 W1 W2 W3 K0 K1 R0', sotuv: 'Q0 R2 R1 R0 S1', syomka: 'C1 C0 W3 K0', dam: 'R1 R0 K1 K0 R2 S1 S0 W3' };
Object.keys(NAVBAT).forEach((k) => { NAVBAT[k] = NAVBAT[k].split(' '); }); const HAMMA_JOY = Object.keys(JOY).filter((j) => !'G0 C0 C1 D0 O0 O1'.includes(j));
const holatTop = (ish, t) => t === 'tik' ? 'tik' : t === 'doska' ? 'yoz' : t === 'kam' ? 'syomka' : ish === 'dam' ? 'dam' : ish === 'sotuv' ? 'sotuv' : ish === 'smm' ? 'smm' : ish === 'ai' && t === 'stol' ? 'ai' : ish === 'reja' && t === 'stul' ? 'reja' : t === 'stol' || t === 'stul' ? 'montaj' : 'noutbuk';

const burch = (a) => Math.atan2(Math.sin(a), Math.cos(a));
class Xodim {
  constructor(d, i) { Object.assign(this, d); this.i = i; this.o = odam(d.kor, TERI[i % 4], SOCHR[(i * 3 + 1) % 4]); this.o.g.scale.setScalar([1, 1.03, .97, 1.02][i % 4] * .97); this.t = i * 3.7; this.navbat = []; this.tartib = i; this.nom2 = ISH[d.ish].loyiha[jamoa.slice(0, i).filter((q) => q.ish === d.ish).length % ISH[d.ish].loyiha.length]; this.muddat = ISH[d.ish].muddat; this.dar = { d: 0, foiz: 97, qoldi: 3, birlik: BIRLIK[d.ish] || 'video' };
    const h = mesh(new T.CylinderGeometry(.4, .4, 1.8, 8), new T.MeshBasicMaterial({ visible: false }), [0, .9, 0], this.o.g, 0); h.userData.x = this; this.urilma = h; }
  joylash() { this.joy = this.uy = joyTop(this); const j = JOY[this.joy]; this.o.g.position.set(j.p[0], 0, j.p[1]); this.yaw = this.nyaw = j.y; this.pose = holatTop(this.ish, j.t); }
  bor(joy) { const b = JOY[joy], g = this.o.g.position; let bosh, tugun; this.navbat = this.navbat.filter((n) => n.cb);
    if (this.pose === 'yur' || !this.joy) { let e = 1e9; Object.entries(TUGUN).forEach(([k, q]) => { const d = Math.hypot(X_(q[0]) - g.x, Z_(q[1]) - g.z); if (d < e) { e = d; tugun = k; } }); bosh = []; if (this.oxirgi) tugun = this.oxirgi; } else { const a = JOY[this.joy]; bosh = a.v.slice().reverse(); tugun = a.n; }
    [...bosh, ...yolTop(tugun, b.n).map((q) => [X_(q[0]), Z_(q[1])]), ...b.v, b.p].forEach((p) => this.navbat.push({ bor: p })); this.navbat.push({ tur: b.y, joy }); this.oxirgi = b.n; return this; }
  nuqta() { return this.on ? this.lavha.getWorldPosition(V()) : this.o.g.position; } // ofisda ko'rinadigan joyi
  qil(pose, sek, cb) { this.navbat.push({ pose, sek, cb }); return this; }
  yur(dt) { this.t += dt; const n = this.navbat[0], g = this.o.g, o = this.o; o.cup.visible = o.mar.visible = o.tel.visible = o.nb.visible = false;
    if (this.qotir) this.pose = this.qotir;
    else if (n && n.bor) { const dx = n.bor[0] - g.position.x, dz = n.bor[1] - g.position.z, d = Math.hypot(dx, dz), q = 2.15 * dt; this.pose = 'yur';
      if (d <= q || sokin) { g.position.set(n.bor[0], 0, n.bor[1]); this.navbat.shift(); } else { g.position.x += dx / d * q; g.position.z += dz / d * q; this.nyaw = Math.atan2(dx, dz); } }
    else if (n && n.joy) { this.joy = n.joy; this.nyaw = n.tur; this.pose = holatTop(this.ish, JOY[n.joy].t); this.navbat.shift(); this.oxirgi = null; this.kelgan = this.t; yangila(); }
    else if (n) { if (!n.bosh) n.bosh = this.t; this.pose = n.pose; if (this.t - n.bosh > n.sek) { this.navbat.shift(); this.pose = holatTop(this.ish, JOY[this.joy].t); n.cb && n.cb(); } }
    let ps = this.pose, yw = this.nyaw;
    if (ps === 'yoz') { const c = (this.t - (this.kelgan || 0)) % 13, j = JOY[this.joy].p; if (c > 9) { ps = 'oyla'; yw = .5; } else { const s = (c / 9 - .5) * 1.1; g.position.x += (j[0] + Math.cos(DOSKA_B) * s - g.position.x) * Math.min(1, dt * 3); g.position.z += (j[1] - Math.sin(DOSKA_B) * s - g.position.z) * Math.min(1, dt * 3); } o.mar.visible = true; }
    if (ps === 'dam') o.cup.visible = true; if (ps === 'smm' || ps === 'sotuv') o.tel.visible = true; if (ps === 'noutbuk') o.nb.visible = true; if (ps === 'quvon' && !this.qotir) yw = .42;
    this.yaw += burch(yw - this.yaw) * (1 - Math.exp(-dt * 9)); g.rotation.y = this.yaw;
    o.N = { ...TIK, ...HOLAT[ps](sokin ? 1 : this.t) }; o.qoy(dt, ps === 'ur' ? 26 : ps === 'montaj' || ps === 'yoz' || ps === 'ai' ? 22 : 13); this.hozir = ps; if (ps === 'dam') tikKrujka(o, this.yaw, hoplam(sokin ? 1 : this.t));
    const pir = (this.t * .27 + this.i * .3) % 1 < .035 ? .1 : 1.25; o.koz.forEach((e) => { e.scale.y = pir; }); }
}
const kq = new T.Quaternion(), ke = new T.Euler(0, 0, 0, 'YXZ'); // krujka doim tik turadi, ho'plaganda og'izga egiladi
function tikKrujka(o, yaw, h) { o.cup.parent.getWorldQuaternion(kq).invert(); ke.set(-h * .75, yaw, 0); o.cup.quaternion.setFromEuler(ke).premultiply(kq); }
const X = []; const bandJoy = (j, p) => X.some((q) => q !== p && !q.yoq && q.uy === j);
const joyTop = (p) => p.on ? 'O' + p.oi : [...NAVBAT[p.ish], ...HAMMA_JOY].find((j) => !bandJoy(j, p) && (p.ish !== 'syomka' || !p.xona || j !== (p.xona === 'White' ? 'C1' : 'C0'))) || 'G0';
jamoa.forEach((d, i) => { const p = new Xodim(d, i); if (p.on) onlaynUla(p); p.joylash(); X.push(p); });
const mehmonlar = [[950, 286, .85, { soch: 'qisqa', kiyim: '#2b3560', soqol: 1 }, 'C1'], [1099, 286, -.85, { soch: 'qisqa', kozoynak: 1, kiyim: '#f4efe6' }, 'C1'], [765, 252, -.75, { soch: 'dum', kiyim: '#ff8fb3' }, 'C0']].map(([a, b, y, kor, kam], i) => { const o = odam(kor, TERI[i], '#6b4a32'); o.g.position.set(X_(a), 0, Z_(b)); o.g.rotation.y = y; return Object.assign(o, { kam, k: 0, f: i * 2.3 }); });

/* ---- Yurakchalar, konfetti, xabar ---- */
const yk = kanvas(64, 64); yurak(yk.x, 32, 34, 17, '#ff2d55'); const yurakM = new T.SpriteMaterial({ map: yk.t, transparent: true, depthWrite: false, toneMapped: false });
const yuraklar = Array.from({ length: 14 }, (_, i) => { const s = new T.Sprite(yurakM); s.visible = false; S.add(s); return s; });
const bk = kanvas(64, 64); { const g = bk.x.createRadialGradient(32, 32, 2, 32, 32, 30); g.addColorStop(0, 'rgba(255,255,255,.85)'); g.addColorStop(1, 'rgba(255,255,255,0)'); bk.x.fillStyle = g; bk.x.fillRect(0, 0, 64, 64); bk.t.needsUpdate = true; }
const bug = Array.from({ length: 30 }, () => { const s = new T.Sprite(new T.SpriteMaterial({ map: bk.t, transparent: true, depthWrite: false, toneMapped: false })); s.visible = false; S.add(s); return s; }); // issiq kofe bug'i, har kishiga 3 ta
const KN = 240, kon = new T.InstancedMesh(new T.PlaneGeometry(.09, .14), new T.MeshStandardMaterial({ side: 2, roughness: .6 }), KN); kon.frustumCulled = false; S.add(kon); const kd = [], D = new T.Object3D();
for (let i = 0; i < KN; i++) { kon.setColorAt(i, new T.Color(ranglar[i % 6])); kd.push({ t: 9 }); D.scale.setScalar(0); D.updateMatrix(); kon.setMatrixAt(i, D.matrix); }
const konfetti = (x, y, z) => { if (!sokin) kd.forEach((k) => Object.assign(k, { t: 0, x, y, z, vx: rnd(-3.4, 3.4), vy: rnd(3.4, 8), vz: rnd(-3.4, 3.4), r: rnd(0, 6), s: rnd(3, 9), u: rnd(2.6, 4.2) })); };
let xt; const xabar = (m) => { const e = $('#xabar'); e.textContent = m; e.classList.add('bor'); clearTimeout(xt); xt = setTimeout(() => e.classList.remove('bor'), 3600); };

/* ---- Voqealar ---- */
let mijozSoni = 12, mijozJami = 30, mijozPop = 0, bosqich = [4, 2, 5, 2, 3], gongT = 9, band = 0, gongda = null;
const OTIRGAN = /^(stol|stul|divan)$/;
const hammaQarsak = (q, sek = 3) => X.forEach((p) => { if (p !== q && !p.yoq && !p.navbat.length) p.qil(OTIRGAN.test(JOY[p.joy].t) ? 'otirQarsak' : 'qarsak', sek + rnd(-.5, .5)); });
const kutuv = []; // bir vaqtda kelgan qabullar navbati
function qabul(p, matn) { p = p || X.filter((q) => q.ish === 'montaj' && !q.navbat.length)[Math.random() * 3 | 0] || X.find((q) => q.ish === 'montaj'); if (!p || p.yoq) return; if (band || p.navbat.length) { kutuv.push([p, matn]); return; }
  band = 1; gongda = p; p.yozuv = 'qabul qilindi!'; yangila(); xabar(matn || `${p.ism}ning videosi qabul qilindi`);
  if (p.on) return jarvisGong(p, () => { gongT = 0; const g = J(815, 652); konfetti(g[0], 1.7, g[2]); hammaQarsak(p, 3.6); p.qil('otirQuvon', 3.8, () => { band = 0; gongda = null; p.yozuv = ''; yangila(); }); });
  p.bor('G0').qil('kotar', .55).qil('ur', .3, () => { gongT = 0; const g = J(815, 652); konfetti(g[0], 1.7, g[2]); hammaQarsak(p, 3.6); }).qil('quvon', 3.6, () => { band = 0; gongda = null; p.yozuv = ''; p.uy = joyTop(p); p.bor(p.uy); yangila(); }); }
function yangiMijoz(soni) { if (mijozSoni >= mijozJami) return xabar(`${mijozJami} mijoz maqsadi bajarildi`); mijozSoni = typeof soni === 'number' ? soni : mijozSoni + 1; mijozPop = 1; chizMijoz(mijozSoni, 1, mijozJami); if (!osish(mijozSoni)) { xabar(`Yangi mijoz keldi: ${mijozSoni} / ${mijozJami}`); hammaQarsak(null, 2.8); } if (ofisOchiq) panel(); }
function ishBer(p, ish, loyiha, muddat, jim) { const L = ISH[ish]; const ozgardi = p.ish !== ish; p.nom2 = loyiha || (ozgardi ? L.loyiha[X.filter((q) => q !== p && q.ish === ish).length % L.loyiha.length] : p.nom2); p.muddat = muddat || L.muddat; if (!ozgardi && (ish !== 'syomka' || joyTop(p) === p.uy)) return yangila(); if (p === gongda) { p.ish = ish; return yangila(); }
  p.ish = ish; const uy = joyTop(p); if (uy !== p.uy || p.pose === 'yur') { p.uy = uy; p.bor(uy); } else p.pose = holatTop(ish, JOY[uy].t); if (!jim) xabar(`${p.ism}: ${L.nom}`); if (ish !== 'dam' && (!jonliRejim || korilgan)) jarvisIsh(p); yangila(); }
function almash() { const l = X.filter((p) => !p.yoq && !p.on && !p.navbat.length && p !== gongda); if (l.length < 4) return; const a = l[Math.random() * l.length | 0], b = l.filter((p) => p.ish !== a.ish)[Math.random() * l.filter((p) => p.ish !== a.ish).length | 0]; if (!b) return;
  [a.ish, b.ish] = [b.ish, a.ish]; [a.nom2, b.nom2] = [b.nom2, a.nom2]; [a.muddat, b.muddat] = [b.muddat, a.muddat]; [a.uy, b.uy] = [b.uy, a.uy]; a.bor(a.uy); b.bor(b.uy); xabar(`${a.ism} va ${b.ism} ish almashdi`); yangila(); }
function bor_yoq(p, yoq) { if (!!p.yoq === !!yoq) return; p.yoq = yoq; p.o.g.visible = !yoq; if (!yoq) { p.navbat = []; p.joylash(); } else { p.uy = null; if (tanlangan === p) tanla(null); } yangila(); }

/* ---- Boshqaruv ---- */
let tanlangan = null, xona = 'hammasi', jonliRejim = false, ofisOchiq = 0, zona = 'kamin';
const ZONA = { kamin: ['Kamin', .43], lava: ['Lava devor', 1.22], pushti: ['Pushti devor', -1.12], oy: ['Oy devori', PI - .5] };
const XONA = { hammasi: ['Hammasi'], jamoa: ['Jamoa xonasi', 362, 542, 601, 737, 1.6], resepshen: ['Resepshen', 597, 479, 860, 737, 1.6], white: ['White', 504, 200, 845, 483, 2.7], black: ['Black', 837, 200, 1217, 581, 2.7] };
$('#belgilar').innerHTML = X.map((p) => `<div class="belgi" id="b-${p.id}"><b><i></i><span></span></b><small></small></div>`).join('');
$('#jamoa').innerHTML = X.map((p) => `<button id="j-${p.id}"><span class="dot"></span><b></b><p><span></span><i></i></p></button>`).join('');
$('#xonalar').innerHTML = Object.keys(XONA).map((k) => `<button data-xona="${k}">${XONA[k][0]}</button>`).join('');
const BE = X.map((p) => $('#b-' + p.id));
function yangila() { document.body.classList.toggle('ichkari', xona !== 'hammasi' || !!tanlangan); $('#zona').hidden = xona !== 'black' || !!tanlangan; document.querySelectorAll('#zona button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.zona === zona)); X.forEach((p, i) => { const n = ISH[p.ish], b = BE[i]; b.hidden = !!p.yoq; b.querySelector('span').textContent = p.ism; { const e = b.querySelector('i'); e.textContent = p.dar.d + 1; e.style.background = DARAJA[p.dar.d][1]; } b.lastChild.textContent = p.yozuv || (p.pose === 'yur' ? 'yo\'lda' : n.nom); b.classList.toggle('katta', !!p.yozuv || p === tanlangan); p.eni = 0;
    const j = $('#j-' + p.id); j.classList.toggle('yoq', !!p.yoq); j.querySelector('.dot').style.background = p.kor.kiyim; j.querySelector('b').textContent = p.ism; j.querySelector('span:not(.dot)').textContent = p.yoq || (p.on ? 'Online, ' + n.nom.toLowerCase() : n.nom); j.querySelector('i').textContent = p.yoq || p.ish === 'dam' ? '' : ': ' + p.nom2; j.setAttribute('aria-pressed', p === tanlangan); });
  const ishda = X.filter((p) => !p.yoq).length; $('#soni').textContent = `${ishda} kishi ishda`; document.querySelectorAll('#xonalar button').forEach((b) => b.setAttribute('aria-pressed', !tanlangan && b.dataset.xona === xona)); if (tanlangan || ofisOchiq) panel(); }
const tug = (on, attr, txt, cl = '', st = '') => `<button class="${cl}" ${attr} aria-pressed="${!!on}" ${st ? `style="background:${st}"` : ''} ${cl ? `aria-label="Rang ${st}"` : ''}>${txt}</button>`;
const toza = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
function panel() { const p = tanlangan, e = $('#panel'); e.hidden = !p && !ofisOchiq; document.body.classList.toggle('ochiq', !!p || !!ofisOchiq); if (!p) { if (ofisOchiq) e.innerHTML = ofisOyna(); return; } const n = ISH[p.ish], k = p.kor, y = e.scrollTop;
  e.innerHTML = `<button id="yop" aria-label="Yopish">×</button><h2>${toza(p.ism)}</h2><p>${p.on ? 'Online ishlaydi<br>' : ''}${n.nom}: ${toza(p.nom2)}<br>${toza(p.muddat)}</p>${darajaQator(p)}
  ${jonliRejim ? '' : `<h3>Darajani sinab ko'rish</h3><div class="qator">${DARAJA.map(([n], i) => tug(p.dar.d === i, `data-dar="${i}"`, n)).join('')}</div><h3>Boshqa ish berish</h3><div class="qator">${Object.keys(ISH).filter((i) => !p.on || i !== 'syomka').map((i) => tug(p.ish === i, `data-ish="${i}"`, ISH[i].nom)).join('')}</div>`}
  ${jonliRejim && !meniki(p) ? '' : `<h3>Ko'rinishi</h3><div class="qator">${Object.keys(SOCH).map((s) => tug(k.soch === s, `data-soch="${s}"`, SOCH[s])).join('')}${Object.keys(QOSH).map((s) => tug(k[s], `data-x="${s}"`, QOSH[s])).join('')}</div>
  <h3>Kiyim rangi</h3><div class="qator ranglar">${KIYIM.map((c) => tug(k.kiyim === c, `data-rang="${c}"`, '', 'rang', c)).join('')}</div>`}`; e.scrollTop = y; }
$('#panel').addEventListener('click', (ev) => { const b = ev.target.closest('button'), p = tanlangan; if (!b) return; const d = b.dataset; if (b.id === 'yop') { ofisOchiq = 0; return p ? tanla(null) : (panel(), olcham()); } if (d.osish) { const n = +d.osish, eski = ofisD; mijozSoni = OSISH[n].n || 6; chizMijoz(mijozSoni, 0, mijozJami); osish(mijozSoni, n < eski); if (n < eski && xona !== 'hammasi') xonaga('hammasi'); return panel(); } if (!p) return; if (d.dar) return darajaOshdi(p, { d: +d.dar, foiz: 12, qoldi: 88, birlik: BIRLIK[p.ish] || 'video' }), panel(); if (d.ish) return ishBer(p, d.ish);
  if (d.soch) p.kor.soch = d.soch; if (d.x) p.kor[d.x] = p.kor[d.x] ? 0 : 1; if (d.rang) p.kor.kiyim = d.rang; p.o.kiyin(p.kor); yangila();
  if (jonliRejim) return korSaqla(p);
  try { localStorage.setItem('kadr-ofis-kor2', JSON.stringify(Object.fromEntries(X.map((q) => [q.id, q.kor])))); } catch (e) {} });
function tanla(p) { if (p) ofisOchiq = 0; tanlangan = p === tanlangan || (p && p.yoq) ? null : p; if (!tanlangan) burilish = 1; panel(); yangila(); olcham(); }
function xonaga(k) { if (k !== xona) zona = 'kamin'; xona = k; if (tanlangan) tanla(null); burilish = 1; olcham(); yangila(); }
X.forEach((p) => $('#j-' + p.id).addEventListener('click', () => tanla(p)));
$('#xonalar').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) xonaga(b.dataset.xona); });
$('#zona').innerHTML = Object.keys(ZONA).map((k) => `<button data-zona="${k}">${ZONA[k][0]}</button>`).join(''); $('#zona').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { zona = b.dataset.zona; burilish = 1; yaqin = 1; yangila(); } });
$('#ofisd').addEventListener('click', () => { const k = !ofisOchiq; if (tanlangan) tanla(null); ofisOchiq = k ? 1 : 0; if (k) xonaga('hammasi'); panel(); olcham(); });
$('#darajab').addEventListener('click', () => { const l = X.filter((p) => !p.yoq && !p.navbat.length && p.dar.d < 5); const p = l[Math.random() * l.length | 0]; if (p) darajaOshdi(p, { d: p.dar.d + 1, foiz: 4, qoldi: 96, birlik: p.dar.birlik }); });
$('#yakunb').addEventListener('click', () => yakunBoshla()); $('#yakun').addEventListener('click', yakunTugat); addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (YK) yakunTugat(); else if (ofisOchiq || tanlangan) { ofisOchiq = 0; tanlangan ? tanla(null) : panel(); } } });
$('#qabul').addEventListener('click', () => qabul()); $('#mijoz').addEventListener('click', () => yangiMijoz()); $('#almash').addEventListener('click', almash); $('#kun').addEventListener('click', () => vaqt(!tun));
let tv = 0, tvT = 0, tvN = -1; $('#tvb').addEventListener('click', () => { tv = tv ? 0 : 1; tvT = 0; tvN = -1; document.body.classList.toggle('tv', !!tv); $('#tvb').textContent = tv ? 'Boshqaruvga qaytish' : 'TV rejimi'; if (tanlangan) tanla(null); xonaga('hammasi'); olcham(); });
const TVX = ['hammasi', 'jamoa', 'resepshen', 'white', 'black'], TVV = [() => qabul(), () => almash(), () => yangiMijoz(), () => $('#darajab').click()];

/* ---- Kamera: tanlangan xona ekranga to'liq sig'adi ---- */
const C = new T.OrbitControls(cam, R.domElement); Object.assign(C, { enablePan: false, enableDamping: true, dampingFactor: .08, minPolarAngle: .35, maxPolarAngle: 1.3, rotateSpeed: .6 });
const AZ = .43, EL = .72, tomonga = (az, el) => V(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
const HUDUD = [[354, 542, 612, 737, 0], [504, 191, 860, 737, 0], [837, 191, 1217, 581, 0], [504, 191, 1217, 213, 3.6], [362, 542, 500, 737, 3]];
let mq = { n: V(0, 1, 0), d: 30 }, yaqin = 0, burilish = 0, joyE = { ong: 0, past: 0, tepa: 0 };
function sigdir(k, az = AZ, el = EL) { const N = tomonga(az, el), ONG = V(Math.cos(az), 0, -Math.sin(az)), TEPA = V().crossVectors(N, ONG), q = [];
  if (k === 'hammasi') { [...HUDUD, [866, 587, 1217, 738, 0], ...(ofisD > 3 ? [[930, 178, 1150, 180, 6.2]] : []), ...(ofisD > 4 ? [[545, 110, 760, 170, 7.4]] : [])].forEach(([a, b, c, d, h]) => [[a, b], [c, b], [a, d], [c, d]].forEach(([x, z]) => q.push(V(X_(x), h, Z_(z))))); }
  else { const [, a, b, c, d, h] = XONA[k], m = V(X_((a + c) / 2), 0, Z_((b + d) / 2)); [[a, b], [c, b], [a, d], [c, d]].forEach(([x, z]) => { const p = V(X_(x), 0, Z_(z)); q.push(p); if ((p.x - m.x) * N.x + (p.z - m.z) * N.z < 0) q.push(V(p.x, h, p.z)); }); } // uzoqdagi burchaklarda devor ham ko'rinsin
  let u0 = 1e9, u1 = -1e9, v0 = 1e9, v1 = -1e9, ch = 0; q.forEach((p) => { const u = p.dot(ONG), w = p.dot(TEPA); u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, w); v1 = Math.max(v1, w); ch += p.dot(N) / q.length; });
  const w = innerWidth - joyE.ong, h = innerHeight - joyE.past - joyE.tepa, vf = Math.tan(cam.fov * PI / 360) * 2, d = Math.max((v1 - v0) / (vf * h / innerHeight), (u1 - u0) / (vf * w / innerHeight)) * 1.08; return { n: ONG.multiplyScalar((u0 + u1) / 2).add(TEPA.multiplyScalar((v0 + v1) / 2)).add(N.multiplyScalar(ch)), d, az, el }; }
function olcham() { const w = innerWidth, h = innerHeight, tik = w < 801; R.setSize(w, h, false); cam.aspect = w / h; joyE = YK ? (w < h ? { ong: 0, past: h * .12, tepa: h * .33 } : { ong: 0, past: h * .06, tepa: h * .2 }) : tv ? { ong: 0, past: 20, tepa: 60 } : tik ? { ong: 0, past: tanlangan || ofisOchiq ? h * .5 : 150, tepa: tanlangan ? 20 : 120 } : { ong: 284, past: $('#voqea').offsetHeight + 32, tepa: xona === 'hammasi' && !tanlangan ? 150 : xona === 'black' && !tanlangan ? 130 : 76 }; C.minDistance = 5; C.maxDistance = 200; yaqin = 1; }
let sx = 0, sy = 0; const sur = (f) => { sx += (joyE.ong / 2 - sx) * f; sy += ((joyE.past - joyE.tepa) / 2 - sy) * f; cam.setViewOffset(innerWidth, innerHeight, sx, sy, innerWidth, innerHeight); };
addEventListener('resize', olcham);
let bos; R.domElement.addEventListener('pointerdown', (e) => { bos = [e.clientX, e.clientY]; }); R.domElement.addEventListener('wheel', () => { yaqin = 0; }, { passive: true });
R.domElement.addEventListener('pointerup', (e) => { if (!bos || Math.hypot(e.clientX - bos[0], e.clientY - bos[1]) > 6) return; const r = new T.Raycaster(); r.setFromCamera(new T.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2), cam); const h = r.intersectObjects([...X.filter((p) => !p.yoq).map((p) => p.urilma), JV.urilma])[0]; if (h && h.object.userData.j) jarvisAyt(jarvisKun(), 5); else if (h) tanla(h.object.userData.x); });

/* ---- Belgilar bir-birini yopmasin ---- */
const v = V();
function belgilar() { const l = []; X.forEach((p, i) => { if (p.yoq) return; if (p.on) { v.copy(p.nuqta()); v.y += .66; } else { p.o.head.getWorldPosition(v); v.y += p.nish ? 1 : .64; } v.project(cam); const e = BE[i]; if (!p.eni) { p.eni = e.offsetWidth; p.boyi = e.offsetHeight; } const m = p.eni / 2 + 4, x = (v.x + 1) / 2 * innerWidth; l.push({ p, e, x: x > -40 && x < innerWidth + 40 ? Math.min(innerWidth - m, Math.max(m, x)) : x, y: (1 - v.y) / 2 * innerHeight, w: p.eni, h: p.boyi }); });
  if (!gapE.hidden) { if (!JV.eni) { JV.eni = gapE.offsetWidth; JV.boyi = gapE.offsetHeight; } v.copy(JV.g.position); v.y += .95; v.project(cam); const m = JV.eni / 2 + 8, o = innerWidth - joyE.ong; l.push({ p: JV, e: gapE, x: Math.min(o - m, Math.max(m, (v.x + 1) / 2 * innerWidth)), y: (1 - v.y) / 2 * innerHeight, w: JV.eni, h: JV.boyi }); }
  l.sort((a, b) => b.y - a.y); const q = []; l.forEach((a) => { let y = a.y - 7; for (let n = 0; n < 14; n++) { const t = q.find((b) => Math.abs(b.x - a.x) < (a.w + b.w) / 2 + 3 && y > b.t - 3 && y - a.h < b.y + 3); if (!t) break; y = t.t - 4; } a.t = y - a.h; q.push({ x: a.x, w: a.w, y, t: a.t }); const s = a.p; s.ky = s.ky === undefined ? a.y - y : s.ky + (a.y - y - s.ky) * .25; a.e.style.setProperty('--h', Math.max(5, s.ky - 1).toFixed(0) + 'px'); a.e.style.transform = `translate(${a.x.toFixed(1)}px,${(a.y - s.ky).toFixed(1)}px) translate(-50%,-100%)`; }); }

/* ---- Jonli ma'lumot: dashboard ichida ochilganda har 20 soniyada yangilanadi ---- */
let korilgan = null, men = '', ceo = false, korT = 0;
const meniki = (p) => ceo || p.ism === men, bosh = () => ({ 'Content-Type': 'application/json', 'X-Token': localStorage.getItem('km_token') || '' });
function korSaqla(p) { korT = Date.now(); fetch('/api/ofis/kor', { method: 'POST', headers: bosh(), body: JSON.stringify({ ism: p.ism, kor: p.kor }) }).then((r) => { if (!r.ok) xabar('Saqlanmadi, qayta urinib ko\'ring'); }).catch(() => xabar('Aloqa yo\'q, saqlanmadi')); }
function jonli(d) { jonliRejim = true; document.body.classList.add('jonli'); $('#izoh').innerHTML = '<a href="/">Dashboardga qaytish</a>'; men = d.men || ''; ceo = !!d.ceo;
  if (Date.now() - korT > 40000) X.forEach((p) => { const k = d.kor && d.kor[p.ism]; if (k && Object.keys(k).some((q) => (k[q] || 0) !== (p.kor[q] || 0))) { Object.assign(p.kor, k); p.o.kiyin(p.kor); } });
  const royxat = new Set((d.xodimlar || []).map((q) => q.ism)); X.forEach((p) => { if (!royxat.has(p.ism)) bor_yoq(p, YOQ); });
  (d.xodimlar || []).forEach((q) => { const p = X.find((e) => e.ism === q.ism); if (!p) return; bor_yoq(p, q.yoq || ''); if (!q.yoq && ISH[q.ish]) { p.xona = q.xona || ''; ishBer(p, q.ish, q.loyiha, q.muddat, 1); } if (q.daraja && !q.yoq && ['d', 'foiz', 'qoldi', 'birlik'].some((k) => q.daraja[k] !== p.dar[k])) darajaOshdi(p, q.daraja, !korilgan); });
  if (d.kun) kunD = d.kun;
  if (d.bosqich) { bosqich = d.bosqich; chizKanban(bosqich); }
  if (d.mijoz) { const n = d.mijoz.soni, eski = mijozSoni; mijozJami = d.mijoz.maqsad || 30; if (korilgan && n > eski) yangiMijoz(n); else { mijozSoni = n; if (!korilgan || n !== eski) { chizMijoz(n, 0, mijozJami); osish(n, true); } } }
  const v2 = d.voqealar || []; if (!korilgan) korilgan = new Set(v2.map((e) => e.id)); else v2.filter((e) => !korilgan.has(e.id)).forEach((e) => { korilgan.add(e.id); const p = X.find((q) => q.ism === e.ism); if (p) qabul(p, e.matn); }); yangila(); }
async function sorov() { const h = new Date().getHours(); if (korilgan && (document.hidden || (tv && h < 6))) return setTimeout(sorov, 20000); // ko'rilmayotganda va televizor tunda yoniq qolsa server bezovta qilinmaydi
  try { const r = await fetch('/api/ofis', { headers: bosh() }); if (r.status === 401 || r.status === 403) return location.replace('/'); if (!r.ok) throw r.status; jonli(await r.json()); const y = $('#yuk'); if (y) y.remove(); } catch (e) { ($('#yuk') || $('#izoh')).textContent = 'Aloqa yo\'q, qayta ulanmoqda'; } setTimeout(sorov, korilgan ? 20000 : 5000); } // birinchi javobgacha parda turadi: namunaviy ishlar ko'rinmaydi

/* ---- Aylanish ---- */
const soat = new T.Clock(); let kadr = 0, yakunKuni = 0; const efirH = [null, null];
function tick() {
  requestAnimationFrame(tick); if (document.hidden) { soat.getDelta(); return; }
  const dt = Math.min(soat.getDelta(), .05), t = soat.elapsedTime; kadr++; qadam(dt, t); if (kadr > 2 && kadr % 2) onlaynChiz();
  if (kadr % 2) R.shadowMap.needsUpdate = true; R.render(S, cam); belgilar();
}
function kadrChiz(dt, t, tez) { kadr++; qadam(dt, t); if (tez) return; onlaynChiz(1); R.shadowMap.needsUpdate = true; R.render(S, cam); belgilar(); } // video: har kadr alohida chiziladi
function qadam(dt, t) {
  X.forEach((p) => { if (!p.yoq) p.yur(dt); });
  const kim = (j) => X.find((p) => p.joy === j && !p.yoq && p.pose !== 'yur' && !p.navbat.some((n) => n.bor));
  const kc = [kim('C0'), kim('C1')]; kc.forEach((k, i) => { if (!!k !== efirH[i]) { efirH[i] = !!k; efir[i](!!k); } KAM[i].k.rotation.y = 1.72 + (k ? Math.sin(k.t * .6) * .1 : 0); KAM[i].led.material.emissiveIntensity = k && Math.sin(t * 6) > 0 ? 4 : .1; });
  mehmonlar.forEach((m) => { const on = m.kam === 'C0' ? kc[0] : kc[1]; m.k += ((on ? 1 : 0) - m.k) * Math.min(1, dt * 6); m.g.visible = m.k > .02; if (!m.g.visible) return; m.g.scale.setScalar(m.k * .97); m.N = { ...TIK, ...HOLAT.gap(sokin ? 1 : t + m.f) }; m.N.hy *= Math.sign(m.g.rotation.y) || 1; m.qoy(dt); });
  if (kadr % 6 === 0) { const m = ['T0', 'T1', 'T2', 'B1', 'B2'].map(kim).filter((p) => p && p.ish === 'montaj'); const k = m[(t / 9 | 0) % (m.length || 1)]; chizEkran(sokin ? 3 : t, k && { ism: k.ism, loyiha: k.nom2 }); }
  { const yozadi = X.some((p) => !p.yoq && p.uy === 'D0'), f = sokin ? 1 : 1 - Math.exp(-dt * 3); doskaG.position.x += (X_(yozadi ? 733 : 702) - doskaG.position.x) * f; doskaG.position.z += (Z_(yozadi ? 590 : 602) - doskaG.position.z) * f; doskaG.rotation.y += ((yozadi ? DOSKA_B : AZ + PI / 2) - doskaG.rotation.y) * f; } // yozadigan odam bo'lmasa doska chetga buriladi, divan to'silmaydi
  if (kadr % 6 === 2) chizMon(sokin ? 3 : t, ['T0', 'T1', 'T2'].map((j) => !!kim(j))); if (kadr % 6 === 4) { const y = kim('D0'); chizDoska(sokin ? 0 : dt * 6, y && y.hozir === 'yoz', !y); } if (kadr % 5 === 1) chizOlov(sokin ? 1 : t); if (kadr % 5 === 3) { const a = X.find((p) => p.hozir === 'ai' && !p.on); if (a) holoM.position.x = a.o.g.position.x; chizHolo(sokin ? 4 : t, !!a); }
  if (kutuv.length && !band) { const i = kutuv.findIndex(([p]) => !p.navbat.length && !p.yoq); if (i >= 0) qabul(...kutuv.splice(i, 1)[0]); }
  if (mijozPop > 0) { mijozPop = Math.max(0, mijozPop - dt * .8); if (kadr % 2 === 0 || !mijozPop) chizMijoz(mijozSoni, mijozPop, mijozJami); }
  gongT += dt; gongD.rotation.z = gongT < 5 ? Math.sin(gongT * 9) * .42 * Math.exp(-gongT * .9) : 0;
  const dm = X.filter((p) => p.hozir === 'dam' && !p.yoq).slice(0, 10); bug.forEach((s, i) => { const p = sokin ? 0 : dm[i / 3 | 0]; s.visible = !!p; if (!p) return; const f = (t * .42 + i / 3) % 1; if (i % 3 === 0) p.o.cup.getWorldPosition(p.kr ||= V()); s.layers.set(p.on ? 1 : 0); s.position.set(p.kr.x + Math.sin(t * 2.2 + i * 2) * .025, p.kr.y + .1 + f * .3, p.kr.z); s.scale.setScalar(.07 + f * .13); s.material.opacity = .75 * Math.sin(f * PI); });
  const sm = X.filter((p) => p.hozir === 'smm' && !p.yoq && !p.on); yuraklar.forEach((s, i) => { const p = sm.length && !sokin ? sm[i % sm.length] : 0; s.visible = !!p; if (!p) return; const f = (t * .3 + i / 14) % 1, g = p.o.g.position; s.position.set(g.x + Math.sin(p.yaw) * .4 + Math.sin(t * 2 + i * 2) * .14, 1.15 + f * 1.5, g.z + Math.cos(p.yaw) * .4); s.scale.setScalar((.13 + i % 3 * .05) * Math.sin(f * PI)); });
  if (kd[0].t < 5) { kd.forEach((k, i) => { k.t += dt; k.vy -= 7 * dt; const s = Math.exp(-dt * 1.4); k.vx *= s; k.vz *= s; k.vy = Math.max(k.vy, -1.5); k.x += k.vx * dt; k.y = Math.max(.03, k.y + k.vy * dt); k.z += k.vz * dt; D.position.set(k.x, k.y, k.z); if (k.y > .04) D.rotation.set(k.r + k.t * k.s, k.r * 2, k.t * k.s * .6); else D.rotation.set(PI / 2, 0, k.r); D.scale.setScalar(k.t > k.u ? Math.max(0, 1 - (k.t - k.u) * 2) : 1); D.updateMatrix(); kon.setMatrixAt(i, D.matrix); }); kon.instanceMatrix.needsUpdate = true; }
  if (tv && !YK && jonliRejim && kadr % 300 === 0) { const s = new Date(); if (s.getHours() === 19 && s.getMinutes() < 5 && yakunKuni !== s.getDate()) { yakunKuni = s.getDate(); yakunBoshla(); } } // televizorda har kuni 19:00 da kun yakuni o'zi chiqadi
  if (tv && !YK) { tvT += dt; const n = tvT / 9 | 0; if (n !== tvN) { tvN = n; if (!jonliRejim && n % 2 === 0) TVV[(n / 2 | 0) % 4](); if (!band) { xona = TVX[n % 5]; if (xona === 'black') zona = Object.keys(ZONA)[(n / 5 | 0) % 4]; } } if (gongda) xona = 'resepshen'; yaqin = 1; burilish = 1; }
  darajaQadam(dt, t); jarvisQadam(dt, t); if (kadr % 5 === 2) chizKatta(sokin ? 1.5 : t);
  // kamera
  if (YK) yakunQadam(dt); else { const f = 1 - Math.exp(-dt * (tv ? 1.7 : 3.4)); if (tanlangan) { const g = tanlangan.nuqta(); v.set(g.x, tanlangan.on ? 1.3 : .95, g.z); mq = { n: v, d: sigdir('jamoa').d * (innerWidth < 801 ? .8 : .66), az: AZ, el: EL }; } else mq = xona === 'black' ? sigdir(xona, ZONA[zona][1], zona === 'kamin' ? EL : .5) : sigdir(xona); const eski = C.target.clone(); C.target.lerp(mq.n, f); cam.position.add(C.target.clone().sub(eski));
    const d = cam.position.clone().sub(C.target); let L = d.length(), az = Math.atan2(d.x, d.z), el = Math.asin(d.y / L); if (yaqin || tanlangan) { L += (mq.d - L) * f; if (Math.abs(L - mq.d) < .05) yaqin = 0; }
    if (burilish) { const da = burch(mq.az - az), de = mq.el - el; az += da * f * .8; el += de * f * .8; if (Math.abs(da) + Math.abs(de) < .01 && !tv) burilish = 0; }
    cam.position.copy(C.target).add(tomonga(az, el).multiplyScalar(L)); const erkin = burilish || (xona === 'black' && !tanlangan); C.minAzimuthAngle = erkin ? -Infinity : -.5; C.maxAzimuthAngle = erkin ? Infinity : 1.3; sur(f); C.update(dt); }
  // Black xonada kameraga orqasini o'girgan devor yashiriladi
  { const x = cam.position.x - C.target.x, z = cam.position.z - C.target.z, L = Math.hypot(x, z), bl = YK ? YK.qora : xona === 'black' && !tanlangan, on = { N: z / L > -.12, W: bl && x / L > .06, E: bl && x / L < -.06, S: bl && z / L < -.12 }; Object.keys(DV).forEach((k) => { const g = DV[k], m = on[k] ? 1 : .001; if (g.scale.y !== m) g.scale.y = Math.abs(m - g.scale.y) < .004 || YK ? m : g.scale.y + (m - g.scale.y) * Math.min(1, dt * 7); g.visible = g.scale.y > .02; }); osishQadam(dt, z / L < -.12); }
}
osish(mijozSoni, true); olcham(); { const m = sigdir('hammasi'); C.target.copy(m.n); cam.position.copy(m.n).add(tomonga(AZ, EL).multiplyScalar(m.d)); sur(1); }
const soatH = new Date().getHours(); vaqt(soatH < 7 || soatH >= 18); yangila();
const yozuvlar = () => { chizNom(); chizResep(); chizOnl(); chizMijoz(mijozSoni, 0, mijozJami); chizBelgi(mijozSoni); chizBino(); chizKanban(bosqich); efirH.fill(null); X.forEach((p) => { p.eni = 0; }); }; yozuvlar();
Promise.all(['800 50px Onest', '600 40px Onest', '700 62px Caveat'].map((f) => document.fonts.load(f))).catch(() => {}).then(yozuvlar);
if (!/[?&]video/.test(location.search)) tick(); if (/^\/ofis(\/|$)/.test(location.pathname)) sorov(); else $('#yuk').remove();
self.ofis = { kadrChiz, R, S, cam, C, X, JOY, qabul, yangiMijoz, ishBer, almash, vaqt, tanla, xonaga, jonli, qadam, yangila, osish, darajaOshdi, zonaga: (k) => { zona = k; burilish = yaqin = 1; yangila(); }, JV, yakunBoshla, yakunTugat, yakunVideo, get YK() { return YK; }, set kun(d) { kunD = d; }, set mijoz(n) { mijozSoni = n; chizMijoz(n, 0, mijozJami); osish(n, true); } }; // sinov uchun
