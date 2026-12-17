"use strict";
// English source strings are stable translation keys. User names/codes are never translated.
// Keys must match the page text and server messages character for character, apostrophes included.
const ja = {
  // Frame and navigation
  "Fire detector workshop":"炎の検出ワークショップ",
  "Instructor controls":"講師用の操作画面",
  "Projector view":"投影用画面", "Instructor":"講師用", "Student site":"学生用ページ",

  // Student masthead
  "Detect fire in photographs":"写真から炎を見つける",
  "Write a program that decides whether each photograph shows fire. You have 90 minutes. Teams have one to three people, so you can also work alone or in a pair.":"それぞれの写真に炎が写っているかどうかを判定するプログラムを書きます。1〜3人のチームで、制限時間は90分です。1人やペアでも参加できます。",

  // Status readout
  "Status":"状態", "Connecting":"接続中", "Time remaining":"残り時間", "Scored on":"採点対象",
  "Registered":"登録人数",
  "Visible images":"公開画像", "Hidden images (final)":"未公開画像（最終）",
  "Ready to join":"参加受付中", "Visible scoring":"公開画像で採点中", "Waiting for reveal":"新しい画像の公開待ち",
  "Hidden scoring":"未公開画像で採点中", "Submissions closed":"提出締切", "Final results":"最終結果",
  "The new images are ready":"新しい画像が公開されました",
  "Run these two lines in your notebook. Do not change your detector.":"ノートブックで次の2行を実行してください。検出器はもう変えません。",

  // Registration
  "Join the workshop":"参加登録",
  "No account is needed. Each member of the team registers separately.":"アカウントは必要ありません。チームの全員がそれぞれ登録してください。",
  "Your name":"名前", "e.g. Yuki":"例：ゆうき",
  "Team name":"チーム名", "Choose a name together":"チームで決めた名前",
  "Team code":"チームコード",
  "Only if you are joining a team that already exists":"すでにあるチームに参加する場合のみ入力します",
  "Leave blank to create a team":"新しいチームを作る場合は空欄のままにします",
  "Register":"登録する",
  "Already registered in another browser?":"別のブラウザーで登録済みですか？",
  "Your saved student code":"保存した個人コード", "Restore registration":"登録情報を復元する",

  // Registration result
  "Your registration":"登録情報", "Name":"名前", "Team":"チーム",
  "If you have teammates, give them the team code.":"チームメイトがいる場合は、チームコードを伝えてください。",
  "Paste these three lines into the scoring cell of your notebook.":"次の3行を、ノートブックの採点セルに貼り付けてください。",
  "Registration details for the notebook":"ノートブックに貼り付ける登録情報",
  "Copy":"コピーする", "Copied":"コピーしました",
  "Selected. Press Ctrl+C or Cmd+C to copy.":"選択しました。Ctrl+C または Cmd+C でコピーしてください。",
  "Keep your student code to yourself. It is saved in this browser.":"個人コードは他の人に教えないでください。このブラウザーに保存されます。",

  // Notebook
  "Your notebook":"ノートブック",
  "Download the notebook":"ノートブックをダウンロード",
  "Upload it to Google Colab: choose File, then Upload notebook, and select the file you downloaded.":"Google Colab にアップロードします。「ファイル」から「ノートブックをアップロード」を選び、ダウンロードしたファイルを開いてください。",
  "Open Google Colab":"Google Colab を開く",
  "Run all the cells, paste your registration details into the scoring cell, and submit.":"すべてのセルを実行し、採点セルに登録情報を貼り付けてから提出してください。",
  "A local Jupyter installation also works. Colab can only reach this site if it has a public address.":"自分のパソコンのJupyterでも実行できます。Colabから使う場合は、このサイトに外部から接続できるアドレスが必要です。",

  // Leaderboard
  "Leaderboard":"ランキング", "Teams":"チーム別", "Individuals":"個人別",
  "A team's score is the median of its members' best scores (1 to 3 people).":"チームの得点は、メンバー（1〜3人）それぞれの最高得点の中央値です。",
  "Each student's best score on the images currently being scored.":"現在の採点対象の画像に対する、各自の最高得点です。",
  "No submissions yet. You can test on your own before others join.":"まだ提出がありません。ほかの人を待たずに1人で試すこともできます。",
  "Team members who have not submitted yet count as zero. Equal scores share a rank.":"まだ提出していないメンバーは0点として計算します。同じ得点の場合は同じ順位になります。",
  "Updates every 5 seconds":"5秒ごとに自動更新します", "Updated {time}":"更新 {time}", "Refresh":"更新する",
  "Rank":"順位", "Score":"得点", "Student":"学生", "Submitted":"提出済み",
  "Best published score":"公開中の最高得点", "Yes":"はい", "No":"いいえ",

  // Scoring reference
  "How scoring works":"採点のしくみ",
  "score = max(0, 100 × (correct fire detections − 3 × false alarms) / fire images)":"得点 = max(0, 100 × (正しく検出した炎の数 − 3 × 誤検出の数) / 炎がある画像の数)",
  "An image counts as fire when a flame is visible, including candles and lit gas burners. Smoke alone, glowing electric burners, and orange objects do not count.":"炎が見えている画像を「炎あり」とします。ろうそくやガスコンロの火も含みます。煙だけの画像、赤く光る電熱器、オレンジ色の物体は「炎なし」です。",
  "After 60 minutes the images change. Your final rank is calculated from those new images.":"60分が経つと画像が入れ替わります。最終順位は、その新しい画像の結果で決まります。",
  "Look at the images your detector gets wrong, and try another approach.":"判定を間違えた画像を見て、別の方法を試してみましょう。",

  // Instructor
  "Start scoring, change to the hidden images, and publish the final ranking.":"採点の開始、未公開画像への切り替え、最終順位の公開を行います。",
  "Sign in":"ログイン",
  "The password is stored on your server, or use the admin password you configured.":"パスワードはサーバーに保存されています。設定済みの管理用パスワードでもログインできます。",
  "Instructor password":"講師用パスワード",
  "Start the workshop":"ワークショップを開始する",
  "Opens scoring on the visible images.":"公開画像での採点を開始します。",
  "Time limit for visible images (minutes)":"公開画像の提出時間（分）",
  "Start scoring":"採点を開始する",
  "Switch to the hidden images":"未公開画像に切り替える",
  "Do this after about 60 minutes.":"開始から60分ほど経ったら実行します。",
  "Time limit for hidden images (minutes)":"未公開画像の提出時間（分）",
  "Reveal the hidden images":"未公開画像を公開する",
  "Tell students to stop changing their detector and run these two lines.":"検出器の変更をやめて、次の2行を実行するよう学生に伝えてください。",
  "Publish the final ranking":"最終順位を公開する",
  "Re-scores the saved hidden predictions and publishes each student's best hidden score. A team's score is the median of its members' scores.":"保存された未公開画像の予測を再採点し、各自の最高得点を公開します。チームの得点は、メンバーの得点の中央値です。",
  "Available after the hidden deadline. Safe to run more than once.":"未公開画像の提出締切後に実行できます。何度実行しても問題ありません。",
  "Rehearsal and records":"リハーサルと記録",
  "Use short test timings":"短い時間でテストする",
  "Download submissions CSV":"提出記録をCSVでダウンロード",
  "New workshop":"新しい回を始める", "Sign out":"ログアウト",
  "To test alone: open the student site, create a team, download the notebook, and submit as yourself. A one-person team is allowed, so your team score equals your individual score.":"1人でテストする場合は、学生用ページでチームを作り、ノートブックをダウンロードして自分で提出してください。1人のチームも認められているので、チーム得点は個人の得点と同じになります。",
  "Starting a new workshop clears the live ranking and the registration list. Earlier records stay in the database. Students register again for the new session.":"新しい回を始めると、表示中のランキングと参加登録がリセットされます。以前の記録はデータベースに残ります。学生は新しい回で登録し直してください。",
  "Current participants":"参加者一覧",

  // Counts
  "{count} students":"{count}人", "{count} student":"{count}人",
  "{count} students submitted":"{count}人が提出済み", "{count} student submitted":"{count}人が提出済み",
  "0 students":"0人", "0 students submitted":"0人が提出済み",

  // Client messages
  "A new workshop has started. Please register again.":"新しい回が始まりました。もう一度登録してください。",
  "Connection interrupted. Showing the last update. {error}":"接続が切れました。最後に取得した内容を表示しています。{error}",
  "Join this workshop or restore a current student code.":"この回に登録するか、有効な個人コードで登録情報を復元してください。",
  "Start a new workshop? The live ranking and the registration list will be cleared. Earlier records stay in the database.":"新しい回を始めますか？表示中のランキングと参加登録がリセットされます。以前の記録はデータベースに残ります。",
  "Enter a time limit greater than zero.":"0より大きい提出時間を入力してください。",
  "The hidden images are now available. Deadline {time}.":"未公開画像を公開しました。提出締切は {time} です。",
  "New workshop created. Students register again from the student site.":"新しい回を作成しました。学生は学生用ページで登録し直してください。",
  "Saved.":"保存しました。",
  "Test timings set: 1 minute for visible images, 15 seconds for hidden images. You can reveal the hidden images before the deadline.":"テスト用の時間を設定しました。公開画像は1分、未公開画像は15秒です。締切前でも未公開画像を公開できます。",
  "Export failed. Check your instructor password.":"ダウンロードできませんでした。講師用パスワードを確認してください。",
  "The request failed. Please try again.":"通信に失敗しました。もう一度試してください。",
  "Network error. Check your connection and try again.":"通信できませんでした。接続を確認して、もう一度試してください。",

  // Server messages (server/app.py) — these strings are keys there too
  "Invalid input. Check the entered values.":"入力内容を確認してください。文字数や提出時間が範囲内か確認してください。",
  "Send one integer 0 or 1 for each image.":"各画像について、整数の0か1を1つずつ送ってください。",
  "Use a non-empty name without control characters.":"名前を入力してください。改行などの特殊な文字は使えません。",
  "Student code is invalid for this workshop. Join on the website first.":"この回では使えない個人コードです。サイトで参加登録してください。",
  "Registration has closed for this workshop.":"この回の参加受付は終了しました。",
  "This workshop has reached its registration limit.":"参加人数の上限に達しました。",
  "This team already exists. Ask a teammate for its team code.":"このチームは登録済みです。チームの人にチームコードを聞いてください。",
  "Team not found. Check the team name or leave the code blank to create one.":"チームが見つかりません。チーム名を確認してください。新しく作る場合はコードを空欄にします。",
  "This team already has three members.":"このチームにはすでに3人登録されています。",
  "That name is already registered on this team. Restore your saved student code.":"この名前は登録済みです。保存した個人コードで登録情報を復元してください。",
  "Dataset version or image ID order does not match.":"画像データのバージョン、または画像IDの順番が一致しません。最新のノートブックを確認してください。",
  "Use the exact name and team from your registration card.":"サイトに表示された名前とチーム名をそのまま使ってください。",
  "Request ID reused with different predictions.":"同じ提出IDで異なる予測が送信されました。新しくsubmitを実行してください。",
  "This submission window is closed.":"現在、この画像セットの提出は受け付けていません。開始・締切時刻を確認してください。",
  "Please wait 10 seconds between new submissions.":"新しい提出は10秒以上間隔を空けてください。",
  "Already started. Create a new workshop to rehearse again.":"すでに開始済みです。もう一度試す場合は新しい回を作ってください。",
  "Start visible scoring before revealing the hidden set.":"先に公開画像の採点を開始してください。",
  "Wait until the hidden submission deadline before finalizing.":"未公開画像の提出締切後に最終得点を確定してください。",
  "Unknown control action.":"操作が見つかりません。",
  "Incorrect instructor password.":"講師用パスワードが違います。",
  "Hidden images are not available yet.":"新しい画像はまだ公開されていません。講師の合図を待ってください。",
  "Request too large.":"送信データが大きすぎます。"
};
let language = localStorage.getItem('fire-workshop-language') === 'en' ? 'en' : 'ja';
// A placeholder value is plain text, {key} for a nested source string, or {date} for a local time.
function t(key, values = {}) {
  const source = language === 'ja' ? (ja[key] || (key.startsWith('Invalid ') ? ja['Invalid input. Check the entered values.'] : key)) : key;
  return source.replace(/\{(\w+)\}/g, (_, name) => {
    const value = values[name];
    if (value && typeof value === 'object') return 'key' in value ? t(value.key) : localTime(value.date);
    return String(value ?? `{${name}}`);
  });
}
const staticText = [], staticAttributes = [], messages = new Map();
const walker = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_TEXT);
while (walker.nextNode()) {
  const node = walker.currentNode;
  if (!node.parentElement.closest('script,style,textarea') && Object.hasOwn(ja, node.textContent.trim())) {
    staticText.push([node, node.textContent]);
  }
}
document.querySelectorAll('[placeholder],[aria-label]').forEach(el => {
  for (const attr of ['placeholder','aria-label']) if (el.hasAttribute(attr)) staticAttributes.push([el, attr, el.getAttribute(attr)]);
});
function text(id, key, values = {}) {
  messages.set(id, [key, values]);
  document.getElementById(id).textContent = t(key, values);
}
function localTime(date = new Date()) { return date.toLocaleTimeString(language === 'ja' ? 'ja-JP' : 'en-GB'); }
function applyLanguage() {
  document.documentElement.lang = language;
  for (const [node, original] of staticText) if (node.isConnected) node.textContent = original.replace(original.trim(), t(original.trim()));
  for (const [el, attr, original] of staticAttributes) el.setAttribute(attr, t(original));
  for (const [id, [key, values]] of messages) document.getElementById(id).textContent = t(key, values);
  document.dispatchEvent(new Event('languagechange'));
}
const languageSelect = document.createElement('select');
languageSelect.id = 'language-select'; languageSelect.setAttribute('aria-label', '言語 / Language');
languageSelect.innerHTML = '<option value="ja">日本語</option><option value="en">English</option>';
languageSelect.value = language;
languageSelect.onchange = () => { language = languageSelect.value; localStorage.setItem('fire-workshop-language', language); applyLanguage(); };
document.querySelector('header nav').append(languageSelect);
applyLanguage();
