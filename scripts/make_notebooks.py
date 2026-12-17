"""Generate clean Colab notebooks from readable Python cell sources."""
import json
from pathlib import Path
import nbformat as nb

ROOT = Path(__file__).resolve().parents[1]
def code(text): return nb.v4.new_code_cell(text.strip())
def md(text): return nb.v4.new_markdown_cell(text.strip())
def form(text):
    cell = code(text)
    cell.metadata['cellView'] = 'form'   # Colab hides the source until it is clicked open
    return cell
def write(path, cells):
    book=nb.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'},'colab':{'name':path.name,'provenance':[]}})
    nb.write(book,path)

# Every value a student edits lives here, at the top, so nothing has to be hunted for
# further down. The functions below read these names at call time, so re-running this
# one cell is enough to apply a change.
CONSTANTS = r"""
# ============================================================
#  設定 / SETTINGS
#  変更するのはこのセルだけで十分です。
#  This is the only cell you need to edit.
#  数字を変えたら、このセルを実行し直してから提出します。
#  After changing anything here, run this cell again, then submit.
# ============================================================

# --- 1. 登録情報 / Your registration -------------------------
# ウェブサイトの登録画面に表示された3行をコピーして貼り付けます。
# Copy these three values from your registration on the workshop website.
NAME = ""
TEAM = ""
STUDENT_CODE = ""      # 自分だけのコード。他の人には教えません。 Keep this one private.

# --- 2. 色のしきい値 / Colour thresholds ---------------------
# 「明るくて暖色」の部分を炎の候補として選ぶための数値です。
# These pick out bright, warm-coloured regions as candidate flames.
# まずはここの数字をひとつずつ動かして、点数の変化を見てみましょう。
# Start by moving these one at a time and watching what happens to your score.
HUE_HIGH = 30          # 色相の上限 / hue ceiling. OpenCV hue is 0-179; warm colours start at 0
SAT_MIN = 25           # 彩度の下限 / minimum saturation, 0-255
VALUE_MIN = 250        # 明るさの下限 / minimum brightness, 0-255
MIN_AREA = 0.001       # 最小の面積（画像全体に対する割合） / smallest region, as a fraction of the image
MAX_FILL = 0.40        # 外接矩形の埋まり具合の上限 / coloured area divided by bounding-box area
MIN_CONTRAST = 120     # 画像の平均よりどれだけ明るいか / how much brighter than the image average

# --- 3. お手本の画像 / Example images ------------------------
# 「炎あり」「炎なし」のお手本IDを入れると、色ではなく「似ているかどうか」で判定できます。
# Fill these with pool image IDs to classify by similarity instead of by colour.
# 空のままでも動きます。使い方はノートブック末尾のヒントにあります。
# They may stay empty; the hints at the end explain how to use them.
fire_gallery = []      # 例 / e.g. ["p_003", "p_027"]
not_fire_gallery = []  # 例 / e.g. ["p_012", "p_041"]

# --- 4. 接続先 / Server addresses ----------------------------
# サイトからダウンロードしたノートブックには自動で入っています。書き換えないでください。
# Filled in automatically by the workshop site. Do not edit these three lines.
SERVER_URL = "http://127.0.0.1:8000"
BUNDLE_URL = SERVER_URL + "/assets/workshop.zip"
BUNDLE_SHA256 = "REPLACE_WITH_BUNDLE_SHA256"
"""

