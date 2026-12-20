// SPDX-License-Identifier: MIT
// What Skinwalker's flasher adds to the board doctor's checks (doctor.mjs, an unchanged copy): which
// board is on the cable, and whether an image's pieces go where the image's own table says. No browser
// and no board here, so it runs under node.
import { parseTable, appsIn, IMAGE_MAGIC, validatePlan } from './doctor.mjs';

export const BOARD_NAMES = { 'skinwalker': 'Skinwalker handheld (Waveshare ESP32-C5-Touch-LCD-3.5)',
  'skinwalker-node': 'Skinwalker node (Seeed XIAO ESP32-C5)' };
// The layouts this page may write: label, type, subtype, offset, size. An image whose own table is
// anything else is not written, whatever its plan says of itself.
const HANDHELD_LAYOUT = [['nvs', 1, 2, 0x9000, 0x5000], ['otadata', 1, 0, 0xE000, 0x2000], ['app0', 0, 16, 0x10000, 0x600000],
  ['app1', 0, 17, 0x610000, 0x600000], ['coredump', 1, 3, 0xC10000, 0x10000]];
const NODE_LAYOUT = [['nvs', 1, 2, 0x9000, 0x5000], ['otadata', 1, 0, 0xE000, 0x2000], ['app0', 0, 16, 0x10000, 0x330000],
  ['app1', 0, 17, 0x340000, 0x330000], ['spiffs', 1, 130, 0x670000, 0x180000], ['coredump', 1, 3, 0x7F0000, 0x10000]];
export const LAYOUTS = { 'skinwalker': HANDHELD_LAYOUT, 'skinwalker-node': NODE_LAYOUT };
export const LAYOUT_BYTES = { 'skinwalker': 16 << 20, 'skinwalker-node': 8 << 20 };
const layoutOf = raw => (parseTable(raw) || []).map(p => [p.label, p.type, p.subtype, p.offset, p.size]);
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
// What a table on a board is laid out for: 'handheld', 'node', or '' for anything else (or nothing).
export const layoutFamily = raw => same(layoutOf(raw), HANDHELD_LAYOUT) ? 'handheld' : same(layoutOf(raw), NODE_LAYOUT) ? 'node' : '';
export const familyOf = board => board === 'skinwalker' ? 'handheld' : 'node';

// The last three bytes of a MAC address, lowercase with colons: "aa:bb:cc".
export function wholeAddress(address) {
  const digits = String(address || '').replace(/[:-]/g, '').toLowerCase();
  return /^(?:[a-f0-9]{12}|[a-f0-9]{16})$/.test(digits) ? digits : '';
}
export function tailOf(address) {
  const hex = String(address || '').toLowerCase().replace(/[^0-9a-f]/g, '');
  return hex.length < 6 ? '' : hex.slice(-6).match(/../g).join(':');
}
// Whether what was typed names this tail. Colons, dashes, spaces and case do not matter.
export function tailMatches(typed, tail) {
  const want = String(tail || '').replace(/:/g, '');
  return want.length === 6 && String(typed || '').toLowerCase().replace(/[^0-9a-f]/g, '') === want;
}

// What a program says of itself: whose it is, for which board, from which build. null without exactly one mark.
export function imageMark(data) {
  const text = new TextDecoder('latin1').decode(data), found = new Set();
  for (const m of text.matchAll(/(LOOKOUT|SKINWALKER)-IMAGE kind=([a-z-]{1,20}) build=([0-9A-Za-z.+-]{1,40})\0/g)) found.add(m.slice(1).join(' '));
  if (found.size !== 1) return null;
  const [product, kind, build] = [...found][0].split(' ');
  return { product, kind, build };
}
// Why this program is not the one the plan describes, or ''. Another product of the same boards has the
// same layouts, so the table alone cannot tell them apart.
export function markProblem(plan, data) {
  const mark = imageMark(data);
  if (!mark) return 'its program does not say what it is';
  if (mark.product !== 'SKINWALKER') return `its program is ${mark.product[0] + mark.product.slice(1).toLowerCase()}'s, not Skinwalker's`;
  if (mark.kind !== plan.board) return `its program is for ${mark.kind}, not ${plan.board}`;
  if (!/^[0-9a-f]{7,40}$/.test(plan.commit || '') || mark.build !== plan.commit.slice(0, 7).toUpperCase())
    return `its program is build ${mark.build}, not the commit the image names (${String(plan.commit || 'none').slice(0, 7)})`;
  return '';
}
// Everything a plan says that decides what is written and where, as one line to compare.
export const planLine = p => JSON.stringify([p.chip, p.board, p.program ?? null, p.commit, p.assembledAt ?? null,
  (Array.isArray(p.parts) ? p.parts : []).map(x => [x.file, x.offset, x.bytes, x.sha256, x.md5])]);
