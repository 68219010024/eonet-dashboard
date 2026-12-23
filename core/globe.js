// ลูกโลก 3 มิติ วาดด้วย Canvas 2D ไม่ใช้ไลบรารี
// หลักการ: ทุกจุดบนโลก (ลองจิจูด, ละติจูด) แปลงเป็น x, y, z บนทรงกลมรัศมี 1 ด้วย sin/cos
//          หมุนโลก = หมุนแกน x, y, z แล้ววาดเฉพาะจุดที่ z > 0 (ด้านที่หันมาหาเรา)
const RAD = Math.PI / 180;
const instances = new WeakMap();

const toXYZ = (lon, lat) => {
  const a = lon * RAD, b = lat * RAD;
  return [Math.cos(b) * Math.sin(a), Math.sin(b), Math.cos(b) * Math.cos(a)];
};
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const fade = z => clamp((z + 0.02) / 0.22, 0, 1);          // จางลงเมื่อใกล้ขอบโลก
const easeOut = k => 1 - Math.pow(1 - k, 3);

// ภาพแสงนวลของแต่ละสี วาดเก็บไว้ครั้งเดียวแล้วใช้ซ้ำ (เร็วกว่าสร้างใหม่ทุกเฟรม)
function glow(color) {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d"), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, "#FFFFFF");
  r.addColorStop(0.18, color);
  r.addColorStop(1, color + "00");
  g.fillStyle = r;
  g.fillRect(0, 0, 64, 64);
  return c;
}

