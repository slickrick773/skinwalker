"""The flasher's own checks (web/checks.mjs): which board, and an image against its own table."""
import shutil, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
if not shutil.which('node'):
    print('Flasher checks: SKIPPED, node is not installed.')
    sys.exit(0)
script = r'''
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const ROOT = process.env.SKINWALKER_ROOT;
const K = await import('file://' + ROOT + '/web/checks.mjs');
const entry = (label, type, subtype, offset, size) => {
  const raw = new Uint8Array(32), view = new DataView(raw.buffer);
  raw[0] = 0xAA; raw[1] = 0x50; raw[2] = type; raw[3] = subtype; view.setUint32(4, offset, true); view.setUint32(8, size, true);
  for (let i = 0; i < label.length; i++) raw[12 + i] = label.charCodeAt(i);
  return raw;
};
const join = (...parts) => { const out = new Uint8Array(0xC00).fill(0xFF); let at = 0; for (const p of parts) { out.set(p, at); at += p.length; } return out; };
const handheld = () => join(entry('nvs', 1, 2, 0x9000, 0x5000), entry('otadata', 1, 0, 0xE000, 0x2000), entry('app0', 0, 16, 0x10000, 0x600000),
  entry('app1', 0, 17, 0x610000, 0x600000), entry('coredump', 1, 3, 0xC10000, 0x10000));
const node = () => join(entry('nvs', 1, 2, 0x9000, 0x5000), entry('otadata', 1, 0, 0xE000, 0x2000), entry('app0', 0, 16, 0x10000, 0x330000),
  entry('app1', 0, 17, 0x340000, 0x330000), entry('spiffs', 1, 130, 0x670000, 0x180000), entry('coredump', 1, 3, 0x7F0000, 0x10000));
const image = n => { const raw = new Uint8Array(n); raw[0] = 0xE9; return raw; };
// A program's own word for what it is, as the firmware carries it: the text and a zero byte.
const marked = (data, text, at = 64) => { data.fill(0, at, at + 80); data.set(new TextEncoder().encode(text + '\0'), at); return data; };
const piece = (file, offset, data) => ({ file, offset, bytes: data.length, data });
const good = (board = 'skinwalker') => ({ chip: 'esp32c5', board, commit: '587d619aa', assembledAt: 1800000000, parts: [piece('bootloader.bin', 0x2000, image(400)),
  piece('partitions.bin', 0x8000, board === 'skinwalker' ? handheld() : node()), piece('otadata.bin', 0xE000, new Uint8Array(0x2000).fill(0xFF)),
  piece('firmware.bin', 0x10000, marked(image(1004), 'SKINWALKER-IMAGE kind=' + board + ' build=587D619'))] });

assert.ok(K.checkPieces(good()));
assert.ok(K.checkPieces(good('skinwalker-node')));
const refuse = (change, why) => { const p = good(); change(p); assert.throws(() => K.checkPieces(p), why); };
refuse(p => { p.board = 'skinwalker-node'; }, /not the layout this page knows/);          // A handheld's table under a node's name.
refuse(p => { p.parts[1].data = node(); }, /not the layout this page knows/);
refuse(p => { p.board = 'other'; }, /wrong shape/);
refuse(p => { p.parts[2] = piece('otadata.bin', 0xF000, new Uint8Array(0x1000).fill(0xFF)); }, /start-up choice is not aimed/);
refuse(p => { p.parts[2].data[3] = 0; }, /not blank/);
refuse(p => { p.parts[3].offset = 0x610000; }, /first slot/);
refuse(p => { p.parts[3] = piece('firmware.bin', 0x10000, image(0x600004)); }, /first slot/);
refuse(p => { p.parts[3].data[0] = 0; }, /not what its name says/);
refuse(p => { p.parts[0] = piece('bootloader.bin', 0x2000, image(0x8000)); }, /saved settings/);
refuse(p => { p.parts[0].data = null; }, /missing/);
// The program says whose it is, for which board, from which commit. Lookout runs on the same boards with the same
// layouts, so without this its program went through under a Skinwalker plan.
refuse(p => { marked(p.parts[3].data, 'LOOKOUT-IMAGE kind=handheld build=0.1.0-587D619'); }, /Lookout's, not Skinwalker's/);
refuse(p => { marked(p.parts[3].data, 'SKINWALKER-IMAGE kind=skinwalker-node build=587D619'); }, /for skinwalker-node, not skinwalker/);
refuse(p => { marked(p.parts[3].data, 'SKINWALKER-IMAGE kind=skinwalker build=7819268'); }, /build 7819268, not the commit the image names/);
refuse(p => { marked(p.parts[3].data, 'SKINWALKER-IMAGE kind=skinwalker build=587D619+'); }, /not the commit the image names/);
refuse(p => { marked(p.parts[3].data, ''); }, /does not say what it is/);
// Whatever byte the linker put before the mark is not part of it (a real image had a letter there).
{ const p = good(); p.parts[3].data[63] = 0x42; assert.ok(K.checkPieces(p)); }
refuse(p => { delete p.commit; }, /not the commit the image names/);
// The folder is asked again before writing. Another image, or no answer, stops it.
const sums = p => ({ ...p, parts: p.parts.map(x => ({ file: x.file, offset: x.offset, bytes: x.bytes, sha256: 'a'.repeat(64), md5: 'b'.repeat(32) })) });
assert.equal(K.packChanged(sums(good()), sums(good())), '');
// All of the plan is compared: an address, a size, an MD5, a file name or the board that differs is another
// image, and so is a served plan that is no usable plan. What the page fetched into its own copy is left out.
const moved = edit => { const p = sums(good()); edit(p); return K.packChanged(sums(good()), p); };
assert.equal(moved(() => {}), '');
assert.match(moved(p => { p.parts[3].md5 = 'c'.repeat(32); }), /another image/);
assert.match(moved(p => { p.parts[3].sha256 = 'c'.repeat(64); }), /another image/);
assert.match(moved(p => { p.parts[3].bytes += 4; }), /another image/);
assert.match(moved(p => { p.parts[2].offset = 0xF000; }), /another image/);
assert.match(moved(p => { p.board = 'skinwalker-node'; }), /another image/);
assert.match(moved(p => { p.program = 'another'; }), /another image/);
assert.match(moved(p => { p.parts[0].file = 'boot.bin'; }), /another image/);
assert.match(moved(p => { p.parts.pop(); }), /another image/);
assert.match(K.packChanged(sums(good()), {}), /another image/);
{ const held = sums(good()); held.parts.forEach(x => { x.data = new Uint8Array(4); }); assert.equal(K.packChanged(held, sums(good())), ''); }
assert.match(K.packChanged(sums(good()), { ...sums(good()), commit: '7819268' }), /another image \(7819268\)/);
assert.match(K.packChanged(sums(good()), { ...sums(good()), assembledAt: 1800000009 }), /another image/);
assert.match(K.packChanged(sums(good()), null), /could not be asked/);

assert.equal(K.layoutFamily(handheld()), 'handheld');
assert.equal(K.layoutFamily(node()), 'node');
assert.equal(K.layoutFamily(new Uint8Array(64).fill(0xFF)), '');
assert.equal(K.tailOf('AA:BB:CC:01:02:03'), '01:02:03');
assert.ok(K.tailMatches('01-02 03', '01:02:03') && !K.tailMatches('010204', '01:02:03') && !K.tailMatches('', ''));
assert.equal(K.flashProblem('skinwalker', 32 << 20), '');
assert.match(K.flashProblem('skinwalker', 8 << 20), /smaller/);
assert.match(K.flashProblem('skinwalker-node', 0), /could not be read/);
assert.equal(K.flashProblem('skinwalker-node', 8 << 20), '');
assert.match(K.flashProblem('skinwalker-node', 32 << 20), /not a node/);          // A handheld told it is a node.

// The page uses them: the typed address, the promise for this image, the board read again before each write.
const page = readFileSync(ROOT + '/web/app.mjs', 'utf8'), html = readFileSync(ROOT + '/web/index.html', 'utf8');
assert.match(html, /id="confirm"/);
assert.match(page, /\$\('cure'\)\.disabled = [^\n]*!\$\('agree'\)\.checked \|\| !confirmed \|\| !!against/);
assert.match(page, /\(other && !\$\('changeover'\)\.checked\)/);
assert.match(page, /await samePack\(plan\);\n    await sameBoard\(\);\n    say\(`Writing/);
assert.match(html, /id="changeover"/);
assert.match(page, /return K\.checkPieces\(plan\);/);
const pair = ['02', '06'].map(first => first + ':00'.repeat(5));
const original = {address: pair[0]};
const suffix = K.tailOf(original.address);
const check = Function('loader','facts','board','$','K', page.match(/async function sameBoard\(\) \{[\s\S]*?\n\}/)[0] + '\nreturn sameBoard;');
const connected = address => check({chip:{readMac:async()=>address}},original,{tail:suffix},()=>({value:suffix}),K)();
await connected(pair[0]);
await assert.rejects(connected(pair[1]));
assert.equal(page.match(/await sameBoard\(\);/g).length, 2);
assert.equal(page.match(/cache: 'no-store'/g).length, 3);
assert.match(page, /\$\('board'\)\.onchange = \(\) => \{ \$\('agree'\)\.checked = false; \$\('changeover'\)\.checked = false;/);
assert.match(page, /addEventListener\('disconnect'/);
// A node is called ready only when it said so.
assert.match(K.startWord(['WIFI_BENCH,ready=1,live=0']), /says ready/);
assert.match(K.startWord(['WIFI_BENCH,ready=1,live=0', 'WIFI_BENCH,ready=0,live=0']), /NOT ready/);
assert.match(K.startWord(['NODE-ID,TX0,network=1', 'WIFI_BENCH,ready=0,live=0']), /NOT ready/);
assert.doesNotMatch(K.startWord(['EMU,state=idle']), /ready/);
assert.match(page, /say\(K\.startWord\(table\)\);/);
{ const chosen = {}, other = {}, back = {};
  assert.equal(K.nextPort(chosen, [other, chosen]), chosen);
  assert.equal(K.nextPort(chosen, [other]), null);
  assert.equal(K.nextPort(chosen, [other, back]), null); }
assert.match(page, /K\.nextPort\(first, await granted\(\)\)/);
assert.match(page, /K\.nextPort\(port, await navigator\.serial\.getPorts\(\)\)/);
assert.doesNotMatch(page, /usbProductId/);
assert.doesNotMatch(page, /remembered/);
console.log('Flasher checks: an image is held to its own table and the page\'s layouts; the board is named by its owner and read again before writing.');
'''
import os
subprocess.run(['node', '--input-type=module', '-e', script], check=True, env={**os.environ, 'SKINWALKER_ROOT': str(root)})
