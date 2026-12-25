/* Kadr virtual ofis: online ishlaydigan xodimlar. Har birining uyidagi stoli alohida kichik sahnada turadi (2-qavat), tasviri devordagi umumiy ekranga jonli uzatiladi */
const UY = [3700, 4300], UY_B = 464; // uy sahnalari ofisdan 60 metr narida, asosiy kamera ularni ko'rmaydi
const ONL = { g: grp(J(553, 556)), kishi: [], tartib: '' }, EKR = { w: 1.62, h: .87, ora: .045 };
{ const p = ONL.p = grp([0, 1.5, 0], ONL.g); // ekran: tepasida nomi, ichida jonli tasvir
  box(1.72, 1.12, .07, qora, [0, 0, 0], p, .05); const nom = ONL.nom = kanvas(1040, 100); rasm(nom, 1.6, .154, [0, .455, .038], p, 1);
  ONL.ust = grp([0, 0, 0], ONL.g); [-.6, .6].forEach((a) => cyl(.03, .03, .16, temir, [a, .98, 0], ONL.ust, 8)); // past devor ustidagi tayanchlar
  ONL.oyoq = grp([0, 0, 0], ONL.g); ONL.tayoq = cyl(.045, .045, 1, temir, [0, .5, -.02], ONL.oyoq, 12); [-.5, .5].forEach((a) => box(.09, .06, .62, temir, [a, .05, 0], ONL.oyoq, .02)); box(1.05, .06, .09, temir, [0, .05, 0], ONL.oyoq, .02); }
const chizOnl = () => { const { x, w, h, t } = ONL.nom; x.clearRect(0, 0, w, h); x.fillStyle = '#37e08a'; x.beginPath(); x.arc(46, h / 2, 17, 0, 7); x.fill(); x.fillStyle = '#fff'; x.font = F(58); x.textAlign = 'left'; x.textBaseline = 'middle'; x.fillText('ONLINE', 84, h / 2 + 4); t.needsUpdate = true; };
function ekranUyda() { ONL.g.position.set(...J(553, 556)); ONL.g.rotation.y = 0; ONL.p.position.y = 1.5; ONL.ust.visible = true; ONL.oyoq.visible = false; }
function ekranQoy(a, b, y, baland) { ONL.g.position.set(...J(a, b)); ONL.g.rotation.y = y; ONL.p.position.y = baland; ONL.ust.visible = false; ONL.oyoq.visible = true; ONL.tayoq.scale.y = Math.max(.05, baland - .5); ONL.tayoq.position.y = ONL.tayoq.scale.y / 2 + .05; } // kun yakunida ekran g'ildirakli tayanchda keladi
ekranUyda();
const qavat = (g) => g.traverse((o) => o.layers.set(1)); S.traverse((o) => { if (o.isLight) o.layers.enable(1); });
const guldon = (g, x, y0, z) => { const y = M('#1f9d5f', .85); cyl(.075, .06, .12, oq, [x, y0, z], g, 14); for (let i = 0; i < 7; i++) ball(.075, y, [x + Math.sin(i * 2.4) * .08, y0 + .11 + (i % 3) * .06, z + Math.cos(i * 2.4) * .06], g, 8); };
const UY_BEZAK = [
  { devor: '#a9d6c6', kursi: '#ff8fb3', stol: yogoch, nur: '#ffc533', bezak(g) { // ssenarist: g'oyalar doskasi, kitoblar, daftar va qalam
    box(.98, .76, .05, yogoch2, [-.74, 1.78, -1.22], g, .02); box(.9, .68, .02, M('#e7c79a', .95), [-.74, 1.78, -1.19], g, .005);
    ['#ffffff', '#ffc533', '#ff8fb3', '#ffffff', '#22b8d8', '#ffffff'].forEach((c, i) => { const q = mesh(new T.PlaneGeometry(.2, .24), M(c, .9), [-1.02 + (i % 3) * .28, 1.94 - (i / 3 | 0) * .32, -1.172], g, 0); q.rotation.z = [.08, -.06, .04, -.05, .07, -.08][i]; ball(.018, M('#ff5a3c', .6), [-1.02 + (i % 3) * .28, 2.04 - (i / 3 | 0) * .32, -1.16], g, 8); });
    [1.36, 1.86].forEach((h) => box(.84, .045, .24, yogoch, [.84, h, -1.14], g, .01)); ['#7a5cff', '#ff5a3c', '#ffffff', '#ffc533', '#2456f0', '#1fae7a'].forEach((c, i) => box(.075, .32 - (i % 3) * .04, .19, M(c, .8), [.52 + i * .088, 1.545 - (i % 3) * .02, -1.14], g, .01)); guldon(g, .62, 1.94, -1.14); ['#ffc533', '#ff8fb3'].forEach((c, i) => box(.3, .06, .2, M(c, .8), [1, 1.915 + i * .06, -1.14], g, .01));
    box(.26, .025, .32, M('#7a5cff', .8), [-.5, .815, .6], g, .008); const w = cyl(.012, .012, .24, M('#ffc533', .6), [-.47, .84, .6], g, 8); w.rotation.set(PI / 2, 0, .5); } },
  { devor: '#f2b894', kursi: '#7a5cff', stol: yogoch2, nur: '#ff5a3c', bezak(g) { // montajchi: deraza, javon, stol chirog'i
    box(.92, 1.02, .06, oq, [-.8, 1.66, -1.22], g, .02); [[-1.01, 1.9], [-.59, 1.9], [-1.01, 1.42], [-.59, 1.42]].forEach(([a, b]) => mesh(new T.PlaneGeometry(.37, .42), glow('#bfe6ff', .95), [a, b, -1.185], g, 0)); box(1.06, .05, .16, oq, [-.8, 1.13, -1.17], g, .01);
    box(.86, .05, .24, yogoch, [.86, 1.52, -1.14], g, .01); ['#ff5a3c', '#2456f0', '#ffc533', '#1fae7a'].forEach((c, i) => box(.07, .3 - (i % 2) * .05, .2, M(c, .8), [.54 + i * .085, 1.7 - (i % 2) * .025, -1.14], g, .01)); guldon(g, 1.08, 1.61, -1.14);
    cyl(.1, .11, .03, oq, [-.6, .815, .5], g, 18); cyl(.014, .014, .36, temir, [-.6, .99, .5], g, 8); cyl(.06, .13, .15, glow('#ffdf9c', 1.5), [-.6, 1.2, .5], g, 20).castShadow = false; } }];
