"""The flasher's site builder: what goes where, and what it refuses."""
import importlib.util, json, shutil, struct, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('web_site', root / 'tools/web_site.py')
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)

def entry(kind, subtype, offset, size, label):
    return b'\xAA\x50' + struct.pack('<BBII', kind, subtype, offset, size) + label.ljust(16, b'\0') + bytes(4)
def refused(call):
    try:
        call()
    except SystemExit:
        return True
    return False

table = (entry(1, 2, 0x9000, 0x5000, b'nvs') + entry(1, 0, 0xE000, 0x2000, b'otadata') +
         entry(0, 0x11, 0x610000, 0x600000, b'app1') + entry(0, 0x10, 0x10000, 0x600000, b'app0')).ljust(0xC00, b'\xFF')
pieces = site.plan(b'\xE9' * 400, table, b'\xE9' * 1001)
assert [(n, o, len(d)) for n, o, d in pieces] == [
    ('bootloader.bin', 0x2000, 400), ('partitions.bin', 0x8000, 0xC00),
    ('otadata.bin', 0xE000, 0x2000), ('firmware.bin', 0x10000, 1004)]
assert pieces[2][2] == b'\xFF' * 0x2000 and pieces[3][2].endswith(b'\xE9\xFF\xFF\xFF')
assert min(o for _, o, _ in pieces) >= 0x2000      # nothing at 0x0: no merged image
assert refused(lambda: site.plan(b'x', table, b'\xE9' * 0x600001))            # larger than its slot
assert refused(lambda: site.plan(b'x', entry(0, 0x10, 0x10000, 0x1000, b'app0'), b'y'))  # no otadata

# The program's own mark: Skinwalker's, for this board, from the commit checked out. Anything else is refused,
# built just now or not (an image left from an earlier commit took the new name).
head = 'abcdef0' + '1' * 33
mark = lambda text: b'\xE9' + bytes(63) + text + b'\0' + bytes(64)
assert site.image_mark(mark(b'SKINWALKER-IMAGE kind=skinwalker build=ABCDEF0'), 'skinwalker', head) == 'ABCDEF0'
assert site.image_mark(b'\xE9' + b'B' * 63 + b'SKINWALKER-IMAGE kind=skinwalker build=ABCDEF0\0', 'skinwalker', head) == 'ABCDEF0'  # a letter before it
assert refused(lambda: site.image_mark(mark(b'SKINWALKER-IMAGE kind=skinwalker build=7819268'), 'skinwalker', head))      # an earlier commit
assert refused(lambda: site.image_mark(mark(b'SKINWALKER-IMAGE kind=skinwalker build=ABCDEF0+'), 'skinwalker', head))     # changes not committed
assert refused(lambda: site.image_mark(mark(b'SKINWALKER-IMAGE kind=skinwalker-node build=ABCDEF0'), 'skinwalker', head)) # the other board
assert refused(lambda: site.image_mark(mark(b'LOOKOUT-IMAGE kind=handheld build=0.1.0-ABCDEF0'), 'skinwalker', head))     # another product
assert refused(lambda: site.image_mark(b'\xE9' * 400, 'skinwalker', head))                                               # says nothing

with tempfile.TemporaryDirectory() as work:
    assert refused(lambda: site.lay_out(work, 'b', 'p', [('firmware.bin', 0x10000, b'at HOME-FOLDER/x')], b'HOME-FOLDER'))
    site.lay_out(work, 'skinwalker', 'test', pieces, b'HOME-FOLDER')
    said = json.loads((Path(work) / 'packs/skinwalker/plan.json').read_text())
    assert said['chip'] == 'esp32c5' and said['board'] == 'skinwalker' and len(said['parts']) == 4
    assert said['commit'] == '' and isinstance(said['assembledAt'], int)
    site.lay_out(work, 'skinwalker', 'test', pieces, b'HOME-FOLDER', head, now=7)
    again = json.loads((Path(work) / 'packs/skinwalker/plan.json').read_text())
    assert again['commit'] == head and again['assembledAt'] == 7
    if shutil.which('node'):   # the page's own check takes what the builder makes
        check = ("import('%s').then(D=>{D.validatePlan(JSON.parse(require('fs').readFileSync('%s')))})"
                 % ((root / 'web/doctor.mjs').as_uri(), Path(work) / 'packs/skinwalker/plan.json'))
        subprocess.run(['node', '-e', check], check=True)
page = (root / 'web/index.html').read_text()
for board, *_ in site.IMAGES:
    assert 'value="%s"' % board in page
print('Flasher site: four pieces from 0x2000 up, oversize and home-path images refused, the page accepts the plan.')
