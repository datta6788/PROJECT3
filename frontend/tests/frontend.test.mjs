import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, readdir, realpath, rm } from 'node:fs/promises';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { basename, dirname, join } from 'node:path';
import { execFileSync } from 'node:child_process';

const root = fileURLToPath(new URL('../', import.meta.url));
const qaRoot = join(root, '.qa');
let tempDir;
let fixture;

before(async () => {
  // Use an isolated SSR build subprocess rather than keeping Vite workers
  // alive in the test runner. No browser or network server is opened.
  await mkdir(qaRoot, { recursive: true });
  tempDir = await mkdtemp(join(qaRoot, 'render-'));
  execFileSync(process.execPath, [
    join(root, 'node_modules', 'vite', 'bin', 'vite.js'),
    'build', '--ssr', 'tests/frontend-render.tsx', '--outDir', tempDir,
    '--logLevel', 'silent',
  ], { cwd: root, timeout: 30000, stdio: 'pipe' });
  const entries = await readdir(tempDir);
  const entry = entries.find(name => /^frontend-render\.(?:js|mjs)$/.test(name));
  assert.ok(entry, 'SSR fixture output must exist');
  fixture = await import(pathToFileURL(join(tempDir, entry)).href);
});

after(async () => {
  if (!tempDir) return;
  const parent = await realpath(qaRoot);
  const actual = await realpath(tempDir);
  assert.equal(dirname(actual), parent);
  assert.ok(basename(actual).startsWith('render-'));
  await rm(actual, { recursive: true, force: true });
});

const routes = [
  ['/', 'Your dashboard'],
  ['/jobs', 'Jobs found'],
  ['/applications', 'Applications'],
  ['/responses', 'Responses'],
  ['/profile', 'My profile'],
  ['/settings', 'Settings'],
];

for (const [path, heading] of routes) {
  test(`route ${path} renders its page and marks the current navigation link`, () => {
    const html = fixture.renderPage(path);
    assert.match(html, new RegExp('<h1(?: [^>]*)?>' + heading + '</h1>'));
    const currentLinks = html.match(/<a\b[^>]*aria-current="page"[^>]*>/g) ?? [];
    assert.equal(currentLinks.length, 1);
    assert.ok(currentLinks[0].includes('href="' + path + '"'));
  });
}

test('shared buttons preserve native button semantics, variants and slotted links', () => {
  const html = fixture.renderButtons();
  assert.match(html, /<button(?=[^>]*type="button")(?=[^>]*class="button button-primary")[^>]*>Default action<\/button>/);
  assert.match(html, /<button(?=[^>]*type="submit")(?=[^>]*class="button button-secondary")[^>]*>Save<\/button>/);
  assert.match(html, /<button(?=[^>]*disabled)(?=[^>]*class="button button-danger")[^>]*>Delete<\/button>/);
  assert.match(html, /<a(?=[^>]*href="\/jobs")(?=[^>]*class="button button-ghost")[^>]*>View jobs<\/a>/);
  assert.doesNotMatch(html, /<button[^>]*>\s*<a/);
  assert.match(html, /class="badge badge-amber">Pending<\/span>/);
});

test('cn composes conditional classes and resolves Tailwind conflicts', () => {
  assert.equal(fixture.cn('p-2', false && 'hidden', ['font-bold', 'p-4'], { 'text-sm': true }), 'font-bold p-4 text-sm');
});

test('dashboard has three clickable metric cards and manual engine controls', () => {
  const html=fixture.renderPage('/');
  const metrics=html.match(/<a\b[^>]*class="metric-card"[^>]*>/g) ?? [];
  assert.equal(metrics.length,3);
  for(const path of ['/jobs','/applications','/responses']) assert.ok(metrics.some(tag=>tag.includes('href="'+path+'"')));
  assert.match(html,/Job collection/);
  assert.match(html,/Job application/);
});

test('jobs, applications and responses expose search, filters, and appropriate row actions', () => {
  const jobs=fixture.renderPage('/jobs');
  assert.match(jobs,/aria-label="Search jobs, skills or companies"/);
  assert.match(jobs,/<option value=""(?: selected="")?>All days<\/option>/);
  assert.match(jobs,/<option value="\d{4}-\d{2}-\d{2}">Today<\/option>/);
  assert.match(jobs,/>Details /);
  const apps=fixture.renderPage('/applications');
  assert.match(apps,/aria-label="Search applications"/);
  assert.match(apps,/<option value="Ready for review">/);
  assert.match(apps,/>Provide details<\/button>/);
  assert.match(apps,/>Review<\/button>/);
  const responses=fixture.renderPage('/responses');
  assert.match(responses,/aria-label="Search responses"/);
  assert.match(responses,/<option value="Awaiting response">/);
  assert.match(responses,/>View email /);
});

test('profile form contains native email, URL, graduation-year and resume controls', () => {
  const html=fixture.renderPage('/profile');
  assert.match(html,/<input[^>]*type="email"/);
  assert.equal((html.match(/<input[^>]*type="url"/g)??[]).length,3);
  assert.match(html,/<input(?=[^>]*inputMode="numeric")(?=[^>]*pattern="\[0-9\]\{4\}")[^>]*>/i);
  assert.match(html,/<input(?=[^>]*type="file")(?=[^>]*accept="\.pdf,\.doc,\.docx")[^>]*>/);
  assert.match(html,/type="submit"[^>]*>.*Save profile/);
});

test('settings form contains constrained daily limits, enabled schedule and disabled optional schedule', () => {
  const html=fixture.renderPage('/settings');
  assert.match(html,/<input(?=[^>]*type="number")(?=[^>]*min="1")(?=[^>]*max="1000")(?=[^>]*step="1")(?=[^>]*required)[^>]*>/);
  assert.match(html,/<input(?=[^>]*type="time")(?=[^>]*required)[^>]*>/);
  assert.match(html,/<input(?=[^>]*type="time")(?=[^>]*disabled)[^>]*>/);
  assert.match(html,/Every application requires your review and explicit approval/);
});

test('each page provides desktop navigation and a mobile menu control', () => {
  for (const [path] of routes) {
    const html=fixture.renderPage(path);
    assert.match(html,/<nav[^>]*class="desktop-nav"/);
    assert.match(html,/<button(?=[^>]*mobile-menu-button)(?=[^>]*aria-expanded="false")(?=[^>]*aria-label="Open navigation")[^>]*>/);
    assert.match(html,/aria-label="Switch to dark mode"/);
  }
});

test('unconnected production rendering does not silently show mock data', () => {
  const html=fixture.renderUnconnected();
  assert.match(html,/Connecting to your workspace/);
  assert.doesNotMatch(html,/Northstar|metric-card|Save profile/);
});

test('engine controls cannot pretend to start an unavailable backend engine', () => {
  const html=fixture.renderPage('/');
  assert.match(html,/Not connected/);
  assert.match(html,/<button[^>]*disabled[^>]*>Start<\/button>/);
  assert.doesNotMatch(html,/Running \(demo\)/);
});
