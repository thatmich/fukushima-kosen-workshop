"""Optional end-to-end rehearsal. Needs build dependencies, Playwright, and Chrome.

Uses an isolated temporary database, an actual HTTP server, and the served notebook.
Screenshots go to /tmp/kosen-site-check. Does not change the real workshop session.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import requests
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        private = Path(tmp)
        for name in ('benchmark.json', 'hidden.zip'):
            shutil.copyfile(ROOT/'private'/name, private/name)
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        origin = f'http://127.0.0.1:{port}'
        token = 'temporary-browser-test-password'
        env = {**os.environ, 'WORKSHOP_PRIVATE_DIR':tmp, 'WORKSHOP_ADMIN_TOKEN':token, 'PUBLIC_URL':origin}
        with (private/'server.log').open('w') as log:
            process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'server.app:create_app', '--factory',
                                        '--host','127.0.0.1','--port',str(port)], cwd=ROOT, env=env, stdout=log, stderr=log)
            try:
                for _ in range(100):
                    try:
                        if requests.get(origin+'/healthz', timeout=1).ok:
                            break
                    except requests.RequestException:
                        pass
                    time.sleep(.1)
                else:
                    raise RuntimeError((private/'server.log').read_text())
                rehearse(origin, token)
            finally:
                process.terminate()
                process.wait(timeout=10)


def check_language(page):
    """Japanese is the default; the picker retranslates the page and the choice persists."""
    assert page.evaluate('document.documentElement.lang') == 'ja'
    assert page.locator('h1').inner_text() == '写真から炎を見つける', page.locator('h1').inner_text()
    assert page.locator('[name=name]').get_attribute('placeholder') == '例：ゆうき'
    page.locator('#language-select').select_option('en')
    assert page.locator('h1').inner_text() == 'Detect fire in photographs', page.locator('h1').inner_text()
    assert page.locator('[name=name]').get_attribute('placeholder') == 'e.g. Yuki'
    page.reload()
    page.wait_for_function('() => document.getElementById("language-select").value === "en"')
    page.locator('#language-select').select_option('ja')
    assert page.locator('h1').inner_text() == '写真から炎を見つける'


def rehearse(origin, token):
    output = Path('/tmp/kosen-site-check'); output.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'), headless=True)
        context = browser.new_context(viewport={'width':1440,'height':1050}, accept_downloads=True)
        student = context.new_page(); errors = []
        student.on('pageerror', lambda error: errors.append(str(error)))
        student.goto(origin)
        check_language(student)
        student.locator('[name=name]').fill('Solo Student')
        student.locator('[name=team]').fill('Flame Finders')
        student.locator('#join-form button').click()
        student.locator('#identity').wait_for(state='visible')
        identity = student.evaluate('JSON.parse(localStorage.getItem("fire-workshop-identity"))')
        with student.expect_download() as download:
            student.locator('a.download').click()
        book = json.loads(Path(download.value.path()).read_text())
        admin = context.new_page()
        admin.on('pageerror', lambda error: errors.append(str(error)))
        admin.goto(origin+'/admin')
        admin.locator('#password').fill(token)
        admin.locator('#login-form button').click()
        admin.locator('#controls').wait_for(state='visible')
        admin.locator('#short-test').click()
        admin.locator('#hidden-minutes').fill('0.05')
        admin.locator('#start').click()
        admin.wait_for_function('() => document.getElementById("phase").textContent === "公開画像で採点中"')
        namespace = {}
        previous_bundle = os.environ.pop('WORKSHOP_BUNDLE', None)
        try:
            started = time.perf_counter()
            with contextlib.redirect_stdout(io.StringIO()):
                for cell in book['cells']:
                    if cell['cell_type']=='code':
                        exec(compile(''.join(cell['source']), 'downloaded-notebook', 'exec'), namespace)
                namespace.update(NAME=identity['name'], TEAM=identity['team'], STUDENT_CODE=identity['student_code'])
                visible = namespace['submit'](identity['name'], identity['team'])
            assert abs(visible['score']-61.1111111)<1e-5, visible
            print(f"Downloaded notebook ran all cells and submitted over HTTP in {time.perf_counter()-started:.2f}s; visible {visible['score']:.1f}.")
            student.locator('#individual-tab').click(); student.locator('#refresh').click()
            student.wait_for_function('() => document.getElementById("board-body").textContent.includes("61.1")')
            student.screenshot(path=str(output/'student-desktop.png'), full_page=True)
            student.set_viewport_size({'width':390,'height':844})
            assert student.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile horizontal overflow'
            student.screenshot(path=str(output/'student-mobile.png'), full_page=True)
            admin.screenshot(path=str(output/'instructor.png'), full_page=True)
            admin.locator('#reveal').click()
            admin.wait_for_function('() => document.getElementById("phase").textContent === "未公開画像で採点中"')
            with contextlib.redirect_stdout(io.StringIO()):
                namespace['use_hidden_set']()
                receipt = namespace['submit'](identity['name'], identity['team'])
            assert 'score' not in receipt and receipt['accepted']
            admin.locator('#finalize').wait_for(state='visible')
            admin.wait_for_function('() => !document.getElementById("finalize").disabled', timeout=12000)
            admin.locator('#finalize').click()
            admin.wait_for_function('() => document.getElementById("phase").textContent === "最終結果"')
            student.locator('#refresh').click()
            student.wait_for_function('() => document.getElementById("board-body").textContent.includes("46.7")')
            assert requests.get(origin+'/api/leaderboard').json()['teams'][0]['score']==0
            with admin.expect_download() as export:
                admin.locator('#export').click()
            assert len(Path(export.value.path()).read_text().splitlines())==3
            student.set_viewport_size({'width':1440,'height':900})
            student.goto(origin+'/?view=board')
            student.locator('#individual-tab').click()
            student.wait_for_function('() => document.getElementById("board-body").textContent.includes("46.7")')
            student.screenshot(path=str(output/'projector-final.png'), full_page=True)
            assert not errors, errors
            print('Browser registration, instructor login/start/reveal/finalize, notebook submission, hidden-only final board, solo median, CSV export, mobile layout, Japanese default and language toggle: PASS.')
            print(f'Screenshots: {output}')
        finally:
            if previous_bundle is not None:
                os.environ['WORKSHOP_BUNDLE']=previous_bundle
            browser.close()


if __name__=='__main__':
    main()
