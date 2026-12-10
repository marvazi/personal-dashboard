// Run with Node's built-in runner: node --test tests/frontend.test.cjs
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function harness() {
  const elements = new Map();
  const get = id => {
    if (!elements.has(id)) elements.set(id, { hidden: true, textContent: '', className: '' });
    return elements.get(id);
  };
  const context = vm.createContext({
    document: { getElementById: get },
    // Keep auto-initialization pending; each test controls its own API responses.
    fetch: () => new Promise(() => {}),
    AbortSignal, setTimeout, clearTimeout,
  });
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../app/static/app.js'), 'utf8'), context);
  return { context, get, run: source => vm.runInContext(source, context) };
}

test('a failed refresh preserves articles and replaces the loading message', async () => {
  const h = harness();
  h.run(`
    state.news = {articles: [{id: 42}]};
    renderNews = () => {};
    api = async () => { throw new Error('offline'); };
  `);
  await assert.rejects(h.run('loadNews(true)'), /offline/);
  assert.equal(h.run('state.news.articles[0].id'), 42);
  assert.match(h.get('news-status').textContent, /ранее загруженные/);
  assert.equal(h.get('news-status').className, 'news-status warning');
});

test('late response for an older selected day cannot replace the newer day', async () => {
  const h = harness();
  h.run(`
    var pending = {};
    api = path => new Promise(resolve => { pending[path] = resolve; });
    renderCalendar = renderHabits = renderEntertainment = () => {};
  `);
  const older = h.run('loadDay("2026-12-09")');
  const newer = h.run('loadDay("2026-12-10")');
  h.run(`pending['/habits?day=2026-12-10']({day:'2026-12-10'}); pending['/entertainment?day=2026-12-10']({day:'2026-12-10'});`);
  await newer;
  h.run(`pending['/habits?day=2026-12-09']({day:'2026-12-09'}); pending['/entertainment?day=2026-12-09']({day:'2026-12-09'});`);
  await older;
  assert.equal(h.run('state.day'), '2026-12-10');
  assert.equal(h.run('state.habits.day'), '2026-12-10');
});

test('non-JSON server errors produce a readable error', async () => {
  const h = harness();
  h.context.fetch = async () => ({ ok: false, json: async () => { throw new SyntaxError('HTML response'); } });
  await assert.rejects(h.run('api("/news")'), /Сервер вернул некорректный ответ/);
});

test('calendar can navigate inside the boundary year', () => {
  const h = harness();
  h.run(`
    state.day = '2100-01-01';
    var requestedDay;
    loadDay = day => { requestedDay = day; };
    shiftMonth(1);
  `);
  assert.equal(h.run('requestedDay'), '2100-02-01');
});
