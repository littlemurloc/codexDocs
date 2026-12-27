from pathlib import Path
for stage in ('fort','rest'):
 exec((Path(__file__).parent/(stage+'.py')).read_text('utf8'))