SETUP = r"""
#@title セットアップ：準備をします / Setup: prepare everything
# ここは「配線」なので、読まなくても大丈夫です。実行するだけで十分。
# This is plumbing. Just run it; you never need to read or change it.
# 画像の入ったZIPをダウンロードして、メモリ上で展開します。
# It downloads one ZIP of images and unpacks it in memory.
import base64, hashlib, html, io, json, os, time, uuid, zipfile
from pathlib import Path
import cv2
import numpy as np
import requests
from PIL import Image
from IPython.display import HTML, display

started = time.perf_counter()
def unpack_bundle(raw):
    # ZIPはメモリ上でだけ開きます。ファイルとして取り出したり実行したりしません。
    # Read in memory: no archive paths are executed or extracted.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        manifest = json.loads(z.read("index.json"))
        vectors = np.load(io.BytesIO(z.read("embeddings.npy")), allow_pickle=False)
        frames = {item["id"]: np.array(Image.open(io.BytesIO(z.read(item["file"]))).convert("RGB")) for item in manifest["images"]}
    assert vectors.shape[0] == len(manifest["images"]) and np.isfinite(vectors).all()
    return manifest, vectors, frames

# ローカルのパスは講師のリハーサル用です。Colabでは小さなZIPを1つだけ取得します。
# Local path is for the instructor's rehearsal. Colab downloads one small ZIP.
local_bundle = os.environ.get("WORKSHOP_BUNDLE")
if local_bundle:
    raw = Path(local_bundle).read_bytes()
else:
    if BUNDLE_URL.startswith("REPLACE_"):
        raise RuntimeError("Ask the instructor for the configured notebook link.")
    response = requests.get(BUNDLE_URL, timeout=20)
    response.raise_for_status()
    raw = response.content
# ダウンロードが壊れていないかを確認します。 Verify the download is intact.
if hashlib.sha256(raw).hexdigest() != BUNDLE_SHA256:
    raise ValueError("Data download failed its check. Run this cell again.")
manifest, vectors, images = unpack_bundle(raw)
VERSION = manifest["version"]
# visible_ids: 採点に使う画像 / the images you are scored on.
# pool_ids:    お手本に使える画像 / extra images you may use as examples.
visible_ids = [r["id"] for r in manifest["images"] if r["split"] == "visible"]
pool_ids = [r["id"] for r in manifest["images"] if r["split"] == "pool"]
rows = {r["id"]: i for i, r in enumerate(manifest["images"])}
boxes = {r["id"]: r["boxes"] for r in manifest["images"]}
active_ids, active_split = visible_ids.copy(), "visible"
last_result = None
pending_submission = None
print(f"Ready: {len(visible_ids)} benchmark images, {len(pool_ids)} example images ({time.perf_counter()-started:.1f}s).")
"""

VIEWER = r"""
#@title 画像を表示する道具 / Image viewer
# show_images(画像IDのリスト) で画像を並べて表示できます。
# show_images(list_of_ids) lays images out in a grid.
# サムネイルをクリックすると大きく表示されます。
# Click a thumbnail to open a larger view.
def show_images(ids, captions=None, columns=6):
    # IDs stay readable even on a small laptop. Click a thumbnail for a larger view.
    cards = []
    for image_id in ids:
        im = Image.fromarray(images[image_id]); im.thumbnail((300, 240))
        buf = io.BytesIO(); im.save(buf, format="JPEG", quality=80)
        src = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
        caption = html.escape(str((captions or {}).get(image_id, image_id)))
        cards.append(f'<details style="background:#f3f4f6;padding:7px;border-radius:8px"><summary style="list-style:none;cursor:pointer"><img src="{src}" style="width:100%;height:115px;object-fit:contain"><div style="font:13px monospace;white-space:pre-wrap">{caption}</div></summary><img src="{src}" style="max-width:100%"></details>')
    display(HTML(f'<div style="display:grid;grid-template-columns:repeat({columns},minmax(100px,1fr));gap:8px">'+"".join(cards)+"</div>"))

# 採点対象の画像をひととおり見てみましょう。 Look through the images you are scored on.
show_images(visible_ids)
"""

