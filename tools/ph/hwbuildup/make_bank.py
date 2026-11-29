# -*- coding: utf-8 -*-
import sys,re,json,os,shutil,glob;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from convert import *
OUT=os.path.join(ROOT,'ph')
# 소단원(학교 번호) → (태그, sub, subname, 학교 소단원 이름, 큰단원 라벨)
SUBS=[('Ⅱ-3','phw3','Ⅱ-A','열역학 제1법칙','열역학 제1법칙','Ⅱ'),
      ('Ⅱ-4','phw4','Ⅱ-B','열기관과 열역학 제2법칙','열기관','Ⅱ'),
      ('Ⅱ-5','phw5','Ⅱ-B','열기관과 열역학 제2법칙','열역학 제2법칙','Ⅱ'),
      ('Ⅲ-1','phw6','Ⅲ-A','단진동','단진동','Ⅲ'),
      ('Ⅲ-2','phw7','Ⅲ-B','탄성파','탄성파','Ⅲ'),
      ('Ⅲ-3','phw8','Ⅲ-C','소리','도플러 효과','Ⅲ'),
      ('Ⅲ-4','phw9','Ⅲ-C','소리','음파의 간섭','Ⅲ'),
      ('Ⅲ-5','phw10','Ⅲ-C','소리','정상파','Ⅲ')]
SUBMAP={s[0]:s for s in SUBS}
UNIT2={'열역학 제1법칙':'Ⅱ-3','열기관':'Ⅱ-4','열역학 제2법칙':'Ⅱ-5'}
UNIT3={'단진동':'Ⅲ-1','탄성파':'Ⅲ-2','도플러 효과':'Ⅲ-3','음파의 간섭':'Ⅲ-4','정상파':'Ⅲ-5'}
# 수준별 평가: 번호 범위 → 소단원
RANGES2=[(142,149,'Ⅱ-3'),(150,155,'Ⅱ-4'),(156,162,'Ⅱ-5'),(181,191,'Ⅱ-3'),(192,202,'Ⅱ-4'),(203,207,'Ⅱ-5'),(213,216,'Ⅱ-3'),(217,220,'Ⅱ-4'),(221,221,'Ⅱ-5')]
RANGES3=[(222,226,'Ⅲ-1'),(227,231,'Ⅲ-2'),(232,239,'Ⅲ-3'),(240,244,'Ⅲ-4'),(245,246,'Ⅲ-5'),
         (247,254,'Ⅲ-1'),(255,262,'Ⅲ-2'),(263,271,'Ⅲ-3'),(272,276,'Ⅲ-4'),(277,284,'Ⅲ-5'),
         (285,285,'Ⅲ-1'),(286,289,'Ⅲ-2'),(290,293,'Ⅲ-3'),(294,295,'Ⅲ-4'),(296,300,'Ⅲ-5')]
def sub_of(n,ranges):
    for a,b,s in ranges:
        if a<=n<=b: return s
SRC={'f2':'Ⅱ 수준별 평가','f3':'Ⅲ 수준별 평가','s2':'Ⅱ 형성 평가','s3':'Ⅲ 형성 평가'}
PTS={'하':2,'중':3,'상':4}
def circ_digits(t):
    return [str('①②③④⑤'.index(c)+1) for c in re.sub(r'\x03\d+\x04','',t) if c in '①②③④⑤']
def load_all():
    allit=[]
    for k in ('f2','s2','f3','s3'):
        D,evs=load_file(k);its,ans=segment(D,evs,k)
        nos=[i['no'] for i in its];qa,ex=parse_answers(ans,nos)
        for i in its:
            i['file']=k;i['D']=D;i['qa']=qa.get(i['no'],'');i['ex']=ex.get(i['no'],[])
            if k=='f2': i['sub']=sub_of(i['no'],RANGES2)
            elif k=='f3': i['sub']=sub_of(i['no'],RANGES3)
            elif k=='s2': i['sub']=UNIT2.get(i['unit'])
            else: i['sub']=UNIT3.get(i['unit'])
            if k.startswith('s'): i['level']='중'
            if i['sub']: allit.append(i)
    return allit
def figs_in_lines(lines): 
    ids=[]
    for l in lines: ids+=pics_in(l)
    return ids
def main():
    allit=load_all()
    order={s[0]:n for n,s in enumerate(SUBS)}
    kord={'f2':0,'f3':0,'s2':1,'s3':1}
    allit.sort(key=lambda i:(order[i['sub']],kord[i['file']],i['no']))
    seq={}
    res=[]
    shutil.rmtree(OUTFIG,ignore_errors=True);os.makedirs(OUTFIG)
    figs={}
    for it in allit:
        sub=SUBMAP[it['sub']];tag0=sub[1];tag=tag0
        no=it['no']
        num=(no if it['file'][0]=='f' else (400 if it['file']=='s2' else 500)+no)
        code='G-%s-%04d'%(tag,num)
        D=it['D'];fig=figs.setdefault(it['file'],Fig(D,it['file']))
        blocks=build(D,fig,it,'%s-%04d'%(tag0,num))
        qhtml=blocks_html(blocks)
        chs=[b for b in blocks if b[0]=='chs']
        mc=bool(chs) and len(chs[0][1])==5
        tag=tag0 if mc else tag0+'e'
        seq[tag]=seq.get(tag,0)+1
        code='G-%s-%04d'%(tag,num)
        lv=it['level'];pts=PTS[lv]
        qa=it['qa']
        if mc:
            ds=circ_digits(qa)
            ans=','.join(ds) if ds else None
            if not ans: print('!! MC without circled answer',code,qa)
        else:
            ans=inl(qa)
        # 해설
        sa=('정답 '+'①②③④⑤'[int(ans.split(',')[0])-1]+(', '+'①②③④⑤'[int(ans.split(',')[1])-1] if ',' in ans else '')) if mc and ans else '정답 '+ans
        exp='<div class="sol" id="s-bk%s"><div class="sh"><span class="sn">%d</span><span class="sa">%s</span><span class="sc2">%s</span></div>'%(code.replace('-',''),seq[tag],sa,code)
        exp+='<div class="ss">출처 : 해원고 부교재 %s %s번 (원본)</div><p><span class="lb">풀이</span></p>'%(SRC[it['file']],no)
        for l in it['ex']:
            exp+='<p class="st">%s</p>'%inl(l)
        exp+='</div>'
        q='<div class="q" id="q-bk%s"><div class="qh"><b class="qn">%d</b><span class="qp">[%d점]</span></div><div class="qs">%s</div></div>'%(code.replace('-',''),seq[tag],pts,qhtml)
        rec={'code':code,'no':seq[tag],'set':'bank' if mc else 'essay','sub':sub[2],'subname':sub[3],'type':'해원고 부교재 · '+sub[4],'ans':ans,'lv':lv,'fam':'phw%d'%num,'hw':'o','ono':num,'q':q,'exp':exp,
             'hwsub':sub[0],'hwunit':sub[4],'src':'%s %d번'%(SRC[it['file']],no)}
        res.append(rec)
    import install
    install.install(res)
    print(len(res),'items; figs',len(os.listdir(OUTFIG)))
    from collections import Counter
    print(Counter((r['hwsub'],r['set']) for r in res))
if __name__=='__main__': main()
