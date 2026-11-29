# -*- coding: utf-8 -*-
import sys,re,json,os,io,html as H;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from raw import *
from eq2mml import eq2mml
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.abspath(os.path.join(HERE,'..','..','..'))
FONT=os.path.join(ROOT,'lib','latex','fonts','ShinMyeongjo.ttf')   # 그림 캡션((가) (나))용
OUTFIG=os.path.join(ROOT,'fig','phhw')
os.makedirs(OUTFIG,exist_ok=True)
SP=re.compile('[         ]')
PAREN={'⑴':'(1)','⑵':'(2)','⑶':'(3)','⑷':'(4)','⑸':'(5)','⑹':'(6)','⑺':'(7)'}
def norm(s):
    s=SP.sub(' ',s)
    for k,v in PAREN.items(): s=s.replace(k,v)
    s=s.replace('◯','○')
    s=re.sub(r'[…]{2,}',' ',s)
    s=re.sub(r'\(\s{2,}\)','(　　　)',s)
    s=re.sub(r'\(\s*\)','(　　　)',s) if False else s
    return s
def inl(s):
    """텍스트(수식 · 그림 표시 포함) → html. 그림 표시는 제거하고 호출 쪽에서 따로 처리"""
    s=re.sub(r'\x03\d+\x04','',s)
    out=[];i=0
    for m in re.finditer(r'\x01(.*?)\x02',s,re.S):
        out.append(H.escape(norm(s[i:m.start()]),quote=False))
        out.append(eq2mml(m.group(1)))
        i=m.end()
    out.append(H.escape(norm(s[i:]),quote=False))
    r=''.join(out)
    r=re.sub(r'[ ]{2,}',' ',r)
    return r.strip()
def pics_in(s): return [int(x) for x in re.findall(r'\x03(\d+)\x04',s)]
class Fig:
    def __init__(s,D,key): s.D=D;s.key=key;s.n=0;s.cache={}
    def raw(s,inst):
        if inst in s.cache: return s.cache[inst]
        p=s.D.pics[inst];ext,d=bin_bytes(s.D,p['bid'])
        im=Image.open(io.BytesIO(d))
        if im.mode in('RGBA','LA','P'):
            im=im.convert('RGBA');bg=Image.new('RGB',im.size,'white');bg.paste(im,mask=im.split()[3]);im=bg
        else: im=im.convert('RGB')
        ow,oh=p['ow'],p['oh']
        if ow and oh:
            sx,sy=im.width/ow,im.height/oh;l,t,r,b=p['crop']
            box=(max(0,round(l*sx)),max(0,round(t*sy)),min(im.width,round(r*sx)),min(im.height,round(b*sy)))
            if box[2]-box[0]>4 and box[3]-box[1]>4 and box!=(0,0,im.width,im.height): im=im.crop(box)
        mm=(p['w'] or p['ow'])/7200*25.4
        s.cache[inst]=(im,mm);return s.cache[inst]
    def make(s,insts,caps,name):
        """여러 그림을 나란히 · 캡션 아래 → 파일 저장, (파일, 폭 mm)"""
        parts=[s.raw(i) for i in insts]
        ppm=max(im.width/mm for im,mm in parts)  # px per mm (가장 정밀한 쪽에 맞춤)
        ppm=min(ppm,16.0)
        gap=int(3*ppm);capH=int(5.5*ppm) if any(caps.get(i) for i in insts) else 0
        ims=[]
        for (im,mm),i in zip(parts,insts):
            w=max(8,round(mm*ppm));h=max(8,round(im.height*w/im.width));ims.append(im.resize((w,h),Image.LANCZOS))
        W=sum(i.width for i in ims)+gap*(len(ims)-1);Hh=max(i.height for i in ims)+capH
        canvas=Image.new('RGB',(W,Hh),'white');x=0;dr=ImageDraw.Draw(canvas)
        font=ImageFont.truetype(FONT,int(3.6*ppm)) if capH else None
        for im,i in zip(ims,insts):
            canvas.paste(im,(x,0))
            c=caps.get(i)
            if c and font:
                cl=c if isinstance(c,list) else [c]
                for k_,c1 in enumerate(cl):
                    tw=dr.textlength(c1,font=font);cx=x+im.width*(k_+.5)/len(cl)
                    dr.text((cx-tw/2,im.height+int(.8*ppm)),c1,font=font,fill='black')
            x+=im.width+gap
        fn='%s.png'%name
        canvas.convert('P',palette=Image.ADAPTIVE,colors=64).save(os.path.join(OUTFIG,fn),optimize=True)
        return fn,W/ppm
# ---------- 블록 ----------
CIRC='①②③④⑤⑥⑦'
def is_bogi(lines):
    t=lines[0].strip() if lines else ''
    return bool(re.match(r'^[\[<|〈]\s*보\s*기\s*[\]>|〉]',t))
