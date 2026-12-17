"""Run after pip install playwright and python -m playwright install chromium."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROME_PATH') or None)
    p=b.new_page()
    p.goto(Path(__file__).with_name('RivalMind.html').resolve().as_uri())
    def month(j):
        p.locator('#steps button').nth(j).click()
    def check(state):
        assert p.inner_text('#status')==state
    for j,state in enumerate(['Forecast','Contrary evidence','Monitoring','Forecast','Forecast','Launch observed']):
        month(j)
        check(state)
        assert p.locator('.ev').count()==j+1
    p.click('#journal')
    assert all(k in p.inner_text('#history') for k in ('Confirmed','Incorrect','Unresolved'))
    p.click('#watch')
    month(2)
    p.click('#memory')
    check('Forecast')
    p.click('#memory')
    check('Monitoring')
    p.click('#add')
    p.select_option('#kind','beta')
    p.fill('#note','Test beta')
    p.fill('#src','Mock release notes')
    p.click('#form .primary')
    check('Forecast')
    p.reload()
    check('Forecast')
    assert 'Test beta' in p.inner_text('#feed')
    month(0)
    assert 'Test beta' not in p.inner_text('#feed')
    with p.expect_download() as d:
        p.click('#export')
    assert 'Test beta' not in d.value.path().read_text()
    month(2)
    p.click('.ev button')
    check('Monitoring')
    p.select_option('#company','QuillPeak')
    assert 'VelaGate' not in p.inner_text('#feed')
    p.set_viewport_size({'width':390,'height':844})
    assert p.evaluate('document.body.scrollWidth')<=390
    print('Replay, memory toggle, outcome log, input, persistence, date cutoff, export, removal, second company and mobile width passed.')
    b.close()
