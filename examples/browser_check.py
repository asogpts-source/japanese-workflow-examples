"""Check browser UI prerequisites. No sign-in, uploads or changes to live sites."""
import argparse
import json
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, Error

TARGETS = {
    "studio": ("https://studio.youtube.com/", "studio.youtube.com", r"作成|^create$|動画をアップロード|upload videos"),
    "note": ("https://note.com/dashboard", "note.com", r"投稿|新規投稿"),
    "qiita": ("https://qiita.com/drafts", "qiita.com", r"記事を投稿|記事を書く|投稿する|新規作成"),
}

def inspect(page, service):
    url, host, name = TARGETS[service]
    try:
        resp = page.goto(url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(3500)
        final = urlsplit(page.url)
        status = resp.status if resp else None
        result = {"service": service, "http": status}
        if final.hostname in {"accounts.google.com", "accounts.youtube.com"} or re.search(
            r"/(login|signin|sessions/new|auth/signin)(/|$)", final.path, re.I
        ):
            return dict(result, state="login_required")
        if final.hostname != host or status is None or status >= 400:
            return dict(result, state="unavailable")
        login = page.get_by_text(re.compile(r"^(ログイン|sign in|ログインする)$", re.I))
        markers = page.get_by_role("button", name=re.compile(name, re.I)).or_(
            page.get_by_role("link", name=re.compile(name, re.I)))
        visible = lambda loc: sum(el.is_visible() for el in loc.all())
        if visible(login) or visible(page.locator('input[type=password]')):
            return dict(result, state="login_required")
        count = visible(markers)
        return dict(result, state="control_visible" if count else "unverified",
                    visible_controls=count, file_inputs=page.locator('input[type=file]').count())
    except Error as exc:
        return {"service": service, "state": "browser_error", "kind":type(exc).__name__}

def offline_test(page, media):
    # about:blank and no remote content. Confirm the real file chooser and text fields work.
    page.set_content("""<label>動画<input type=file accept="video/mp4"></label>
        <label>タイトル<input id=t></label><label>説明<textarea></textarea></label>
        <button onclick="document.querySelector('output').textContent=document.querySelector('textarea').value">保存</button><output></output>""")
    with page.expect_file_chooser() as pending:
        page.locator('input[type=file]').click()
    pending.value.set_files(media)
    assert page.locator('input[type=file]').evaluate("(el)=>el.files[0].size")==media.stat().st_size
    page.get_by_label("タイトル").fill("架空の練習用動画")
    for text in ["初版", "追記後"]:
        page.get_by_label("説明").fill(text)
        page.get_by_role("button",name="保存").click()
        assert page.locator("output").inner_text()==text
    print("OFFLINE_ONLY file_chooser and edit OK", media.stat().st_size)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--media",type=Path)
    ap.add_argument("--channel",choices=["chrome","msedge"])
    args = ap.parse_args()
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as td:
        browser = pw.chromium.launch(channel=args.channel,headless=True)
        media = args.media or Path(td)/"fixture.mp4"
        if args.media is None:
            media.write_bytes(b"file selection fixture only")
        tab = browser.new_page()
        offline_test(tab,media)
        tab.close()
        for site in TARGETS:
            tab = browser.new_page(locale="ja-JP")
            print(json.dumps(inspect(tab,site)))
            tab.close()
        browser.close()
