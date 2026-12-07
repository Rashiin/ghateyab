// Score the rules against the demo data, where the true part of every item is known.
// Run with: node tool/eval_demo.js
const R=require("./rules.js");
const d=require("../data/factories.json"), t=require("../data/truth.json");
const rows=d.items.map(i=>({plant:i.factory,code:i.id,desc:i.desc,qty:i.stock,price:i.price}));
const rep=R.analyse(rows);
const part=i=>t.items[d.items[i].id].part;
let found=0,wrong=0;const wrongEx=[];
for(const g of rep.groups){for(let a=0;a<g.idx.length;a++)for(let b=a+1;b<g.idx.length;b++){if(part(g.idx[a])===part(g.idx[b]))found++;else{wrong++;wrongEx.push([d.items[g.idx[a]].desc,d.items[g.idx[b]].desc])}}}
let truePairs=0;const byPart={};d.items.forEach((it,i)=>{if(t.items[it.id].identifiable)(byPart[part(i)]=byPart[part(i)]||[]).push(i)});
for(const k in byPart){const n=byPart[k].length;truePairs+=n*(n-1)/2}
console.log('groups',rep.groups.length,'cross',rep.groups.filter(g=>g.crossPlant).length,'pairs found',found,'of',truePairs,'wrong',wrong,'review',rep.review.length,'nearMiss',rep.nearMisses.length);
const why={};rep.review.forEach(i=>{const w=rep.reads[i].why.split(':')[0];why[w]=(why[w]||0)+1});console.log(why);
