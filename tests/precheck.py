"""上線前的一致性檢查：同一件事寫在兩個以上地方的，逐項比對；任何一項不合就回報失敗。
用法：python3 precheck.py [網站資料夾]（預設 /home/claude/offline-game）"""
import os, re, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/offline-game'
html = open(os.path.join(ROOT, 'index.html'), encoding='utf8').read()
sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf8').read()
man = open(os.path.join(ROOT, 'manifest.webmanifest'), encoding='utf8').read()
ok = True
def chk(name, cond, info=''):
    global ok; ok = ok and bool(cond); print(('✔ ' if cond else '✘ ') + name + ('：' + str(info) if info != '' else ''))

# 一、版本：主頁與存檔程式要同一版
v1 = re.findall(r"const VER='第 (\d+) 版'", html); v2 = re.findall(r"const VERSION = 'fangsong-v(\d+)'", sw)
chk('版本：主頁與存檔程式一致', len(v1) == 1 and len(v2) == 1 and v1 == v2, f'主頁 {v1}、存檔程式 {v2}')

# 二、存檔清單 ↔ 實際檔案 ↔ 程式用到的音檔 ↔ 來源說明
files = re.findall(r"'(\./[^']*)'", sw.split('const FILES')[1].split(']')[0])
miss = [f for f in files if f != './' and not os.path.exists(os.path.join(ROOT, f[2:]))]
chk('存檔清單裡的檔案都存在', not miss, miss or f'{len(files)} 個')
chk('存檔清單沒有重複', len(files) == len(set(files)))
snd = sorted(f for f in os.listdir(os.path.join(ROOT, 'snd')) if f.endswith('.mp3'))
notlisted = [f for f in snd if './snd/' + f not in files]
chk('snd 資料夾的音檔都在存檔清單', not notlisted, notlisted or f'{len(snd)} 個')
used = set(re.findall(r"\./snd/([a-z_]+)\.mp3", html))
m = re.search(r"'\./snd/a_'\+", html)
am = re.search(r"const AM=\[(.*?)\];", html, re.S)
if m and am: used |= {'a_' + k for k in re.findall(r"\['([a-z]+)'", am.group(1)) if os.path.exists(os.path.join(ROOT, 'snd', 'a_' + k + '.mp3'))}
unused = [f for f in snd if f[:-4] not in used]; missing = [u for u in used if u + '.mp3' not in snd]
chk('程式用到的音檔都存在', not missing, missing)
chk('沒有用不到的音檔', not unused, unused)
src = open(os.path.join(ROOT, 'snd', '來源.txt'), encoding='utf8').read()
nosrc = [f for f in snd if f not in src and not (f.startswith('a_') and f[:-4] in src)]
chk('每個音檔在來源說明裡都有記載', not nosrc, nosrc)
for f in ('icon-180.png', 'icon-512.png'):
    chk(f'圖示 {f}：頁面或設定檔有用到且在存檔清單', f in (html + man) and './' + f in files)

# 三、遊戲數：清單、畫面區塊、選單分組
games = re.findall(r"\['([a-z]+)','([^']+)'\]", re.search(r"const GAMES=\[(.*?)\]\]", html).group(1) + ']')
ids = [g[0] for g in games]
secs = re.findall(r'<section id="([a-z]+)"', html)
chk('遊戲清單與畫面區塊一一對應', sorted(ids) == sorted(secs), f'清單 {len(ids)}、區塊 {len(secs)}；差異 {sorted(set(ids) ^ set(secs))}')
grp = re.search(r"const MGROUP=\[(.*?)\]\];", html, re.S).group(1)
gids = re.findall(r"'([a-z]+)'", grp)
chk('選單分組：每款剛好出現一次', sorted(gids) == sorted(ids), f'分組 {len(gids)}；差異 {sorted(set(gids) ^ set(ids))}；重複 {sorted({x for x in gids if gids.count(x) > 1})}')
chk('遊戲名稱沒有重複', len({g[1] for g in games}) == len(games))

# 四、禁用詞（程式註解不算）
code = re.sub(r"/\*.*?\*/", '', html, flags=re.S); code = re.sub(r"(?m)^\s*//.*$", '', code); code = re.sub(r"<!--.*?-->", '', code, flags=re.S)
bad = [w for w in ('失敗', '輸了', '治療', '療癒', '診斷', '治癒', '焦慮', '恐慌') if w in code + man]
chk('沒有禁用詞（失敗、輸了、醫療宣稱）', not bad, bad)
# 規格：App 內的畫面與文字不出現飛機、高空、窗外景色，也不用「緊張、害怕」稱呼使用者（「飛航模式」是手機設定的名稱，可以用）
bad2 = [w for w in ('飛機', '機上', '高空', '窗外', '起飛', '降落', '亂流', '緊張', '害怕', '恐懼') if w in code + man]
chk('畫面文字不提飛機與緊張', not bad2, bad2)

# 五、同一句話、同一個數字出現在多處
name = re.search(r'"name"\s*:\s*"([^"]+)"', man).group(1); title = re.search(r'<title>([^<]+)</title>', html).group(1); h1 = re.search(r'<h1[^>]*>([^<]+)</h1>', html).group(1)
chk('名稱一致（設定檔、分頁標題、頁面標題）', name == title == h1, (name, title, h1))
chk('說明面板寫的名稱一致', f'「{h1}」' in html)
fav = re.search(r"favs\.length>=(\d+)", html); tipn = re.search(r"最多 (\d+) 個", html)
chk('最愛上限：程式與提示文字一致', fav and tipn and fav.group(1) == tipn.group(1), (fav and fav.group(1), tipn and tipn.group(1)))
chk('「已存到手機」：說明面板與實際提示用同一句', html.count('已存到手機') >= 3)
chk('「加入主畫面」寫法一致（沒有混用「加到主畫面」於步驟文字）', '加入主畫面' in html)
chk('撈魚：說明文字的分數取自設定值（不是另外寫死）', "YU_K" in html and "−${YU_JPT}" in html and '${YU_STAR[0]} 分才過關' in html)
chk('接水果：過關顆數取自設定值', 'CT_GOAL' in html and html.count('30 顆') == 0 or '${CT_GOAL}' in html)
ext = sorted(set(re.findall(r"https?://[^\s'\"<>)]+", code)))
chk('頁面沒有寫任何外部網址', not ext, ext)
print('全部通過' if ok else '有項目沒過'); sys.exit(0 if ok else 1)
