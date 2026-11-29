# -*- coding: utf-8 -*-
"""HWP 수식 스크립트 → MathML (문제은행 q/exp 형식에 맞춤)"""
import re
from html import escape
GREEK={'alpha':'α','beta':'β','gamma':'γ','delta':'δ','theta':'θ','lambda':'λ','mu':'μ','pi':'π','rho':'ρ','sigma':'σ','phi':'φ','omega':'ω','tau':'τ','epsilon':'ε','eta':'η'}
SYM={'TIMES':'×','DELTA':'Δ','TRIANGLE':'Δ','PROPTO':'∝','APPROX':'≈','CENTIGRADE':'℃','CDOTS':'…','CDOT':'·','LEQ':'≤','GEQ':'≥','SIM':'∼','THEREFORE':'∴','RARROW':'→','LARROW':'←','DEG':'°','PLUSMINUS':'±','NEQ':'≠','INF':'∞','LE':'≤','GE':'≥','DIV':'÷'}
FUNCS={'sin','cos','tan','log','ln'}
UNITS={'atm','Hz','cm','kJ','mL','kcal','kg','km','mm','cal','Pa','kHz','mol','min','mA'}
WORDS=sorted(list(GREEK)+list(SYM)+['over','sqrt','rm','it','RM','IT','sin','cos','tan','log','ln'],key=len,reverse=True)
def tokenize(s):
    s=s.replace('+-','\x00')   # ± ('+-')
    toks=[];i=0;n=len(s)
    while i<n:
        c=s[i]
        if c.isspace(): i+=1;continue
        if c=='\x00': toks.append(('op','±'));i+=1;continue
        if c in '{}':toks.append((c,c));i+=1;continue
        if c in '_^':toks.append((c,c));i+=1;continue
        if c=='`' or c=='~':toks.append(('sp',' '));i+=1;continue
        if c.isdigit() or (c=='.' and i+1<n and s[i+1].isdigit()):
            j=i
            while j<n and (s[j].isdigit() or (s[j]=='.' and j+1<n and s[j+1].isdigit())): j+=1
            toks.append(('num',s[i:j]));i=j;continue
        if c.isascii() and c.isalpha():
            j=i
            while j<n and s[j].isascii() and s[j].isalpha(): j+=1
            run=s[i:j];k=0
            if run in UNITS and run!='mA':
                toks.append(('let_rm',run));i=j;continue
            while k<len(run):
                m=None
                for w in WORDS:
                    if run.startswith(w,k) and (w in('rm','it','RM','IT') or w.upper()==w and False or True):
                        m=w;break
                # 'it' / 'rm' 만 소문자 접두어일 때 명령으로 본다
                if m:
                    if m in ('rm','RM'): toks.append(('cmd','rm'))
                    elif m in ('it','IT'): toks.append(('cmd','it'))
                    elif m=='over': toks.append(('over','over'))
                    elif m=='sqrt': toks.append(('sqrt','sqrt'))
                    elif m in GREEK: toks.append(('greek',GREEK[m]))
                    elif m in SYM: toks.append(('op',SYM[m]))
                    elif m in FUNCS: toks.append(('func',m))
                    k+=len(m)
                else:
                    toks.append(('let',run[k]));k+=1
            i=j;continue
        if c in '´′': toks.append(('prime','′'));i+=1;continue
        if c in '+-=<>/*()[]|,.:;!?%：': toks.append(('op','−' if c=='-' else c));i+=1;continue
        toks.append(('txt',c));i+=1
    return toks
class P:
    def __init__(s,t): s.t=t;s.i=0
    def peek(s): return s.t[s.i] if s.i<len(s.t) else (None,None)
    def next(s): x=s.peek();s.i+=1;return x
