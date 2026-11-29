# -*- coding: utf-8 -*-
import os,sys,re,json,glob;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hwp2 import *
from eq2mml import eq2mml
CIRC='①②③④⑤'
def text_of(inl):
    s=''
    for x in inl:
        if isinstance(x,str): s+=x
        elif x[0]=='eq': s+='\x01'+x[1].strip()+'\x02'
        elif x[0]=='gso' and not x[2]:
            for i in x[1]: s+='\x03%d\x04'%i
    return s
def is_layout(cells):
    n=0
    for c in cells:
        for p in c['p']:
            t=text_of(p['inl'])
            if re.match(r'\s*(\d{1,3})\s*\.(?!\d)|\s*\|[^|]+\||\s*\[\s*\d+\s*[~∼-]',re.sub(r'\x03\d+\x04','',t)) : return True
            n+=1
        for p in c['p']:
            for x in p['inl']:
                if not isinstance(x,str) and x[0]=='tbl' and len(x[1])>1 and is_layout(x[1]): return True
    return n>40
def ev(paras):
    out=[]
    for p in paras:
        inl=p['inl'];t=text_of(inl)
        subs=[x for x in inl if not isinstance(x,str) and x[0] in ('tbl','gso')]
        if t.strip():
            for piece in t.split('\n'):
                if piece.strip(): out.append(('line',piece))
        for x in subs:
            if x[0]=='gso':
                if x[2]:
                    out.append(('gbox',x[1],ev(x[2])))
            else:
                cells=sorted(x[1],key=lambda c:(c['r'],c['c']))
                if len(x[1])==1:
                    out.append(('box',ev(x[1][0]['p'])))
                elif is_layout(x[1]):
                    for c in x[1]: out+=ev(c['p'])
                else:
                    texts=[(c['r'],c['c'],' '.join(text_of(q['inl']).strip() for q in c['p']).strip(),c['cs'],c['rs']) for c in cells]
                    # 선지 표(① 내용 ② 내용 ...)
                    flat=[t for _,_,t,_,_ in texts]
                    if flat and all(re.fullmatch('[①②③④⑤]',flat[i]) for i in range(0,min(len(flat),10),2) if i<len(flat)) and flat[0]=='①' and any(t=='②' for t in flat):
                        # (원, 내용) 쌍
                        cur=None;opts={}
                        for r,c,t,_,_ in texts:
                            if re.fullmatch('[①②③④⑤]',t): cur=t;opts[cur]=''
                            elif cur: opts[cur]=(opts[cur]+' '+t).strip()
                        for k in CIRC:
                            if k in opts: out.append(('line',k+' '+opts[k]))
                    else:
                        out.append(('table',texts))
    return out
import hwp2
def load(path):
    hwp2.PICS.clear()
    D=open_doc(path);tree=build_tree(D.body)
    paras=[para(p) for p in tree if p['tag']==0x42]
    r=ev(paras);D.pics=list(hwp2.PICS);return D,r
def flat_text(e):
    if e[0]=='line': return e[1]
    if e[0] in('box',): return ' / '.join(flat_text(x) for x in e[1])
    if e[0]=='gbox': return ' / '.join(flat_text(x) for x in e[2])
    if e[0]=='table': return 'TABLE'
    return ''
if __name__=='__main__':
    D,evs=load(sys.argv[1])
    def show(es,ind=0):
        for e in es:
            if e[0]=='line': print('  '*ind+e[1].replace('\x01','$').replace('\x02','$').replace('\x03','[IMG').replace('\x04',']')[:150])
            elif e[0]=='box': print('  '*ind+'<box>');show(e[1],ind+1)
            elif e[0]=='gbox': print('  '*ind+'<gbox pics=%s>'%e[1]);show(e[2],ind+1)
            elif e[0]=='table': print('  '*ind+'<table %s>'%[(r,c,t[:15]) for r,c,t,_,_ in e[1]][:8])
    show(evs)
