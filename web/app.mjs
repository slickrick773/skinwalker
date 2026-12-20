// SPDX-License-Identifier: MIT
// Skinwalker's flasher: connect, check, and write. Adapted from the ESP32-C5-BSP's
// web doctor (web/doctor/app.mjs at 805b551, MIT); rom.mjs, doctor.mjs and vendor/ are unchanged copies.
// The page: connect, check, and write. Everything happens between this browser
// and the board; nothing read from the board is sent anywhere.
import { Transport } from './vendor/esptool-js-0.7.0.js';
import { C5Rom, reach, writeAndVerify } from './rom.mjs';
import * as D from './doctor.mjs';
import * as K from './checks.mjs';

const $ = id => document.getElementById(id);
const pause = ms => new Promise(done => setTimeout(done, ms));
let port = null, transport = null, loader = null, facts = null, busy = false;
let board = null;   // The board that was read: its address tail and what its table is laid out for.
let lost = false;   // The chosen port is not among the browser's: the board has to be chosen again.
let missed = 0;   // Tries that found the board gone again: a board that keeps dropping off USB.

function say(text) { $('status').textContent = text; }
function show(id, text) { $(id).textContent = text; $(id).hidden = !text; }
function log(text) { $('log').textContent = ($('log').textContent + text + '\n').slice(-20000); }
function bar(done, total) { $('progress').value = total ? Math.round(100 * done / total) : 0; }

function controls() {
  const able = 'serial' in navigator && window.isSecureContext;
  $('connect').disabled = !able || busy;
  const image = $('board').value, confirmed = board && K.tailMatches($('confirm').value, board.tail);
  const against = board && image ? K.flashProblem(image, facts.flashBytes) : '';
  $('agreetext').textContent = image ? `The board in front of me is a ${K.BOARD_NAMES[image]}, and this is the image I mean.` : 'Choose an image first.';
  // A board that carries the other kind's layout is not written in the ordinary way: that takes its own tick.
  const other = !!(board && image && board.family && board.family !== K.familyOf(image));
  $('changeoverline').hidden = !other;
  $('changeover').disabled = busy;
  $('against').textContent = against || (other
    ? `What is on this board now is laid out as a ${board.family}'s. The image is for a ${K.BOARD_NAMES[image]}. Look at the board before going on.` : '');
  $('confirmed').textContent = !board ? '' : confirmed ? 'Matches this board.' : 'Type the last three bytes of the address shown above.';
  $('cure').disabled = !able || busy || !loader || !board || !image || !$('agree').checked || !confirmed || !!against || (other && !$('changeover').checked);
  $('confirm').disabled = busy || !board;
  $('board').disabled = busy;
  $('agree').disabled = busy || !image;
  $('listen').disabled = !able || busy || !port;
}

async function letGo() {
  if (transport) { try { await transport.disconnect(); } catch { /* already gone */ } }
  transport = loader = null;
}

async function examine() {
  const atZero = await loader.readFlashSlow(0, 64);
  const atBootloader = await loader.readFlashSlow(D.BOOTLOADER_AT, 64);
  const tableRaw = await loader.readFlashSlow(D.TABLE_AT, D.TABLE_SIZE, bar);
  const table = D.parseTable(tableRaw), heads = [];
  board = { tail: K.tailOf(facts.address), family: K.layoutFamily(tableRaw) };
  for (const part of D.appsIn(table)) heads.push(await loader.readFlashSlow(part.offset, 0x100));
  // This page does not watch the board start. A board that slipped away from it
  // twice or more before it was caught counts as dropping off USB.
  const lines = D.reportLines(facts, atBootloader, table, heads);
  if (missed >= 2) lines.push(`start-up:    came and went on USB ${missed} times before it was caught`);
  return { finding: D.diagnose(true, atZero, atBootloader, tableRaw, heads, null, missed >= 2 ? 0 : null), lines };
}

function conclude(finding, lines, heading) {
  show('taillabel', board.tail ? 'This board\'s address ends' : ''); show('tail', board.tail || ''); $('thisboard').textContent = board.tail || 'not read';
  show('report', lines.join('\n'));
  $('finding').className = finding === D.HEALTHY ? 'good' : 'bad';
  show('finding', `${heading}: ${finding.replaceAll('_', ' ')}`);
  show('advice', D.ADVICE[finding]);
}

const ESPRESSIF = 0x303A;   // The USB maker number of the chip's own USB port.
const GONE = 'The board went away and the browser cannot tell which one came back. Connect again and choose it.';
const granted = async () => (await navigator.serial.getPorts()).filter(p => p.getInfo().usbVendorId === ESPRESSIF);

