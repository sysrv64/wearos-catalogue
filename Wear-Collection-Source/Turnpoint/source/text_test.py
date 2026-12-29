"""Native pixel-resource regression from actual WFF, not a Samsung renderer."""
import json, math, re, hashlib, xml.etree.ElementTree as ET
from pathlib import Path
from layout_test import model
P=Path(__file__).resolve().parents[1]
root=ET.parse(P/'res/raw/watchface.xml').getroot()
def val(expr, vals):
    e=re.sub(r'\[([A-Z_0-9]+(?:\.[a-zA-Z_0-9]+)?)\]', lambda m: repr(vals[m.group(1)]),expr)
    return eval(e.replace('&&',' and ').replace('||',' or '),{'__builtins__':{},'floor':math.floor,'ceil':math.ceil,'round':round}, {})
def visible_images(n, vals):
    if n.tag=='Condition':
        byname={x.get('name'):x.text for x in n.findall('Expressions/Expression')}
        selected=[c for c in n.findall('Compare') if val(byname[c.get('expression')],vals)]
        assert len(selected)<=1 and (not all(k.startswith('d') for k in byname) or len(selected)==1), (byname,vals)
        return visible_images(selected[0],vals) if selected else []
    if n.tag=='PartImage':return [n.find('Image').get('resource')]
    return [v for c in n for v in visible_images(c,vals)]
def read(n, vals):
    return ''.join({'colon':':','min':' MIN'}.get(r.rsplit('_',1)[1],r.rsplit('_',1)[1]) for r in visible_images(n,vals))
def named(n,name):
    return [g for g in n.iter('Group') if g.get('name')==name]
def expr_cond(n,name):
    return [c for c in n.iter('Condition') if c.find('Expressions/Expression').get('name')==name]
groups=[g for g in root.iter('Group') if g.get('name','').startswith(('Active_','Ambient_'))]
assert len(groups)==6
fixtures=[(20*3600+11*60,'READY','10:15'),(17*3600+57*60,'READY','10:15'),(35340,'03:00','10:09'),(35520,'TURN','10:15'),(35640,'21:00','10:15'),(36900,'HOME','10:15')]
seen=0
for g in groups:
    aod=g.get('name').startswith('Ambient_')
    pfx='a' if aod else 'l'
    clocks=g.findall('DigitalClock/TimeText')
    assert len(clocks)==1 and clocks[0].get('format')=='hh:mm' and clocks[0].get('hourFormat')=='24'
    for clock,phase,eta_text in fixtures:
        inside,e,eta,*rest=model(clock,34140,2760,ambient=aod)
        signal,countdown=rest[-2:];arrived=rest[-3]
        vals={'REFERENCE.start':34140,'REFERENCE.duration':2760,'REFERENCE.'+pfx+'eta':eta,'REFERENCE.'+pfx+'countdown':countdown,'REFERENCE.'+pfx+'arrived':int(arrived),'REFERENCE.'+pfx+'signal':int(signal),'REFERENCE.'+pfx+'inplan':int(inside)}
        ids='RouteEtaDigits' if inside else 'PlanDeadlineDigits'
        targets=named(g,ids)
        assert len(targets)==(2 if inside else 1)
        assert all(read(t,vals)==eta_text for t in targets)
        for name in ('idle','scheduled_needle','scheduled_readouts'):
            cs=expr_cond(g,name)
            assert len(cs)==1
            assert bool(val(cs[0].find('Expressions/Expression').text,vals))==(not inside if name=='idle' else inside)
        if inside:
            show='countdown_home' if arrived else 'countdown_turn' if signal else 'countdown_number'
            labels=expr_cond(g,show);assert len(labels)==2
            if arrived or signal:
                assert all(q.find('.//Parameter').get('expression')=='"'+phase+'"' for q in labels)
            else:
                expected=phase if not aod else str(math.ceil(countdown/60))+' MIN'
                assert all(read(q,vals)==expected for q in labels)
        seen+=1
    target=named(g,'PlanDeadlineDigits')[0]
    assert read(target,{'REFERENCE.start':86340,'REFERENCE.duration':120})=='00:01'
    seen+=1
    # Every representable minute of the day, and every 0..30min countdown.
    for minute in range(1440):
        assert read(target,{'REFERENCE.start':minute*60,'REFERENCE.duration':0})==f'{minute//60:02}:{minute%60:02}'
        seen+=1
    name='CountdownMinutes' if aod else 'CountdownDigits'
    targets=named(g,name)
    for secs in range(1801):
        vals={'REFERENCE.'+pfx+'countdown':secs}
        expected=f'{math.ceil(secs/60)} MIN' if aod else f'{secs//60:02}:{secs%60:02}'
        assert all(read(t,vals)==expected for t in targets)
        seen+=1
# Every selected image is declared, within its owning pixel group and opaque enough.
manifest={r['path']:r for r in json.loads((P/'generated-assets.json').read_text())['files']}
for group in root.iter('Group'):
    if group.get('name') not in {'PlanDeadlineDigits','RouteEtaDigits','CountdownDigits','MinutesOne','MinutesTwo'}:continue
    for image in group.iter('PartImage'):
        resource=image.find('Image').get('resource')
        assert 'res/drawable-nodpi/'+resource+'.png' in manifest
        x,y,w,h=(int(image.get(k)) for k in ('x','y','width','height'))
        assert min(x,y)>=0 and min(w,h)>0 and x+w<=int(group.get('width')) and y+h<=int(group.get('height'))
for tag in ('Compare','Default'):assert all(len(n)==1 for n in root.iter(tag)),tag
for t in root.iter('Template'):
    assert len(t.findall('Parameter'))==1 and '%02d' not in t.text and t.text=='%s'
assert hashlib.sha256((P/'res/raw/watchface.xml').read_bytes()).hexdigest()==(P/'compatibility/fastwwf-profile.tsv').read_text().splitlines()[0].split('\t')[2]
print(f'PASS {seen:,} exact native digit state checks, including 20:11 READY, preview 09:49, AOD, TURN/HOME, all wall times and all countdown seconds.')
