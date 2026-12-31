"""用 Mac 上真正的 Safari 檢查「放鬆一下」的離線存檔。
做法：本機開一個小伺服器 → Safari 打開 → 等存檔完成 → 關掉伺服器（等於斷網）→ 重新打開。
注意：這只能檢查 Safari 分頁，檢查不了 iPhone「加到主畫面」那一步。"""
import os, subprocess, sys, time
from selenium import webdriver

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8780
URL = f'http://localhost:{PORT}/'
ok = True


def check(name, cond, info=''):
    global ok
    ok = ok and bool(cond)
    print(('✔ ' if cond else '✘ ') + name + ('：' + str(info) if info != '' else ''), flush=True)


def serve():
    p = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    return p


STATE = """
const done = arguments[arguments.length - 1];
(async () => {
  try {
    const reg = await navigator.serviceWorker.getRegistration();
    const ks = await caches.keys();
    let n = 0;
    for (const k of ks) n += (await (await caches.open(k)).keys()).length;
    const m = document.documentElement.innerHTML.match(/const VER='([^']+)'/);
    done({active: !!(reg && reg.active), keys: ks, files: n, ver: m ? m[1] : '?', tip: document.getElementById('off').textContent,
          ctrl: !!navigator.serviceWorker.controller});
  } catch (e) { done({error: String(e)}); }
})();
"""


def state(d):
    return d.execute_async_script(STATE)


def wait_files(d, want, secs):
    s = {}
    for _ in range(secs * 2):
        s = state(d)
        if s.get('files', 0) >= want and s.get('active'):
            break
        time.sleep(0.5)
    return s


need = 0
with open(os.path.join(ROOT, 'sw.js'), encoding='utf8') as f:
    src = f.read()
need = src.split('const FILES')[1].split(']')[0].count("'./")
print('清單上要存的檔案數：', need, flush=True)

srv = serve()
d = webdriver.Safari()
d.set_script_timeout(30)
try:
    caps = d.capabilities
    print('瀏覽器：', caps.get('browserName'), caps.get('browserVersion'), '｜系統：', caps.get('platformName'), flush=True)

    # 一、全新安裝
    d.get(URL)
    s = wait_files(d, need, 60)
    check('一、全新安裝後存檔完成', s.get('files') == need and s.get('active'), s)

    # 二、斷網（關掉伺服器）後重新打開
    srv.terminate(); srv.wait()
    time.sleep(1)
    try:
        d.get(URL)
        time.sleep(6)
        title = d.execute_script("return (document.querySelector('h1')||{}).textContent||''")
        d.execute_script("document.getElementById('mOpen').click()")
        time.sleep(0.5)
        games = d.execute_script("return document.querySelectorAll('#mGrid .mg').length")
        snd = d.execute_async_script("const done=arguments[arguments.length-1];fetch('snd/paper.mp3').then(r=>r.arrayBuffer()).then(b=>done(b.byteLength)).catch(e=>done('失敗 '+e))")
        tip = d.execute_script("return document.getElementById('off').textContent")
        check('二、斷網後打得開', title == '放鬆一下', title)
        check('二、斷網後遊戲都在', games == 21, games)
        check('二、斷網後聲音檔取得到', isinstance(snd, int) and snd > 1000, snd)
        print('   斷網時的提示：', tip, flush=True)
    except Exception as e:
        check('二、斷網後打得開', False, str(e)[:200])

    # 三、存檔被清掉（存檔程式還在），連網重開要自己補回
    srv = serve()
    d.get(URL)
    time.sleep(3)
    d.execute_async_script("const done=arguments[arguments.length-1];caches.keys().then(ks=>Promise.all(ks.map(k=>caches.delete(k)))).then(()=>done(1))")
    d.refresh()
    s = wait_files(d, need, 60)
    check('三、存檔被清後自動補回', s.get('files') == need, s)

    # 四、線上出了新版：自動換成新版
    import shutil, tempfile, re
    tmp = tempfile.mkdtemp()
    shutil.copytree(ROOT, os.path.join(tmp, 'site'), ignore=shutil.ignore_patterns('.git', '.github', 'tests'))
    site = os.path.join(tmp, 'site')
    cur = int(re.search(r"fangsong-v(\d+)", src).group(1)); nxt = cur + 1
    for fn, a, b in (('sw.js', f'fangsong-v{cur}', f'fangsong-v{nxt}'), ('index.html', f"const VER='第 {cur} 版'", f"const VER='第 {nxt} 版'")):
        p = os.path.join(site, fn); t = open(p, encoding='utf8').read(); assert a in t; open(p, 'w', encoding='utf8').write(t.replace(a, b))
    srv.terminate(); srv.wait(); time.sleep(1)
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=site, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    d.refresh()
    s = {}
    # 自動檢查在每次開啟後 3 秒只做一次；沒換成新版就再重開一次（等於使用者下次打開），最多三次
    for i in range(120):
        try:
            s = state(d)
        except Exception:
            s = {}
        if s.get('ver') == f'第 {nxt} 版':
            break
        if i in (40, 80):
            print('   還沒更新，重新開啟一次再等', flush=True)
            d.refresh()
        time.sleep(0.5)
    check('四、有新版時自動更新', s.get('ver') == f'第 {nxt} 版', s)
finally:
    try:
        d.quit()
    except Exception:
        pass
    try:
        srv.terminate()
    except Exception:
        pass

print('全部通過' if ok else '有項目沒過', flush=True)
sys.exit(0 if ok else 1)
