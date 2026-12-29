// SPDX-License-Identifier: GPL-3.0-or-later
// Only load the original SVG functions, no Sharp or external rendering.
const Module = require('node:module');
const load=Module._load;
Module._load=function(req,...args){if(req==='sharp')return ()=>{throw Error('Not used by SVG bridge')};return load.call(this,req,...args)};
const {frame,clock,svg}=require('./concept/Crosslight.cjs');
const state=JSON.parse(process.argv[2]||'{}');
const kind=process.argv[3]||'full';
if(kind==='full')process.stdout.write(svg(state,Number(process.argv[4]||480)));
else if(kind==='glass'||kind==='top'||kind==='facets'){
 const txt=frame(state), time=state.time||0, h=Math.floor(time/3600)%24, m=Math.floor(time/60)%60;
 const mark=clock(h,m,state.ambient?'#d1dee0':'#ffffff',state.ambient?4.5:6);
 const cut=txt.indexOf(mark);
 if(cut<0)throw Error('Original clock boundary not found');
 let art=txt.slice(0,cut);
 if(kind==='top'){
  const fold='<g opacity="0.16"><path d="M-1 -1H481V481H-1Z" fill="url(#fold)" stroke="none" stroke-width="0" stroke-linejoin="round" stroke-linecap="round"/></g>';
  if(!art.includes(fold))throw Error('Fold layer not found');
  art=art.replace(fold,'');
 }
 if(kind==='facets'){let n=0;art=art.replace(/<path d="[^"]+" fill="none" stroke="url\(#edge\)" stroke-width="1\.15"[^>]*\/>/g,()=>{n++;return ''});if(n!==2)throw Error('Expected two removed crossing edges, got '+n);}
 process.stdout.write(art);
}else throw Error('Unknown part');