// Reach the chip, trying again for a while. A board that restarts over and over
// is only on USB for a moment at a time: each time it is there, grab it and ask
// the chip to stop in its loader. `first` is the port the user just picked; only
// that board is tried (checks.mjs, nextPort).
async function catchChip(first, seconds = 30) {
  const until = Date.now() + seconds * 1000;
  let candidate = first, problem = Error('no board appeared'), goneSince = 0;
  missed = 0;
  while (Date.now() < until) {
    if (!candidate) {
      candidate = K.nextPort(first, await granted());
      // Gone for five seconds: it is not coming back as the port that was chosen.
      if (!candidate) { goneSince ||= Date.now(); if (Date.now() - goneSince > 5000) throw Error(GONE); await pause(50); continue; }
      goneSince = 0;
    }
    try {
      port = candidate;
      transport = new Transport(port);
      loader = new C5Rom({ transport, baudrate: 115200, romBaudrate: 115200, terminal: { clean() {}, write: log, writeLine: log } });
      facts = await reach(loader, 2);
      return;
    } catch (why) {
      problem = why;
      missed++;
      log(String(why?.message || why));
      await letGo();
      if (/not an ESP32-C5|locked/.test(why?.message || '')) throw why;
      candidate = null;
      await pause(100);
      say('The board comes and goes. Still trying to catch it…');
    }
  }
  throw problem;
}

$('connect').onclick = async () => {
  busy = true; board = null; $('confirm').value = ''; $('agree').checked = $('changeover').checked = false; controls(); $('log').textContent = ''; show('taillabel', ''); show('tail', ''); $('thisboard').textContent = 'connect first'; show('report', ''); show('finding', ''); show('advice', ''); show('heard', ''); bar(0, 1);
  try {
    await letGo();
    say('Choose the board in the list the browser shows. It is called "USB JTAG/serial debug unit". If it flickers in and out of the list, click it the moment it shows: once is enough.');
    let picked = null;
    try {
      picked = await navigator.serial.requestPort({ filters: [{ usbVendorId: ESPRESSIF }] });
    } catch (problem) {
      if (problem?.name !== 'NotFoundError') throw problem;
      say('No board was chosen. If it flickers in and out of the list it is restarting over and over: connect again and click it the moment it shows.');
      return;
    }
    say('Asking the chip…');
    try {
      await catchChip(picked);
    } catch (problem) {
      log(String(problem?.stack || problem));
      await letGo();
      if (/not an ESP32-C5|locked|went away/.test(problem.message)) { say(problem.message); return; }
      conclude(D.NO_ANSWER, [], 'Finding');
      say('The chip did not answer.');
      return;
    }
    say('Reading what is stored on the board…');
    const { finding, lines } = await examine();
    conclude(finding, lines, 'Finding');
    say('Checked. Read the address above: make sure this is the board you mean, then choose what to write and type the address\'s last three bytes.');
  } catch (problem) {
    await letGo();
    say(`Stopped: ${problem.message}`);
    log(String(problem?.stack || problem));
  } finally { busy = false; controls(); }
};

async function fetchPlan(board) {
  const base = new URL(`packs/${board}/`, location.href);
  const answer = await fetch(new URL('plan.json', base), { cache: 'no-store' });
  if (!answer.ok) throw Error('No image for that board is in this folder.');
  const plan = D.validatePlan(await answer.json());
  if (plan.board !== board) throw Error('The image found is for another board.');
  for (const p of plan.parts) {
    const got = await fetch(new URL(p.file, base), { cache: 'no-store' });
    if (!got.ok) throw Error(`${p.file} could not be downloaded.`);
    p.data = new Uint8Array(await got.arrayBuffer());
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', p.data));
    const hex = Array.from(digest, b => b.toString(16).padStart(2, '0')).join('');
    if (p.data.length !== p.bytes || hex !== p.sha256) throw Error(`${p.file} arrived damaged. Nothing was written.`);
  }
  return K.checkPieces(plan);
}

// The image about to be written must still be the one the folder serves: it is asked, not assumed.
async function samePack(plan) {
  let served = null;
  try {
    const answer = await fetch(new URL(`packs/${plan.board}/plan.json`, location.href), { cache: 'no-store' });
    if (answer.ok) served = await answer.json();
  } catch { /* no answer: packChanged says so, and nothing is written */ }
  const moved = K.packChanged(plan, served);
  if (moved) throw Error(moved + ' Nothing was written.');
}

function saveFile(name, bytes) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([bytes], { type: 'application/octet-stream' }));
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60000);
}

// The board on the cable must still be the one read and confirmed: boards get swapped on the same port,
// and a board that dropped off USB may have been caught again as another one this page was allowed before.
async function sameBoard() {
  const current = K.wholeAddress(await loader.chip.readMac(loader));
  if (!current || current !== K.wholeAddress(facts.address)) throw Error('Board changed. Nothing was written. Connect again.');
  const now = K.tailOf(current);
  if (!board || now !== board.tail || !K.tailMatches($('confirm').value, now))
    throw Error(`The board now answers as ${now || 'nothing'}, not ${board ? board.tail : 'the one read'}. Nothing was written. Connect again.`);
}

