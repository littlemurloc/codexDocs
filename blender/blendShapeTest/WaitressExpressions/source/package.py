from pathlib import Path
import struct,zipfile,hashlib
root=Path(__file__).resolve().parents[1]
movie=(root/'Waitress_expressions.mp4').read_bytes()
def atom(data,name):
    p=0
    while p+8<=len(data):
        n,t=struct.unpack_from('>I4s',data,p)
        if n<8:break
        if t==name:return data[p+8:p+n]
        p+=n
    raise ValueError(name)
chunk=movie
for a in (b'moov',b'trak',b'mdia',b'minf',b'stbl',b'stsz'):chunk=atom(chunk,a)
frames=struct.unpack_from('>I',chunk,8)[0]
assert frames==69
files=[root/n for n in ('Waitress_Cycles.blend','Waitress_EEVEE.blend','Waitress_expressions.mp4','README.md','work_state.md','index.html','expressions.png','nine_expressions.jpg','neutral.png','grin.png','sob.png')]
files.extend(root/'checks'/f'{n}.png' for n in ['grin_quarter','sob_quarter','half_blink','half_jaw','single_corner','in_between','eevee_sob'])
files.extend(root/'checks'/'face_review'/n for n in ('comparison.jpg','first.jpg','second.jpg','transitions.jpg','continuity.json','gaze_before.json','gaze_after.json'))
with zipfile.ZipFile(root/'Waitress_Expressions.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
    for f in files:z.write(f,f.relative_to(root))
with zipfile.ZipFile(root/'Waitress_Expressions.zip') as z:
    assert z.testzip() is None
    for f in files:assert hashlib.sha256(z.read(f.relative_to(root).as_posix())).digest()==hashlib.sha256(f.read_bytes()).digest()
print('H264 frame count:',frames,'; archive verified:',len(files),'files')



