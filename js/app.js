// Application shell: settings, routing, and the shared context every view renders from.
import { h, store, NIGHTLY, nowIn, isDate, addDays, addMonths, parseDate, fmtTime, MONTHS, WDAYS } from './util.js';
import * as data from './data.js';
import { renderDina } from './view-dina.js';
import { renderKala } from './view-kala.js';
import { renderMasa, renderSaura, renderChandra, monthSpan, monthName } from './view-masa.js';
import { renderParva } from './view-parva.js';
import { openSettings, renderSettings, renderAbout, openFestival, sheet } from './view-misc.js';
import { dayIcons } from './parts.js';
import { renderSaptaha } from './view-saptaha.js';
import { renderMore, renderVarjya, renderNava } from './view-more.js';
import { renderGuide } from './view-guide.js';
import { makeU, LANGUAGE_FOR_SCRIPT } from './i18n.js';

// Words that belong to the app rather than to the pañcāṅga.
const CHROME = new Set(['vishayasuuchii', 'horaaplus', 'sankshepah', 'dinam', 'kaalaah', 'vistarah', 'maasah', 'saptaahah', 'parvaani', 'anyat', 'vinyaasah',
  'anveshanam', 'preshanam', 'chitram', 'lekhah', 'sanketah', 'pratilipih', 'pratiikshasva', 'nopalabhyate', 'nagaram',
  'lipih', 'bhaashaa', 'akshararupam', 'samayarupam', 'horaa24', 'horaa12', 'varnah', 'svatah', 'shuklam', 'shyaamam',
  'parichayah', 'abhipraayah', 'yogadaanam', 'kritajnataa', 'margadarshika', 'adya', 'idaaniim', 'anantaram', 'sheshah', 'parvasrotaamsi', 'atiriktaani',
  'sarvaani', 'smaaranaani']);
// (Headings of pañcāṅga content, as on the Kālas tab, are the pañcāṅga's words, in Sanskrit; the
// tab names, buttons and the app's own pages follow the interface language.)
import { openShare } from './share.js';
import { renderPathana } from './view-pathana.js';
import { renderSankalpa } from './view-sankalpa.js';
import { renderMuhurta, renderUuna } from './view-muhurta.js';
import { renderBala } from './view-bala.js';
import { renderJanma } from './view-janma.js';
import { renderShannavati } from './view-shannavati.js';
import { renderFeedback, renderContribute, renderThanks, renderPrivacy, renderBlog } from './view-info.js';
import { renderReminders, refreshReminders } from './reminders.js';
import { noteView, startUsage } from './usage.js';

const VIEWS = ['dina', 'kala', 'masa', 'parva', 'anyat', 'about', 'pathana', 'sankalpa', 'saptaha', 'varjya', 'nava', 'guide',
  'abhyanga', 'kshaura', 'vidyarambha', 'uuna', 'janma', 'shannavati', 'feedback', 'contribute', 'thanks', 'smarana', 'saura', 'chandra', 'settings', 'privacy', 'blog', 'taarabala', 'chandrabala'];
