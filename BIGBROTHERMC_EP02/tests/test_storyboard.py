"""Verify schedule arithmetic only; this does not verify scenes or video."""
import json
from pathlib import Path

p = Path(__file__).resolve().parents[1] / 'storyboard.json'
d = json.loads(p.read_text())
assert d['frame_rate'] == 60
assert d['resolution'] == [1080, 1920]
assert d['frame_count'] == 12600
expected = 1
for number, scene in enumerate(d['scenes'], 1):
    assert scene['number'] == number
    assert scene['first'] == expected
    assert scene['last'] >= expected
    expected = scene['last'] + 1
assert len(d['scenes']) == 8 and expected == d['frame_count'] + 1
print('PASS: eight contiguous planned ranges; does not prove any scene was rendered')