RULES = r"""
# 検出器の中身 / Your detector.
# 数値は一番上の「設定」セルにあります。ここでは考え方そのものを変えます。
# The numbers live in the SETTINGS cell at the top; this cell is the logic itself.
# 関数の名前と引数はそのままにしてください。中身は自由に書き換えてかまいません。
# Keep the function names and arguments; everything inside them is yours to change.

def is_fire_region(mask, frame):
    # 入力: mask は H×W の bool 配列、frame は H×W×3 の RGB 画像。返り値は bool。
    # Contract: mask is H×W bool; frame is H×W×3 RGB uint8. Return bool.
    # この関数は丸ごと書き直してもOKです。 Rewrite this function if you want.
    yy, xx = np.where(mask)
    # 小さすぎる領域は炎とみなしません。 Too small to be a flame.
    if len(xx) < MIN_AREA * mask.size:
        return False
    width, height = xx.max() - xx.min() + 1, yy.max() - yy.min() + 1
    # fill: 外接矩形のうち、実際に色がついている割合。炎はすき間が多い。
    # fill: how much of the bounding box is actually coloured. Flames are ragged.
    fill = len(xx) / (width * height)
    brightness = frame.max(axis=2)
    region_brightness = brightness[yy.min():yy.max()+1, xx.min():xx.max()+1].mean()
    # contrast: まわりと比べてどれだけ明るいか。 How much brighter than the whole image.
    contrast = region_brightness - brightness.mean()
    return bool(width / height <= 4 and fill < MAX_FILL and contrast >= MIN_CONTRAST)

def fire_regions(frame):
    # 炎らしい四角形 (x1,y1,x2,y2) のリストを返します。x2,y2 は含みません。
    # Return proposed boxes (x1,y1,x2,y2), in pixels; x2/y2 are exclusive.
    hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
    # しきい値の範囲に入る画素だけを白くしたマスクを作ります。
    # Build a mask of the pixels inside the colour thresholds.
    mask = cv2.inRange(hsv, (0,SAT_MIN,VALUE_MIN), (HUE_HIGH,255,255))
    # つながった白い画素のかたまりごとに分けます。 Group connected pixels into regions.
    count, components, stats, _ = cv2.connectedComponentsWithStats(mask)
    result = []
    for region in range(1, count):
        if stats[region, cv2.CC_STAT_AREA] < MIN_AREA * mask.size:
            continue
        selected = components == region
        if is_fire_region(selected, frame):
            yy, xx = np.where(selected)
            result.append((int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)))
    return result

def predict(image_id, frame):
    # 1枚の画像につき「炎あり(True)」か「炎なし(False)」を返します。
    # Return True (fire) or False (no fire) for one image.
    # 名前と引数は変えないでください。画像の順番も変えないでください。
    # Keep this signature. Return bool or integer 0/1; never change image order.
    return bool(fire_regions(frame))
"""