// Whether the folder now serves another image than the one in hand: '' or what to say. No answer is not a yes.
// The plan served is checked as a plan, and all of it is compared: the commit, the time and the pieces'
// SHA-256 alone left the addresses, sizes, MD5s and the board to differ unseen.
export function packChanged(held, served) {
  if (!served) return 'The folder could not be asked whether it still holds this image. Check the connection to the page and try again.';
  let usable = true;
  try { validatePlan(served); } catch { usable = false; }
  if (usable && planLine(held) === planLine(served)) return '';
  return `The folder now holds another image (${String(served.commit || 'no commit').slice(0, 7)}) than the one read (${String(held.commit || '').slice(0, 7)}). Start again.`;
}

// An image's pieces as fetched, against the image's own partition table: the layout is the one this
// page knows for that board, each piece goes exactly where that table puts it, and nothing reaches the
// saved settings. Run after the pieces' hashes have been checked.
export function checkPieces(plan) {
  const bad = why => { throw Error('This image is not usable: ' + why); };
  if (!plan || !LAYOUTS[plan.board] || !Array.isArray(plan.parts) || plan.parts.length !== 4) bad('wrong shape');
  const [bootloader, tablePiece, choice, program] = plan.parts;
  if (plan.parts.some(p => !(p.data instanceof Uint8Array) || p.data.length !== p.bytes)) bad('a piece is missing');
  if (!same(layoutOf(tablePiece.data), LAYOUTS[plan.board])) bad('its partition table is not the layout this page knows for that board');
  const table = parseTable(tablePiece.data), flash = LAYOUT_BYTES[plan.board];
  if (table.some(p => p.offset + p.size > flash) || plan.parts.some(p => p.offset + p.bytes > flash)) bad('it runs past the end of the flash');
  const otadata = table.find(p => p.type === 1 && p.subtype === 0), nvs = table.find(p => p.type === 1 && p.subtype === 2);
  const first = appsIn(table).sort((a, b) => a.offset - b.offset)[0];
  if (choice.offset !== otadata.offset || choice.bytes !== otadata.size) bad('the start-up choice is not aimed where its table has it');
  if (choice.data.some(b => b !== 0xFF)) bad('the start-up choice is not blank');
  if (program.offset !== first.offset || program.bytes > first.size) bad('the program is not aimed at its table\'s first slot, or does not fit it');
  if (bootloader.data[0] !== IMAGE_MAGIC || program.data[0] !== IMAGE_MAGIC) bad('a piece is not what its name says');
  const mark = markProblem(plan, program.data);
  if (mark) bad(mark);
  for (const p of plan.parts)
    if (p.offset < nvs.offset + nvs.size && nvs.offset < p.offset + p.bytes) bad(p.file + ' would overwrite the saved settings');
  return plan;
}

// Why this image must not go on this board as it stands, or ''.
export function flashProblem(board, flashBytes) {
  const needs = LAYOUT_BYTES[board];
  if (!flashBytes) return 'The size of this board\'s flash could not be read. Nothing will be written.';
  if (flashBytes < needs) return `This board's flash (${flashBytes >> 20} MB) is smaller than the image needs (${needs >> 20} MB). Nothing will be written.`;
  // A node is a small board with 8 MB. A board with more is not one, whatever was ticked: the handheld has 32.
  if (familyOf(board) === 'node' && flashBytes !== needs)
    return `This board's flash is ${flashBytes >> 20} MB. A node has ${needs >> 20} MB: this is not a node. Nothing will be written.`;
  return '';
}

// What to say of a board that is printing, from its own lines (newest last). A node says whether its Wi-Fi
// started (WIFI_BENCH,ready=1 or 0): "ready" is said only when the node said so itself.
export function startWord(lines) {
  const node = [...lines].reverse().map(line => /^WIFI_BENCH,ready=(\d)/.exec(line)).find(Boolean);
  if (!node) return 'The board started and is printing. The handheld starts with its radio off.';
  return node[1] === '1' ? 'The node started and says ready. It waits for a handheld.'
    : 'The node started but says it is NOT ready (ready=0): its Wi-Fi did not start. Press RST and listen again.';
}

// Which port to try next. Only the board that was chosen: the same port while it is there, or, once
// it has gone, one that was not there when it was chosen (the same board back from a restart shows
// as a new port). Another board the browser already knew is never taken. null: nothing to try yet.
export function nextPort(chosen, others, now) {
  if (now.includes(chosen)) return chosen;
  return now.find(p => !others.includes(p)) ?? null;
}
