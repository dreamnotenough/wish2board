'use strict';
const video = document.querySelector('video');
const start = document.getElementById('start');
const chapters = document.getElementById('chapters');
const buttons = [...chapters.querySelectorAll('button')];
const counter = document.getElementById('position');
const fallback = document.getElementById('fallback');
let current = -1;

function showChapter() {
  let next = 0;
  for (const [i, button] of buttons.entries()) {
    if (Number(button.dataset.time) <= video.currentTime + 0.01) next = i;
  }
  if (next === current) return;
  buttons[current]?.removeAttribute('aria-current');
  current = next;
  const selected = buttons[current];
  selected.setAttribute('aria-current', 'true');
  counter.textContent = String(current + 1).padStart(2, '0') + ' / ' + buttons.length;
  // 只滚动章节列表，读者在看下方步骤时不移动页面。
  const box = chapters.getBoundingClientRect();
  const row = selected.getBoundingClientRect();
  if (row.bottom > box.bottom) chapters.scrollTop += row.bottom - box.bottom;
  if (row.top < box.top) chapters.scrollTop -= box.top - row.top;
}
function unavailable() {
  start.hidden = true;
  fallback.hidden = false;
}
async function play() {
  try {
    await video.play();
  } catch (error) {
    if (error.name !== 'AbortError') unavailable();
  }
}
function seek(time) {
  if (Number.isFinite(time) && time >= 0 && time < video.duration) {
    video.currentTime = time;
    showChapter();
  }
}
function followLink() {
  const time = new URLSearchParams(location.hash.slice(1)).get('t');
  if (time !== null && time.trim()) seek(Number(time));
}
if (video.canPlayType('video/mp4') && !video.error) start.hidden = false;
else unavailable();
start.addEventListener('click', play);
video.addEventListener('play', () => {
  start.hidden = true;
  fallback.hidden = true;
});
video.addEventListener('error', unavailable);
video.addEventListener('timeupdate', showChapter);
video.addEventListener('seeked', showChapter);
window.addEventListener('hashchange', followLink);
if (video.readyState >= 1) followLink();
else video.addEventListener('loadedmetadata', followLink, {once: true});
buttons.forEach(button => button.addEventListener('click', () => {
  const time = Number(button.dataset.time);
  history.replaceState(null, '', '#t=' + time);
  if (video.readyState >= 1) seek(time);
  if (video.getBoundingClientRect().top < 0) video.scrollIntoView({block: 'center'});
  play();
}));
showChapter();
