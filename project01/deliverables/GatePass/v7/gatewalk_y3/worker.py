"""Run the local Y3 requests outside Blender's UI thread."""
import sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import engine
try:
    job=json.loads(sys.stdin.buffer.read())
    if job.get('independent'):
        import pipeline
        session=pipeline.Session(job['data'])
        if job.get('revert'):
            pipeline.need(job['apply'] and job['confirm']==session.preview(),'预览过期')
            result=session.rollback(session.state['backup'])
        else:result=session.apply(job['confirm']) if job['apply'] else session.preview()
    else:result=engine.sync(job['data'],job['apply'],job['confirm'])
    response=dict(ok=True,result=result)
except Exception as exc:
    response=dict(ok=False,error=str(exc)[:350])
sys.stdout.buffer.write(json.dumps(response,ensure_ascii=False).encode('utf8'))