def split_choices(lines):
    """['① ㄱ   ② ㄷ ...', ...] → [5개] (줄 단위 이어붙임)"""
    txt=' '.join(lines)
    parts=re.split(r'([①②③④⑤⑥⑦])',txt)
    ch=[];
    for i in range(1,len(parts),2): ch.append((parts[i],parts[i+1].strip()))
    return ch
def build(D,fig,item,tag):
    """item events → html blocks (list of str), choices, info"""
    evs=[]
    if item['group']:
        evs+=item['group']['ev']
    evs+=item['ev']
    # 캡션 gbox 분리
    caps={};stream=[];mk=''
    for e in evs:
        if e[0]=='gbox' and e[1] and all(x[0]=='line' for x in e[2]) and len(' '.join(x[1] for x in e[2]).strip())<=10:
            for i in e[1]: caps[i]=norm(' '.join(x[1] for x in e[2])).strip();mk+='\x03%d\x04'%i
            continue
        if mk: stream.append(('line',mk));mk=''
        stream.append(e)
    if mk: stream.append(('line',mk))
    used=set();blocks=[];choice_lines=[];counter=[0];first_line=[True];last_fig=[];pend_labels=[]
    def flush_choices():
        nonlocal choice_lines
        if choice_lines:
            ch=[]
            for cc,t in split_choices(choice_lines):
                ids=figs_for(pics_in(t));im=None
                if ids:
                    counter[0]+=1;im=fig.make(ids,caps,'%s-%d'%(tag,counter[0]))
                ch.append((cc,t,im))
            blocks.append(('chs',ch));choice_lines=[]
    def figs_for(ids):
        ids=[i for i in ids if i not in used]
        for i in ids: used.add(i)
        return ids
    def emit_figs(ids):
        ids=figs_for(ids)
        if not ids: return
        if pend_labels and len(pend_labels)==len(ids):
            for i_,l_ in zip(ids,pend_labels): caps[i_]=l_
            pend_labels[:]=[]
        counter[0]+=1
        nm='%s-%d'%(tag,counter[0])
        fn,w=fig.make(ids,caps,nm)
        blocks.append(('fig',fn,w))
        last_fig[:]=[ids,nm,len(blocks)-1]
    def handle_line(t):
        # 선지 줄
        ts=t.strip()
        if re.match(r'^[①②③④⑤⑥⑦]',re.sub(r'\x03\d+\x04','',ts)) or (choice_lines and not re.match(r'^(\(\d\)|[ㄱ-ㅎ]\.)',ts) and re.match(r'^\S',ts) and False):
            choice_lines.append(ts);return
        if choice_lines and ts and not re.match(r'^[①②③④⑤]',ts):
            # 선지 뒤 이어진 줄(선지 안에서 줄바꿈) → 마지막 선지에 붙임
            choice_lines.append(ts);return
        flush_choices()
        ids=pics_in(t)
        # 그림 표시를 기준으로 글 · 그림 순서 보존
        pieces=re.split(r'(\x03\d+\x04)',t);buf=''
        run=[];deferred=[]
        def pushtext():
            nonlocal buf
            if buf.strip(): blocks.append(('p',inl(buf)))
            buf=''
        seen_text=False
        for pc in pieces:
            m=re.fullmatch(r'\x03(\d+)\x04',pc)
            if m:
                run.append(int(m.group(1)))
            else:
                if run and pc.strip():
                    midsent=bool(buf.strip()) and not re.search(r'[\.\?!다요)]\s*$',buf.rstrip())
                    if (not seen_text and first_line[0]) or midsent: deferred+=run
                    else:
                        pushtext();emit_figs(run)
                    run=[]
                buf+=pc
                if pc.strip(): seen_text=True
        if run:
            if not seen_text and first_line[0]: deferred+=run
            else: pushtext();emit_figs(run)
        pushtext()
        if deferred: emit_figs(deferred)
        first_line[0]=False
    for e in stream:
        if e[0]=='line': handle_line(e[1])
        elif e[0] in ('box','gbox'):
            flush_choices()
            inner=e[1] if e[0]=='box' else e[2]
            lines=[x[1] for x in inner if x[0]=='line']
            gp=e[1] if e[0]=='gbox' else []
            txt=' '.join(lines).strip()
            if re.fullmatch(r'서\s*술\s*형',txt) : continue
            lab=re.findall(r'\([가-라]\)',txt)
            if lab and re.fullmatch(r'(\s*\([가-라]\))+\s*',txt):
                if last_fig and len(lab)==len(last_fig[0]):
                    for i_,l_ in zip(last_fig[0],lab): caps[i_]=l_
                    fn,w=fig.make(last_fig[0],caps,last_fig[1]);blocks[last_fig[2]]=('fig',fn,w)
                elif gp and len(gp)==1:
                    caps[gp[0]]=lab;emit_figs([gp[0]])
                else: pend_labels[:]=lab
                continue
            if lines and is_bogi(lines):
                # 보기 안의 표(ㄱ. [그림] ㄴ. [그림])는 줄로 펼친다
                ext=[]
                for x in inner:
                    if x[0]=='table':
                        cells=sorted(x[1],key=lambda c_:(c_[0],c_[1]))
                        k=0
                        while k<len(cells):
                            lbl=cells[k][2].strip()
                            if re.fullmatch(r'[ㄱ-ㅎ]\.',lbl) and k+1<len(cells):
                                ext.append(lbl+' '+cells[k+1][2]);k+=2
                            else:
                                if lbl: ext.append(lbl)
                                k+=1
                lines=lines+ext
                body=[];cur=None
                for l in lines[1:]:
                    l2=re.sub(r'\x03\d+\x04','',l)
                    if re.match(r'^\s*[ㄱ-ㅎ]\s*\.',l2) or cur is None: cur=l;body.append(cur)
                    else: body[-1]+=' '+l   # 줄바꿈된 보기
                fixed=[]
                for l in body:
                    fixed+=re.split(r'\s{2,}(?=[ㄱ-ㅎ]\s*\.)',l)
                rows=[]
                for l in fixed:
                    if not l.strip(): continue
                    ids=figs_for(pics_in(l));h=inl(l)
                    for i_ in ids:
                        counter[0]+=1;fn_,w_=fig.make([i_],caps,'%s-%d'%(tag,counter[0]))
                        h+=' <img src="fig/phhw/%s" style="width:%d%%" alt="">'%(fn_,max(8,min(60,round(w_/86.0*100))))
                    rows.append(h)
                bids=figs_for(list(gp));bf=None
                if bids:
                    counter[0]+=1;bf=fig.make(bids,caps,'%s-%d'%(tag,counter[0]))
                blocks.append(('bogi',rows,bf))
            else:
                sub=[]
                allp=[]
                for x in inner:
                    if x[0]=='line': allp.append(x[1])
                    elif x[0]=='table': sub.append(('table',x[1]))
                    elif x[0] in('box','gbox'): allp+= [y[1] for y in (x[1] if x[0]=='box' else x[2]) if y[0]=='line']
                ids=[]
                for l in allp: ids+=pics_in(l)
                ids+=gp
                blocks.append(('hwbox',[inl(l) for l in allp if re.sub(r'\x03\d+\x04','',l).strip()],figs_for(ids)))
        elif e[0]=='table':
            flush_choices()
            blocks.append(('table',e[1]))
    flush_choices()
    # hwbox 안의 그림 → 박스 뒤 그림 블록
    out=[]
    for b in blocks:
        if b[0]=='hwbox':
            out.append(('hwbox',b[1]))
            if b[2]:
                counter[0]+=1;fn,w=fig.make(b[2],caps,'%s-%d'%(tag,counter[0]));out.append(('fig',fn,w))
        else: out.append(b)
    return out
