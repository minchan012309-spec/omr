# -*- coding: utf-8 -*-
"""make_bank.py 가 만든 문항(res)을 저장소에 쓴다: ph/phw*.json · ph/index.json · presets/ph-haewon-buildup.json(쪽 목록은 finalize.py 가 채움)"""
import json,os,glob,collections
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.abspath(os.path.join(HERE,'..','..','..'))
TITLE='2026학년도 2학기 해원고 역학과 에너지 기말고사 빌드업 문항 모음'
PHRASE='열은 높은 곳에서 낮은 곳으로 흘러도 내 성적은 계속 올라간다'
def install(res):
    for f in glob.glob(ROOT+'/ph/phw*.json'): os.remove(f)
    bytag=collections.OrderedDict()
    for r in res: bytag.setdefault(r['code'].split('-')[1],[]).append(r)
    idx=json.load(open(ROOT+'/ph/index.json'))
    for k in [k for k in idx if k.startswith('phw')]: del idx[k]
    for tag,items in bytag.items():
        json.dump(items,open('%s/ph/%s.json'%(ROOT,tag),'w'),ensure_ascii=False,separators=(',',':'))
        lv=collections.Counter(i['lv'] for i in items);e=items[0]
        ent={'lv':{k:lv[k] for k in ('하','중','상') if lv[k]},'label':e['type'],'sub':e['sub'],'subname':e['subname'],'n':len(items),'hw':1,'hwn':len(items)}
        if e['set']=='essay': ent['set']='essay'
        idx[tag]=ent
    json.dump(idx,open(ROOT+'/ph/index.json','w'),ensure_ascii=False,separators=(',',':'))
    pre={'id':'22643736','subj':'ph','subject':'역학과 에너지','title':TITLE,'phrase':PHRASE,'pdf':'presets/ph-haewon-buildup.pdf','owner':'',
         'bank':'ph/phw*.json','bigunits':{'Ⅱ':'Ⅱ. 열과 에너지','Ⅲ':'Ⅲ. 탄성파와 소리'},'codes':[r['code'] for r in res],'ono':[r['ono'] for r in res],'pages':[]}
    json.dump(pre,open(ROOT+'/presets/ph-haewon-buildup.json','w'),ensure_ascii=False,indent=1)
