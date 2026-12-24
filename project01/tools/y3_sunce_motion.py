"""Read only upper-body joint paths in the installed 504086 rig, not a general anim importer."""
import argparse
from pathlib import Path
import struct
import sys

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.agents/skills/y3-model-retexture/scripts'))
from y3_texture import unpack_resource

# Inferred from the 504086 bone order and constant local translations, not a skeleton export.
JOINTS = {1: 'Pelvis', 2: 'Spine', 3: 'Spine1', 4: 'Spine2',
          5: 'RightClav', 6: 'RightArm', 7: 'RightForeArm', 8: 'RightHand',
          17: 'LeftClav', 18: 'LeftArm', 19: 'LeftForeArm', 20: 'LeftHand'}
PARENT = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 6, 8: 7, 17: 4, 18: 17, 19: 18, 20: 19}


def check(ok):
    if not ok:
        raise ValueError("Unsupported rig/clip layout; do not infer this motion")


def trajectory(path):
    data, warnings = unpack_resource(path.read_bytes())
    check(not warnings)
    check(data[16:26] == b'CHAR::ANIM' and struct.unpack_from('<H', data, 48)[0] == 52)
    offset = 50
    for joint in range(52):
        size = data[offset]
        if joint in JOINTS:
            check(data[offset+1:offset+1+size] == ('b_'+JOINTS[joint]).encode())
        offset += size+3
    start = (offset+15)//16*16
    check(data[start+8:start+16] == bytes.fromhex('10ac10ac03000000'))
    buf = data[start+16:start+struct.unpack_from('<I', data, start)[0]]
    bones, segments = struct.unpack_from('<HH', buf)
    check(bones == 52 and buf[4:11] == bytes([4, 3, 3, 7, 7, 1, 1]))
    frames, fps, header, defaults, fixed, constants, ranges = struct.unpack_from('<II5H', buf, 12)
    check(fps == 60 and abs((frames-1)*1000/fps-struct.unpack_from('<I', data, 32)[0]) < 2)

    def mask(pos):
        return ''.join(f'{x:032b}' for x in struct.unpack_from('<5I', buf, pos))[:bones*3]

    default, const = mask(defaults), mask(fixed)
    varying = [i for i, bit in enumerate(const) if bit == '0']
    static = [i for i, bit in enumerate(const) if bit == '1' and default[i] == '0']
    check(ranges-constants == 12*len(static))
    samples = np.zeros((frames, bones*3, 3))
    samples[:, 2::3] = 1
    samples[:, static] = np.frombuffer(buf, '<f', len(static)*3, constants).reshape(-1, 3)
    frame = 0
    for segment in range(segments):
        count, bits, rates, bounds, tracks = struct.unpack_from('<5I', buf, header+20*segment)
        packed = np.unpackbits(np.frombuffer(buf, 'u1', (bits*count+7)//8, tracks))
        packed = packed[:bits*count].reshape(count, bits)
        cursor = 0
        # ACL v3: segment-normalized triples inside clip ranges. Rate zero stores a fixed triple.
        for j, channel in enumerate(varying):
            rate = buf[rates+j]
            check(rate <= 18)
            lo, span = np.frombuffer(buf, '<f', 6, ranges+24*j).reshape(2, 3)
            if rate:
                width = 32 if rate == 18 else rate+2
                raw = packed[:, cursor:cursor+3*width].reshape(count, 3, width)
                cursor += 3*width
                integers = raw @ (1 << np.arange(width-1, -1, -1))
                if width == 32:
                    samples[frame:frame+count, channel] = integers.astype('uint32').view('float32')
                    continue
                frac = integers / ((1 << width)-1)
                minimum, extent = np.frombuffer(buf, 'u1', 6, bounds+6*j).reshape(2, 3)/255
                value = minimum+extent*frac
            else:
                value = np.frombuffer(buf, '>u2', 3, bounds+6*j)/65535
            samples[frame:frame+count, channel] = lo+span*value
        check(cursor == bits)
        frame += count
    check(frame == frames and np.allclose(samples[:, 2::3][:, [0, *JOINTS]], 1))
    xyz = samples[:, 0::3]
    w2 = 1-(xyz**2).sum(axis=2)
    check(w2.min() > -.002)
    quat = np.concatenate((xyz, np.sqrt(np.maximum(0, w2))[:, :, None]), axis=2)
    rot = Rotation.from_quat(quat.reshape(-1, 4)).as_matrix().reshape(frames, bones, 3, 3)
    pos = samples[:, 1::3].copy()
    for joint, parent in PARENT.items():
        pos[:, joint] = pos[:, parent]+np.einsum('nij,nj->ni', rot[:, parent], pos[:, joint])
        rot[:, joint] = rot[:, parent] @ rot[:, joint]
    check(np.max(abs(pos[0]-pos[-1])) < .02)
    return fps, pos[:, [1, 8, 20]]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('animation_directory', type=Path)
    parser.add_argument('--step', type=int, default=4)
    args = parser.parse_args()
    for path in sorted(args.animation_directory.glob('ability_*.anim')):
        fps, positions = trajectory(path)
        print(path.stem, fps, 'Hz', len(positions), 'frames; ms, pelvis Y, right Y, left Y, hand separation')
        for i in range(0, len(positions), args.step):
            pelvis, right, left = positions[i]
            print(round(i*1000/fps), *np.round([pelvis[1], right[1], left[1], np.linalg.norm(right-left)], 3))
