# -*- coding: utf-8 -*-
"""행위 주체 교정 재검증 — 710건 전수.

1) 개인 비위 키워드가 있는데도 '담당 부서'가 변명·행위 주체로 남은 건
2) 개인 비위 사건인데 '담당자'가 변명 주체로 남은 건(계약·기술료·적극행정)
3) 조사 오류(직원가·부서이·을(를)·'이라고 주장한' 등)
"""
import json
import re

cases = json.load(open('cases.json', encoding='utf-8'))
KW = ['사적 이용', '개인 취미', '음주', '성비위', '성희롱', '성추행', '갑질', '무단결근', '겸직',
      '허위 출장', '사적 수취', '사적 유용', '횡령', '유용', '편취', '개인 명의', '개인 이익',
      '사적 이익', '사적 사용', '사적 심부름', '무단 반출', '리베이트', '차명', '사생활 유포']


def texts(c):
    return [(f, v) for f, v in c.items() if isinstance(v, str)]


fail = 0
a = [c['id'] for c in cases
     if any(k in c['title'] for k in KW) and '담당 부서' in c['facts']]
print(f'[1] 개인 비위 + 담당 부서 잔존: {len(a)}건', a)
fail += len(a)

b = [c['id'] for c in cases
     if c['category'] in ('계약', '기술료', '적극행정')
     and any(k in c['title'] for k in KW)
     and re.search(r'담당자는|담당자가 내세운|담당자의 설명', c['facts'])]
print(f'[2] 개인 비위 + 담당자(변명) 잔존: {len(b)}건', b)
fail += len(b)

jo = {'직원가': r'해당 직원가', '부서이': r'담당 부서이[^ ]', '담당자이': r'담당자이[^ ]',
      '부서은': r'담당 부서은', '담당자은': r'담당자은', '을(를)': r'을\(를\)',
      "'이라고'": r"'이라고 주장한", '직원이은': r'해당 직원이은'}
for name, pat in jo.items():
    hits = [(c['id'], f) for c in cases for f, v in texts(c) if re.search(pat, v)]
    print(f'[3] 조사·어형 오류 {name}: {len(hits)}건', hits[:3])
    fail += len(hits)

print('\n총 지적:', fail, '건')