def parse_seq(p,end=None):
    nodes=[];style='it'
    while True:
        k,v=p.peek()
        if k is None: break
        if k=='}' : 
            if end=='}': break
            p.next();continue
        if k=='cmd': style=v;p.next();continue
        if k=='sp': p.next();nodes.append(('sp',));continue
        if k=='over':
            p.next();a=nodes.pop() if nodes else ('mrow',[])
            b=parse_atom(p,style)
            nodes.append(('frac',a,b));continue
        if k in '_^':
            p.next();arg=parse_atom(p,style)
            base=nodes.pop() if nodes else ('mrow',[])
            if base[0]=='msub' and k=='^': nodes.append(('msubsup',base[1],base[2],arg))
            elif base[0]=='msup' and k=='_': nodes.append(('msubsup',base[1],arg,base[2]))
            else: nodes.append(('msub' if k=='_' else 'msup',base,arg))
            continue
        a=parse_atom(p,style)
        if a is not None: nodes.append(a)
    return nodes
def parse_atom(p,style):
    k,v=p.peek()
    if k is None: return ('mrow',[])
    if k=='sp': 
        p.next();return parse_atom(p,style)
    if k=='cmd':
        p.next();return parse_atom(p,v)
    if k=='{':
        p.next();ns=parse_seq(p,'}')
        if p.peek()[0]=='}': p.next()
        return ('mrow',ns)
    if k=='sqrt':
        p.next();a=parse_atom(p,style);return ('sqrt',a)
    p.next()
    if k=='let':
        # 로만체 모드: 연속 문자를 한 덩어리로
        if style=='rm':
            s=v
            while p.peek()[0]=='let': s+=p.next()[1]
            return ('mi_rm',s)
        return ('mi',v)
    if k=='let_rm': return ('mi_rm',v)
    if k=='num': return ('mn',v)
    if k=='greek': return ('mi_g',v)
    if k=='func': return ('mi_rm',v)
    if k in('op','prime'): return ('mo',v)
    if k=='txt': 
        s=v
        while p.peek()[0]=='txt': s+=p.next()[1]
        return ('mtext',s)
    return None
def emit(n):
    t=n[0]
    if t=='mi': return '<mi>%s</mi>'%escape(n[1])
    if t=='mi_rm': return '<mi mathvariant="normal">%s</mi>'%escape(n[1])
    if t=='mi_g': return '<mi>%s</mi>'%n[1]
    if t=='mn': return '<mn>%s</mn>'%n[1]
    if t=='mo': return '<mo>%s</mo>'%escape(n[1])
    if t=='mtext': return '<mtext>%s</mtext>'%escape(n[1])
    if t=='sp': return ''
    if t=='mrow': return '<mrow>%s</mrow>'%''.join(emit(x) for x in n[1])
    if t=='frac': return '<mfrac>%s%s</mfrac>'%(wrap(n[1]),wrap(n[2]))
    if t=='sqrt': return '<msqrt>%s</msqrt>'%inner(n[1])
    if t=='msub': return '<msub>%s%s</msub>'%(wrap(n[1]),wrap(n[2]))
    if t=='msup': return '<msup>%s%s</msup>'%(wrap(n[1]),wrap(n[2]))
    if t=='msubsup': return '<msubsup>%s%s%s</msubsup>'%(wrap(n[1]),wrap(n[2]),wrap(n[3]))
    raise ValueError(t)
def inner(n): return ''.join(emit(x) for x in n[1]) if n[0]=='mrow' else emit(n)
def wrap(n):
    if n[0]=='mrow':
        xs=[x for x in n[1] if x[0]!='sp']
        if len(xs)==1: return emit(xs[0])
        return '<mrow>%s</mrow>'%''.join(emit(x) for x in xs)
    return emit(n)
def eq2mml(s,block=False):
    s=s.strip()
    toks=tokenize(s);p=P(toks);ns=parse_seq(p)
    # 남은 '}' 무시
    body=''.join(emit(x) for x in ns)
    return '<math>%s</math>'%body
if __name__=='__main__':
    import sys
    for e in sys.argv[1:]: print(eq2mml(e))
