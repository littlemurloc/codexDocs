import subprocess as sp,base64,json,zipfile,time
import numpy as np
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent
B=Path("D:/tools/IndexTTS2/bin")
video=P/'Embers-Wind.mp4'
def ff(*args):sp.run([str(B/'ffmpeg.exe'),'-hide_banner','-loglevel','error',*args],check=True)
def wait(p):
 for _ in range(400):
  if p.is_file():
   try:
    with Image.open(p) as image:
     image.load()
     assert image.size==(1920,1080)
     return
   except OSError:pass
  time.sleep(1)
 raise RuntimeError(str(p))
wait(P/'seam.png')
frames=sorted((P/'frames').glob('field_*.png'))
assert len(frames)==192 and frames[-1].stem=='field_0192'
def rgb(p):return np.asarray(Image.open(p).convert('RGB')).astype('f')
first=rgb(frames[0])
same=np.abs(first-rgb(P/'seam.png'))
print('mean absolute seam difference',same.mean(),'max',same.max(),flush=True)
assert same.mean()<.25
ff('-n','-framerate','24','-start_number','1','-i',str(P/'frames/field_%04d.png'),'-frames:v','192','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','6','-preset','medium','-crf','15','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(video))
report=json.loads(sp.check_output([str(B/'ffprobe.exe'),'-v','error','-show_entries','stream=duration,nb_frames,width,height,r_frame_rate,codec_name','-of','json',str(video)]))['streams'][0]
assert int(report['nb_frames'])==192 and report['r_frame_rate']=='24/1' and float(report['duration'])==8.0
a=np.frombuffer(sp.check_output([str(B/'ffmpeg.exe'),'-v','error','-i',str(video),'-vf','scale=480:270','-pix_fmt','gray','-f','rawvideo','-']),dtype='uint8').reshape(192,270,480).astype('f')
diff=np.abs(a-np.roll(a,1,axis=0))
d=diff.mean((1,2))
report.update(seam_mean=float(same.mean()),decoded_loop_change=float(d[0]),decoded_median_change=float(np.median(d)),min_change=float(d.min()),max_change=float(d.max()))
for name,x,y,w,h in [('flag',400,21,76,71),('canopy',1,0,87,88),('river',301,221,152,19),('fire',289,30,86,72),('center',152,125,163,47)]:
 report[name]=float(diff[:,y:y+h,x:x+w].mean())
print(report,flush=True)
assert d.min()>.05 and d[0]<2*np.median(d)
(P/'video-check.json').write_text(json.dumps(report,indent=2))
text=(P/'preview.html').read_text(encoding='utf8')
sp.run(['node','--check','-'],input=text.split('<script>')[1].split('</script>')[0].encode(),check=True)
(P/'Embers-Wind.html').write_text(text.replace('src="Embers-Wind.mp4"','src="data:video/mp4;base64,'+base64.b64encode(video.read_bytes()).decode()+'"').replace('<a href="Embers-Wind.mp4">单独打开视频 ↗</a>','<span>点击画面暂停或继续</span>'),encoding='utf8')
with zipfile.ZipFile(P/'Chapter01-V4.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ['Embers-Wind.blend','Embers-Wind.mp4','preview.html','README.md','animation-check.json','video-check.json']:
  z.write(P/name,name)
with zipfile.ZipFile(P/'Chapter01-V4.zip') as z:assert z.testzip() is None
print('verified',flush=True)
