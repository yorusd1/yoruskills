// Node 20+, no dependencies. Write the design choices before asking an image provider for art.
import { mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { parseArgs } from 'node:util';
const {values:v} = parseArgs({options:Object.fromEntries(['game','screen','look','motion','out','action','aspect'].map(k=>[k,{type:'string'}]).concat([['help',{type:'boolean'}]]))});
const usage='node scripts/brief.mjs --game "Sky Couriers" --screen "Relic inventory" --look paper --motion orbit --action Equip --out ./new-study [--aspect 16:9]';
if(v.help){console.log(usage);process.exit(0)}
const fail=m=>{console.error(m+'\n'+usage);process.exit(2)};
const looks={
 futuristic:{palette:{base:'#151331',face:'#39317B',ink:'#FFFFFF',accent:'#67ECFF',primary:'#C7FF5F',flare:'#FF56BE'},motion:'burst',
 type:'Heavy italic display, short verbs, thick navy keyline. Set counters in clear tabular numerals.',
 brief:'Prismatic glass, irregular asymmetrical top ribbon and clipped badge corners. Scale a subtle diamond lattice by card size. Use cyan edges and one bright lime action, expressive hand-inked icons and a legible player XP bar. Leave clean margins around the focal actor.'},
 paper:{palette:{base:'#131F33',face:'#ECD9AB',ink:'#302317',accent:'#247375',primary:'#FFE298',flare:'#C18445'},motion:'unroll',
 type:'Painted display title, compact humanist labels with open counters. Keep numbers sharp and level.',
 brief:'Illustrated paper, indigo glass, warm gold fittings and one nautical detail that does a job. Restrict small pixel chips to icon silhouettes. Keep type and faces smooth, pigment rich and shadows soft. Use amber and jade to distinguish states.'},
 fantasy:{palette:{base:'#0D2731',face:'#175052',ink:'#FFF6DC',accent:'#E8C979',primary:'#F4E7C9',flare:'#B7A0FC'},motion:'orbit',
 type:'Elegant high-contrast serif headings, clear sans labels and stable numerals. Leave calm space around text.',
 brief:'Minimal celestial fantasy, deep jade enamel, ivory silk and restrained orbit geometry. One thin brass rule or orbit leads to the selected item. Use a single small luminous focal stone and preserve open space. Keep small text off detailed highlights.'}
};
const times={
 burst:[['cut and edge',0,145],['window',70,325],['cards',175,475],['labels and values',258,510],['single glint',490,680]],
 unroll:[['edge approaches',0,130],['sheet opens',105,430],['blank hold',430,503],['ink appears',503,715],['focus',710,838]],
 orbit:[['ring starts',0,250],['surface',90,350],['items',165,460],['labels',255,495],['focus glint',450,720]],
 none:[['final state',0,0]]
};
for(const s of ['game','screen','out'])if(!v[s]?.trim())fail('Missing --'+s);
const tag=s=>s.trim().toLowerCase().replace(/[-_\s]+/g,'');
let look=tag(v.look||'futuristic');if(look==='paperpixel')look='paper';if(look==='minimalfantasy')look='fantasy';
if(!Object.hasOwn(looks,look))fail('Choose futuristic, paper or fantasy.');
let theme=looks[look],motion=tag(v.motion||theme.motion);
if(!Object.hasOwn(times,motion))fail('Choose burst, unroll, orbit or none.');
const aspect=v.aspect||'16:9';if(!/^[1-9]\d{0,3}:[1-9]\d{0,3}$/.test(aspect))fail('Use a width:height ratio such as 16:9.');
const action=v.action||(/invent|relic|gear|squad/i.test(v.screen)?'Equip':/shop/i.test(v.screen)?'Buy':/summon/i.test(v.screen)?'Summon':/sett/i.test(v.screen)?'Apply':'Select');
const concept=[
 'Design one original full-bleed '+aspect+' game viewport for '+v.game+'. Show the '+v.screen+' at its settled interactive state, straight on, at game scale. No surrounding device, presentation board or outer frame.',
 'The main action reads "'+action+'". Make its target unmistakable. Keep active selection and a secondary exit distinct. Use one clear title reflecting the screen. Avoid filler copy.',
 theme.brief,theme.type,
 'Starting colors by role: '+Object.entries(theme.palette).map(([key,value])=>key+' '+value).join(', ')+'. Check contrast over both bright sky and dark ground.',
 'Use original designs and a coherent game world with near, middle and far shapes. Keep scenery quieter under words. Preserve control space for handheld play. No watermark, blood, gore, skulls or bones.'
].join('\n');
const split=[
 'Fully repaired background scenery at the approved camera position, with every actor and UI element removed.',
 'Main character or focal illustration only, full silhouette, original position, transparent elsewhere.',
 'Empty '+v.screen+' frame and glass or paper body, no labels, icons, values or actors. Complete all occluded edges.',
 'Trim, dividers and static ornaments only. No text or counters.',
 'Item pictures and icons only at their original positions, no slots, badges or backing rectangles.'
];
const objects=[
 ['world',null,'background','fill'],['actor',null,'subject','fit'],['window',null,'group','safe'],['surface','window','art','nine-slice'],
 ['pattern','window','tiled','clip'],['trim','window','art','fit'],['entry','window','button','layout'],['icon','entry','art','fit'],['label','entry','live-text','measure'],['focus','entry','state','fit'],['rail','window','progress-track','layout'],['fill','rail','live-value','mask-left'],['value','rail','live-text','measure'],['primary','window','button','layout'],['verb','primary','live-text','measure'],['exit','window','button','layout'],['accent','window','effect','clip']
];
const layers=objects.map(([id,parent,role,fit],i)=>({id,parent,role,fit,z:i*10,interactive:role==='button',pivot:id==='fill'?[0,.5]:[.5,.5],...(id==='verb'?{text:action}:{})}));
const design={game:v.game,screen:v.screen,action,aspect,look,motion,palette:theme.palette,typography:theme.type,keysMs:times[motion].map(([part,start,end])=>({part,start,end})),layers};
const destination=resolve(v.out);
if(existsSync(destination))fail('Choose a new output folder to preserve the previous study.');
mkdirSync(destination,{recursive:true});
for(const [name,data] of Object.entries({'concept.txt':concept,'layers.txt':split.join('\n'),'design.json':JSON.stringify(design,null,2)}))writeFileSync(join(destination,name),data+'\n',{flag:'wx'});
console.log('Wrote concept.txt, layers.txt and design.json in',destination);
console.log('Review the text and adapt the sample component list. No images requested.');
