"""Stage, install and reverse the scoped camp/lines/Han Dang update."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path

import y3_hero_lines as lines
from y3_snow_and_arrow import ARROW, HUD, INIT, REG, VAULT, arrow, snow
from y3_suspend_special import PROJECT, digest, exclusive, idle, replace_locked, require

WORK = Path(__file__).resolve().parents[1]/'tmp/camp-update'
STAGE = WORK/'stage'
BACKUP = Path.home()/'Documents/Y3Backups/ProjectMonster02-camp-handang-v1'
TABLES = [f'maps/{name}/tables/单位台词表.json' for name in ('map3','EntryMap')]
BEFORE = {
    ARROW:'a88e6b630985a793ea239bbb72298c391bd611ba0e4d7f08b3bd1a020ced9793',
    HUD:'42c9ebae3085dc3a509a234552a48cad69ff3fc259598ec116d05b03cbcc40a9',
    REG:'7088fc3b7980cfbd3e085352031b5b4827ed2ca132bbe9e312a75064a7820ab7',
    INIT:'cae775e28eb23b4734482229cd9baf5c9395cb33a35ab4e9277ae01799d1ebc5',
    TABLES[0]:'3119f8b2ff0b706cf0a3fd61f6659f78d5fbe9e60876ee95e38b1c4f3f3e5f79',
    TABLES[1]:'963b6e57acd94076b9df01b43d4daf905a27627d4f2d99c6ed184767f36635bf',
}


def encode(rel, doc):
    raw = json.dumps(doc,ensure_ascii=rel!=INIT,indent=4,separators=(', ',': ')).encode()
    return raw if rel==TABLES[0] else raw.replace(b'\n',b'\r\n')


def build():
    docs = {}
    for rel,key in BEFORE.items():
        raw = (PROJECT/rel).read_bytes()
        require(digest(raw)==key,'Source drift: '+rel)
        docs[rel] = json.loads(raw)
        require(encode(rel,docs[rel])==raw,'JSON formatting: '+rel)
    arrow(docs[ARROW])
    snow(docs[HUD],docs[REG],docs[INIT],json.loads((PROJECT/VAULT).read_bytes()))
    for rel in TABLES:
        docs[rel] = lines.build(docs[rel])
    require(docs[TABLES[0]]==docs[TABLES[1]],'Dialogue drift')
    return {k:encode(k,v) for k,v in docs.items()}


def stage():
    payload = build()
    for rel,data in payload.items():
        path = STAGE/rel
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(data)
    manifest = dict(before=BEFORE,after={k:digest(v) for k,v in payload.items()})
    raw = json.dumps(manifest,indent=2,ensure_ascii=False).encode()
    (STAGE/'receipt.json').write_bytes(raw)
    print(digest(raw))


def check_idle():
    idle()
    require(not list((PROJECT/'lock').glob('*.lock')),'Editor lock present')


def publish(mode, key):
    restore = mode=='restore'
    raw = ((BACKUP if restore else STAGE)/'receipt.json').read_bytes()
    require(digest(raw)==key,'Receipt changed')
    receipt = json.loads(raw)
    require(receipt['before']==BEFORE and receipt['after'].keys()==BEFORE.keys(),'Wrong release')
    before,after = (receipt['after'],BEFORE) if restore else (BEFORE,receipt['after'])
    if mode=='verify':
        for rel in BEFORE:
            require(digest((PROJECT/rel).read_bytes())==after[rel],rel)
            require(digest((BACKUP/rel).read_bytes())==before[rel],rel)
        print('Verified six installed files and originals')
        return
    check_idle()
    proposed = {k:(BACKUP/k).read_bytes() for k in BEFORE} if restore else build()
    require({k:digest(v) for k,v in proposed.items()}==after,'Candidate changed')
    with ExitStack() as locks:
        files, old = {}, {}
        for rel in BEFORE:
            path = PROJECT/rel
            require(path.resolve()==path and path.stat().st_nlink==1,rel)
            files[rel] = locks.enter_context(exclusive(path))
            old[rel] = files[rel].read()
            require(digest(old[rel])==before[rel],'Concurrent change: '+rel)
        if not restore:
            require(BACKUP.resolve()==BACKUP,'Linked backup')
            BACKUP.mkdir(parents=True)
            for rel,data in {**old,'receipt.json':raw}.items():
                dest = BACKUP/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as out:
                    out.write(data)
                require(dest.read_bytes()==data,'Backup failed: '+rel)
        check_idle()
        written = []
        try:
            for rel,data in proposed.items():
                written.append(rel)
                replace_locked(files[rel],data)
        except BaseException:
            for rel in reversed(written):
                replace_locked(files[rel],old[rel])
            raise
    for rel in BEFORE:
        require(digest((PROJECT/rel).read_bytes())==after[rel],rel)
    print(mode,len(BEFORE),BACKUP)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=['stage','verify','apply','restore'])
    parser.add_argument('--receipt')
    args = parser.parse_args()
    if args.mode=='stage':
        stage()
    else:
        publish(args.mode,args.receipt)
