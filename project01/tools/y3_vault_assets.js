// Slice the reviewed ImageGen masters. No layer of text, rarity, or game state.
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const sharp = require('sharp');
const assert = require('node:assert/strict');
const base = path.resolve(__dirname, '..');
const dir = path.join(base, 'assets/art/packages/safezone-vault-jade-v01');
const rows = name => JSON.parse(fs.readFileSync(path.join(base, 'deliverables/军藏宝库-v01/tables/军藏_'+name+'.json'))).table_data.data.slice(2);
const manifest = {};
async function add(id, name, pixels, meta = {}) {
    const key = 'vault_'+id.toLowerCase(), file = 'png/'+key+'.png';
    const out = path.join(dir, file);
    const bytes = pixels ? await pixels.png().toBuffer() : fs.readFileSync(out);
    const sha256 = crypto.createHash('sha256').update(bytes).digest('hex');
    const {width,height,hasAlpha} = await sharp(bytes).metadata();
    if (fs.existsSync(out) && !fs.readFileSync(out).equals(bytes)) throw Error('Existing texture mismatch '+key);
    if (!fs.existsSync(out)) fs.writeFileSync(out, bytes);
    manifest[key] = {id,name,file,width,height,hasAlpha,sha256,...meta};
}

async function main(){
    const records = [...rows('藏品'), ...rows('遗物'), ['ticket','寻宝券'], ['spirit','遗物券'],
                     ['points','军藏积分'], ['ding','军藏鼎装饰']];
    assert.equal(records.length,80);
    for(let i=0;i<80;i++){
        const sheet = 1+Math.floor(i/20), source = 'source/sheet'+sheet+'.png';
        let left = 280*(i%4), top = 280*Math.floor(i%20/4), width = 280, height = 280;
        // Rows have 1–4 px local deviations. Keep the complete silhouette on each side.
        if(i===56) width=284;
        if(i===57){left+=4; width-=4;}
        if(i===70) height-=3;
        if(i===74){top-=4; height+=4;}
        if([7,53].includes(i)) {top-=4; height+=4;}
        if(i===19){top-=3; height+=3;}
        if(i===15) width+=2;
        const crop = {left,top,width,height};
        const raw = sharp(path.join(dir,source)).extract(crop);
        const {data,info} = await raw.clone().removeAlpha().raw().toBuffer({resolveWithObject:true});
        assert.equal(info.channels,3);
        let max=0;
        for(let y=0;y<height;y++) for(let x=0;x<width;x++){
            if (x && y && x!==width-1 && y!==height-1) continue;
            const p=(y*width+x)*3;
            max=Math.max(max,data[p],data[p+1],data[p+2]);
        }
        if(max>55) console.warn('Inspect edge',i+1,max);
        const size = Math.max(width,height);
        const square = raw.extend({left:0,top:0,bottom:size-height,right:size-width,extendWith:'copy'});
        const png = await square.png().toBuffer();
        await add(...records[i].slice(0,2),sharp(png).resize(232,232).extend({
            left:12,right:12,top:12,bottom:12,extendWith:'copy'
        }),{source,crop});
    }
    for (const [index,name] of rows('宝箱池')) {
        const source = 'source/chests.png', crop = {left:724*(Number(index)-1)+27,top:119,width:670,height:560};
        const original=sharp(path.join(dir,source)).extract(crop);
        const pixels=await original.png().toBuffer();
        const alpha=await sharp(pixels).extractChannel('alpha').raw().toBuffer();
        for(let i=0;i<alpha.length;i++){
            if(alpha[i]<48)continue;
            assert(i%670>2 && i%670<667 && i>3*670 && i<557*670);
        }
        await add('chest'+index,name+'宝箱',sharp(pixels).resize(335,280),{source,crop});
        await add('scene'+index,name+'宝箱插画');
    }
    assert.equal(new Set(Object.values(manifest).map(v=>v.sha256)).size,86);
    fs.writeFileSync(path.join(dir,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');
    console.log(Object.keys(manifest).length,'distinct assets');
}
main().catch(e=>{console.error(e);process.exitCode=1});
