/* Kadr virtual ofis: qahramonlar va harakatlar */
const BOSH = ['y', 'tx', 'ty', 'tz', 'hx', 'hy', 'hz', 'lsx', 'lsz', 'le', 'rsx', 'rsz', 're', 'lh', 'lk', 'rh', 'rk'];
const TIK = { y: .79, tx: 0, ty: 0, tz: 0, hx: 0, hy: 0, hz: 0, lsx: 0, lsz: .12, le: -.15, rsx: 0, rsz: .12, re: -.15, lh: 0, lk: 0, rh: 0, rk: 0 };
function odam(kor, teri = '#f2bd92', sochR = '#2b1c16') {
  const g = new T.Group(), o = { g, P: { ...TIK } }; S.add(g);
  const sk = M(teri, .75), shim = M('#2b3560', .9), poy = M('#ffffff', .6);
  o.hips = grp([0, .79, 0], g); o.tor = grp([0, 0, 0], o.hips);
  o.kiy = new T.MeshStandardMaterial({ color: kor.kiyim, roughness: .9 }); o.kiy.userData.alohida = 1;
  const t = cap(.205, .26, o.kiy, [0, .3, 0], o.tor); t.scale.set(1.12, 1, .86);
  const b = cap(.17, .04, shim, [0, .04, 0], o.tor); b.scale.set(1.2, 1, .95);
  cyl(.075, .085, .12, sk, [0, .62, 0], o.tor, 16);
  o.head = grp([0, .66, 0], o.tor); const h = ball(.3, sk, [0, .24, 0], o.head); h.scale.set(.96, 1, .94);
  [-1, 1].forEach((s) => { ball(.06, sk, [s * .285, .22, 0], o.head).scale.x = .6;
    const e = ball(.036, M('#1a1420', .25), [s * .105, .25, .262], o.head); e.scale.set(.85, 1.25, .5); (o.koz ||= []).push(e);
    ball(.011, new T.MeshBasicMaterial({ color: '#fff' }), [s * .105 + .012, .268, .282], o.head);
    const q = cap(.011, .055, M(sochR, .9), [s * .108, .335, .262], o.head); q.rotation.z = PI / 2 + s * .12; q.castShadow = false;
    const yo = ball(.045, M('#f59a86', .9), [s * .17, .165, .222], o.head); yo.scale.set(1, .7, .3); });
  ball(.032, M('#e9a87c', .8), [0, .195, .288], o.head);
  const lab = mesh(new T.TorusGeometry(.055, .011, 8, 16, PI * .8), M('#9c3d35', .7), [0, .15, .268], o.head, 0); lab.rotation.z = PI * 1.1;
  o.arm = [-1, 1].map((s) => { const a = grp([s * .265, .47, 0], o.tor); cap(.078, .18, o.kiy, [0, -.13, 0], a); const e = grp([0, -.27, 0], a); cap(.062, .17, sk, [0, -.11, 0], e); ball(.078, sk, [0, -.26, 0], e); return { a, e, s }; });
  o.leg = [-1, 1].map((s) => { const a = grp([s * .112, 0, 0], o.hips); cap(.098, .2, shim, [0, -.17, 0], a); const k = grp([0, -.36, 0], a); cap(.083, .2, shim, [0, -.15, 0], k); box(.17, .12, .3, poy, [0, -.37, .05], k, .055); return { a, k }; });
  const cup = grp([0, -.3, .06], o.arm[1].e); cyl(.075, .062, .15, M('#ff5a3c', .5), [0, 0, 0], cup, 20); cyl(.066, .066, .006, M('#5a3420', .35), [0, .074, 0], cup, 20); mesh(new T.TorusGeometry(.042, .013, 8, 18), M('#ff5a3c', .5), [.095, 0, 0], cup, 0); yigish(cup); cup.visible = false; o.cup = cup;
  const mar = cap(.018, .12, M('#ff5a3c', .5), [0, -.33, .05], o.arm[1].e); mar.rotation.x = 1.2; mar.visible = false; o.mar = mar;
  o.kiyin = (k) => { o.kiy.color.set(k.kiyim); if (o.bezak) o.head.remove(o.bezak); const z = o.bezak = grp([0, .24, 0], o.head), sm = M(sochR, .85);
    const qop = (r, m, th, rx) => { const q = mesh(new T.SphereGeometry(r, 32, 20, 0, PI * 2, 0, th), m, null, z); q.rotation.x = rx; return q; };
    if (k.soch === 'qisqa') { qop(.318, sm, PI * .5, -.42); const f = cap(.085, .26, sm, [.02, .215, .16], z); f.rotation.set(0, .1, PI / 2 + .12); }
    if (k.soch === 'jingalak') { qop(.31, sm, PI * .5, -.45); for (let i = 0; i < 26; i++) { const a = i * 2.4, y = 1 - i / 26 * .95, r = Math.sqrt(1 - y * y); const zz = Math.cos(a) * r; if (zz > .55 && y < .55) continue; ball(.095, sm, [Math.sin(a) * r * .28, y * .28 + .03, zz * .28 - .02], z, 10); } }
    if (k.soch === 'uzun') { qop(.325, sm, PI * .52, -.5); const b1 = cap(.2, .34, sm, [0, -.2, -.17], z); b1.scale.set(1.35, 1, .62); [-1, 1].forEach((s) => { const c = cap(.06, .34, sm, [s * .27, -.1, .06], z); c.rotation.z = s * .08; }); }
    if (k.soch === 'dum') { qop(.322, sm, PI * .5, -.46); ball(.07, sm, [0, .16, -.31], z, 14); const d = cap(.085, .3, sm, [0, -.08, -.38], z); d.rotation.x = -.22; ball(.05, M('#ff5a3c', .8), [0, .12, -.35], z, 12); [-1, 1].forEach((s) => { const c = cap(.035, .13, sm, [s * .28, .02, .12], z); c.rotation.z = s * .1; }); }
    if (k.soch === 'turmak') { qop(.322, sm, PI * .5, -.46); ball(.14, sm, [0, .33, -.12], z, 18); [-1, 1].forEach((s) => { const c = cap(.035, .1, sm, [s * .285, .02, .1], z); c.rotation.z = s * .1; }); }
    if (k.quloqchin) { const q = M('#1b2138', .5), b = mesh(new T.TorusGeometry(.345, .024, 8, 28, PI), q, [0, .02, -.02], z); [-1, 1].forEach((s) => { const c = cyl(.092, .092, .07, M('#ff5a3c', .6), [s * .335, -.01, -.01], z, 18); c.rotation.z = PI / 2; }); }
    if (k.soch === 'romol') { const rm = M(k.kiyim === '#f4efe6' ? '#ff8fb3' : '#fff0dc', .95, { side: 2 }); const q = mesh(new T.SphereGeometry(.335, 36, 24, 0, PI * 2, PI * .235, PI * .765), rm, null, z); q.rotation.x = PI / 2 + .12; q.scale.set(1, 1.02, 1.03); q.position.y = .012; const e = cap(.2, .1, rm, [0, -.3, -.03], z); e.scale.set(1.3, .8, 1.02); const h2 = mesh(new T.TorusGeometry(.232, .024, 10, 40), rm, [0, .036, .232], z); h2.rotation.x = .12; h2.scale.y = 1.05; }
    if (k.soch === 'kepka') { qop(.312, sm, PI * .55, -.5); const km = M('#2456f0', .8); qop(.336, km, PI * .43, -.12); const s = cyl(.21, .21, .03, km, [0, .1, .32], z); s.scale.z = .85; s.rotation.x = .14; ball(.03, km, [0, .335, -.03], z); }
    if (k.soqol) { const q = mesh(new T.SphereGeometry(.306, 32, 16, 0, PI * 2, PI * .66, PI * .34), sm, [0, .004, .008], z); q.rotation.x = -.38; q.scale.set(.98, 1.02, .98); }
    if (k.kozoynak) { const f = M('#1b2138', .4); [-1, 1].forEach((s) => { const r = mesh(new T.TorusGeometry(.078, .012, 8, 28), f, [s * .108, .012, .292], z); r.rotation.y = s * .16; const c = cap(.008, .22, f, [s * .24, .02, .15], z); c.rotation.x = PI / 2; c.rotation.z = s * -.35; }); const c = cap(.009, .03, f, [0, .02, .3], z); c.rotation.z = PI / 2; } yigish(z); };
  const tel = box(.075, .15, .018, M('#1b2138', .3), [.01, -.3, .07], o.arm[1].e, .01); tel.visible = false; o.tel = tel;
  const nb = grp([0, .17, .4], o.hips); box(.42, .025, .28, temir, [0, 0, 0], nb, .01); { const e = box(.42, .27, .02, temir, [0, .13, .17], nb, .01); e.rotation.x = .32; } nb.visible = false; o.nb = nb; yigish(nb);
  yigish(o.head, o.koz); yigish(o.tor, [o.head, ...o.arm.map((a) => a.a)]); o.arm.forEach((a) => { yigish(a.a, [a.e]); yigish(a.e, [cup, mar, tel]); }); o.leg.forEach((l) => { yigish(l.a, [l.k]); yigish(l.k); });
  o.kiyin(kor);
  o.qoy = (dt, tez = 10) => { const f = 1 - Math.exp(-dt * tez), P = o.P, N = o.N; BOSH.forEach((k) => { P[k] += (N[k] - P[k]) * f; });
    o.hips.position.y = P.y; o.tor.rotation.set(P.tx, P.ty, P.tz); o.head.rotation.set(P.hx, P.hy, P.hz);
    [['lsx', 'lsz', 'le'], ['rsx', 'rsz', 're']].forEach(([x, z, e], i) => { const a = o.arm[i]; a.a.rotation.set(P[x], 0, a.s * P[z]); a.e.rotation.x = P[e]; });
    [['lh', 'lk'], ['rh', 'rk']].forEach(([x, k], i) => { o.leg[i].a.rotation.x = P[x]; o.leg[i].k.rotation.x = P[k]; }); };
  return o;
}
const DAM_Q = [-1.7, -.8, -.6]; // krujka og'izga yetgandagi qo'l burchaklari
const hoplam = (t) => { const c = t % 5.2, k = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); }; return k((c - 1.6) / .7) * (1 - k((c - 3.7) / .7)); }; // 5 soniyada bir ho'plam
const OTIR = { y: .6, lh: -1.5, rh: -1.5, lk: 1.45, rk: 1.45 };
const HOLAT = {
  tik: (t) => ({ tz: Math.sin(t * 1.3) * .02, hy: Math.sin(t * .7) * .25 }),
  yur: (t) => { const s = Math.sin(t * 10), c = Math.cos(t * 10); return { y: .79 + Math.abs(c) * .04, lh: s * .62, rh: -s * .62, lk: Math.max(0, -c) * .8 + .08, rk: Math.max(0, c) * .8 + .08, lsx: -s * .55, rsx: s * .55, le: -.5, re: -.5, tx: .06, ty: s * .08 }; },
  montaj: (t) => { const m = Math.sin(t * .45); return { ...OTIR, tx: .12, hx: .1 + Math.sin(t * 3.4) * .035, hy: m * .16, hz: Math.sin(t * 1.7) * .04, lsx: -.72, le: -.98 + Math.sin(t * 17) * .07, lsz: .02, rsx: -.72 + Math.max(0, m) * -.08, re: -.98 + Math.sin(t * 15 + 1) * .07, rsz: m > .3 ? .28 : .02 }; },
  syomka: (t) => { const p = Math.sin(t * .6); return { tx: .1, ty: p * .1, hx: .08, hy: p * .06, lsx: -1.12, le: -.55, lsz: -.05, rsx: -1.2, re: -.5 + Math.sin(t * 2) * .03, rsz: .02, lh: -.12, rh: .14, rk: .06, y: .775 }; },
  yoz: (t) => ({ rsx: -1.85 + Math.sin(t * 7) * .1, rsz: .12 + Math.sin(t * 11) * .1, re: -.35 + Math.sin(t * 9) * .08, hx: -.12, lsx: .1, le: -.9, lsz: .3 }),
  oyla: (t) => ({ rsx: -.75, re: -2.15, rsz: -.12, lsx: -.55, le: -1.5, lsz: -.25, hx: -.14, hz: .16, hy: Math.sin(t * .8) * .2, tz: .03 }),
  dam: (t) => { const h = hoplam(t), a = (x, y) => x + (y - x) * h; return { ...OTIR, y: .56, tx: a(-.16, -.08), hx: a(.04, -.1), hy: (1 - h) * Math.sin(t * .5) * .32, rsx: a(-.5, DAM_Q[0]), re: a(-1.25, DAM_Q[1]), rsz: a(.02, DAM_Q[2]), lsx: -.28, lsz: -.05, le: -.62, lh: -1.45, rh: -1.55 }; },
  gap: (t) => ({ ...OTIR, y: .55, hy: -.3 + Math.sin(t * .9) * .12, hx: Math.sin(t * 5) * .05, rsx: -.8 + Math.sin(t * 2.4) * .3, re: -1.2 + Math.sin(t * 3.1) * .3, rsz: .25, lsx: -.6, le: -.9, lsz: .1 }),
  quvon: (t) => { const j = Math.abs(Math.sin(t * 6.5)); return { y: .79 + j * .22, lsx: -2.8, rsx: -2.8, lsz: .3 + Math.sin(t * 13) * .22, rsz: .3 - Math.sin(t * 13) * .22, le: -.3, re: -.3, hx: -.15, hz: Math.sin(t * 6.5) * .14, lh: -.2 * j, rh: -.2 * j, lk: .4 * j, rk: .4 * j }; },
  qarsak: (t) => { const c = Math.abs(Math.sin(t * 11)); return { lsx: -1.25, rsx: -1.25, le: -.75, re: -.75, lsz: -.12 - c * .2, rsz: -.12 - c * .2, hx: -.05, hz: Math.sin(t * 4) * .07 }; },
  otirQarsak: (t) => ({ ...OTIR, ...HOLAT.qarsak(t) }),
  noutbuk: (t) => { const m = Math.sin(t * .4); return { ...OTIR, y: .58, tx: .1, hx: .24 + Math.sin(t * 2.6) * .03, hy: m * .12, lsx: -.5, le: -.92 + Math.sin(t * 15) * .06, lsz: -.08, rsx: -.5, re: -.92 + Math.sin(t * 13 + 1) * .06, rsz: -.08 }; },
  smm: (t) => ({ ...OTIR, y: .58, tx: -.04, hx: .26, hy: -.08 + Math.sin(t * .6) * .06, rsx: -.72, re: -1.28 + Math.max(0, Math.sin(t * 2.2)) * .1, rsz: -.12, lsx: -.55, le: -1.35 + Math.sin(t * 6) * .08, lsz: -.22 }),
  smmStol: (t) => ({ ...HOLAT.smm(t), y: .6 }),
  sotuv: (t) => ({ ...OTIR, tx: .04, hz: -.12, hy: Math.sin(t * .8) * .3, hx: Math.sin(t * 3.2) * .05, rsx: -1.35, re: -2.25, rsz: .5, lsx: -.75 + Math.sin(t * 1.9) * .18, le: -.95 + Math.sin(t * 2.7) * .28, lsz: .18 }),
  reja: (t) => { const g = Math.sin(t * .42); return g > .25 ? { ...OTIR, y: .58, hx: -.04 + Math.sin(t * 4) * .05, hy: Math.sin(t * .9) * .4, rsx: -.95 + Math.sin(t * 2.3) * .28, re: -1.05 + Math.sin(t * 2.9) * .3, rsz: .28, lsx: -.75 + Math.sin(t * 1.7) * .2, le: -1, lsz: .15 } : { ...HOLAT.montaj(t), y: .58, hy: Math.sin(t * .7) * .35 }; },
  ai: (t) => ({ ...HOLAT.montaj(t), hx: -.12 + Math.sin(t * 1.1) * .1, rsx: Math.sin(t * .5) > .4 ? -1.5 + Math.sin(t * 3) * .2 : -.72 }),
  otirQuvon: (t) => ({ ...HOLAT.quvon(t), ...OTIR, y: .6 + Math.abs(Math.sin(t * 6.5)) * .05 }),
  salom: (t) => ({ tz: Math.sin(t * 1.6) * .03, hy: Math.sin(t * .9) * .12, hz: .08, rsx: -2.75, rsz: .35 + Math.sin(t * 7) * .28, re: -.5, lsx: .05, lsz: .2, le: -.3 }),
  otirSalom: (t) => ({ ...HOLAT.salom(t), ...OTIR, tz: 0 }),
  kotar: () => ({ rsx: -2.5, re: -.7, rsz: .1, ty: -.35, lsx: .2 }),
  ur: () => ({ rsx: -1.35, re: -.1, rsz: 0, ty: .4, tx: .12, lsx: .3 }),
};

