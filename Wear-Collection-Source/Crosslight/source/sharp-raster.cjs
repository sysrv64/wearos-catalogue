// SPDX-License-Identifier: GPL-3.0-or-later
// Original pinned Sharp/libvips SVG renderer, no machine fonts.
const fs=require('node:fs');
const sharp=require('./concept/node_modules/sharp');
sharp.concurrency(1);
const jobs=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
async function run(){
 let i=0;
 await Promise.all(Array.from({length:4},async()=>{while(i<jobs.length){const [src,png]=jobs[i++];await sharp(fs.readFileSync(src)).ensureAlpha().png().toFile(png);}}));
}
run().catch(e=>{console.error(e);process.exit(1)});