SUBMIT = r"""
#@title 提出のしくみ / Submission machinery
# ここも「配線」です。読まなくても大丈夫。 More plumbing; you can leave it collapsed.
# 使うのは submit(NAME, TEAM) と use_hidden_set() の2つだけです。
# You only ever call submit(NAME, TEAM) and, at minute 60, use_hidden_set().
def server_request(body=None, action="status"):
    if SERVER_URL.startswith("REPLACE_"):
        raise RuntimeError("The instructor needs to set SERVER_URL.")
    endpoint = SERVER_URL.rstrip("/") + "/api/" + (action if body is None else "submit")
    response = requests.get(endpoint, timeout=35) if body is None else requests.post(endpoint, json=body, timeout=35)
    try:
        result = response.json()
    except ValueError:
        raise RuntimeError("The scoring server did not return JSON. Ask the instructor to check deployment access and service status.") from None
    if result.get("error"):
        raise RuntimeError(result["error"])
    response.raise_for_status()
    return result

def failure_cases():
    # 直前の提出で間違えた画像を表示します。 Show the images your last submission got wrong.
    if last_result is None:
        print("Submit first."); return
    if last_result["split"] != "visible":
        print("Hidden feedback is saved for the final discussion."); return
    wrong = last_result.get("failures", [])
    if not wrong:
        print("No mistakes on this submission!"); return
    # 誤報を先に表示します（減点が大きいため）。赤: 誤報 / 青: 見逃し。
    # False positives first: these are expensive. Red: false alarm. Blue: missed fire.
    wrong = sorted(wrong, key=lambda r: -r["predicted"])
    names = {0:"no fire", 1:"fire"}
    captions = {r["id"]:f'{r["id"]}\n{"🔴 FALSE ALARM" if r["predicted"] else "🔵 MISSED FIRE"}\npredicted: {names[r["predicted"]]}\nactual: {names[r["actual"]]}' for r in wrong}
    show_images([r["id"] for r in wrong], captions, columns=5)

def send_pending():
    # 通信が失敗したとき、同じ内容をもう一度送ります。 Retry the same submission after a timeout.
    global last_result
    if pending_submission is None:
        print("Nothing to retry."); return
    last_result = server_request(pending_submission)
    if "score" in last_result:
        print(f'Score: {last_result["score"]:.1f}/100 | correct fire: {last_result["tp"]} | false alarms: {last_result["fp"]}')
    else:
        print(last_result.get("message", "Saved."))
    failure_cases()
    return last_result

def submit(name, team):
    # すべての採点対象画像に predict() を適用して、結果をサーバーに送ります。
    # Run predict() over every active image and send the answers to the server.
    global pending_submission
    if not name or not team or not STUDENT_CODE:
        print("Fill in NAME, TEAM, and STUDENT_CODE first."); return
    predictions = []
    for image_id in active_ids:
        value = predict(image_id, images[image_id])
        if not isinstance(value, (bool, int, np.bool_, np.integer)) or int(value) not in (0,1):
            raise ValueError(f"predict({image_id!r}, frame) must return bool or integer 0/1.")
        predictions.append(int(value))
    pending_submission = dict(request_id=str(uuid.uuid4()),name=name,team=team,student_code=STUDENT_CODE,version=VERSION,split=active_split,ids=active_ids.copy(),predictions=predictions)
    # If the network times out, call send_pending() to retry the  same submission.
    return send_pending()

def use_hidden_set():
    # 60分後に、新しい（未公開の）画像に切り替えます。 At minute 60, switch to the new images.
    global active_ids, active_split, vectors, last_result
    result = server_request(action="hidden")
    raw = base64.b64decode(result["zip_base64"])
    if hashlib.sha256(raw).hexdigest() != result["sha256"]:
        raise ValueError("Hidden download failed its check. Try again.")
    hidden, extra, frames = unpack_bundle(raw)
    if hidden["version"] != VERSION:
        raise ValueError("Dataset version mismatch.")
    # 二重に実行しても安全です。 Idempotent: safe to rerun after a timeout or double click.
    for i, item in enumerate(hidden["images"]):
        if item["id"] not in rows:
            rows[item["id"]] = len(vectors)
            vectors = np.concatenate([vectors, extra[i:i+1]], axis=0)
        boxes[item["id"]] = item["boxes"]
    images.update(frames)
    active_ids, active_split = [r["id"] for r in hidden["images"]], "hidden"
    last_result = None
    print(f"Hidden set ready: {len(active_ids)} images. Run submit(NAME, TEAM).")
"""

RUN = r"""
# 提出する / Submit.
# 上のセルを直したら、そのセルを実行してから、このセルを実行します。
# After editing a cell above, run that cell, then run this one.
# 間違えた画像が下に表示されます。そこから次の工夫を考えましょう。
# The images you got wrong appear below. Use them to decide what to try next.
submit(NAME, TEAM)

# 60分たったら、講師の合図で次の2行を実行します（検出器はもう変えません）。
# At minute 60, when the instructor says so, run these two lines. Do not change your detector after that:
# use_hidden_set()
# submit(NAME, TEAM)
"""

