# -*- coding: utf-8 -*-
"""cases.json을 index.html 내 initialCases 배열로 동기화한다(포맷 동일: indent=1)."""
import json

cases = json.load(open('cases.json', encoding='utf-8'))
block = json.dumps(cases, ensure_ascii=False, indent=1)

s = open('index.html', encoding='utf-8').read()
marker = 'const initialCases = '
start = s.index(marker) + len(marker)
dec = json.JSONDecoder()
obj, end = dec.raw_decode(s[start:])
assert len(obj) == len(cases), (len(obj), len(cases))
new = s[:start] + block + s[start + end:]
open('index.html', 'w', encoding='utf-8').write(new)

# 재검증
s2 = open('index.html', encoding='utf-8').read()
start2 = s2.index(marker) + len(marker)
obj2, _ = dec.raw_decode(s2[start2:])
print('index.html 동기화 완료:', len(obj2), '건 / cases.json 일치:', obj2 == cases)
