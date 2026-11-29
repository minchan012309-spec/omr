# -*- coding: utf-8 -*-
"""PDF 를 만든 뒤(build.py 가 --out 폴더에 layout.json · buildup.pdf 를 남김) 쪽 ↔ 문항 목록을 프리셋에 채우고 PDF 를 presets/ 에 둔다.
   python3 tools/ph/hwbuildup/finalize.py <build.py 출력 폴더>"""
import json,shutil,sys,os
HERE=os.path.dirname(os.path.abspath(__file__));R=os.path.abspath(os.path.join(HERE,'..','..','..'));S=sys.argv[1]
p=json.load(open(R+'/presets/ph-haewon-buildup.json'));l=json.load(open(S+'/layout.json'));codes=p['codes']
p['pages']=[[codes[i-1] for i in l['pages'][str(k)]] for k in range(1,l['problem_pages']+1)]
assert [c for a in p['pages'] for c in a]==codes
json.dump(p,open(R+'/presets/ph-haewon-buildup.json','w'),ensure_ascii=False,indent=1)
shutil.copy(S+'/buildup.pdf',R+'/presets/ph-haewon-buildup.pdf')
print('쪽',len(p['pages']),'문항',len(codes))
