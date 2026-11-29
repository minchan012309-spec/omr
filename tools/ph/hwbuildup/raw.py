# -*- coding: utf-8 -*-
import sys,re,json,glob,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from items import *
import os
# 입력 HWP: 환경 변수 HW_F2(Ⅱ 수준별) HW_F3(Ⅲ 수준별) HW_S2(Ⅱ 형성) HW_S3(Ⅲ 형성)
FILES={'f2':'HW_F2','f3':'HW_F3','s2':'HW_S2','s3':'HW_S3'}
UNITNAMES={'단열과 열팽창','이상 기체 법칙','열역학 제1법칙','열기관','열역학 제2법칙','단진동','탄성파','도플러 효과','음파의 간섭','정상파'}
NUM=re.compile(r'^\s*(?:\x03\d+\x04)*\s*(\d{1,3})\s*(?:\x03\d+\x04)*\s*(?:\x03\d+\x04)*\s*[\.]\s*(.*)$',re.S)
def split_num(t):
    """'1[IMG24]86. 그림...' 처럼 번호 안에 그림 표시가 끼어도 번호 · 그림 · 나머지로 분리"""
    imgs=re.findall(r'\x03\d+\x04',t)
    m=re.match(r'^\s*((?:\d|\x03\d+\x04)+)\s*\.(?!\d)\s*(.*)$',t,re.S)
    if not m: return None
    head=m.group(1);digits=re.sub(r'\x03\d+\x04','',head)
    if not digits or len(digits)>3: return None
    im=''.join(re.findall(r'\x03\d+\x04',head))
    return int(digits),digits,im,m.group(2)
def load_file(key):
    path=os.environ[FILES[key]]
    D,evs=load(path);return D,evs
def has_struct(es):
    for e in es:
        if e[0]=='line':
            if (split_num(e[1]) and True) or re.search(r'★\s*(개념|실력)',e[1]): return True
        elif e[0]=='table':
            if any(c[1]==1 and c[0]==0 and c[2].strip() in UNITNAMES for c in e[1]) and len(e[1])==2: return True
        elif e[0]=='box':
            if has_struct(e[1]): return True
        elif e[0]=='gbox':
            if has_struct(e[2]): return True
    return False
def explode(evs):
    out=[]
    for e in evs:
        if e[0]=='box' and has_struct(e[1]): out+=explode(e[1])
        elif e[0]=='gbox' and has_struct(e[2]): out+=explode(e[2])
        else: out.append(e)
    return out
def segment(D,evs,kind):
    evs=explode(evs)
    """문제 구간 / 정답해설 구간 분리 → items, ans_events"""
    items=[];cur=None;unit=None;level=None;group=None;tag=None;ansstart=None;pend='';skip=False
    for idx,e in enumerate(evs):
        # 정답 및 해설 표시
        if e[0]=='gbox' and any(flat_text(x).strip()=='정답 및 해설' for x in e[2]): ansstart=idx;break
        if e[0]=='line' and e[1].strip()=='정답 및 해설': ansstart=idx;break
        if e[0]=='table':
            hm=[re.search(r'★\s*(개념 확인|개념 평가|실력 향상)',c[2]) for c in e[1]]
            hm=[m for m in hm if m]
            if hm:
                level={'개념 확인':'하','개념 평가':'중','실력 향상':'상'}[hm[0].group(1)];cur=None;group=None;continue
            cell=[c for c in e[1] if c[1]==1 and c[0]==0]
            if cell and cell[0][2].strip() in UNITNAMES and len(e[1])==2:
                unit=cell[0][2].strip();cur=None;group=None;continue
        if e[0]=='gbox':
            tx=' '.join(flat_text(x) for x in e[2])
            m=re.search(r'★\s*(개념 확인|개념 평가|실력 향상)',tx)
            if m:
                level={'개념 확인':'하','개념 평가':'중','실력 향상':'상'}[m.group(1)];cur=None;group=None;continue
        if e[0]=='box':
            tx=' '.join(flat_text(x) for x in e[1])
            m=re.search(r'★\s*(개념 확인|개념 평가|실력 향상)',tx)
            if m:
                level={'개념 확인':'하','개념 평가':'중','실력 향상':'상'}[m.group(1)];cur=None;group=None;continue
        if e[0]=='line':
            t=e[1]
            m=re.search(r'★\s*(개념 확인|개념 평가|실력 향상)',t)
            if m:
                level={'개념 확인':'하','개념 평가':'중','실력 향상':'상'}[m.group(1)];cur=None;group=None;continue
            tm=re.match(r'^\s*((?:\x03\d+\x04)*)\s*\|([^|]+)\|\s*$',t)
            if tm:
                tag=tm.group(2).strip()
                if tm.group(1): pend=tm.group(1)
                continue
            tn=re.sub(r'\x03\d+\x04','',t)
            gm=re.match(r'^\s*\[\s*(\d+)\s*[~∼\-]\s*(\d+)\s*\]\s*(.*)$',tn,re.S)
            if gm:
                mk=''.join(re.findall(r'\x03\d+\x04',t))
                gev=[('line',gm.group(3))] if gm.group(3).strip() else []
                if mk: gev.append(('line',mk))
                group={'a':int(gm.group(1)),'b':int(gm.group(2)),'ev':gev,'rest':[]}
                cur=None;gmode=True;skip=False;continue
            sn=split_num(t)
            if sn and not (sn[1].startswith('0') and len(sn[1])>1) and (not items or sn[0]==items[-1]['no']+1):
                no,dig,im,rest=sn
                im=pend+im;pend='';skip=False
                cur={'no':no,'unit':unit,'level':level,'tag':tag,'ev':[('line',(im+rest))] if (im+rest).strip() else [],'group':None}
                if group and group['a']<=no<=group['b']: cur['group']=dict(group)
                elif group and no>group['b']: group=None
                items.append(cur);tag=None;continue
            if sn and sn[1].startswith('0'): cur=None;skip=True;continue   # 다른 문서에서 딸려온 줄(024. 같은 번호)
        # 그 외
        if skip: continue
        if cur is not None: cur['ev'].append(e)
        elif group is not None: group['ev'].append(e)
    # 다음 문항의 그림이 앞 문항의 선지 뒤에 붙어 있는 경우(그림 앵커가 번호 앞에 있음) → 다음 문항으로
    for a,b in zip(items,items[1:]):
        ev=a['ev']
        if ev and ev[-1][0]=='line' and re.fullmatch(r'\s*(\x03\d+\x04\s*)+',ev[-1][1]):
            before=[e for e in ev[:-1] if e[0]=='line' and re.match(r'^\s*[①②③④⑤]',re.sub(r'\x03\d+\x04','',e[1]))]
            atxt=' '.join(flat_text(e) for e in ev[:-1]);btxt=' '.join(flat_text(e) for e in b['ev'][:3])
            bhas=any(e[0]=='line' and '\x03' in e[1] for e in b['ev'])
            if before or ('그림' not in atxt and '표' not in atxt and '그림' in btxt and not bhas):
                b['ev'].insert(0,ev.pop())
    return items,evs[ansstart+1:] if ansstart is not None else []
