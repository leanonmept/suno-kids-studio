import json, subprocess, time, sys
from playwright.sync_api import sync_playwright

PORT = 8899
ROOT = 'work/suno-kids-studio'
results = []
puts = []


def ok(name, cond, extra=''):
    results.append((bool(cond), name, extra))
    print(('PASS ' if cond else 'FAIL ') + name + ((' · ' + str(extra)) if extra else ''))


srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)


def handler(route):
    req = route.request
    if req.method == 'PUT':
        try:
            puts.append(json.loads(req.post_data or '{}'))
        except Exception:
            pass
    route.abort()


try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True, locale='ko-KR',
                            permissions=['clipboard-read', 'clipboard-write'])
        ctx.route('**://suno-studio-sync.dudghks1210.workers.dev/**', handler)
        pg = ctx.new_page()
        errs = []
        pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append('pageerror:' + str(e)))
        pg.goto(f'http://127.0.0.1:{PORT}/index.html', wait_until='load')
        pg.wait_for_timeout(1500)

        # 1. 브랜딩·보드
        ok('제목 수노 스튜디오', pg.locator('.brand-text h1').inner_text() == '수노 스튜디오')
        ok('부제 멀티영상', '멀티영상' in pg.locator('.brand-text p').inner_text(), pg.locator('.brand-text p').inner_text())
        ok('doc title', '수노 스튜디오' in pg.title(), pg.title())
        cards = pg.locator('.song-card')
        ok('보드 3곡', cards.count() == 3, cards.count())
        ok('첫 곡 치카치카', pg.locator('.sc-title').first.inner_text() == '치카치카 양치송')
        ok('Flow 요청 버튼', '🎬 Flow 영상 요청' in pg.locator('#song-list').inner_text())

        # 2. 상세 ③ 멀티 장면
        pg.locator('.song-card').first.click()
        pg.wait_for_timeout(400)
        pg.locator('.step-tab[data-step="2"]').click()
        pg.wait_for_timeout(500)
        ok('Anchor 캐릭터 입력', pg.locator('#v-character').input_value() == 'a cute smiling baby tooth character')
        ok('Anchor 배경 입력', pg.locator('#v-scene').input_value() == 'in a sunny bathroom')
        segs = pg.locator('#scene-count-seg button')
        ok('장면 수 세그먼트 5개', segs.count() == 5, segs.count())
        ok('기본 5컷 선택', 'on' in (segs.nth(4).get_attribute('class') or ''))
        ok('장면 카드 5개', pg.locator('#scene-list .scene').count() == 5, pg.locator('#scene-list .scene').count())
        labels = [pg.locator('#scene-list .scene').nth(i).locator('.scene-label').input_value() for i in range(5)]
        ok('장면 이름 도입·1절·후렴·브리지·엔딩', labels == ['도입', '1절', '후렴', '브리지', '엔딩'], labels)
        p0 = pg.locator('#scene-prompt-0').inner_text()
        ok('장면1 프롬프트에 Anchor 포함', 'A cute smiling baby tooth character' in p0 and 'in a sunny bathroom' in p0, p0)
        ok('장면1 동작', 'waving hello and bouncing lightly' in p0)
        ok('연속성 문구', 'Same character, same background and lighting' in p0)
        p4 = pg.locator('#scene-prompt-4').inner_text()
        ok('장면5 프롬프트에도 같은 Anchor', 'A cute smiling baby tooth character' in p4 and 'smiling brightly' in p4, p4)
        ok('장면별 프롬프트 블록 5개', pg.locator('#video-prompts .prompt-block').count() == 5)
        ok('전체 복사 버튼 보임', pg.locator('#copy-scenes-btn').is_visible())
        ok('단일 복사 숨김', not pg.locator('#copy-video-btn').is_visible())

        # 장면 동작 수정 → 저장 반영
        first_motion = pg.locator('#scene-list .scene').first.locator('[data-sf="motion"]')
        first_motion.fill('smiling and waving both hands')
        pg.wait_for_timeout(500)
        ok('수정한 동작이 프롬프트에', 'smiling and waving both hands' in pg.locator('#scene-prompt-0').inner_text())
        ok('수정 저장됨', pg.evaluate(
            "JSON.parse(localStorage.getItem('suno-kids-studio-v1')).songs.find(s=>s.id==='s-chika').video.scenes[0].motion") == 'smiling and waving both hands')

        # 장면 수 줄이기 3 → 1 → 5
        pg.locator('#scene-count-seg button[data-scene-count="3"]').click()
        pg.wait_for_timeout(500)
        ok('3컷 → 카드 3개', pg.locator('#scene-list .scene').count() == 3)
        ok('3컷 라벨', [pg.locator('#scene-list .scene').nth(i).locator('.scene-label').input_value() for i in range(3)] == ['도입', '후렴', '엔딩'])
        ok('3컷 → 프롬프트 3개', len(pg.evaluate("JSON.parse(localStorage.getItem('suno-kids-studio-v1')).songs.find(s=>s.id==='s-chika').video.prompts")) == 3)
        pg.locator('#scene-count-seg button[data-scene-count="1"]').click()
        pg.wait_for_timeout(400)
        ok('1컷 → 카드 1개', pg.locator('#scene-list .scene').count() == 1)
        ok('1컷 → 프롬프트 1개', pg.evaluate("JSON.parse(localStorage.getItem('suno-kids-studio-v1')).songs.find(s=>s.id==='s-chika').video.prompts.length") == 1)
        pg.locator('#scene-count-seg button[data-scene-count="5"]').click()
        pg.wait_for_timeout(400)
        ok('5컷 복귀', pg.locator('#scene-list .scene').count() == 5)
        ok('줄였던 장면 내용 보존', pg.locator('#scene-list .scene').nth(1).locator('[data-sf="motion"]').input_value() == 'brushing upper and lower teeth with a big toothbrush', pg.locator('#scene-list .scene').nth(1).locator('[data-sf="motion"]').input_value())

        # 3. 프리셋(다장르)
        pg.locator('.step-tab[data-step="1"]').click()
        pg.wait_for_timeout(400)
        presets = pg.locator('#preset-grid .preset')
        ok('프리셋 10종', presets.count() == 10, presets.count())
        names = [presets.nth(i).locator('b').inner_text() for i in range(presets.count())]
        ok('첫 프리셋 유아 율동곡', names[0] == '핑크퐁·뽀로로 유아 율동곡', names)
        for need in ['한국어 발라드', '어쿠스틱 포크', '시티팝', '로파이·카페 BGM', 'CCM·묵상 찬양']:
            ok('프리셋 있음: ' + need, need in names, names)
        expect = 'Korean toddler action song, nursery rhyme, cute childlike vocal, kids choir, marimba, glockenspiel, toy piano, bouncy tuba bass, hand claps, cartoon sfx, 118 BPM, simple repetitive melody, clean Korean pronunciation'
        ok('유아 율동곡 프롬프트 일치', pg.locator('#style-prompt').inner_text() == expect)
        ok('215자 표시', '215' in pg.locator('#style-count').inner_text(), pg.locator('#style-count').inner_text())

        idx = names.index('한국어 발라드')
        presets.nth(idx).click()
        pg.wait_for_timeout(400)
        ballad = pg.locator('#style-prompt').inner_text()
        ok('발라드 프롬프트', ballad.startswith('Korean ballad') and 'kids' not in ballad.lower(), ballad)
        ok('발라드 BPM 72', pg.locator('#bpm-val').inner_text() == '72')
        idx = names.index('CCM·묵상 찬양')
        presets.nth(idx).click()
        pg.wait_for_timeout(400)
        ccm = pg.locator('#style-prompt').inner_text()
        ok('CCM 프롬프트', 'CCM worship' in ccm, ccm)
        presets.nth(0).click()
        pg.wait_for_timeout(400)
        ok('유아 프리셋 복귀', pg.locator('#style-prompt').inner_text() == expect)

        # 4. Flow 요청 → PUT에 5장면 모두
        puts.clear()
        pg.locator('.step-tab[data-step="0"]').click()
        pg.wait_for_timeout(300)
        pg.locator('#auto-row [data-flow]').click()
        pg.wait_for_timeout(1500)
        ok('Flow 대기 pill', '🎬 Flow 대기' in pg.locator('#auto-row').inner_text())
        song = None
        for body in puts:
            for s in body.get('songs', []):
                if s.get('id') == 's-chika':
                    song = s
        ok('PUT에 곡 포함', song is not None, len(puts))
        if song:
            ok('PUT 장면 5개', len((song.get('video') or {}).get('scenes') or []) == 5)
            ok('PUT 장면 프롬프트 5개', len((song.get('video') or {}).get('prompts') or []) == 5)
            ok('PUT flowStatus queued', song.get('flowStatus') == 'queued')

        # 원복
        pg.locator('#auto-row [data-flow-cancel]').click()
        pg.wait_for_timeout(600)
        ok('Flow 대기 원복', '🎬 Flow 대기' not in pg.locator('#auto-row').inner_text())

        # 5. 서버가 flow 완료를 알려오면 링크 표시 (가짜 응답)
        db = pg.evaluate("JSON.parse(localStorage.getItem('suno-kids-studio-v1'))")
        srv_song = dict(db['songs'][0])
        srv_song['flowStatus'] = 'generated'
        srv_song['flowUrls'] = ['https://flow.example/clip1', 'https://flow.example/clip2', 'https://flow.example/clip3', 'https://flow.example/clip4', 'https://flow.example/clip5']
        srv_song['updatedAt'] = 9999999999999

        def handler2(route):
            req = route.request
            if req.method == 'PUT':
                route.fulfill(status=200, content_type='application/json', body='{"ok":true}')
                return
            route.fulfill(status=200, content_type='application/json', body=json.dumps(
                {'songs': [srv_song], 'meta': db['meta'], 'updatedAt': '2026-12-02T00:00:00Z'}))
        ctx.unroute('**://suno-studio-sync.dudghks1210.workers.dev/**')
        ctx.route('**://suno-studio-sync.dudghks1210.workers.dev/**', handler2)
        pg.reload(wait_until='load')
        pg.wait_for_timeout(2000)
        board = pg.locator('#song-list').inner_text()
        ok('Flow 완료 배지', '🎬 Flow 완료' in board, board[:120])
        ok('Flow에서 보기 링크', pg.locator('.song-card a.flow-link').count() >= 1)
        pg.locator('.song-card').first.click()
        pg.wait_for_timeout(400)
        pg.locator('.step-tab[data-step="2"]').click()
        pg.wait_for_timeout(500)
        ok('장면별 클립 링크', pg.locator('#scene-list .scene-link').count() == 5, pg.locator('#scene-list .scene-link').count())

        # 6. 클립보드 (장면 전체 복사)
        pg.locator('#copy-scenes-btn').click()
        pg.wait_for_timeout(700)
        clip = pg.evaluate("navigator.clipboard.readText()")
        ok('전체 복사 5장면', clip.count('장면 ') >= 5 and 'A cute smiling baby tooth character' in clip, clip[:80])

        # 7. 캐시·레이아웃
        sw = pg.evaluate("""async () => ({regs:(await navigator.serviceWorker.getRegistrations()).length, keys: await caches.keys()})""")
        ok('서비스워커', sw['regs'] >= 1, sw)
        ok('캐시 v3', 'suno-kids-studio-v3' in sw['keys'], sw['keys'])
        overflow = pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        ok('가로 넘침 없음', overflow <= 0, overflow)
        ok('콘솔/페이지 오류 0', len([e for e in errs if 'ERR_FAILED' not in e and 'ERR_ABORTED' not in e]) == 0, errs[:6])

        pg.locator('#btn-back').click()
        pg.wait_for_timeout(500)
        pg.screenshot(path='downloads/suno-studio-verify/local_v3_board.png', full_page=True)
        pg.locator('.song-card').first.click()
        pg.wait_for_timeout(400)
        pg.locator('.step-tab[data-step="2"]').click()
        pg.wait_for_timeout(600)
        pg.screenshot(path='downloads/suno-studio-verify/local_v3_scenes.png', full_page=True)
        b.close()
finally:
    srv.terminate()

print()
print(f"{sum(1 for r in results if r[0])}/{len(results)} passed")
for okk, name, extra in results:
    if not okk:
        print('FAILED:', name, extra)
