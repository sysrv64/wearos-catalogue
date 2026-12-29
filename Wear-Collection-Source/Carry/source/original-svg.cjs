// SPDX-License-Identifier: GPL-3.0-or-later
// Load the original, untouched renderer without requiring Sharp for pure SVG.
const Module=require('node:module');
const load=Module._load;
Module._load=function(request,...args){
  if(request==='sharp')return function(){throw Error('Sharp not used by SVG renderer')};
  return load.call(this,request,...args);
};
const {svg}=require('./concept/Carry.cjs');
process.stdout.write(svg(JSON.parse(process.argv[2]),Number(process.argv[3]||480)));