ALTERNATIVE = r"""
#@title 別のやり方：似ている画像で判定する / Alternative: classify by similarity
# 色のルールの代わりに、「お手本にどれだけ似ているか」で判定する方法です。
# Instead of colour rules, decide by how similar an image is to your examples.
# お手本のリスト（fire_gallery / not_fire_gallery）は一番上の設定セルにあります。
# The two example lists live in the SETTINGS cell at the top.
def embedding(image_id, box=None):
    # 計算済みのベクトルを返します。モデルのダウンロードは起きません。
    # Return a precomputed unit vector. Optional box: (x1,y1,x2,y2), pixels.
    # A box uses the closest precomputed crop; no network/model download.
    if box is None:
        return vectors[rows[image_id], 0]
    x1,y1,x2,y2 = box
    def overlap(b):
        a,bottom,c,d = b
        inter = max(0,min(x2,c)-max(x1,a)) * max(0,min(y2,d)-max(y1,bottom))
        return inter / max(1,(x2-x1)*(y2-y1)+(c-a)*(d-bottom)-inter)
    index = max(range(len(boxes[image_id])), key=lambda i: overlap(boxes[image_id][i]))
    return vectors[rows[image_id], index]

def gallery_predict(image_id, box=None):
    # お手本のうち、近いものの多数決で決めます。 Majority vote among the nearest examples.
    # Contract: image ID and optional pixel box -> bool. Edit only the two lists.
    positive, negative = list(dict.fromkeys(fire_gallery)), list(dict.fromkeys(not_fire_gallery))
    if not positive or not negative:
        return False
    if set(positive) & set(negative):
        raise ValueError("An example cannot be in both lists.")
    ids = positive + negative
    if not set(ids) <= set(pool_ids):
        raise ValueError("Use candidate-pool IDs only.")
    features = np.stack([embedding(i) for i in ids])
    similarities = features @ embedding(image_id, box)
    k = min(3,len(ids))
    nearest = np.argsort(-similarities,kind="stable")[:k]
    return bool(sum(i < len(positive) for i in nearest) > k/2)

# お手本に使える画像です。ここからIDを選んで、一番上の設定セルに書きます。
# These are the images you may use as examples. Copy IDs into the SETTINGS cell.
show_images(pool_ids)
"""