function uyQur(i) { const b = UY_BEZAK[i % UY_BEZAK.length], g = grp([X_(UY[i]), 0, Z_(UY_B)]); // umumiy qismi: devor, kursi, stol, noutbuk, krujka
  box(8, 3.6, .1, M(b.devor, .95), [0, 1.7, -1.3], g, .01); box(8, .1, 5, yogoch2, [0, -.05, .4], g, .01); b.bezak(g);
  box(.5, .62, .09, M(b.kursi, .75), [0, .92, -.3], g, .05); box(2.9, .07, .72, b.stol, [0, .765, .66], g, .02);
  box(.48, .022, .3, temir, [0, .812, .56], g, .008); const e = box(.48, .3, .018, temir, [0, .95, .76], g, .01); e.rotation.x = .24; ball(.028, glow(b.nur, 1.2), [0, .955, .775], g, 10).scale.z = .3; cyl(.05, .042, .11, M(b.nur, .5), [.43, .855, .62], g, 14);
  yigish(g); qavat(g); }
function onlaynUla(p) { const i = p.oi = ONL.kishi.length, rt = new T.WebGLRenderTarget(8, 8, { type: T.HalfFloatType, samples: 4 }), kam = new T.PerspectiveCamera(24.5, 1, .5, 9); uyQur(i); kam.layers.set(1); kam.position.set(X_(UY[i]) + .3, 1.5, Z_(UY_B) + 3.3); kam.lookAt(X_(UY[i]), 1.37, Z_(UY_B));
  const lavha = new T.Mesh(new T.PlaneGeometry(1, 1), new T.MeshBasicMaterial({ map: rt.texture })), hoshiya = new T.Mesh(new T.PlaneGeometry(1, 1), glow('#37e08a', 1.1)); hoshiya.visible = false; ONL.p.add(lavha, hoshiya); lavha.userData.x = p; p.lavha = lavha; ONL.kishi.push({ p, rt, kam, lavha, hoshiya });
  const kiy = p.o.kiyin; p.o.kiyin = (k) => { kiy(k); qavat(p.o.g); }; qavat(p.o.g); p.o.g.remove(p.urilma); p.urilma = lavha; }
function onlaynTartib(l) { const w = (EKR.w - EKR.ora * (l.length - 1)) / l.length; ONL.kishi.forEach((k) => { const i = l.indexOf(k); k.lavha.visible = i >= 0; k.hoshiya.visible = false; if (i < 0) return; const x = -EKR.w / 2 + w / 2 + i * (w + EKR.ora); // ekran soniga qarab teng bo'linadi
  k.lavha.position.set(x, -.075, .04); k.lavha.scale.set(w, EKR.h, 1); k.hoshiya.position.set(x, -.075, .037); k.hoshiya.scale.set(w + .036, EKR.h + .036, 1); k.rt.setSize(Math.round(w * 640), Math.round(EKR.h * 640)); k.kam.aspect = w / EKR.h; k.kam.updateProjectionMatrix(); }); }
let onlN = 0;
function onlaynChiz(hammasi) { const l = ONL.kishi.filter((k) => k.p.yoq !== YOQ), n = l.map((k) => k.p.id).join(); ONL.g.visible = !!l.length; if (!l.length) return; if (n !== ONL.tartib) { ONL.tartib = n; onlaynTartib(l); hammasi = 1; }
  const band = l.map(({ p }) => !!(p.qotir || p.yozuv || p.hozir === 'otirQuvon')); l.forEach((k, i) => { k.hoshiya.visible = l.length > 1 && (tanlangan === k.p || (band[i] && band.includes(false))); }); // gap kim haqida bo'lsa, oynasi yashil hoshiyada
  (hammasi ? l : [l[onlN++ % l.length]]).forEach((k) => { R.setRenderTarget(k.rt); R.render(S, k.kam); }); R.setRenderTarget(null); }
const YOQ = 'Ofisda emas';
