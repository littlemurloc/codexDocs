"""Group original FBX shape channels into per-action regions, preserving each sampled curve."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
clips = [
    dict(id='Grin', name='露齿坏笑', start=1, end=32, peak=15),
    dict(id='Sob', name='夸张大哭', start=33, end=69, peak=47),
    dict(id='HalfBlink', name='半闭眼', start=70, end=107, peak=86),
    dict(id='HalfJaw', name='半张嘴', start=108, end=145, peak=124),
    dict(id='SingleCorner', name='单侧提嘴角', start=146, end=183, peak=162),
]
clips += json.loads((root/'source/nine_clips.json').read_text(encoding='utf8'))
weights = json.loads((root/'checks/maya_weights.json').read_text(encoding='utf8'))


def region_for(mesh, key):
    if mesh.startswith('Brow_'):
        return 'Brows'
    if mesh.startswith(('Eye_', 'Lashes_', 'Spiral_')) or (mesh == 'Body' and key.endswith(('_Eyes', '_Eyelids'))):
        return 'Eyes'
    if mesh.startswith('Tear_'):
        return 'Tears'
    if mesh in ('Body', 'Teeth_Lower', 'Tongue'):
        return 'Mouth'
    raise ValueError('Unassigned shape key: {}.{}'.format(mesh, key))


channels = {(mesh, key): tuple(column)
            for mesh, rows in weights.items() if not mesh.endswith('_channels')
            for key, column in zip(weights[mesh+'_channels'], zip(*rows))}
frame_end = clips[-1]['end']
assert len(clips) == 14
assert [f for clip in clips for f in range(clip['start'], clip['end']+1)] == list(range(1, frame_end+1))
assert all(len(col) == frame_end and min(col) >= 0 and max(col) <= 1 for col in channels.values())
reconstructed = {key: [0.0]*frame_end for key in channels}
for clip in clips:
    sl = slice(clip['start']-1, clip['end'])
    active = {binding: col[sl] for binding, col in channels.items() if any(col[sl])}
    envelope = [max(row) for row in zip(*active.values())]
    peak = max(envelope)
    clip['timeline'] = [v/peak for v in envelope]
    clip['regions'] = {name: [] for name in ('Brows','Eyes','Mouth','Tears')}
    for (mesh, key), col in active.items():
        profile = [value/e*peak if e else 0.0 for value, e in zip(col, envelope)]
        # Keep proportional profiles stable as the whole action ramps to zero.
        active_samples = [i for i, v in enumerate(envelope) if v]
        for i, e in enumerate(envelope):
            if not e:
                profile[i] = profile[min(active_samples, key=lambda t: abs(t-i))]
        clip['regions'][region_for(mesh,key)].append([mesh,key,profile])
        reconstructed[mesh,key][sl] = [v*w for v,w in zip(clip['timeline'],profile)]
    clip['regions'] = {name: entries for name, entries in clip['regions'].items() if entries}

err = max(abs(a-b) for binding, col in channels.items() for a,b in zip(col,reconstructed[binding]))
assert err < 1e-12,err
assert {tuple(entry[:2]) for clip in clips for entries in clip['regions'].values() for entry in entries} == set(channels)
out = root/'Maya/ShapeKeyRig/action_controls.json'
out.write_text(json.dumps(dict(frame_end=frame_end, clips=clips),ensure_ascii=False,separators=(',',':')),encoding='utf8')
print(len(clips), 'actions,',len(channels),'original keys; maximum weight error:',err)
