// The hanging card: a damped pendulum driven by drag, pointer and phone tilt.
const stage = document.querySelector('.stage');
const rig = document.querySelector('.rig');
const pendant = document.querySelector('.pendant');
const card = document.querySelector('.card');
const sheen = document.querySelector('.card__sheen');
const front = document.querySelector('.card__face--front');
const back = document.querySelector('.card__face--back');
const lens = document.querySelector('.lens');
const lensRing = document.querySelector('.lens__ring');
const timecode = document.querySelector('.finder__time');

const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (v, max) => Math.max(-max, Math.min(max, v));

const swing = { a: still ? 0 : 0.2, v: 0 }; // whole lanyard, radians
const twist = { a: 0, v: 0 }; // card at the clip, radians
const yaw = { a: still ? 0 : -26, v: 0 }; // degrees
const pitch = { a: 0, v: 0 }; // degrees
const drop = { a: still ? 0 : -window.innerHeight, v: 0 }; // px
const flip = { a: 0, v: 0 }; // degrees, 0 front, 180 back
let flipTarget = 0;

const look = { x: 0, y: 0 }; // -1..1 from mouse or phone tilt
let drag = null;

function spring(s, target, stiffness, damping, dt) {
  s.v += ((target - s.a) * stiffness - s.v * damping) * dt;
  s.a += s.v * dt;
}

function angleFromPivot(x, y) {
  const pivotY = rig.offsetTop;
  return Math.atan2(x - window.innerWidth / 2, Math.max(y - pivotY, 80));
}

stage.addEventListener('pointerdown', (e) => {
  if (drag) return;
  stage.setPointerCapture(e.pointerId);
  stage.classList.add('is-dragging');
  drag = {
    id: e.pointerId,
    x: e.clientX,
    y: e.clientY,
    dx: 0,
    dy: 0,
    moved: 0,
    offset: swing.a + angleFromPivot(e.clientX, e.clientY),
  };
  drag.target = swing.a;
});

stage.addEventListener('pointermove', (e) => {
  if (e.pointerType === 'mouse') {
    look.x = (e.clientX / window.innerWidth) * 2 - 1;
    look.y = (e.clientY / window.innerHeight) * 2 - 1;
  }
  if (!drag || e.pointerId !== drag.id) return;
  drag.dx = e.clientX - drag.x;
  drag.dy = e.clientY - drag.y;
  drag.moved = Math.max(drag.moved, Math.hypot(drag.dx, drag.dy));
  // CSS rotation is clockwise, so a move to the right is a negative angle
  drag.target = clamp(drag.offset - angleFromPivot(e.clientX, e.clientY), 0.42);
});

function release(e) {
  if (!drag || e.pointerId !== drag.id) return;
  if (drag.moved < 8 && e.type === 'pointerup') {
    // a tap turns the card over, with no flash to hide the turn
    const side = e.clientX < window.innerWidth / 2 ? 1 : -1;
    flipTarget += side * 180;
    if (still) flip.a = flipTarget;
    swing.v += side * 0.35;
  }
  drag = null;
  stage.classList.remove('is-dragging');
}

stage.addEventListener('pointerup', release);
stage.addEventListener('pointercancel', release);

// Stops in-app browsers from bouncing or closing the page while swiping the card
document.addEventListener('touchmove', (e) => e.preventDefault(), { passive: false });

// Android tilts without asking; iOS stays silent without a permission button
window.addEventListener('deviceorientation', (e) => {
  if (e.gamma === null || e.beta === null) return;
  look.x = clamp(e.gamma / 30, 1);
  look.y = clamp((e.beta - 55) / 35, 1);
});

function step(dt, t) {
  const before = swing.v;
  if (drag) {
    spring(swing, drag.target, 140, 20, dt);
  } else {
    const breeze = still ? 0 : Math.sin(t * 1.25) * 0.11 + Math.sin(t * 0.47) * 0.07;
    swing.v += (-9 * Math.sin(swing.a) - 0.85 * swing.v + breeze) * dt;
    swing.a += swing.v * dt;
  }

  const kick = (swing.v - before) / dt;
  twist.v += (-55 * twist.a - 5 * twist.v - 0.55 * kick) * dt;
  twist.a = clamp(twist.a + twist.v * dt, 0.25);

  const idle = still ? 0 : Math.sin(t * 0.7) * 5;
  const yawTarget = drag ? clamp(drag.dx * 0.14, 24) : look.x * 11 + idle - swing.v * 7;
  const pitchTarget = drag ? clamp(-drag.dy * 0.07, 12) : -look.y * 7;
  spring(yaw, yawTarget, 38, 5.5, dt);
  spring(flip, flipTarget, 70, 12, dt);
  spring(pitch, pitchTarget, 40, 9, dt);
  spring(drop, drag ? clamp(drag.dy * 0.22, 44) : 0, 60, 10, dt);
}

function render() {
  rig.style.transform = `translate3d(0, ${drop.a.toFixed(2)}px, 0) rotate(${swing.a.toFixed(4)}rad)`;
  pendant.style.transform = `rotate(${twist.a.toFixed(4)}rad)`;
  const turn = clamp(yaw.a, 28) + flip.a;
  card.style.transform = `perspective(1400px) rotateX(${pitch.a.toFixed(2)}deg) rotateY(${turn.toFixed(2)}deg)`;
  // some phone browsers ignore backface-visibility, so hide the far side by hand
  const showBack = Math.cos((turn * Math.PI) / 180) < 0;
  front.style.visibility = showBack ? 'hidden' : 'visible';
  back.style.visibility = showBack ? 'visible' : 'hidden';
  // the focus ring turns as the card swings, and the lens sits a little behind it
  lensRing.style.transform = `rotate(${(-swing.a * 90 + (still ? 0 : time * 1.5)).toFixed(2)}deg)`;
  lens.style.transform = `translate3d(${(-yaw.a * 0.4).toFixed(2)}px, ${(pitch.a * 0.4).toFixed(2)}px, 0)`;
  sheen.style.transform = `translate3d(${(-yaw.a * 1.1 - swing.a * 40).toFixed(2)}%, 0, 0)`;
}

const two = (n) => String(n).padStart(2, '0');

function showTimecode(seconds) {
  const s = Math.floor(seconds);
  const frame = Math.floor((seconds - s) * 24);
  timecode.textContent = `${two(Math.floor(s / 3600))}:${two(Math.floor(s / 60) % 60)}:${two(s % 60)}:${two(frame)}`;
}

const STEP = 1 / 120;
let last = 0;
let time = 0;
let pending = 0;

function frame(now) {
  const elapsed = last ? Math.min((now - last) / 1000, 0.05) : 0;
  last = now;
  pending += elapsed;
  while (pending >= STEP) {
    time += STEP;
    step(STEP, time);
    pending -= STEP;
  }
  render();
  showTimecode(time);
  requestAnimationFrame(frame);
}

render();

// Drop in only once the artwork is ready, so an empty card never swings in
const art = document.querySelector('.card__art');
const start = () => requestAnimationFrame(frame);
if (art.decode) art.decode().then(start, start);
else start();
