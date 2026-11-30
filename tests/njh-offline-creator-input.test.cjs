/* node tests/njh-offline-creator-input.test.cjs
 * 0.1.2.1 regression (Ichsan: "kenapa bikin karakternya gabisa"):
 * 1. Capacitor captureInput:true swaps the WebView InputConnection for a bare BaseInputConnection,
 *    so Android keyboards don't echo typed text into <input> until a space/close: the nickname
 *    stayed empty and "Lanjut" refused. It must stay false.
 * 2. On a landscape phone njh98.css collapsed the creator's preview + tools to 4 px. The offline
 *    phone CSS must carry the short-landscape creator layout (B5) and the keyboard-up layout (B6).
 * The touch flow itself: tools/offline/creator-touch.mjs (both phone viewports, run by creator-touch-all.sh). */
'use strict';
const assert=require('node:assert/strict');const fs=require('node:fs');const path=require('node:path');
const root=path.resolve(__dirname,'..');
const cfg=JSON.parse(fs.readFileSync(path.join(root,'njh-android/capacitor.config.json'),'utf8'));
assert.equal(cfg.android?.captureInput===true,false,'captureInput must not be true: Android keyboards stop echoing text into the creator inputs');
const css=fs.readFileSync(path.join(root,'mainkan/njh-offline-phone.css'),'utf8');
for(const rule of ['#classicCreator.cc-paint{display:grid!important','#classicCreator .cc-workspace{display:contents!important','grid-template-areas:"form"!important'])
  assert.ok(css.includes(rule),'phone CSS lost the creator rule '+rule);
for(const line of css.split('\n'))if(/\{/.test(line)&&!/^\s*(\/\*|\*|@media|\})/.test(line)&&!line.trim().startsWith('body.njh-offline'))
  assert.fail('unscoped offline phone CSS rule (must start with body.njh-offline): '+line.trim().slice(0,80));
const build=fs.readFileSync(path.join(root,'tools/offline/build-offline.mjs'),'utf8');
assert.ok(build.includes('njh-offline-phone.css'),'build-offline must link the phone CSS');
console.log('njh offline creator input ok');
