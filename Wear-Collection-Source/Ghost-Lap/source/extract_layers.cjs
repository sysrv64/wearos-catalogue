// Evaluate the user's original geometry without the Sharp/FFmpeg preview tool.
const fs=require('fs'),path=require('path'),cp=require('child_process')
const D=process.argv[2];fs.mkdirSync(D,{recursive:true})
let src=fs.readFileSync(path.join(__dirname,'original-concept.cjs'),'utf8')
src=src.replace("const sharp=require('sharp')","const sharp=null").replace(/if\(require.main===module\)main\(\).*/,'')
const render=(name,body,w,h,x=0,y=0,scale=2)=>{
 const f=path.join(D,name+'.svg'),o=path.join(D,name+'.png')
 fs.writeFileSync(f,'<svg xmlns="http://www.w3.org/2000/svg" width="'+w*scale+'" height="'+h*scale+'" viewBox="'+x+' '+y+' '+w+' '+h+'">'+body+'</svg>')
 cp.execFileSync('inkscape',[f,'--export-type=png','--export-filename='+o,'--export-background-opacity=0'],{stdio:'ignore'});fs.unlinkSync(f)
}
new Function('require','module','process','render',src+`
 render('track_surface','<defs>'+defs+'</defs>'+circle(240,240,240,'url(#ground)')+circle(240,240,176,'url(#dial)')+circle(240,240,174,'url(#mesh)')+flag(),480,480)
 for (const tone of ['active','ambient']) {
  for(let i=0;i<10;i++){
   const c=tone==='active'?'url(#ivory)':'#9EA9B3',n=String(i);
   let g=num(n,n==='1'?48:78,90,c);
   if(n==='1')g=move(15,0,g);
   render('digit_'+tone+'_'+i,'<defs>'+defs+'</defs>'+g,78,90);
  }
 }
 render('shoe_icon',shoe(active),32,32,-16,-16)
 render('shoe_ambient',shoe('#7A9357'),32,32,-16,-16)
 render('pace_icon',history(past),32,32,-16,-16)
 for(let i=0;i<2;i++)for(let f=0;f<2;f++)render('runner_'+i+'_'+f,circle(0,0,18.4,ink)+circle(0,0,15.82,i?past:active)+scale(-1,1,runner(.15+f*.25,ink,.81)),40,40,-20,-20);
`)(require,{exports:{}},process,render)