def table_html(cells):
    rows={}
    for r,c,t,cs,rs in cells: rows.setdefault(r,[]).append((c,t,cs,rs))
    h='<table class="tb">'
    for ri,r in enumerate(sorted(rows)):
        h+='<tr>'
        for c,t,cs,rs in sorted(rows[r]):
            tag='th' if ri==0 else 'td'
            attrs=(' colspan="%d"'%cs if cs>1 else '')+(' rowspan="%d"'%rs if rs>1 else '')
            h+='<%s%s>%s</%s>'%(tag,attrs,inl(t),tag)
        h+='</tr>'
    return h+'</table>'
def blocks_html(blocks,pct_col=86.0):
    out=''
    for b in blocks:
        k=b[0]
        if k=='p': out+='<p>%s</p>'%b[1]
        elif k=='fig':
            pct=max(14,min(100,round(b[2]/pct_col*100)))
            out+='<div class="fg"><img src="fig/phhw/%s" style="width:%d%%" alt=""></div>'%(b[1],pct)
        elif k=='bogi':
            im=''
            if len(b)>2 and b[2]:
                pct=max(14,min(96,round(b[2][1]/pct_col*100)))
                im='<p><img src="fig/phhw/%s" style="width:%d%%" alt=""></p>'%(b[2][0],pct)
            out+='<div class="bogi"><div class="bt">&lt;보기&gt;</div>'+''.join('<p>%s</p>'%x for x in b[1])+im+'</div>'
        elif k=='hwbox': out+='<div class="hwbox">'+''.join('<p>%s</p>'%x for x in b[1])+'</div>'
        elif k=='table': out+=table_html(b[1])
        elif k=='chs':
            ch=b[1]
            long_=max((len(re.sub('<[^>]+>','',t)) for _,t,_i in ch),default=0)>20 or any(i for _,_t,i in ch)
            def cimg(i):
                if not i: return ''
                pct=max(10,min(60,round(i[1]/pct_col*100)))
                return '<img src="fig/phhw/%s" style="width:%d%%" alt="">'%(i[0],pct)
            out+='<div class="chs%s">'%(' v' if long_ else '')+''.join('<div><b>%s</b><span>%s%s</span></div>'%(c,inl_choice(t),cimg(i)) for c,t,i in ch)+'</div>'
    return out
def inl_choice(t): return inl(t)