$('cure').onclick = async () => {
  busy = true; controls(); show('heard', '');
  try {
    const chosen = $('board').value;
    if (!$('agree').checked) throw Error('Say which board this is first. Nothing was written.');
    say('Reading the image and checking it…');
    const plan = await fetchPlan(chosen);
    if (chosen !== $('board').value || plan.board !== chosen) throw Error('The image chosen changed. Nothing was written.');
    const against = K.flashProblem(chosen, facts.flashBytes);
    if (against) throw Error(against);
    if (board.family && board.family !== K.familyOf(chosen) && !$('changeover').checked)
      throw Error('This board carries the other kind\'s layout. Nothing was written.');
    await sameBoard();
    say('Saving the board\'s first 64 KB as it is now…');
    const before = await loader.readFlashSlow(0, D.SAVE_SIZE, bar);
    if (!before) throw Error('The board\'s first 64 KB could not be read to save it. Nothing was written.');
    saveFile(`${plan.board}-before-${new Date().toISOString().replace(/[-:]/g, '').slice(0, 15)}.bin`, before);
    await samePack(plan);
    await sameBoard();
    say(`Writing ${plan.program}. Keep the board connected.`);
    await writeAndVerify(loader, plan.parts, (index, written, total) => {
      bar(index + written / total, plan.parts.length);
      say(`Writing piece ${index + 1} of ${plan.parts.length}: ${Math.floor(100 * written / total)} %`);
    });
    bar(1, 1);
    say('Written and read back correctly. Checking again…');
    missed = 0;   // How the board behaved before the cure says nothing about the program now on it.
    const { finding, lines } = await examine();
    conclude(finding, lines, 'Finding after writing');
    await letGo();
    say(`Written: ${plan.program}. Now press the RST button on the board once (do not hold BOOT). `
      + 'Then press "Listen to the board" to see what it prints as it starts.');
  } catch (problem) {
    say(`Writing stopped: ${problem.message}`);
    log(String(problem?.stack || problem));
  } finally { busy = false; controls(); }
};

// The lines Skinwalker's handheld (EMU, NODES) and node (WIFI_BENCH, NODE-ID) print, newest last.
const said = heard => heard.split(/\r?\n/).filter(line => /^(EMU|NODES|WIFI_BENCH|PULSE|NODE-ID),/.test(line)).slice(-24);

// Open the board's serial port as plain text and collect what it prints. The
// port goes away for a moment each time the chip restarts, so keep reopening.
async function hear(seconds) {
  const until = Date.now() + seconds * 1000, decoder = new TextDecoder();
  let heard = '';
  while (Date.now() < until) {
    let reader = null;
    try {
      // Only the port that was chosen: another board of the same kind is never opened in its place.
      if (!K.nextPort(port, await navigator.serial.getPorts())) { lost = true; await pause(300); continue; }
      lost = false;
      await port.open({ baudRate: 115200 });
      // Without these two lines raised the board's program keeps its text to itself
      // (measured: 0 of 14 board check lines arrive without them, 14 of 14 with).
      await port.setSignals({ dataTerminalReady: true, requestToSend: true });
      reader = port.readable.getReader();
      const mine = reader;
      pause(until - Date.now()).then(() => mine.cancel().catch(() => {}));   // Stop waiting when the time is up.
      while (Date.now() < until) {
        const { value, done } = await reader.read();
        if (done) break;
        heard += decoder.decode(value, { stream: true });
        show('heard', said(heard).join('\n') || 'Listening…');
      }
    } catch { await pause(300); }
    finally {
      try { reader?.releaseLock(); } catch { /* lost with the port */ }
      try { await port.close(); } catch { /* already closed */ }
    }
  }
  return heard;
}

$('listen').onclick = async () => {
  busy = true; controls(); bar(0, 1);
  try {
    await letGo();
    say('Listening for 20 seconds. Press RST on the board now if you have not yet.');
    show('heard', 'Listening…');
    const heard = await hear(20), table = said(heard), restarts = D.countRestarts(heard);
    if (restarts >= 3) {
      $('finding').className = 'bad';
      show('finding', `Finding: restarting (${restarts} times in 20 seconds)`);
      show('advice', D.ADVICE[D.RESTARTING]);
      say('The board keeps restarting.');
    } else if (table.length) {
      show('heard', table.join('\n'));
      say(K.startWord(table));
    } else {
      show('heard', '');
      say(lost ? GONE : 'Nothing was heard. Press RST once and listen again.');
    }
  } catch (problem) {
    say(`Listening stopped: ${problem.message}`);
  } finally { busy = false; controls(); }
};

$('agree').onchange = $('changeover').onchange = $('confirm').oninput = controls;
$('board').onchange = () => { $('agree').checked = false; $('changeover').checked = false; controls(); };   // Another image is another promise.
// A board unplugged between the check and the write is no longer the board that was read.
if ('serial' in navigator) navigator.serial.addEventListener('disconnect', async gone => {
  if (busy || gone.target !== port || !loader) return;
  await letGo(); board = null; $('confirm').value = ''; $('agree').checked = $('changeover').checked = false;
  say('The board was unplugged. Connect and check again.'); controls();
});
if (!('serial' in navigator) || !window.isSecureContext)
  say('This page needs desktop Chrome or Edge. Safari, Firefox and phones cannot talk to a board over USB.');
controls();
