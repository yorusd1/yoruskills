#!/usr/bin/env node
// Optional local adapter. Uses only the built-in modules in Node.js 20+.
import fs from 'node:fs';
import path from 'node:path';
import https from 'node:https';
import assert from 'node:assert/strict';

const usage = 'node scripts/google.mjs --prompt brief.txt --out new-dir [--ref source.png ...] [--mode concept|alpha|layers] [--size 2K] [--aspect 16:9] [--run]\nnode scripts/google.mjs --self-test';
const model = 'gemini-nano-banana-3';
function check(ok, message) { if (!ok) throw new Error(message); }
function options(args) {
  const o = {ref:[], mode:'concept', size:'2K', aspect:'16:9', run:false};
  const used = new Set();
  for (let i=0;i<args.length;i++) {
    const arg=args[i];
    check(/^--(ref|mode|size|aspect|prompt|out|run)$/.test(arg), 'Unknown option. '+usage);
    check(!used.has(arg) || arg==='--ref', 'Duplicate option '+arg);
    used.add(arg);
    if (arg==='--run') { o.run=true; continue; }
    check(args[i+1] && !args[i+1].startsWith('--'), 'Missing value for '+arg);
    if (arg==='--ref') {
      do { o.ref.push(args[++i]); } while (args[i+1] && !args[i+1].startsWith('--'));
    } else o[arg.slice(2)]=args[++i];
  }
  check(o.out && o.prompt, usage);
  check(['concept','alpha','layers'].includes(o.mode), 'Choose concept, alpha or layers.');
  check(/^[1248]K$/.test(o.size), 'Specify 1K, 2K, 4K or 8K.');
  check(/^[1-9]\d?:[1-9]\d?$/.test(o.aspect), 'Use an aspect ratio such as 16:9.');
  if(o.mode==='layers') check(o.ref.length===1, 'Layers requires one source PNG.');
  return o;
}
function png(bytes) {
  check(bytes.length>=57 && bytes.subarray(0,16).toString('hex')==='89504e470d0a1a0a0000000d49484452','Missing PNG signature or IHDR.');
  const w=bytes.readUInt32BE(16), h=bytes.readUInt32BE(20);
  let data=false, end=false, alpha=[4,6].includes(bytes[25]);
  for (let off=8;off+12<=bytes.length;) {
    const len=bytes.readUInt32BE(off), type=bytes.toString('ascii',off+4,off+8);
    off+=len+12;
    check(off<=bytes.length, 'Truncated PNG.');
    if (type==='IDAT' && len) data=true;
    if (type==='tRNS') alpha=true;
    if (type==='IEND') { end=len===0; break; }
  }
  check(w && h && data && end, 'Invalid PNG structure or size.');
  return {w,h,alpha};
}
function matches({w,h}, aspect) {
  const [x,y]=aspect.split(':').map(Number);
  return Math.abs(w*y/(h*x)-1)<0.015;
}
function source(file) {
  const bytes=fs.readFileSync(file);
  const mime=bytes.subarray(0,3).toString('hex')==='ffd8ff' ? 'image/jpeg'
    : bytes.toString('ascii',0,4)==='RIFF' && bytes.toString('ascii',8,12)==='WEBP' ? 'image/webp'
    : 'image/png';
  const dims=mime==='image/png'?png(bytes):undefined;
  return {dims, input:{type:'image',mime_type:mime,data:bytes.toString('base64')}};
}
function prepare(o, text, refs) {
  text=text.trim();
  check(text.length, 'The prompt is empty.');
  const format={type:'image',aspect_ratio:o.aspect,image_size:o.size,mime_type:'image/png'};
  let labels=[o.mode];
  if (o.mode==='alpha') format.background='transparent';
  if (o.mode==='layers') {
    check(refs.length===1 && refs[0].dims, 'Supply exactly one PNG for layers.');
    check(matches(refs[0].dims,o.aspect), 'Choose --aspect to match the input PNG.');
    labels=text.split(/\r?\n/).map(s=>s.trim()).filter(Boolean);
    check(labels.length>=3 && labels.length<=6,'Specify 3 to 6 lines, one per layer, with the clean background first.');
    text='Separate this artwork into '+labels.length+' individual PNG files on equally sized full canvases. Keep source proportions, exact positions, color and alignment. Do not crop, center or scale individual subjects. Fill the hidden areas of the opaque background naturally. Every other layer is transparent outside its named element. Return the following in order from back to front, each as a separate image, no montage, labels or extra artwork.\n'+labels.map((name,i)=>(i+1)+'. '+name).join('\n');
  }
  const request={model,input:[...refs.map(r=>r.input),{type:'text',text}],generation_config:{thinking_level:'high'},response_format:format};
  return {request,labels};
}
function extract(reply, plan) {
  const blocks=(reply.steps??[]).filter(s=>s.type==='model_output').flatMap(s=>s.content??[]).filter(c=>c.type==='image');
  const files=[],issues=[];
  if (blocks.length!==plan.labels.length) issues.push('Expected '+plan.labels.length+' images, received '+blocks.length+'.');
  blocks.forEach((block,i)=>{
    const file='layer_'+String(i).padStart(2,'0')+'.png';
    try {
      check(typeof block.data==='string','Image has no inline data.');
      const bytes=Buffer.from(block.data,'base64');
      const dims=png(bytes);
      files.push({file,bytes,...dims,expected:plan.labels[i]??'extra'});
      if (!matches(dims,plan.request.response_format.aspect_ratio)) issues.push(file+' has a different aspect ratio.');
      if (dims.w!==files[0].w || dims.h!==files[0].h) issues.push(file+' has mismatched dimensions.');
      if ((i>0 || plan.request.response_format.background==='transparent') && !dims.alpha) issues.push(file+' lacks an alpha channel.');
    } catch (e) { issues.push(file+' '+e.message); }
  });
  return {files,issues};
}
async function post(plan, key) {
  const body=JSON.stringify(plan.request);
  return new Promise((resolve,reject)=>{
    const req=https.request('https://generativelanguage.googleapis.com/v1beta/interactions',{
      method:'POST',signal:AbortSignal.timeout(420000),
      headers:{'x-goog-api-key':key,'Content-Type':'application/json','Api-Revision':'2026-05-20','Content-Length':Buffer.byteLength(body)}
    },res=>{
      const chunks=[];
      res.on('data',b=>chunks.push(b));
      res.on('error',()=>reject(new Error('Response interrupted.')));
      res.on('end',()=>{
        if(res.statusCode!==200) return reject(new Error('Google returned HTTP '+res.statusCode+'.'));
        try {resolve(JSON.parse(Buffer.concat(chunks).toString('utf8')));}
        catch {reject(new Error('Response was not JSON.'));}
      });
    });
    req.on('error',()=>reject(new Error('Request interrupted.')));
    req.end(body);
  });
}
function selfTest() {
  const sample='iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=';
  const block={type:'image',data:sample,mime_type:'image/png'};
  const small=png(Buffer.from(sample,'base64'));
  const flags=['--prompt','sample.txt','--out','unused','--aspect','1:1'];
  const layerOptions=options([...flags,'--mode','layers','--ref','sample.png']);
  assert.equal(layerOptions.run,false);
  const plan=prepare(layerOptions,'Scene\nFrame\nSeal',[{dims:small,input:block}]);
  assert.equal(plan.request.response_format.background,undefined);
  const fixture={steps:[{type:'thought',content:[block]},{type:'model_output',content:[{type:'text'},block,block]},{type:'model_output',content:[block]}]};
  const valid=extract(fixture,plan);
  assert.deepEqual(valid.issues,[]);
  assert.deepEqual(valid.files.map(f=>f.file),['layer_00.png','layer_01.png','layer_02.png']);
  assert.equal(valid.files[2].expected,'Seal');
  const altered=Buffer.from(sample,'base64');altered.writeUInt32BE(2,16);
  fixture.steps[2].content[0]={...block,data:altered.toString('base64')};
  assert.match(extract(fixture,plan).issues.join(' '),/mismatched dimensions/);
  fixture.steps.pop();
  assert.match(extract(fixture,plan).issues[0],/received 2/);
  assert.throws(()=>png(Buffer.from('not an image')));
  assert.throws(()=>prepare(layerOptions,'a\nb',[{dims:small,input:block}]));
  assert.throws(()=>options([...flags,'--mode','layers']));
  const alpha=prepare(options([...flags,'--mode','alpha']),'Seal',[]);
  assert.equal(alpha.request.response_format.background,'transparent');
  assert.equal(prepare(options(flags),'Scene',[]).labels[0],'concept');
  console.log('Offline checks passed for concept, transparency, layer order, missing data and canvas dimensions.');
}
async function main(args) {
  if (args.length===1 && args[0]==='--self-test') return selfTest();
  if (!args.length || args.includes('--help')) { console.log(usage); return; }
  const o=options(args);
  check(!fs.existsSync(o.out), 'Choose a new output directory.');
  const refs=o.ref.map(source);
  const plan=prepare(o,fs.readFileSync(o.prompt,'utf8'),refs);
  console.log(JSON.stringify({model,mode:o.mode,format:plan.request.response_format,refs:o.ref.map(f=>path.basename(f)),expected:plan.labels.length,prompt:plan.request.input.at(-1).text},null,2));
  if (!o.run) {console.log('Dry run only. No API request or files created.');return;}
  const key=process.env.GEMINI_API_KEY;
  check(key,'Set GEMINI_API_KEY in the environment before a live request.');
  fs.mkdirSync(o.out);
  try {
    const reply=await post(plan,key);
    const {files,issues}=extract(reply,plan);
    for (const f of files) fs.writeFileSync(path.join(o.out,f.file),f.bytes,{flag:'wx'});
    const report={model,mode:o.mode,files:files.map(({bytes,...meta})=>meta),issues};
    fs.writeFileSync(path.join(o.out,'check.json'),JSON.stringify(report,null,2)+'\n',{flag:'wx'});
    console.log('Saved '+files.length+' PNGs. Inspect check.json and the stack before use.');
    if (issues.length) {console.error(issues.join('\n'));process.exitCode=2;}
  } catch (e) {
    throw new Error(e.message+' Check the output directory and provider status before any retry. A charge may already exist.');
  }
}
main(process.argv.slice(2)).catch(e=>{console.error(e.message);process.exitCode=1;});
