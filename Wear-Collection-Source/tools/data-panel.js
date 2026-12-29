// Source-side WFF4 data panel. Original layout remains the default; the
// live provider is selected independently in the native Wear OS editor.
const fs = require("node:fs");
const path = require("node:path");
const { Resvg } = require("@resvg/resvg-js");
const SOURCE = path.join(__dirname, "material-symbols");
const TYPES = ["SHORT_TEXT", "RANGED_VALUE", "MONOCHROMATIC_IMAGE", "EMPTY"];
const FILL = "[CONFIGURATION.palette.4]";
const INK = "[CONFIGURATION.palette.0]";
const ACCENT = "[CONFIGURATION.palette.1]";
const options = {
  original:"Original layout", weather:"Weather temperature", heart:"Heart rate",
  steps:"Daily steps", battery:"Battery", provider:"Choose a complication",
};
function addDataPanel(face, geometry) {
  face.setting("data_panel", "Live data panel", options);
  face.dataPanel = geometry;
  if (geometry.inset) {
    face.dataInset = { scale: 0.78, dy: -44 };
  }
}
function svgIcon(name, color) {
  const raw = fs.readFileSync(path.join(SOURCE,"svg",name+".svg"),"utf8");
  // These official Material Symbols are 960-unit outlined paths; use
  // their unchanged geometry inside the renderer's 40-unit icon viewport.
  const content = raw.match(/<svg[^>]*>([\s\S]*?)<\/svg>/)[1];
  return '<svg x="0" y="0" width="40" height="40" viewBox="0 -960 960 960" fill="'+color+'">'+content+'</svg>';
}
const icons = ["thermostat","favorite","directions_walk","battery_full","monitoring"];
function writeIcons(dir) {
  for (const icon of icons) {
    const body='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40" width="120" height="120">'+svgIcon(icon,"#FFFFFF")+"</svg>";
    fs.writeFileSync(path.join(dir,"drawable-nodpi","ms_"+icon+".png"),new Resvg(body).render().asPng());
  }
  const lines=["NOTICE.txt","LICENSE.txt"].map(f=>fs.readFileSync(path.join(SOURCE,f),"utf8"));
  fs.writeFileSync(path.join(dir,"raw","material_symbols_notice.txt"),lines.join("\n\n"));
}
function liveXML(face,tag,esc) {
  if(!face.dataPanel) return "";
  const {x,y,w,h}=face.dataPanel;
  const box=(x,y,width,height)=>({x,y,width,height});
  const tr=(target,value)=>tag("Transform",{target,value});
  const compare=(expr,inner)=>tag("Condition",{},tag("Expressions",{},tag("Expression",{name:"show"},esc(expr)))+tag("Compare",{expression:"show"},inner));
  const panel=()=>tag("PartDraw",box(0,0,w,h),tag("RoundRectangle",{x:0,y:0,width:w,height:h,cornerRadiusX:Math.floor(h/2),cornerRadiusY:Math.floor(h/2)},tag("Fill",{color:FILL})));
  const img=(resource,cx,cy,size)=>tag("PartImage",{...box(Math.round(cx-size/2),Math.round(cy-size/2),size,size),tintColor:ACCENT},tag("Image",{resource}));
  const text=(expr,x,y,width,height,size,color=INK)=>tag("PartText",box(x,y,width,height),
    tag("Text",{align:"CENTER",maxLines:1,isAutoSize:"TRUE",ellipsis:"TRUE"},
      tag("Font",{family:"SYNC_TO_DEVICE",size,weight:"BOLD",color},tag("Template",{},Array.isArray(expr)? "%s".repeat(expr.length)+expr.map(expression=>tag("Parameter",{expression})).join("") : "%s"+tag("Parameter",{expression:expr})))));
  const native=(name,expr)=>panel()+img("ms_"+name,25,h/2,28)+text(expr,45,1,w-51,h-2,w<140?23:26);
  const data = [];
  data.push(compare('[CONFIGURATION.data_panel] == "heart"',native("favorite",'clamp([HEART_RATE],0,240) > 0 ? numberFormat("0", round(clamp([HEART_RATE],0,240))) : "--"')));
  data.push(compare('[CONFIGURATION.data_panel] == "steps"',native("directions_walk",'[STEP_COUNT] >= 0 ? numberFormat("0", [STEP_COUNT]) : "--"')));
  data.push(compare('[CONFIGURATION.data_panel] == "battery"',native("battery_full",["[BATTERY_PERCENT] >= 0 && [BATTERY_PERCENT] <= 100 ? numberFormat(\"0\", [BATTERY_PERCENT]) : \"--\"", "[BATTERY_PERCENT] >= 0 && [BATTERY_PERCENT] <= 100 ? \"%\" : \"\""])));
  // Never access unavailable weather metrics; leave zero degrees valid.
  const temp=["numberFormat(\"0\", [WEATHER.TEMPERATURE])", "[WEATHER.TEMPERATURE_UNIT] == 1 ? \"°C\" : ([WEATHER.TEMPERATURE_UNIT] == 2 ? \"°F\" : \"°\")", "[WEATHER.IS_ERROR] ? \"!\" : \"\""];
  data.push(compare('[CONFIGURATION.data_panel] == "weather"',
    compare("[WEATHER.IS_AVAILABLE]",native("thermostat",temp))+
    compare("![WEATHER.IS_AVAILABLE]",native("thermostat",'"--"'))));
  const local=tag("Group",{...box(x,y,w,h),name:"LiveData",alpha:255},tag("Variant",{mode:"AMBIENT",target:"alpha",value:0})+data.join(""));
  // Native provider content is gated by the explicit data layout. In the
  // original mode the default EMPTY branch draws literally nothing.
  const visible=inner=>compare('[CONFIGURATION.data_panel] == "provider"',inner);
  const providerIcon=img("[COMPLICATION.MONOCHROMATIC_IMAGE]",25,Math.floor(h/2)-5,28);
  const valueText=(expr)=>text(expr,45,0,w-51,30,w<140?22:25);
  const title=text("[COMPLICATION.TITLE]",45,29,w-51,16,13,ACCENT);
  const range="[COMPLICATION.RANGED_VALUE_VALUE]";
  const low="[COMPLICATION.RANGED_VALUE_MIN]",high="[COMPLICATION.RANGED_VALUE_MAX]";
  const ratio=high+" > "+low+" ? clamp(("+range+"-"+low+")/("+high+"-"+low+"),0,1) : 0";
  const line=(col,expr)=>tag("PartDraw",box(0,0,w,h),tag("Line",{startX:13,startY:h-5,endX:w-13,endY:h-5},tag("Stroke",{color:col,thickness:3,cap:"ROUND"})+(expr?tr("endX",expr):"")));
  const ranged=panel()+providerIcon+valueText('[COMPLICATION.TEXT] != "" ? [COMPLICATION.TEXT] : numberFormat("0.#", '+range+')')+title+
    line("#343434")+compare(high+" > "+low,line(ACCENT,"13 + "+(w-26)+" * ("+ratio+")"));
  const comp=[
    tag("Complication",{type:"SHORT_TEXT"},visible(panel()+providerIcon+valueText("[COMPLICATION.TEXT]")+title)),
    tag("Complication",{type:"RANGED_VALUE"},visible(ranged)),
    tag("Complication",{type:"MONOCHROMATIC_IMAGE"},visible(panel()+img("[COMPLICATION.MONOCHROMATIC_IMAGE]",w/2,h/2,Math.min(h-10,38)))),
    // Explicit editor affordance, not a simulated data icon or reading.
    tag("Complication",{type:"EMPTY"},visible(panel()+img("ms_monitoring",25,h/2,26)+text('"SET DATA"',45,1,w-51,h-2,16))),
  ].join("");
  return local+tag("ComplicationSlot",{...box(x,y,w,h),slotId:0,displayName:"live_data_source",supportedTypes:TYPES.join(" "),isCustomizable:"TRUE"},
    tag("BoundingBox",box(0,0,w,h))+
    tag("DefaultProviderPolicy",{defaultSystemProvider:"EMPTY",defaultSystemProviderType:"EMPTY"})+
    tag("Variant",{mode:"AMBIENT",target:"alpha",value:0})+comp);
}
const xmlEscape=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
function panelProof(face,over,v) {
  if(!face.dataPanel || over.ambient) return "";
  const mode=v["CONFIGURATION.data_panel"];
  if(mode==="original") return "";
  const {x,y,w,h}=face.dataPanel,ink=v["CONFIGURATION.palette.0"],accent=v["CONFIGURATION.palette.1"],fill=v["CONFIGURATION.palette.4"];
  const rect='<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+h/2+'" fill="'+fill+'"/>';
  const icon=(n,cx,cy,size)=>'<g transform="translate('+(cx-size/2)+' '+(cy-size/2)+') scale('+size/40+')">'+svgIcon(n,accent)+"</g>";
  const text=(s,cx,cy,size,col=ink)=>'<text x="'+cx+'" y="'+cy+'" fill="'+col+'" font-family="DejaVu Sans" font-weight="700" font-size="'+size+'" dominant-baseline="central" text-anchor="middle">'+xmlEscape(s)+"</text>";
  const value=(n,s)=>rect+icon(n,x+25,y+h/2,28)+text(s,x+(w+45)/2,y+h/2,w<140?20:23);
  if(mode==="weather"){
    if(!v["WEATHER.IS_AVAILABLE"])return value("thermostat","--");
    const unit=v["WEATHER.TEMPERATURE_UNIT"],suffix=unit===1?"°C":unit===2?"°F":"°";
    return value("thermostat",Math.round(v["WEATHER.TEMPERATURE"])+suffix+(v["WEATHER.IS_ERROR"]?"!":""));
  }
  if(mode==="heart")return value("favorite",Math.min(Math.max(Number(v.HEART_RATE),0),240)>0?Math.round(Math.min(Math.max(Number(v.HEART_RATE),0),240)):"--");
  if(mode==="steps")return value("directions_walk",v.STEP_COUNT>=0?Math.round(v.STEP_COUNT):"--");
  if(mode==="battery")return value("battery_full",v.BATTERY_PERCENT>=0&&v.BATTERY_PERCENT<=100?Math.round(v.BATTERY_PERCENT)+"%":"--");
  const sample=over.complication;
  if(!sample) return rect+icon("monitoring",x+25,y+h/2,26)+text("SET DATA",x+(w+45)/2,y+h/2,13);
  if(sample.type==="MONOCHROMATIC_IMAGE")return rect+icon(sample.icon||"monitoring",x+w/2,y+h/2,Math.min(h-10,38));
  const ranged=sample.type==="RANGED_VALUE";
  const num=sample.text ?? (ranged?sample.value:""),marker=sample.icon?icon(sample.icon,x+25,y+h/2-5,28):"";
  let proof=rect+marker+text(num,x+(w+45)/2,y+15,w<140?20:23)+text(sample.title||"",x+(w+45)/2,y+37,11,accent);
  if(ranged){
    const low=sample.min,high=sample.max,f=high>low?Math.min(1,Math.max(0,(sample.value-low)/(high-low))):0;
    proof+='<line x1="'+(x+13)+'" y1="'+(y+h-5)+'" x2="'+(x+w-13)+'" y2="'+(y+h-5)+'" stroke="#343434" stroke-width="3" stroke-linecap="round"/>';
    if(high>low)proof+='<line x1="'+(x+13)+'" y1="'+(y+h-5)+'" x2="'+(x+13+(w-26)*f)+'" y2="'+(y+h-5)+'" stroke="'+accent+'" stroke-width="3" stroke-linecap="round"/>';
  }
  return proof;
}
function writeFixtureProofs(face,paint,png) {
  const fixtures={
    weather:{data_panel:"weather"},heart:{data_panel:"heart"},steps:{data_panel:"steps"},battery:{data_panel:"battery"},
    unavailable:{data_panel:"weather",data:{"WEATHER.IS_AVAILABLE":false}},
    stale:{data_panel:"weather",data:{"WEATHER.IS_ERROR":true,"WEATHER.TEMPERATURE":0}},
    pulse_missing:{data_panel:"heart",data:{HEART_RATE:0}},
    provider:{data_panel:"provider",complication:{type:"SHORT_TEXT",icon:"thermostat",text:"-8°C",title:"OUTSIDE"}},
    ranged:{data_panel:"provider",complication:{type:"RANGED_VALUE",icon:"monitoring",value:74,min:0,max:100,text:"74%",title:"BATTERY"}},
    icon:{data_panel:"provider",complication:{type:"MONOCHROMATIC_IMAGE",icon:"directions_walk"}},
    empty:{data_panel:"provider"},
    ambient:{data_panel:"weather",ambient:true}
  };
  for(const [label,over] of Object.entries(fixtures))png(face.name+"/previews/data-"+label,paint(face,over),960);
}
module.exports={addDataPanel,liveXML,writeIcons,panelProof,writeFixtureProofs};
