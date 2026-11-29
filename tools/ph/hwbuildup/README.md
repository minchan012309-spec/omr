# 해원고 역학과 에너지 빌드업(학습지 2264-3736) 생성기

학교에서 받은 한글(HWP) 문제지 4개 — 수준별 평가 Ⅱ · Ⅲ단원(하 · 중 · 상), 형성 평가 Ⅱ · Ⅲ단원 —에서
**열역학 제1법칙(Ⅱ-3)부터 정상파(Ⅲ-5)까지 168문항**을 하 · 중 · 상, 형성 평가 구분 없이 소단원 순서대로 다시 모아
`tools/me/buildup/build.py`(미적분 I 서바이벌 모의평가 양식)로 PDF 를 만든다.

| 단계 | 명령 | 결과 |
|---|---|---|
| 1. 문항 만들기 | `HW_F2=… HW_F3=… HW_S2=… HW_S3=… python3 tools/ph/hwbuildup/make_bank.py` | `ph/phw*.json`(문항), `ph/index.json`(phw 항목), `fig/phhw/*.png`(그림), `presets/ph-haewon-buildup.json` |
| 2. PDF 만들기 | `python3 tools/me/buildup/build.py --fonts <글꼴 폴더> --out <출력 폴더> --preset presets/ph-haewon-buildup.json` | `<출력 폴더>/buildup.pdf`, `layout.json` |
| 3. 쪽 목록 · PDF 반영 | `python3 tools/ph/hwbuildup/finalize.py <출력 폴더>` | 프리셋의 `pages`(쪽 ↔ 문항), `presets/ph-haewon-buildup.pdf` |

- `HW_F2` 수준별 Ⅱ, `HW_F3` 수준별 Ⅲ, `HW_S2` 형성 Ⅱ, `HW_S3` 형성 Ⅲ 는 HWP 파일 경로. HWP 원본은 저장소에 두지 않는다.
- 글꼴 폴더에는 ShinMyeongjo.ttf · KoPubWorldBold.ttf · KoPubDotumMedium.ttf · HYHWPEQ.ttf · latinmodern-math.otf 가 있어야 한다(`tools/me/buildup/build.py` 설명과 같음, 글꼴은 저장소에 두지 않음).
- 필요한 파이썬 꾸러미: `olefile` `Pillow` `beautifulsoup4` `fonttools`, XeLaTeX(`texlive-xetex` `texlive-latex-extra`).

## 변환 규칙

- **HWP 해석**(`hwp2.py` · `items.py`): HWP 5 의 레코드를 직접 읽어 문단 · 표 · 글상자 · 수식 · 그림을 얻는다. 한 단 / 두 단 배치용 표는 풀어서 읽는 순서로 편다.
- **수식**(`eq2mml.py`): 한글 수식 스크립트(`{1} over {2}`, `rm kJ`, `omega` …)를 MathML 로 바꿔 문제은행 형식(`<math>`)으로 넣는다. PDF 에서는 `conv.py` 가 HYHWPEQ / Latin Modern Math 수식으로 조판한다.
- **그림**(`convert.py`): 문서에 들어 있는 그림을 그대로 꺼내 PNG 로 저장한다(HWP 의 잘라내기 영역 적용). (가) (나) 이름표는 그림 아래에 새겨 넣고, 한 그림 파일을 잘라 쓴 선지 그림도 선지마다 따로 만든다.
- **문항 나누기**(`raw.py`): 번호가 `앞 번호 + 1` 인 줄만 새 문항으로 본다(다른 문서에서 딸려 온 `024.` 같은 줄은 버림). `[145~147]` 처럼 묶음 문제는 공통 지문 · 그림을 묶음의 각 문항에 넣는다. 수준별 평가는 소단원 표시가 없어 번호 범위로 소단원을 정했다(`make_bank.py` 의 `RANGES2` · `RANGES3`).
- **정답 · 해설**: 문서 뒤쪽 「정답 및 해설」의 빠른 정답과 해설을 번호로 맞춰 붙인다. 서술형은 「해설 참조」를 원문 그대로 둔다.
- **배열**: 소단원 순서(Ⅱ-3 → Ⅲ-5) → 수준별 평가(번호순) → 형성 평가. 5지선다는 태그 `phw3`~`phw10`, 서술형은 `phw3e`~`phw10e`.
