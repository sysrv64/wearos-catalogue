// Exact independent assets from the supplied procedural SVG concept. No Sharp or npm.
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process')
const root=path.resolve(process.argv[2]),D=path.join(root,'res/drawable-nodpi')
fs.mkdirSync(D,{recursive:true})
const src=fs.readFileSync(path.join(root,'source/concept/Turnpoint.cjs'),'utf8')
 .replace("const sharp = require('sharp')","const sharp = null")
 .replace("const letters = require('./letters.json')","const letters = "+fs.readFileSync(path.join(root,'source/concept/letters.json'),'utf8'))
 .split('if (require.main === module)')[0]
const render=(name,body,w,h,x=0,y=0,scale=3)=>{
 const f=path.join(D,name+'.svg'),o=path.join(D,name+'.png')
 fs.writeFileSync(f,'<svg xmlns="http://www.w3.org/2000/svg" width="'+w*scale+'" height="'+h*scale+'" viewBox="'+x+' '+y+' '+w+' '+h+'">'+body+'</svg>')
 cp.execFileSync('inkscape',[f,'--export-type=png','--export-filename='+o,'--export-background-opacity=0'],{stdio:'ignore'});fs.unlinkSync(f)
}
new Function('require','module','render',src+`
 for(let i=0;i<60;i+=5)render('minute_'+i,label(two(i),23,15,15.5,'#ffffff',-18,'index'),46,30)
 for(let i=2;i<59;i+=2)render('deadline_'+i,label(two(i),16,11,11.7,'#ffffff',-42,'code'),32,22)
 for(const [n,f] of Object.entries({heart,home,uturn:turnIcon,flag,nav,check}))
   render(n,f('#ffffff'),32,32,-16,-16,4)
 const batteryMask='<defs><mask id="cut" maskUnits="userSpaceOnUse" x="-16" y="-16" width="32" height="32"><rect x="-16" y="-16" width="32" height="32" fill="white"/><path d="M1 -6L-2.5 1H-.4L-1.1 6L2.8 -1H.6Z" fill="black"/></mask></defs>'
 render('battery',batteryMask+'<g mask="url(#cut)">'+rect(-5,-7.2,10,15.5,1.6,'white')+rect(-2.3,-9.2,4.6,3,.6,'white')+'</g>',32,32,-16,-16,4)
`)(require,{exports:{}},render)
for (const id of ['monitoring','steps','weather']){
 const icon=fs.readFileSync(path.join(root,'source/'+id+'.svg'),'utf8').replace('<path ','<path fill="white" ')
 fs.writeFileSync(path.join(D,id+'.svg'),icon)
 cp.execFileSync('inkscape',[path.join(D,id+'.svg'),'--export-type=png','--export-width=96','--export-height=96','--export-filename='+path.join(D,id+'.png'),'--export-background-opacity=0'],{stdio:'ignore'})
 fs.unlinkSync(path.join(D,id+'.svg'))
}
