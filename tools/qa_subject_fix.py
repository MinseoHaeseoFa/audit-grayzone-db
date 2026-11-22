# -*- coding: utf-8 -*-
"""감사 그레이존 DB 행위 주체 교정 — 로컬/원격 실화면 QA.

- 콘솔 에러(pageerror/console.error) 수집
- 가로 오버플로우(documentElement.scrollWidth - clientWidth) 측정
- 검색 → 카드 클릭 → 모달 본문에 '해당 직원' 반영 확인 + 스크린샷
"""
import asyncio
import json
import pathlib
import sys

from playwright.async_api import async_playwright

OUT = pathlib.Path('/workspace/downloads/grayzone-subject-qa')
OUT.mkdir(parents=True, exist_ok=True)

CASES = ['ETHICS-32', 'HR-07', 'CONTRACT-02', 'TECH-87']


async def run(url, tag, viewport, is_mobile=False):
    result = {'url': url, 'tag': tag, 'console_errors': [], 'page_errors': [],
              'overflow_px': None, 'shots': [], 'modal_checks': []}
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport=viewport,
                                        is_mobile=is_mobile,
                                        has_touch=is_mobile,
                                        device_scale_factor=2 if is_mobile else 1)
        page = await ctx.new_page()
        page.on('console', lambda m: result['console_errors'].append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: result['page_errors'].append(str(e)))
        await page.goto(url, wait_until='networkidle')
        await page.wait_for_selector('#cardContainer > div', timeout=30000)
        await page.wait_for_timeout(1200)

        result['card_count'] = await page.locator('#cardContainer > div').count()
        result['overflow_px'] = await page.evaluate(
            "() => document.documentElement.scrollWidth - document.documentElement.clientWidth")

        await page.screenshot(path=str(OUT / f'{tag}-01-list.png'), full_page=False)

        for cid in CASES:
            inp = page.locator('#searchInput')
            await inp.fill('')
            await inp.fill(cid)
            await page.wait_for_timeout(900)
            card = page.locator('#cardContainer > div').first
            n = await page.locator('#cardContainer > div').count()
            if n == 0:
                result['modal_checks'].append({'id': cid, 'found': False})
                continue
            await card.click()
            await page.wait_for_timeout(900)
            facts = await page.locator('#modalFacts').inner_text()
            title = await page.locator('#modalTitle').inner_text()
            ov = await page.evaluate(
                "() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check = {'id': cid, 'found': True, 'title': title,
                     'facts_head': facts[:120],
                     'has_해당직원': '해당 직원' in facts,
                     'has_담당부서': '담당 부서' in facts,
                     'modal_overflow_px': ov}
            result['modal_checks'].append(check)
            if cid == 'ETHICS-32':
                shot = OUT / f'{tag}-02-modal-ETHICS-32.png'
                await page.screenshot(path=str(shot))
                result['shots'].append(str(shot))
            # 모달 닫기
            await page.keyboard.press('Escape')
            await page.wait_for_timeout(400)

        result['overflow_after_px'] = await page.evaluate(
            "() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        await browser.close()
    return result


async def main():
    url = sys.argv[1]
    tag = sys.argv[2]
    res = []
    res.append(await run(url, f'{tag}-pc', {'width': 1440, 'height': 900}))
    res.append(await run(url, f'{tag}-mobile', {'width': 390, 'height': 844}, is_mobile=True))
    print(json.dumps(res, ensure_ascii=False, indent=1))


asyncio.run(main())
