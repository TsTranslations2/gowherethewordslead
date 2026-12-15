import sys, json, re, zipfile, docx
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

def runs_of(p):
    out=[]
    for r in p.runs:
        t=r.text
        if not t: continue
        f=r.font.name or ''
        k='p' if 'Semitic' in f else ('e' if r.bold else ('t' if r.italic else 'x'))
        if out and out[-1][0]==k: out[-1][1]+=t
        else: out.append([k,t])
    return out

def chapter(full, tl):
    res={}
    for key,fn in (('full',full),('tl',tl)):
        d=docx.Document(fn)
        ps=d.paragraphs
        start=next(i for i,p in enumerate(ps) if re.match(r'Mizmowr / Psalms \d+',p.text.strip()))
        items=[]
        for p in ps[start+1:]:
            txt=p.text
            if not txt.strip(): continue
            if txt.startswith('Listen to this'): break
            rs=runs_of(p)
            m=re.match(r'(\d+)\t',txt)
            if m:
                # strip verse number from first runs
                n=m.group(1); s=len(m.group(0))
                while s and rs:
                    if len(rs[0][1])<=s: s-=len(rs[0][1]); rs.pop(0)
                    else: rs[0][1]=rs[0][1][s:]; s=0
                items.append({'v':int(n),'r':rs})
            elif txt.startswith('Translator note'):
                rs[0][1]=rs[0][1].replace('Translator note: ','',1)
                if not rs[0][1]: rs.pop(0)
                items.append({'note':rs})
            else:
                items.append({'other':rs})
        res[key]=items
    rels=zipfile.ZipFile(full).read('word/_rels/document.xml.rels').decode()
    yt=re.findall(r'Target="(https://youtu[^"]+)"',rels)
    res['yt']=yt[-1] if yt else None
    return res

def glyphs(fontpath, chars):
    f=TTFont(fontpath); cm=f.getBestCmap(); gs=f.getGlyphSet(); upm=f['head'].unitsPerEm
    out={}
    for c in sorted(chars):
        g=cm.get(ord(c))
        if not g: continue
        pen=SVGPathPen(gs); tp=TransformPen(pen,(1,0,0,-1,0,0))
        gs[g].draw(tp)
        out[c]={'d':pen.getCommands(),'w':gs[g].width}
    return {'upm':upm,'asc':f['hhea'].ascent,'desc':f['hhea'].descent,'g':out}

if __name__=='__main__':
    n=sys.argv[1]; base=f'/mnt/project-files/Miz {n}/Miz {n} - '
    ch=chapter(base+'full picto.docx', base+'translit only.docx')
    ch['n']=int(n)
    json.dump(ch,open(f'/home/user/site/miz{n}.json','w'),ensure_ascii=False)
    chars=set(''.join(t for it in ch['full'] for k in ('r','note','other') for kk,t in it.get(k,[]) if kk=='p'))|set('rfmzm')
    json.dump(glyphs('/mnt/project-files/fonts/Semitic Early Canva.ttf',chars),open('/home/user/site/glyphs.json','w'))
    print(len(ch['full']),len(ch['tl']),ch['yt'],sorted(chars))
