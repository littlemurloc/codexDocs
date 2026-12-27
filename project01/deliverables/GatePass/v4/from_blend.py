"""One-command preview or sync for a saved GatePass Blender scene."""
from pathlib import Path
import argparse,subprocess,shutil,json,os
from sync import sync,P
def main():
    p=argparse.ArgumentParser()
    p.add_argument('blend',type=Path)
    p.add_argument('--apply',action='store_true')
    p.add_argument('--blender',default=os.environ.get('BLENDER_EXE') or shutil.which('blender') or 'D:/tools/blender-5.2.3-windows-x64/blender.exe')
    a=p.parse_args()
    f=a.blend.resolve(strict=True)
    if f.suffix.lower()!='.blend':p.error('Expected a saved Blender file')
    proc=subprocess.run([a.blender,'-b','--factory-startup','--disable-autoexec','-t','4',str(f),'--python-exit-code','1','-P',str(P/'export_layout.py'),'--','stdout'],stdout=subprocess.PIPE,timeout=90)
    if proc.returncode:raise RuntimeError(proc.stdout.decode('utf8','replace')[-1600:])
    data,=[line[14:] for line in proc.stdout.splitlines() if line.startswith(b'GATEPASS_JSON ')]
    r=sync(json.loads(data)['layout'],a.apply)
    print(json.dumps(r,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