function create(root) {
  const $ = s => root.querySelector(s);
  const cv = $("canvas"), ctx = cv.getContext("2d"), tip = $(".tip"), slider = $("input"), play = $(".play");
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const ac = new AbortController(), on = (el, ev, fn, o = {}) => el.addEventListener(ev, fn, { ...o, signal: ac.signal });

  let d = null, land = [], bins = [], tracks = [], sprites = [], stars = [];
  let W = 0, H = 0, cx = 0, cy = 0, R = 0, base = 0;
  let lon = 0, lat = 0, zoom = 1, vel = 0, target = null;    // มุมกล้อง
  let day = 0, playing = false, speed = 0, grow = calm ? 1 : 0;
  let hover = null, dragging = null, visible = true, raf = 0, last = 0;

  // ---------------------------------------------------------------- ขนาดและตำแหน่งลูกโลก
  function layout() {
    const box = cv.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2);
    W = cv.clientWidth || box.width; H = cv.clientHeight || box.height;
    if (!W || !H) return;
    cv.width = W * dpr; cv.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const narrow = W < 760;
    // จอกว้าง: โลกอยู่ขวา ข้อความอยู่ซ้าย  จอแคบ: โลกอยู่ใต้ข้อความ
    base = narrow ? Math.min(W * 0.43, H * 0.25) : Math.min(H * 0.355, W * 0.21);
    cx = narrow ? W / 2 : W * 0.755;
    cy = narrow ? H - base - 205 : H * 0.425;
    // ดาวใช้สูตรคงที่ ไม่สุ่ม หน้าจึงเหมือนเดิมทุกครั้ง
    stars = Array.from({ length: Math.round(W / 9) }, (_, i) =>
      [(i * 137.508) % W, (i * 97.31 + i * i * 0.37) % H, 0.4 + (i % 5) * 0.22, i % 7]);
  }

  // หมุนจุดตามมุมกล้อง: รอบแกนตั้ง (ลองจิจูด) แล้วรอบแกนนอน (ละติจูด)
  let sA, cA, sB, cB;
  const spin = p => {
    const x = p[0] * cA - p[2] * sA, z = p[0] * sA + p[2] * cA;
    return [x, p[1] * cB - z * sB, p[1] * sB + z * cB];
  };

  const countAt = (b, t) => { let n = 0; while (n < b.d.length && b.d[n] <= t) n++; return n; };
  // ความสูงใช้รากที่สอง ช่องที่มีมากจึงไม่สูงจนบังช่องอื่น
  // ค่าสูงสุดอย่างน้อย 12 หน้าที่มีช่องละ 1 เหตุการณ์จึงไม่ได้แท่งสูงเกินจริง
  const heightOf = n => n ? 0.04 + 0.34 * Math.sqrt(n / d.peak) : 0;

  // ---------------------------------------------------------------- วาด 1 เฟรม
  function draw(now) {
    ctx.clearRect(0, 0, W, H);
    R = base * zoom * (0.86 + 0.14 * grow);
    sA = Math.sin(lon * RAD); cA = Math.cos(lon * RAD); sB = Math.sin(lat * RAD); cB = Math.cos(lat * RAD);

    ctx.fillStyle = "#FFFFFF";
    for (const [x, y, r, k] of stars) {
      ctx.globalAlpha = calm ? 0.35 : 0.22 + 0.2 * Math.sin(now / 900 + k);
      ctx.fillRect(x, y, r, r);
    }
    ctx.globalAlpha = grow;

    // บรรยากาศ: วงแสงรอบขอบโลก
    let g = ctx.createRadialGradient(cx, cy, R * 0.94, cx, cy, R * 1.3);
    g.addColorStop(0, "rgba(106,168,236,.50)"); g.addColorStop(0.22, "rgba(82,138,210,.18)"); g.addColorStop(1, "rgba(60,110,190,0)");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, R * 1.3, 0, 7); ctx.fill();
    // ผิวน้ำ: สว่างด้านบนซ้ายเหมือนมีแสงส่อง
    g = ctx.createRadialGradient(cx - R * 0.45, cy - R * 0.5, R * 0.1, cx, cy, R);
    g.addColorStop(0, "#1C3B68"); g.addColorStop(0.55, "#0F2443"); g.addColorStop(1, "#091528");
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, 7); ctx.fill();

    // แผ่นดิน
    const dot = clamp(R / 82, 1.4, 5);
    ctx.fillStyle = "#8FB2E0";
    for (const p of land) {
      const q = spin(p);
      if (q[2] <= 0.02) continue;
      ctx.globalAlpha = grow * (0.3 + 0.65 * q[2]);
      const s = dot * (0.45 + 0.55 * q[2]);
      ctx.fillRect(cx + q[0] * R - s / 2, cy - q[1] * R - s / 2, s, s);
    }

    // เส้นทางพายุ: วาดเฉพาะส่วนที่เกิดแล้วถึงวันที่เลือก
    ctx.lineWidth = 1.8; ctx.lineCap = "round";
    for (const t of tracks) {
      let prev = null, head = null;
      ctx.strokeStyle = t.color;
      for (const [dd, p] of t.p) {
        if (dd > day) break;
        const q = spin(p), x = cx + q[0] * R * 1.012, y = cy - q[1] * R * 1.012;
        if (prev && q[2] > 0 && prev[2] > 0) {
          ctx.globalAlpha = grow * 0.85 * fade(q[2]);
          ctx.beginPath(); ctx.moveTo(prev[0], prev[1]); ctx.lineTo(x, y); ctx.stroke();
        }
        prev = head = [x, y, q[2]];
      }
      if (head && head[2] > 0) { ctx.globalAlpha = grow * fade(head[2]); ctx.drawImage(t.glow, head[0] - 8, head[1] - 8, 16, 16); }
    }

    // แท่งเหตุการณ์ เรียงจากไกลมาใกล้ แท่งหน้าจึงทับแท่งหลัง
    for (const b of bins) {
      const n = countAt(b, day), want = heightOf(n) * grow;
      if (n > b.n) b.flash = 1;                             // มีเหตุการณ์ใหม่ในช่องนี้ แท่งสว่างวาบ
      b.n = n;
      b.h = calm ? want : b.h + (want - b.h) * 0.16;
      b.flash *= 0.93;
      b.q = spin(b.xyz);
    }
    bins.sort((a, b) => a.q[2] - b.q[2]);
    for (const b of bins) {
      b.sx = null;
      const a = fade(b.q[2]);
      if (b.h < 0.004 || !a) continue;
      const k = 1 + b.h, x0 = cx + b.q[0] * R, y0 = cy - b.q[1] * R, x1 = cx + b.q[0] * R * k, y1 = cy - b.q[1] * R * k;
      const pick = b === hover;
      if (b.o && day >= d.days && !calm) {                  // ยังเกิดอยู่: วงกระเพื่อมที่ฐาน
        const w = (now / 1700 + b.phase) % 1;
        ctx.globalAlpha = grow * a * (1 - w) * 0.75; ctx.lineWidth = 1.2; ctx.strokeStyle = b.color;
        ctx.beginPath(); ctx.arc(x0, y0, 2 + w * 13, 0, 7); ctx.stroke();
      }
      ctx.strokeStyle = b.color;
      ctx.lineWidth = (pick ? 5 : 2.4) * Math.min(zoom, 1.5); ctx.globalAlpha = grow * a * (pick ? 1 : 0.82);
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
      const s = 9 + b.flash * 20 + (pick ? 10 : 0);
      ctx.globalAlpha = grow * a;
      ctx.drawImage(b.glow, x1 - s / 2, y1 - s / 2, s, s);
      if (a > 0.3) { b.sx = [x0, y0, x1, y1]; }
    }

    if (d.pin) {                                            // หมุดตำแหน่งที่ผู้ใช้เลือก
      const q = spin(d.pinXYZ);
      if (q[2] > 0) {
        const x = cx + q[0] * R, y = cy - q[1] * R;
        ctx.globalAlpha = grow; ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.arc(x, y, 8, 0, 7); ctx.stroke();
        ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(x, y, 3, 0, 7); ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
  }

  // ---------------------------------------------------------------- เวลาเดิน
  function frame(now) {
    raf = 0;
    const dt = Math.min(0.05, (now - last) / 1000 || 0.016);
    last = now;
    grow = Math.min(1, grow + dt / 0.9);
    if (playing) {
      setDay(day + dt * speed);
      if (day >= d.days) setPlaying(false);
    }
    if (!dragging) {
      if (target) {                                         // หมุนไปหาจุดที่กำหนด แล้วค่อยหมุนช้า ๆ เอง
        const k = 1 - Math.pow(0.02, dt);
        lon += (((target[0] - lon + 540) % 360) - 180) * k;
        lat += (target[1] - lat) * k; zoom += (target[2] - zoom) * k;
        if (Math.abs(target[1] - lat) < 0.05 && Math.abs(target[2] - zoom) < 0.003) target = null;
      } else if (!calm) {
        vel *= Math.pow(0.12, dt);
        lon += vel * dt + (hover || d.pin || d.view[2] > 1.3 ? 0 : 2.6 * dt);
      }
    }
    draw(now);
    schedule();
  }
  // ไม่วาดเมื่อเลื่อนพ้นจอ และเมื่อผู้ใช้ขอลดการเคลื่อนไหวจะวาดเฉพาะตอนมีการเปลี่ยนแปลง
  function schedule(force) {
    if (raf || !visible || !d) return;
    if (calm && !force && !playing && !target && !dragging) return;
    raf = requestAnimationFrame(frame);
  }

  function setDay(v) {
    day = clamp(v, 0, d.days);
    const n = bins.reduce((s, b) => s + countAt(b, day), 0);
    const t = new Date(d.start + "T00:00:00Z");
    t.setUTCDate(t.getUTCDate() + Math.floor(day));
    const p = x => String(x).padStart(2, "0"), when = `${p(t.getUTCDate())}/${p(t.getUTCMonth() + 1)}/${t.getUTCFullYear()}`;
    $(".count").textContent = `${n.toLocaleString("en-US")} ${word(n)}`;
    $(".when").textContent = `${d.text.upto} ${when}`;
    slider.value = Math.floor(day);
    slider.setAttribute("aria-valuetext", `${when}: ${n}`);
  }
  function setPlaying(v) {
    playing = v;
    play.classList.toggle("playing", v);
    $(".lbl").textContent = v ? d.text.pause : d.text.play;
    play.setAttribute("aria-label", v ? d.text.pause : d.text.play);
    schedule(true);
  }

  // ---------------------------------------------------------------- เมาส์ นิ้ว คีย์บอร์ด
  const word = n => n === 1 ? d.text.event1 : d.text.events;
  function showTip(b, x, y) {
    tip.textContent = "";
    const line = (tag, text) => { const e = document.createElement(tag); e.append(text); tip.append(e); return e; };
    const sw = document.createElement("i");
    sw.style.background = b.color;
    line("b", `${d.cats[b.c].name} ${b.n.toLocaleString("en-US")} ${word(b.n)}`).prepend(sw);
    if (b.o) line("span", `${d.text.ongoing} ${b.o}`);
    b.t.forEach(t => line("span", t));
    if (b.d.length > b.t.length) line("span", `${d.text.more} ${b.d.length - b.t.length} ${d.text.more2}`);
    tip.hidden = false;
    tip.style.transform = `translate(${clamp(x + 16, 4, W - tip.offsetWidth - 4)}px, ${clamp(y - tip.offsetHeight - 12, 4, H - tip.offsetHeight - 4)}px)`;
  }
  function pick(e) {
    const r = cv.getBoundingClientRect(), x = (e.clientX - r.left) * W / r.width, y = (e.clientY - r.top) * H / r.height;
    let best = null, min = 13;
    for (const b of bins) {
      if (!b.sx || !b.n) continue;
      const [x0, y0, x1, y1] = b.sx, dx = x1 - x0, dy = y1 - y0;
      const t = clamp(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy || 1), 0, 1);
      const m = Math.hypot(x - x0 - t * dx, y - y0 - t * dy);
      if (m < min) { min = m; best = b; }
    }
    hover = best;
    if (best) showTip(best, x, y); else tip.hidden = true;
    schedule(true);
  }
  on(cv, "pointerdown", e => {
    dragging = { x: e.clientX, y: e.clientY, t: performance.now() }; target = null; vel = 0;
    cv.classList.add("drag");
    try { cv.setPointerCapture(e.pointerId); } catch { /* นิ้วหรือเมาส์ถูกปล่อยไปแล้ว */ }
    schedule(true);
  });
  on(cv, "pointermove", e => {
    if (!dragging) return pick(e);
    const k = 57.3 / R, dx = e.clientX - dragging.x, dy = e.clientY - dragging.y, now = performance.now();
    lon -= dx * k; lat = clamp(lat + dy * k, -80, 80);
    vel = clamp(-dx * k / Math.max(0.008, (now - dragging.t) / 1000), -240, 240);
    dragging = { x: e.clientX, y: e.clientY, t: now };
    if (Math.abs(dx) + Math.abs(dy) > 2) { tip.hidden = true; hover = null; }
  });
  const drop = e => { if (dragging) { dragging = null; cv.classList.remove("drag"); if (e.type === "pointerup") pick(e); } };
  on(cv, "pointerup", drop); on(cv, "pointercancel", drop);
  on(cv, "pointerleave", () => { hover = null; tip.hidden = true; });
  on(cv, "keydown", e => {
    const m = { ArrowLeft: [-12, 0], ArrowRight: [12, 0], ArrowUp: [0, 10], ArrowDown: [0, -10] }[e.key];
    if (!m) return;
    e.preventDefault();
    target = [lon + m[0], clamp(lat + m[1], -80, 80), zoom]; schedule(true);
  });
  on(play, "click", () => {
    if (!playing && day >= d.days) setDay(0);
    speed = d.days / 9;
    setPlaying(!playing);
  });
  on(slider, "input", () => { setPlaying(false); setDay(+slider.value); schedule(true); });

  const ro = new ResizeObserver(() => { layout(); schedule(true); });
  ro.observe(cv);
  const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting; schedule(true); });
  io.observe(cv);

  // ---------------------------------------------------------------- รับข้อมูลจาก Python (ทุกครั้งที่เปลี่ยนตัวกรอง)
  function update(next) {
    const first = !d, viewChanged = first || String(next.view) !== String(d.view);
    d = { ...next, peak: Math.max(12, ...next.bins.map(b => b.d.length)) };
    if (d.pin) d.pinXYZ = toXYZ(d.pin[0], d.pin[1]);
    if (first) { land = []; for (let i = 0; i < d.land.length; i += 2) land.push(toXYZ(d.land[i], d.land[i + 1])); }
    sprites = d.cats.map(c => glow(c.color));
    bins = d.bins.map((b, i) => ({ ...b, xyz: toXYZ(b.p[0], b.p[1]), color: d.cats[b.c].color, glow: sprites[b.c],
                                   h: 0, n: 0, flash: 0, phase: (i * 0.618) % 1, q: [0, 0, 0] }));
    tracks = d.tracks.map(t => ({ color: d.cats[t.c].color, glow: sprites[t.c], p: t.p.map(([k, x, y]) => [k, toXYZ(x, y)]) }));
    cv.setAttribute("aria-label", d.text.aria);
    slider.max = d.days; slider.setAttribute("aria-label", d.text.date);
    $(".hint").textContent = d.text.hint;
    const lg = $(".legend");
    lg.textContent = "";
    for (const c of d.cats) {
      const s = document.createElement("span"), i = document.createElement("i");
      i.style.background = c.color; s.append(i, `${c.name} ${c.n.toLocaleString("en-US")}`); lg.append(s);
    }
    layout();
    // เปิดหน้าแรกครั้งแรก: เล่น 90 วันย้อนหลังให้ดู 1 รอบ  ครั้งต่อไปขึ้นภาพล่าสุดเลย ไม่ต้องรอ
    let intro = false;
    if (first) {
      try { intro = d.intro && !calm && !sessionStorage.getItem("eonet_intro"); if (intro) sessionStorage.setItem("eonet_intro", "1"); } catch { intro = false; }
      [lon, lat, zoom] = calm ? d.view : [d.view[0] - (intro ? 150 : 45), d.view[1] + 6, d.view[2] * 0.92];
    }
    if (viewChanged && !calm) target = [...d.view];
    if (viewChanged && calm) [lon, lat, zoom] = d.view;
    setDay(intro ? 0 : d.days);
    speed = d.days / 5.5;
    setPlaying(intro);
  }
  return { update, destroy() { ac.abort(); ro.disconnect(); io.disconnect(); cancelAnimationFrame(raf); d = null; } };
}

export default function ({ data, parentElement }) {
  let g = instances.get(parentElement);
  if (!g) { g = create(parentElement); instances.set(parentElement, g); }
  const stamp = JSON.stringify([data.total, data.start, data.days, data.view, data.pin, data.text.play, data.cats, data.bins.length]);
  if (g.stamp !== stamp) { g.stamp = stamp; g.update(data); }   // ข้อมูลเดิมไม่ต้องเริ่มแอนิเมชันใหม่
  return () => { g.destroy(); instances.delete(parentElement); };
}