def main():
    cells=[md("""
# 炎を見つけよう / Fire detector challenge

写真に炎が写っているかどうかを判定するプログラムを作ります。制限時間は90分です。
Build a program that decides whether a photograph shows fire. You have 90 minutes.

**チーム / Teams** — 1〜3人のチームです。1人やペアでも参加できます。1人1つのノートブックを動かします。
チームの得点は、メンバーそれぞれの最高得点の**中央値**です（2人なら平均）。全員の点数が効いてきます。
Teams have one to three people; you can work alone or in a pair. One notebook each. The team score is
the **median of the members' best scores** (the mean for a pair), so everyone matters.

**進め方 / How to work**
1. 一番上の「設定」セルに、サイトに表示された名前・チーム・個人コードを貼り付けます。
   Paste your name, team, and student code into the SETTINGS cell at the top.
2. **ランタイム → すべてのセルを実行 / Runtime → Run all** を実行します。
   Then run every cell.
3. 設定セルの数字を変える、または検出器のセルを書き直す。そのセルを実行してから、提出セルを実行します。
   Change a number in SETTINGS, or rewrite the detector, run that cell, then run the submit cell.

灰色にたたまれているセルは「配線」です。読まなくてもかまいません（クリックすれば開けます）。
The grey collapsed cells are plumbing. You can ignore them, or click to open them.

**炎の定義 / What counts as fire** — 炎が見えていれば「炎あり」です。ろうそくやガスコンロの火も含みます。
煙だけ、赤く光る電熱器、オレンジ色の物体は「炎なし」です。
Fire means a visible flame: candles and lit gas burners count. Smoke alone, glowing electric
burners, and orange objects do not.

**60分の時点で / At minute 60** — 検出器はそのままにして、新しい画像で実行します。65分までに提出してください。
最終順位はその新しい画像の結果で決まります。
Keep your detector fixed and run it on new images. Submit before minute 65; the final ranking
uses those images.

AIに手伝ってもらってもかまいません。関数の名前と引数だけは変えないでください。
AI coding help is allowed; keep the function signatures. Download your edited notebook to save your work.
"""),
        md("""## 設定 / Settings
最初に、そして変更のたびに、このセルを実行します。 Run this cell first, and again after every change."""),
        code(CONSTANTS),
        md("""## 準備 / Setup
読まなくてよいセルです。 Nothing to read here; just run it."""),
        form(SETUP),
        md("""## 画像 / Images
採点対象の画像です。どんな写真が「炎あり」なのか、まず眺めてみましょう。
The images you are scored on. Look through them before writing any rules."""),
        form(VIEWER),
        md("""## 検出器 / Your detector
ここが工夫のしどころです。数値は設定セル、考え方はこのセルにあります。
This is where the work happens: the numbers are in SETTINGS, the reasoning is here."""),
        code(RULES),
        md("""## 提出と間違い / Submitting and mistakes
得点 / Score = `max(0, 100 × (正しく検出した炎 − 3 × 誤報) / 炎がある画像の数)`

誤報1つで、正しい検出3つ分の価値が失われます。 One false alarm costs three correct detections.
正解ラベルはサーバーが持っています。手元では確認できません。 The labels are held by the server."""),
        form(SUBMIT),
        code(RUN),
        md("""## 別のやり方 / Another approach
色のルールで行きづまったら、こちらも試してみてください。
If the colour rules stall, try this instead - or combine the two."""),
        form(ALTERNATIVE),
        md("""## ヒント / Hints
<details><summary>ヒント1 / Hint 1</summary>間違えた画像をよく見てみましょう。 Look at which images you fail on.</details>
<details><summary>ヒント2 / Hint 2</summary>ノートブックを最後まで読みましたか？ Did you read the whole notebook?</details>
<details><summary>ヒント3 / Hint 3</summary>設定セルの2つのリストにお手本を入れると、例から判定できます。「炎あり」だけでなく、間違えやすい「炎なし」も選ぶのが大切です。<code>predict</code> の中から <code>gallery_predict(image_id)</code> を呼べます。色のルールで場所を見つけて、例で確かめる、という組み合わせもできます。<code>gallery_predict(image_id, box)</code> は範囲を受け取ります。<br>The two lists can teach a detector using examples. Pick both fire and look-alike negatives from the pool. You can call <code>gallery_predict(image_id)</code> inside <code>predict</code>. Could colour rules find a region and examples check it? <code>gallery_predict(image_id, box)</code> accepts a region.</details>""")]
    bundle=ROOT/'public/data/workshop.zip'
    if bundle.exists():
        import hashlib
        digest=hashlib.sha256(bundle.read_bytes()).hexdigest()
        # Search every code cell: the constants moved cells once already.
        for cell in cells:
            if cell.cell_type=='code':cell.source=cell.source.replace('REPLACE_WITH_BUNDLE_SHA256',digest)
    write(ROOT/'public/fire_challenge.ipynb',cells)
    write(ROOT/'instructor/control.ipynb',[
        md('# Instructor controls\nThe website at `/admin` provides these same controls. See `docs/setup.md`. Keep your password private. Start at minute 0, reveal at 60, finalize after 65. Run action cells separately, never “Run all.”'),
        code('''import getpass, requests
SERVER_URL = input("Workshop URL (e.g. https://fire.example.org): ").strip().rstrip("/")
ADMIN_TOKEN = getpass.getpass("Admin token: ")
def control(action, **durations):
    r = requests.post(SERVER_URL + "/api/admin/control", json={"action":action, **durations}, headers={"Authorization":"Bearer " + ADMIN_TOKEN}, timeout=30)
    r.raise_for_status()
    data = r.json()
    if data.get("error"): raise RuntimeError(data["error"])
    return data
def status():
    return requests.get(SERVER_URL + "/api/status", timeout=30).json()
status()'''),
        md('## Minute 0: start\nOpens visible scoring for 60 minutes. Project the website at `/?view=board`. Rehearse first; `control("start", visible_seconds=60)` gives a one-minute test.'),code('# Run this line at minute 0:\n# control("start")'),
        md('## Minute 60: reveal\nCloses visible scoring and opens five minutes of hidden submissions. The service now serves the private ZIP. Tell students to run `use_hidden_set()` and then `submit(NAME, TEAM)` with their existing detector.'),code('# Run this line at minute 60:\n# control("reveal")'),
        md('## Minute 65: final scores\nAfter the deadline, rebuild the leaderboard from stored hidden predictions. The server rejects early finalization. Missing submissions count as zero. Repeating this action is safe.'),code('# Run this line at minute 65:\n# final = control("finalize")\n# final["board"]'),
        md('## Refresh or rehearse again\nThe website refreshes every five seconds. Hidden rankings appear only after finalization. Records live in private SQLite storage. `control("new_session")` starts a fresh workshop, archives existing records, and requires everyone to register again.'),code('# control("refresh")\n# control("new_session")\nstatus()')])

if __name__=='__main__': main()