def ev_text(es):
    return ' '.join((e[1] if e[0]=='line' else flat_text(e)) for e in es)
if __name__=='__main__':
    for k in FILES:
        D,evs=load_file(k);its,ans=segment(D,evs,k)
        print(k,len(its),'items',[i['no'] for i in its][:5],'...',[i['no'] for i in its][-3:],'ans events',len(ans))
        from collections import Counter
        print(Counter((i['unit'],i['level']) for i in its))

def flat_lines(es):
    out=[]
    for e in es:
        if e[0]=='line':
            if e[1].strip(): out.append(e[1])
        elif e[0] in('box',): out+=flat_lines(e[1])
        elif e[0]=='gbox': out+=flat_lines(e[2])
        elif e[0]=='table':
            for r,c,t,cs,rs in e[1]:
                if t.strip(): out.append(t)
    return out
def parse_answers(ans_evs,nos):
    """정답 및 해설 구간 → {번호:(빠른정답 문자열, [해설 줄])}"""
    lines=flat_lines(ans_evs)
    nos=sorted(nos);first=nos[0]
    # 빠른 정답과 해설 경계: 첫 번호가 두 번째로 나오는 줄
    seen=0;cut=None
    for i,l in enumerate(lines):
        m=re.match(r'^\s*%d\s*[\.\s]'%first,l)
        if m:
            seen+=1
            if seen==2: cut=i;break
    quick=' '.join(lines[:cut]) if cut else ' '.join(lines)
    exp_lines=lines[cut:] if cut else []
    # 빠른 정답: 번호 순서대로 위치 찾기
    pos=[];p=0
    for n in nos:
        m=re.compile(r'(?<![\d.,])%d\s*\.?\s'%n).search(quick,p)
        if not m: m=re.compile(r'(?<![\d.,])%d\s*\.?(?=\S)'%n).search(quick,p)
        pos.append(m.start() if m else None)
        if m: p=m.end()
    qa={}
    for k,n in enumerate(nos):
        if pos[k] is None: continue
        end=next((pos[j] for j in range(k+1,len(nos)) if pos[j] is not None),len(quick))
        v=quick[pos[k]:end];v=re.sub(r'^\s*%d\s*\.?\s*'%n,'',v).strip()
        qa[n]=v
    # 해설
    ex={};cur=None;want=0
    for l in exp_lines:
        m=re.match(r'^\s*(\d{1,3})\s*\.\s*(.*)$',l,re.S)
        if m and (int(m.group(1))==(nos[want] if want<len(nos) else -1)):
            cur=int(m.group(1));ex[cur]=[m.group(2)];want+=1
        elif m and want<len(nos) and int(m.group(1)) in nos[want:want+3] and int(m.group(1))>(nos[want-1] if want else 0):
            cur=int(m.group(1));want=nos.index(cur)+1;ex[cur]=[m.group(2)]
        elif cur is not None: ex[cur].append(l)
    return qa,ex
