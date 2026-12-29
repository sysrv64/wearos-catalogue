// Verify original defaults, source-side geometry and explicit data fixtures.
// Run node tools/test-data-panel.js. No physical Wear OS runtime is emulated.
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {paint}=require("./proof");
const names=["Daylight","Sling","Folio","Orbit"];
for(const name of names){
 const f=require("../"+name+"/face").make();
 const g=f.dataPanel;
 for(const xx of [g.x,g.x+g.w])for(const yy of [g.y,g.y+g.h])
  assert((xx-240)**2+(yy-240)**2<240**2,name+" panel bounds");
 if(f.dataInset){
  const {scale,dy}=f.dataInset;
  assert(scale*240+Math.abs(dy)<240,name+" inset can clip round dial");
  assert(240+dy+scale*240<g.y,name+" moving dial can obscure data slot");
 }
 const at=(source,data={},complication)=>paint(f,{data_panel:source,data,complication});
 assert(at("weather",{"WEATHER.IS_AVAILABLE":true,"WEATHER.TEMPERATURE":0,"WEATHER.TEMPERATURE_UNIT":2}).includes(">0°F</text>"));
 assert(at("weather",{"WEATHER.IS_AVAILABLE":true,"WEATHER.IS_ERROR":true,"WEATHER.TEMPERATURE":-8,"WEATHER.TEMPERATURE_UNIT":1}).includes(">-8°C!</text>"));
 assert(at("weather",{"WEATHER.IS_AVAILABLE":false}).includes(">--</text>"));
 assert(at("heart",{HEART_RATE:0}).includes(">--</text>"));
 assert(at("battery",{BATTERY_PERCENT:100}).includes(">100%</text>"));
 assert(at("steps",{STEP_COUNT:0}).includes(">0</text>"));
 assert(at("provider",{}, {type:"SHORT_TEXT",text:"-8°C",title:"WEATHER",icon:"thermostat"}).includes(">-8°C</text>"));
 assert(at("provider").includes(">SET DATA</text>"));
 for(const source of Object.keys(f.settings.data_panel.choices))
  assert.equal(paint(f,{data_panel:source,ambient:true}),paint(f,{ambient:true}),name+" AOD differs");
 const xml=fs.readFileSync(name+"/res/raw/watchface.xml","utf8");
 for(const type of ["SHORT_TEXT","RANGED_VALUE","MONOCHROMATIC_IMAGE","EMPTY"])
  assert(xml.includes('<Complication type="'+type+'">') || xml.includes('<Complication type="'+type+'" />'));
 assert(xml.includes('defaultSystemProvider="EMPTY"'));
 assert(xml.includes('[WEATHER.IS_AVAILABLE]')&&xml.includes('[WEATHER.IS_ERROR]'));
 assert(xml.includes('[COMPLICATION.MONOCHROMATIC_IMAGE]')&&xml.includes('family="SYNC_TO_DEVICE"'));
 console.log(name+" panel geometry, source guards, provider fixtures, and AOD identity: PASS");
}
