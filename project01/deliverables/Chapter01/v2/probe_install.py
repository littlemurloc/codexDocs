from lab import *
main=m/'script/main.lua'
backup=(s.folder/'original-entry/script/main.lua').read_bytes()
assert p.read('Y3/verified.json')['formation_unchanged']==18
positions=[]
for r in form['rects']:
 l,b,h,t=r['bounds'];positions.append('{%s,%.5f,%.5f}'%(r['id'],(l+h)/2,(b+t)/2))
probe=(P/'probe.lua').read_text(encoding='utf8').replace('@AREAS@',','.join(positions)).encode()
temp=backup+b'\n'+probe
if sys.argv[1]=='install':
 assert main.read_bytes()==backup and (m/'editor_table/editorunit/134230970.json').is_file()
 p.engine.commit(main,temp)
 print('test script ready')
elif sys.argv[1]=='restore':
 assert main.read_bytes()==temp
 p.engine.commit(main,backup)
 print('restored',main.read_bytes()==backup)
