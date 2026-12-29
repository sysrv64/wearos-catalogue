// SPDX-License-Identifier: GPL-3.0-or-later
// Direct concept renderer, not an independent reconstruction of port geometry.
const {createCanvas}=require('@napi-rs/canvas')
const {draw}=require('./studio.cjs')
const fs=require('node:fs')
const [file,time,ambient]=process.argv.slice(2)
const c=createCanvas(480,480)
draw(c.getContext('2d'),480,{time:Number(time),ambient:Number(ambient),weekday:'TUE',date:29})
fs.writeFileSync(file,c.toBuffer('image/png'))
