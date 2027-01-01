#!/usr/bin/env node
/*
 * Turns the old ZabanTo source into one JSON file the importer can load.
 *
 *   node scripts/export_content.js /path/to/zabanto content.json
 *
 * Reads:
 *   web/data/<lang>.json   topics (T), units (U), stories (S), one story body (st), lesson bodies (L)
 *   app/zx_<lang>.js       exercise banks (Z12.fix), exams (Z12.exams), exam times and names
 *   app/zpod_<lang>.json   podcast episodes
 *
 * The zx_*.js files call helper builders (abc, mt, hrf, habc) that are not in the
 * source import. They are stubbed here to keep each task's question list, which is
 * all the importer needs. Exam answer order is shuffled by the file itself at load
 * time, exactly as the old app did, so the exported order is the one learners see.
 */
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = process.argv[2];
const out = process.argv[3] || 'content.json';
if (!root) {
  console.error('usage: export_content.js <old-zabanto-repo> [out.json]');
  process.exit(1);
}

const LANG_NAMES = { de: 'آلمانی', en: 'انگلیسی', tr: 'ترکی', fr: 'فرانسوی', es: 'اسپانیایی', ru: 'روسی', ar: 'عربی' };
const LANGS = Object.keys(LANG_NAMES);

function readJSON(p) {
  return JSON.parse(fs.readFileSync(p, 'utf8'));
}

/** Runs a zx_<lang>.js file in a sandbox and returns its Z12 namespace. */
function loadExercises(file) {
  const ctx = { window: {}, console: { log() {} } };
  // Builders only need to keep their inputs. abc/mt/hrf/habc take (title, questions, ...).
  for (const name of ['abc', 'mt', 'hrf', 'habc']) {
    ctx[name] = (t, q, ...rest) => ({ k: name, t, q, rest });
  }
  vm.createContext(ctx);
  try {
    vm.runInContext(fs.readFileSync(file, 'utf8'), ctx, { timeout: 10000 });
  } catch (e) {
    // The file ends by calling Z12.go(), which needs the browser. Everything before it is data.
  }
  return ctx.window.Z12 || {};
}

/** Splits "target|persian" sentence strings from the story body. */
function splitSentence(s) {
  const i = s.indexOf('|');
  return i < 0 ? [s, ''] : [s.slice(0, i), s.slice(i + 1)];
}

function buildLanguage(lang) {
  const data = readJSON(path.join(root, 'web', 'data', `${lang}.json`));
  const zx = path.join(root, 'app', `zx_${lang}.js`);
  const Z = fs.existsSync(zx) ? loadExercises(zx) : {};
  const fix = Z.fix || {};
  const ti = fix.ti || {};

  // Units: consecutive runs of lessons, in course order.
  const units = [];
  const unitOf = [];
  let pos = 0;
  data.U.forEach(([level, title, count], i) => {
    units.push({ position: i, level, title, lesson_count: count });
    for (let j = 0; j < count; j++) unitOf[pos++] = i;
  });
  if (pos !== data.T.length) {
    throw new Error(`${lang}: units cover ${pos} lessons but there are ${data.T.length} topics`);
  }

  // Lessons: T[i] = [title_fa, level]. L[i] is the body when the source has one.
  const lessons = data.T.map(([titleFa, level], i) => {
    const englishTitle = ti[String(i)] ? ti[String(i)][1] : null;
    const body = data.L[i]
      ? { w: data.L[i].w || [], x: data.L[i].x || [], g: data.L[i].g || [], d: data.L[i].d || null }
      : null;
    return {
      position: i,
      unit_index: unitOf[i],
      level,
      title: englishTitle || titleFa,
      title_fa: titleFa,
      body,
    };
  });

  // Exercise banks: every key of the fix object, keyed by lesson position.
  const banks = [];
  for (const kind of ['gp', 'ex', 'wd', 'nw', 'M', 'ti']) {
    for (const key of Object.keys(fix[kind] || {})) {
      banks.push({ key, kind, data: fix[kind][key] });
    }
  }

  // Stories: S = [level, title, title_fa]. Only one body is present in the source.
  const stories = data.S.map(([level, title, titleFa], i) => {
    const body = data.st && data.st.t === title ? data.st : null;
    return {
      position: i,
      level,
      title,
      title_fa: titleFa,
      sentences: body ? body.s.map(splitSentence) : null,
      questions: body && body.q ? body.q : null,
    };
  });

  // Exams: Z12.exams[exam][level] = { L, H, S, P }, with minutes and names.
  const exams = [];
  for (const exam of Object.keys(Z.exams || {})) {
    for (const level of Object.keys(Z.exams[exam])) {
      exams.push({
        exam,
        level,
        name: (Z.names && Z.names[level]) || `${exam} ${level}`,
        minutes: (Z.times && Z.times[exam] && Z.times[exam][level]) || {},
        sections: Z.exams[exam][level],
      });
    }
  }

  return { code: lang, name: LANG_NAMES[lang], word_count: data.wc, course_key: data.k, units, lessons, banks, stories, exams };
}

const result = { languages: LANGS.map(buildLanguage), podcasts: [] };

const zpod = path.join(root, 'app', 'zpod_de.json');
if (fs.existsSync(zpod)) {
  const pod = readJSON(zpod);
  result.podcasts = pod.eps.map((ep) => ({ language: 'de', episode: ep.id, level: ep.lv, title: ep.title, title_fa: ep.fa, data: Object.assign({ hosts: pod.hosts }, ep) }));
}

fs.writeFileSync(out, JSON.stringify(result, null, 1));
const summary = result.languages.map((l) => `${l.code}: ${l.lessons.length} lessons, ${l.units.length} units, ${l.banks.length} banks, ${l.stories.length} stories, ${l.exams.length} exams`);
console.log(summary.join('\n'));
console.log(`podcasts: ${result.podcasts.length}`);
console.log(`wrote ${out}`);