const TABS = [
  ['dina', 'dinam', 'M4 5h16v15H4zM4 9h16M8 3v4M16 3v4'],
  ['kala', 'kaalaah', 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18zM12 7v5l3 2'],
  ['masa', 'maasah', 'M4 5h16v15H4zM4 10h16M9 10v10M15 10v10M4 15h16'],
  ['parva', 'parvaani', 'M12 3l2.6 5.6 6 .7-4.5 4.1 1.3 6-5.4-3.1-5.4 3.1 1.3-6L3.4 9.3l6-.7z'],
  ['anyat', 'anyat', 'M5 12h.01M12 12h.01M19 12h.01'],
];
// Pages reached from a tab other than their own.
const TAB_OF = { pathana: 'anyat', sankalpa: 'anyat', varjya: 'anyat', nava: 'anyat', guide: 'anyat', about: 'anyat', saptaha: 'masa',
  abhyanga: 'anyat', kshaura: 'anyat', vidyarambha: 'anyat', uuna: 'anyat', janma: 'anyat',
  shannavati: 'anyat', feedback: 'anyat', contribute: 'anyat', thanks: 'anyat', smarana: 'anyat', saura: 'masa', chandra: 'masa', settings: 'anyat', privacy: 'anyat', blog: 'anyat',
  taarabala: 'anyat', chandrabala: 'anyat' };
// Pages that show a year rather than a day, so the top bar has no day arrows.
const NO_DAY_NAV = ['parva', 'about', 'anyat', 'guide', 'nava', 'abhyanga', 'kshaura', 'vidyarambha', 'uuna', 'janma', 'shannavati', 'feedback', 'contribute', 'thanks', 'smarana', 'settings', 'privacy', 'blog', 'taarabala', 'chandrabala'];

const settings = Object.assign(
  { city: 'Chennai', script: 'devanagari', time: '24', theme: 'auto', face: 'noto', repos: {} },
  store('settings') || {},
);

const main = document.getElementById('main');
const topbar = document.getElementById('topbar');
const tabbar = document.getElementById('tabbar');
let index = null;
let renderToken = 0;
let stepNow = null;   // the top bar's ‹ › for the page shown (the keyboard's arrows use it too)

function applyChrome() {
  const root = document.documentElement;
  root.dataset.script = settings.script;
  root.dataset.time = settings.time;
  root.dataset.face = settings.script === 'devanagari' ? settings.face : '';
  if (settings.theme === 'auto') delete root.dataset.theme;
  else root.dataset.theme = settings.theme;
  root.lang = settings.script === 'iso' ? 'sa-Latn' : 'sa';
}

export function saveSettings(patch) {
  Object.assign(settings, patch);
  store('settings', settings);
  applyChrome();
  render();
}

function parseRoute() {
  // #/<City>/<YYYY-MM-DD>/<view>
  const parts = decodeURIComponent(location.hash.replace(/^#\/?/, '')).split('/').filter(Boolean);
  const route = { city: settings.city, date: null, view: 'dina' };
  for (const p of parts) {
    if (isDate(p)) route.date = p;
    else if (VIEWS.includes(p)) route.view = p;
    else if (index && index.cities.some((c) => c.id === p)) route.city = p;
  }
  return route;
}

export function go(patch) {
  const r = Object.assign(parseRoute(), patch);
  const today = nowIn(cityRec(r.city).tz).date;
  const parts = [r.city];
  if (r.date && r.date !== today) parts.push(r.date);
  if (r.view !== 'dina') parts.push(r.view);
  const hash = '#/' + parts.join('/');
  if (hash === location.hash) render();
  else location.hash = hash;
}

function cityRec(id) {
  return index.cities.find((c) => c.id === id) || index.cities[0];
}

function clampDate(city, date) {
  const range = data.rangeOf(city);
  if (!range) return date;
  return date < range.start ? range.start : date > range.end ? range.end : date;
}

async function buildContext(route) {
  const city = cityRec(route.city);
  const now = nowIn(city.tz);
  const date = route.date || clampDate(city, now.date);
  const [S, F, P, R] = await Promise.all([
    data.loadStatic(settings.script),
    data.loadFestNames(settings.script),
    data.loadPhrases(settings.script),
    data.loadRepos(),
  ]);
  // Festival repositories: each one's default, overridden by what the reader has chosen.
  const chosen = settings.repos || {};
  const enabled = new Set(R.repos.filter((r) => (r.id in chosen ? chosen[r.id] : r.on)).map((r) => r.id));
  const showKey = (key) => { const repo = R.fest[key]; return !repo || enabled.has(repo); };
  const showEntry = (e) => showKey(e.k || e.id);
  // A day as the reader has chosen to see it: only festivals from enabled repositories, and the
  // icons those festivals call for.
  const filterDay = (day) => {
    const fest = day.fest.filter(showEntry);
    let anadhyayana = null;
    if (day.anadhyayana) {
      const list = day.anadhyayana.list.filter(showEntry);
      if (list.length) anadhyayana = { ...day.anadhyayana, list };
    }
    const out = { ...day, fest, icons: dayIcons([...fest, ...(anadhyayana ? anadhyayana.list : [])]) };
    if (anadhyayana) out.anadhyayana = anadhyayana; else delete out.anadhyayana;
    return out;
  };
  const lang = settings.lang || LANGUAGE_FOR_SCRIPT[settings.script] || 'en';
  const U = makeU(lang, S.labels);
  const digits = S.digits;
  const ctx = {
    index, settings, route: { ...route, date }, city, date, S, F, P, now,
    // Interface words follow the interface language; pañcāṅga words are always Sanskrit.
    L: (k) => (CHROME.has(k) ? U(k) : S.labels[k] ?? U(k)),
    U,
    lang,
    T: (m) => fmtTime(m, settings.time),
    num: (n) => String(n).replace(/\d/g, (d) => digits[+d]),
    cityName: city.name[settings.script] || city.label,
    range: data.rangeOf(city),
    go, saveSettings, repos: R, enabled, showKey,
    // Remember a setting without re-drawing the page (folded sections and the like).
    saveQuiet(patch) { Object.assign(settings, patch); store('settings', settings); },
    // Whether a foldable section is folded, and a <details> that remembers it.
    folded: (id) => !!(settings.folded || {})[id],
    fold(id, summary, ...body) { return this.foldAs(id, false, summary, ...body); },
    // The same, starting folded until the reader opens it once.
    foldShut(id, summary, ...body) { return this.foldAs(id, true, summary, ...body); },
    foldAs(id, shut, summary, ...body) {
      const saved = (settings.folded || {})[id];
      return h('details', { class: 'fold', 'data-fold': id, open: (saved ?? shut) ? undefined : true,
        ontoggle: (e) => { settings.folded = { ...(settings.folded || {}), [id]: !e.target.open }; store('settings', settings); } },
      h('summary', null, summary), ...body);
    },
    async loadDay(date) {
      const got = await data.loadDay(city, date);
      return got && { ...got, day: filterDay(got.day) };
    },
    async loadMonthDays(ym) {
      return (await data.loadMonthDays(city, ym)).map(filterDay);
    },
    openFestival: (entry, day) => openFestival(ctx, entry, day),
    openShare: (what) => openShare(ctx, sheet, what),
    openSettings: () => openSettings(ctx),
    // Minutes after the shown date's midnight, if "now" falls on this page (a page runs to the next sunrise).
    nowOn(day) {
      if (now.date === day.date) return now.minutes;
      if (addDays(day.date, 1) === now.date && now.minutes + 1440 < day.next_sunrise) return now.minutes + 1440;
      return null;
    },
    festName(e) {
      return F[e.k || e.id] || e.id;
    },
    festTimes(e) {
      if (!e.t) return '';
      return `${e.t[0] == null ? '' : ctx.T(e.t[0])}▸${e.t[1] == null ? '' : ctx.T(e.t[1])}`;
    },
  };
  return ctx;
}

function renderTopbar(ctx) {
  const { date, city } = ctx;
  const dt = parseDate(date);
  const monthView = ctx.route.view === 'masa';
  const weekView = ctx.route.view === 'saptaha';
  const yearView = NO_DAY_NAV.includes(ctx.route.view);
  // A solar or lunar month steps to the first day of the next or previous one.
  const spanKind = ['saura', 'chandra'].includes(ctx.route.view) ? ctx.route.view : null;
  const step = async (n) => {
    if (!spanKind) return go({ date: clampDate(city, monthView ? addMonths(date, n) : addDays(date, weekView ? 7 * n : n)) });
    const s = await monthSpan(ctx, date, spanKind);
    if (!s) return;
    let target = n > 0 ? addDays(s.end, 1) : addDays(s.start, -1);
    if (n < 0) { const p = await monthSpan(ctx, target, spanKind); if (p) target = p.start; }
    go({ date: clampDate(city, target) });
  };
  stepNow = step;
  const label = monthView
    ? `${MONTHS[dt.getUTCMonth()]} ${dt.getUTCFullYear()}`
    : spanKind ? h('span', { class: 'span-label' }, '…')
      : `${WDAYS[dt.getUTCDay()]} ${dt.getUTCDate()} ${MONTHS[dt.getUTCMonth()].slice(0, 3)}`;
  if (spanKind) monthName(ctx, date, spanKind).then((name) => { label.textContent = name; });
  const isToday = date === ctx.now.date;
  const picker = h('input', {
    type: 'date', id: 'date-picker', class: 'date-input', value: date, min: ctx.range?.start, max: ctx.range?.end,
    'aria-label': ctx.L('dinam'),
    onchange: (e) => e.target.value && go({ date: clampDate(city, e.target.value) }),
    // On a phone a tap on the (invisible) field opens the picker; on a desktop a click only puts the
    // cursor in the field, and the calendar opens from its own icon, hidden here. So open it.
    onclick: (e) => {
      if (matchMedia('(pointer: fine)').matches) try { e.target.showPicker?.(); } catch { /* not allowed: the field still works */ }
    },
  });
  topbar.replaceChildren(
    h('button', { class: 'city-btn', type: 'button', onclick: () => openSettings(ctx), 'aria-label': ctx.L('vinyaasah') },
      h('span', { class: 'city-name' }, ctx.cityName),
      h('span', { class: 'city-sub' }, city.label, NIGHTLY && h('span', { class: 'nightly-tag' }, ' nightly'))),
    yearView ? h('span', { class: 'datenav' }) : h('div', { class: 'datenav' },
      h('button', { type: 'button', class: 'nav-btn', 'aria-label': '‹', disabled: ctx.range && date <= ctx.range.start, onclick: () => step(-1) }, '‹'),
      h('label', { class: 'date-label', for: 'date-picker' }, label, picker),
      h('button', { type: 'button', class: 'nav-btn', 'aria-label': '›', disabled: ctx.range && date >= ctx.range.end, onclick: () => step(1) }, '›')),
    h('div', { class: 'top-actions' },
      !yearView && !isToday && h('button', { type: 'button', class: 'today-btn', onclick: () => go({ date: null }) }, ctx.L('adya')),
      h('button', { type: 'button', class: 'icon-btn', 'aria-label': ctx.L('vinyaasah'), onclick: () => openSettings(ctx) },
        h('span', { html: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M4 7h10M18 7h2M4 12h3M11 12h9M4 17h12M20 17h0"/><circle cx="16" cy="7" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="18" cy="17" r="2"/></svg>' }))),
  );
}

function renderTabbar(ctx) {
  tabbar.replaceChildren(...TABS.map(([view, label, path]) =>
    h('button', {
      type: 'button', class: 'tab' + ((TAB_OF[ctx.route.view] || ctx.route.view) === view ? ' active' : ''),
      'aria-current': ctx.route.view === view ? 'page' : null,
      onclick: () => go({ view }),
    },
    h('span', { html: `<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"><path d="${path}"/></svg>` }),
    h('span', { class: 'tab-label' }, ctx.L(label)))));
}

const RENDERERS = { janma: renderJanma, abhyanga: renderMuhurta, kshaura: renderMuhurta, vidyarambha: renderMuhurta, uuna: renderUuna,
  dina: renderDina, kala: renderKala, masa: renderMasa, parva: renderParva, about: renderAbout, pathana: renderPathana, sankalpa: renderSankalpa, saptaha: renderSaptaha,
  anyat: renderMore, varjya: renderVarjya, nava: renderNava, guide: renderGuide,
  shannavati: renderShannavati, feedback: renderFeedback, contribute: renderContribute, thanks: renderThanks, smarana: renderReminders,
  saura: renderSaura, chandra: renderChandra, taarabala: renderBala, chandrabala: renderBala, settings: renderSettings, privacy: renderPrivacy, blog: renderBlog };

// Where each page was left (its scroll, and its list's), so that coming back to it, by a tab or the
// back button, finds it there. Kept for this visit only, and only for the same day (the festival list:
// the same year), city and script.
const leftAt = new Map();
const memoryKey = (route, ctx) => [route.view, ctx.city.id, settings.script,
  route.view === 'parva' ? data.yearFor(ctx.city, ctx.date)?.kali : ctx.date].join('|');

// Each minute on a live page: the page is built again off screen, and if nothing has changed but
// its live parts (marked data-live), only those are swapped in, so folds, scroll and the rest stay
// as they are. Otherwise (an anga or kāla has changed) the page is redrawn as usual.
function patchLive(old, fresh) {
  if (!old) return false;
  const a = old.querySelectorAll('[data-live]'), b = fresh.querySelectorAll('[data-live]');
  if (!a.length || a.length !== b.length) return false;
  const rest = (v) => {
    const c = v.cloneNode(true);
    c.querySelectorAll('[data-live]').forEach((e) => e.replaceWith(document.createComment('live')));
    return c.innerHTML;
  };
  if (rest(old) !== rest(fresh)) return false;
  a.forEach((e, i) => e.replaceWith(b[i]));
  return true;
}

async function render({ soft = false } = {}) {
  const token = ++renderToken;
  const route = parseRoute();
  if (route.city !== settings.city) {
    settings.city = route.city;
    store('settings', settings);
  }
  let ctx;
  try {
    ctx = await buildContext(route);
  } catch (e) {
    main.replaceChildren(h('p', { class: 'empty' }, 'Data could not be loaded. Check the connection and reload.'));
    return;
  }
  if (token !== renderToken) return;
  renderTopbar(ctx);
  renderTabbar(ctx);
  const view = h('div', { class: 'view view-' + route.view });
  // Views append optional pieces; skip the ones that are absent.
  view.append = (...c) => Element.prototype.append.apply(view, c.flat().filter((x) => x != null && x !== false));
  const same = main.dataset.view === route.view + '|' + ctx.date + '|' + settings.script;
  // A page with a scrolling region (.pane-scroll) keeps its top part in place: only that region
  // scrolls. Its position is kept across a re-render of the same page, and when the reader comes back.
  const oldPane = main.querySelector('.pane-scroll');
  if (main.dataset.memory) leftAt.set(main.dataset.memory.split('|')[0], { key: main.dataset.memory, y: window.scrollY, pane: oldPane ? oldPane.scrollTop : null });
  const memory = memoryKey(route, ctx);
  const back = !same && leftAt.get(route.view)?.key === memory ? leftAt.get(route.view) : null;
  const keepScroll = same ? window.scrollY : back ? back.y : 0;
  const keepPane = same && oldPane ? oldPane.scrollTop : back ? back.pane : null;
  try {
    await RENDERERS[route.view](ctx, view);
  } catch (e) {
    console.error(e);
    view.replaceChildren(h('p', { class: 'empty' }, ctx.L('nopalabhyate')));
  }
  if (token !== renderToken) return;
  if (soft && same && patchLive(main.firstElementChild, view)) return;
  // Reminders, if on: resend this phone's list when it is a week old (once a session, in the background).
  refreshReminders(ctx).catch(() => {});
  noteView(ctx, route.view);
  const pane = view.querySelector('.pane-scroll');
  document.body.classList.toggle('pane', !!pane);
  main.replaceChildren(view);
  main.dataset.view = route.view + '|' + ctx.date + '|' + settings.script;
  main.dataset.memory = memory;
  data.prefetchYear(ctx.city, ctx.date, settings.script, index.build);
  window.scrollTo(0, pane ? 0 : keepScroll);
  if (pane && keepPane != null) pane.scrollTop = keepPane;
  else if (pane && view.paneStart) view.paneStart(pane);
  document.title = `${ctx.cityName} · ${ctx.date} · Adyatithi Panchaanga`;
}

// Swipe left/right on the day views to change the day.
let touch = null;
main.addEventListener('touchstart', (e) => {
  touch = e.touches.length === 1 ? { x: e.touches[0].clientX, y: e.touches[0].clientY } : null;
}, { passive: true });
main.addEventListener('touchend', (e) => {
  if (!touch) return;
  const dx = e.changedTouches[0].clientX - touch.x;
  const dy = e.changedTouches[0].clientY - touch.y;
  touch = null;
  const r = parseRoute();
  if (!['dina', 'kala', 'pathana', 'sankalpa', 'varjya'].includes(r.view) || e.target.closest('.no-swipe')) return;
  if (Math.abs(dx) > 70 && Math.abs(dx) > 2.2 * Math.abs(dy)) {
    const city = cityRec(r.city);
    const base = r.date || clampDate(city, nowIn(city.tz).date);
    go({ date: clampDate(city, addDays(base, dx < 0 ? 1 : -1)) });
  }
}, { passive: true });

document.addEventListener('keydown', (e) => {
  if (e.target.closest('input, select, textarea, dialog')) return;
  const r = parseRoute();
  if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
  const city = cityRec(r.city);
  const base = r.date || clampDate(city, nowIn(city.tz).date);
  const n = e.key === 'ArrowLeft' ? -1 : 1;
  if (stepNow && !NO_DAY_NAV.includes(r.view)) return stepNow(n);
  go({ date: clampDate(city, r.view === 'masa' ? addMonths(base, n) : addDays(base, r.view === 'saptaha' ? 7 * n : n)) });
});

async function boot() {
  applyChrome();
  try {
    index = await data.loadIndex();
  } catch (e) {
    main.replaceChildren(h('p', { class: 'empty' }, 'Data could not be loaded. Check the connection and reload.'));
    return;
  }
  if (!index.cities.some((c) => c.id === settings.city)) settings.city = index.cities[0].id;
  startUsage(index.build?.date);
  // Going to another page (a tap, or the phone's back button) closes any open sheet.
  window.addEventListener('hashchange', () => { document.querySelectorAll('dialog[open]').forEach((d) => d.close()); render(); });
  await render();
  // Keep "now" honest while the page stays open.
  setInterval(() => {
    const live = ['dina', 'kala'].includes(parseRoute().view);
    if (live && !document.hidden && !document.querySelector('dialog[open]')) render({ soft: true });
  }, 60000);
  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    navigator.serviceWorker.register('sw.js').catch(() => {});
  }
}
boot();
