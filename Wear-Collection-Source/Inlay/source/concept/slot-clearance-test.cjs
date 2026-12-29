// SPDX-License-Identifier: GPL-3.0-or-later
const assert = require('node:assert/strict');
const { createCanvas } = require('@napi-rs/canvas');
const { draw } = require('./studio.cjs');
const canvas = createCanvas(480, 480);
const ctx = canvas.getContext('2d');
const rectangles = [
  [210, 9, 60, 24], [198, 443, 84, 26],
  [13, 224, 50, 30], [417, 224, 50, 30],
];
for (let minute = 0; minute < 1440; minute++) {
  for (let ms of [0,120,260,390,500,660,55000]) {
    draw(ctx, 480, { time: minute * 60 + ms / 1000, still: ms > 1000 });
    for (const [x,y,w,h] of rectangles) {
      const rgba = ctx.getImageData(x,y,w,h).data;
      for (let i = 0; i < rgba.length; i += 4)
        assert(Math.max(rgba[i],rgba[i+1],rgba[i+2]) <= 20,
          `Complication strip touches ink at minute ${minute}, phase ${ms}ms`);
    }
  }
}
console.log('10,080 source geometry frames x 4 complication strips remain clear');
