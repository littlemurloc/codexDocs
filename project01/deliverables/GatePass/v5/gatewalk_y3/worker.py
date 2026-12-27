"""Run the local Y3 requests outside Blender's UI thread."""
import sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import engine
try:
    job=json.loads(sys.stdin.buffer.read())
    result=engine.sync(job['data'],job['apply'],job['confirm'])
    response=dict(ok=True,result=result)
except Exception as exc:
    response=dict(ok=False,error=str(exc)[:350])
sys.stdout.buffer.write(json.dumps(response,ensure_ascii=False).encode('utf8'))
