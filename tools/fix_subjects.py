# -*- coding: utf-8 -*-
"""710건 사례 DB 행위 주체(담당 부서/담당자/해당 직원) 1:1 맥락 교정 스크립트.

원칙
- 개인 비위(사적 유용·횡령·갑질·성비위·복무·겸직·이해충돌 등 개인 행위)  → '해당 직원'
- 개별 행정·계약·회계·특허·연구비 처리 실무(담당 업무 처리)              → '담당자'
- 부서 단위 제도 운영·심의·감독·조직적 결정                              → '담당 부서'
- 대량 일괄 치환 금지: 사건별로 주체를 지정하고 조사(은/는/이/가/을/를)를 자동 호응시킨다.
"""
import json
import re
import sys

TERM_DEFAULT = {
    '연구비': '해당 직원',
    '계약': '담당자',
    '기술료': '담당자',
    '복무·이해충돌': '해당 직원',
    '괴롭힘·성비위': '해당 직원',
    '적극행정': '담당자',
}

TERM_CASE = {}

# 계약: 부서 단위 조직적 결정·관리 책임 → 담당 부서 유지
for cid in ['CONTRACT-07', 'CONTRACT-12', 'CONTRACT-72', 'CONTRACT-97']:
    TERM_CASE[cid] = '담당 부서'

# 기술료: 개인(연구자) 행위 → 해당 직원
for cid in ['TECH-01', 'TECH-07', 'TECH-22', 'TECH-26', 'TECH-27', 'TECH-35', 'TECH-39',
            'TECH-41', 'TECH-43', 'TECH-44', 'TECH-47', 'TECH-50', 'TECH-51', 'TECH-58',
            'TECH-61', 'TECH-67', 'TECH-71', 'TECH-78', 'TECH-79', 'TECH-82', 'TECH-86',
            'TECH-88', 'TECH-93', 'TECH-96', 'TECH-99']:
    TERM_CASE[cid] = '해당 직원'

# 기술료: 부서 단위 특허 관리·심의 결정 → 담당 부서
for cid in ['TECH-02', 'TECH-12', 'TECH-17', 'TECH-31', 'TECH-32', 'TECH-37', 'TECH-42',
            'TECH-52', 'TECH-57', 'TECH-62', 'TECH-72', 'TECH-77', 'TECH-92', 'TECH-97',
            'TECH-102']:
    TERM_CASE[cid] = '담당 부서'

# 괴롭힘·성비위: 집단 행위
for cid in ['HR-04', 'HR-22', 'HR-43', 'HR-61', 'HR-93']:
    TERM_CASE[cid] = '해당 직원들'

# 사건 내 주체가 둘 이상인 경우
TERM_CASE['HR-149'] = '해당 부서장'
TERM_CASE['HR-160'] = '감사실'        # 감사실 직권 중징계 의결
TERM_CASE['CONTRACT-106'] = '담당 부서'  # 발주자(발주부서) 일방 거부·상주 강요
OCC_TERM = {
    ('HR-127', 'facts', 1): '담당 부서',
}

# 이미 역할이 명시된 표현은 보존
PROTECT_PREFIX = ['계약 ', '입고 ', '실제 입고 ', '서무 ', '민원 ', '발주부서 ', '계약부서 ', '핵심 실무']

PARTICLES = ['에게서', '에게', '에서', '으로부터', '으로', '부터', '보다', '라고', '라는', '이다',
             '은', '는', '이', '가', '을', '를', '의', '에', '로', '와', '과', '도', '만']


def has_jong(ch):
    return ('가' <= ch <= '힣') and (ord(ch) - 0xAC00) % 28 != 0


def josa(term, particle):
    jong = has_jong(term[-1])
    p = particle
    if p in ('은', '는'):
        p = '은' if jong else '는'
    elif p in ('이', '가'):
        p = '이' if jong else '가'
    elif p in ('을', '를'):
        p = '을' if jong else '를'
    elif p in ('과', '와'):
        p = '과' if jong else '와'
    elif p in ('으로', '로'):
        p = '으로' if jong else '로'
    return term + p


def term_for(cid, cat, field, idx):
    if (cid, field, idx) in OCC_TERM:
        return OCC_TERM[(cid, field, idx)]
    return TERM_CASE.get(cid, TERM_DEFAULT.get(cat, '담당자'))


def fix_quotes(text):
    def r1(m):
        return "'%s'라고 주장한" % m.group(1)

    text = re.sub(r"'([^']{2,60})'이라고 주장한", r1, text)

    def r2(m):
        q = m.group(1)
        p = '을' if has_jong(q[-1]) else '를'
        return "'%s'%s 문제" % (q, p)

    text = re.sub(r"'([^']{2,60})'을\(를\) 문제", r2, text)
    return text


def transform_case(c):
    cid, cat = c['id'], c['category']
    changes = []
    for field, val in list(c.items()):
        if not isinstance(val, str) or '담당' not in val:
            continue
        out, pos, idx = [], 0, 0
        for m in re.finditer(r'담당자|담당 ?부서', val):
            if any(val[max(0, m.start() - 8):m.start()].endswith(p) for p in PROTECT_PREFIX):
                continue
            cur = '담당 부서' if m.group().replace(' ', '') == '담당부서' else '담당자'
            idx += 1
            term = term_for(cid, cat, field, idx - 1)
            if term == cur:
                continue
            rest = val[m.end():]
            part = next((p for p in PARTICLES if rest.startswith(p)), '')
            new = josa(term, part) if part else term
            out.append(val[pos:m.start()])
            out.append(new)
            pos = m.end() + len(part)
            changes.append({'id': cid, 'field': field, 'term': term,
                            'before': val[max(0, m.start() - 45):m.end() + 30],
                            'after': val[max(0, m.start() - 45):m.start()] + new + val[pos:pos + 30]})
        if out:
            out.append(val[pos:])
            newval = ''.join(out)
            if field in ('facts', 'rationale', 'title', 'action'):
                newval = fix_quotes(newval)
            c[field] = newval
    return changes


def main():
    dry = '--apply' not in sys.argv
    cases = json.load(open('cases.json', encoding='utf-8'))
    all_changes = []
    for c in cases:
        all_changes += transform_case(c)
    for c in cases:
        for f, v in list(c.items()):
            if isinstance(v, str) and ('을(를)' in v or '이라고 주장한' in v):
                c[f] = fix_quotes(v)
    out_path = 'scratch_cases_new.json' if dry else 'cases.json'
    json.dump(cases, open(out_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(all_changes, open('tools/subject_changes.json', 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    from collections import Counter
    print('changed occurrences:', len(all_changes))
    print(Counter(ch['term'] for ch in all_changes))
    print(Counter(ch['field'] for ch in all_changes))
    print('wrote', out_path)


if __name__ == '__main__':
    main()
