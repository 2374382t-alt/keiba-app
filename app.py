import streamlit as st
import pandas as pd
import sqlite3
import itertools
from datetime import date
import calendar
import json
# ===========================
# netkeiba風：枠色スタイル
# ===========================

FRAME_COLORS = {
    1: {"bg": "#FFFFFF", "fg": "#111827", "bd": "#D1D5DB"},  # 白
    2: {"bg": "#111827", "fg": "#FFFFFF", "bd": "#111827"},  # 黒
    3: {"bg": "#DC2626", "fg": "#FFFFFF", "bd": "#DC2626"},  # 赤
    4: {"bg": "#2563EB", "fg": "#FFFFFF", "bd": "#2563EB"},  # 青
    5: {"bg": "#FDE047", "fg": "#111827", "bd": "#F59E0B"},  # 黄
    6: {"bg": "#16A34A", "fg": "#FFFFFF", "bd": "#16A34A"},  # 緑
    7: {"bg": "#F97316", "fg": "#FFFFFF", "bd": "#F97316"},  # 橙
    8: {"bg": "#F472B6", "fg": "#111827", "bd": "#EC4899"},  # 桃
}

def style_shutuba(df: pd.DataFrame):
    # 枠列名は「枠」
    if "枠" not in df.columns:
        return df.style

    def waku_style(v):
        try:
            w = int(v)
        except:
            return ""
        c = FRAME_COLORS.get(w)
        if not c:
            return ""
        return (
            f"background-color:{c['bg']};"
            f"color:{c['fg']};"
            f"border:1px solid {c['bd']};"
            f"font-weight:700;"
            f"text-align:center;"
        )

    styler = (
        df.style
        .applymap(waku_style, subset=["枠"])
        .set_table_styles([
            {"selector": "thead th", "props": [("background-color", "#E6F2EC"), ("color", "#0B6E3C"), ("font-weight", "700")]},
            {"selector": "tbody td", "props": [("border-bottom", "1px solid #E5E7EB")]},
        ])
        
    )

    return styler

# ===== ページ設定 =====
st.set_page_config(
    page_title="競馬予想アプリ（JRA）",
    layout="wide"
)

# ===== JRA風グリーン基調CSS =====
st.markdown("""
<style>

/* ===== 全体 ===== */
.stApp {
  background-color: #F7FBF9;
}

.block-container {
  padding-top: 1.8rem;
  padding-bottom: 2.5rem;
}

/* ===== 見出し ===== */
h1 {
  font-size: 1.6rem;
  font-weight: 700;
  color: #0B6E3C;
  border-bottom: 3px solid #0B6E3C;
  padding-bottom: 6px;
  margin-bottom: 1.2rem;
}

h2 {
  font-size: 1.3rem;
  font-weight: 700;
  color: #145A32;
  margin-top: 1.6rem;
  margin-bottom: 0.6rem;
}

h3 {
  font-size: 1.1rem;
  font-weight: 600;
  color: #145A32;
}

/* ===== カード（JRA公式風） ===== */
.jra-card {
  background: #ffffff;
  border: 1px solid #CFE3D9;
  border-left: 6px solid #0B6E3C;
  border-radius: 6px;
  padding: 16px 18px;
  margin-bottom: 16px;
}

/* ===== 補足テキスト ===== */
.jra-note {
  color: #4B5563;
  font-size: 0.9rem;
}

/* ===== ボタン ===== */
.stButton > button {
  background-color: #0B6E3C;
  color: #ffffff;
  font-weight: 600;
  border-radius: 6px;
  border: none;
}

.stButton > button:hover {
  background-color: #095C32;
}

/* ===== 入力・セレクト ===== */
input, textarea {
  border-color: #0B6E3C !important;
}

div[data-baseweb="select"] > div {
  border-color: #0B6E3C;
}

/* ===== 表 ===== */
.stDataFrame thead tr th {
  background-color: #E6F2EC !important;
  color: #0B6E3C !important;
  font-weight: 700;
}

.stDataFrame tbody tr:nth-child(even) {
  background-color: #F2F8F5;
}

/* ===== 強調（軸馬などに使える） ===== */
.axis-horse {
  background-color: #DFF2EA;
  font-weight: 700;
}
/* ===== タイトルヘッダー（白抜き） ===== */
.jra-header {
  background: linear-gradient(90deg, #0B6E3C, #0E7C4A);
  color: #ffffff;
  font-size: 1.7rem;
  font-weight: 800;
  padding: 14px 20px;
  border-radius: 8px;

  margin-top: 0;         /* ← これが重要（上にはみ出さない） */
  margin-bottom: 1.6rem;

  letter-spacing: 0.05em;

  overflow: hidden;      /* ← 角丸で中身が欠ける対策 */
}

.jra-header span {
  font-size: 1.1rem;
  font-weight: 500;
  opacity: 0.9;
}
/* ===== Streamlitの標準ヘッダー/フッターを消す ===== */
header[data-testid="stHeader"] {
  display: none;
}
footer {
  display: none;
}

</style>
""", unsafe_allow_html=True)

# ===== タイトル =====
st.markdown("""
<div class="jra-header">
  競馬予想アプリ <span>（中央競馬・JRA）</span>
</div>
""", unsafe_allow_html=True)



# ===== CSSここまで =====

# ---------------------------
# DB
# ---------------------------
@st.cache_resource
def get_conn():
    conn = sqlite3.connect("keiba_app.sqlite3", check_same_thread=False)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS race_meta(
        race_id TEXT PRIMARY KEY,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    # 評価者（列名）をレースごとに保持
    cur.execute("""
    CREATE TABLE IF NOT EXISTS race_evaluators(
        race_id TEXT PRIMARY KEY,
        evaluators_json TEXT NOT NULL
    );
    """)
    # 出走表（貼り付けたCSVを保持）
    cur.execute("""
    CREATE TABLE IF NOT EXISTS race_entries(
        race_id TEXT PRIMARY KEY,
        entries_json TEXT NOT NULL
    );
    """)
    # 入力済み表（編集結果を保持）
    cur.execute("""
    CREATE TABLE IF NOT EXISTS race_edits(
        race_id TEXT PRIMARY KEY,
        edits_json TEXT NOT NULL
    );
    """)
    conn.commit()
    return conn

def db_set(conn, table, race_id, json_text):
    cur = conn.cursor()
    cur.execute(f"""
        INSERT INTO {table}(race_id, { 'evaluators_json' if table=='race_evaluators' else 'entries_json' if table=='race_entries' else 'edits_json'})
        VALUES(?, ?)
        ON CONFLICT(race_id) DO UPDATE SET
        { 'evaluators_json' if table=='race_evaluators' else 'entries_json' if table=='race_entries' else 'edits_json'}=excluded.{ 'evaluators_json' if table=='race_evaluators' else 'entries_json' if table=='race_entries' else 'edits_json'}
    """, (race_id, json_text))
    conn.commit()

def db_get(conn, table, race_id):
    cur = conn.cursor()
    col = 'evaluators_json' if table=='race_evaluators' else 'entries_json' if table=='race_entries' else 'edits_json'
    cur.execute(f"SELECT {col} FROM {table} WHERE race_id=?", (race_id,))
    row = cur.fetchone()
    return row[0] if row else None

# ---------------------------
# Utility
# ---------------------------
def safe_name(s: str) -> str:
    # 列名に使うので少し整形（空白を_へ）
    s = (s or "").strip()
    s = s.replace(" ", "_").replace("　", "_")
    return s

def normalize_training(x: str) -> str:
    if x is None:
        return ""
    s = str(x).strip()
    # ありがちなブレ補正
    if s in ["Ａ", "あ", "a", "A"]:
        return "A"
    if s in ["Ｂ", "b", "B"]:
        return "B"
    if s in ["Ｓ", "s", "S"]:
        return "S"
    return s

# 印の共通選択肢（全評価者で共通）
MARK_OPTIONS = ["", "◎", "○", "▲", "△", "☆", "消"]

def pick_axis(ranked_df: pd.DataFrame, mode: str):
    # mode: "総合点1位" / "◎数最多" / "上位数最多"
    df = ranked_df.copy()

    if mode == "◎数最多":
        df = df.sort_values(["◎数", "総合点", "上位数(◎○▲)"], ascending=False)
    elif mode == "上位数最多":
        df = df.sort_values(["上位数(◎○▲)", "総合点", "◎数"], ascending=False)
    else:
        df = df.sort_values(["総合点", "◎数", "上位数(◎○▲)"], ascending=False)

    axis1_no = int(df.iloc[0]["馬番"])
    axis_name = str(df.iloc[0]["馬名"])
    reason = f"総合点={int(df.iloc[0]['総合点'])}, ◎数={int(df.iloc[0]['◎数'])}, 上位数={int(df.iloc[0]['上位数(◎○▲)'])}"
    return axis1_no, axis_name, reason

def comb2(n: int) -> int:
    return n * (n - 1) // 2


def suggest_wide(top_horses, max_tickets=6):
    return list(itertools.combinations(top_horses, 2))[:max_tickets]

def suggest_umaren(top_horses, max_tickets=6):
    return list(itertools.combinations(top_horses, 2))[:max_tickets]

def suggest_sanrenpuku(top_horses, max_tickets=10):
    return list(itertools.combinations(top_horses, 3))[:max_tickets]

# ---------------------------
# レース指定（曜日バグ回避あり）
# ---------------------------
venues = ["東京", "中山", "阪神", "京都", "中京", "小倉", "新潟", "福島", "札幌", "函館"]

st.markdown('<div class="jra-card">', unsafe_allow_html=True)

st.subheader("レース指定")
use_simple_date = st.checkbox("曜日表示が崩れる場合は簡易日付入力を使う（回避策）", value=False)

c1, c2, c3 = st.columns(3)
with c2:
    v = st.selectbox("競馬場", venues, index=2)
with c3:
    rno = st.selectbox("レース番号", list(range(1, 13)), index=10)

with c1:
    if not use_simple_date:
        d = st.date_input("開催日", value=date.today())
    else:
        today = date.today()
        y = st.selectbox("年", list(range(today.year - 1, today.year + 2)), index=1)
        m = st.selectbox("月", list(range(1, 13)), index=today.month - 1)
        last_day = calendar.monthrange(y, m)[1]
        day = st.selectbox("日", list(range(1, last_day + 1)), index=min(today.day, last_day) - 1)
        d = date(y, m, day)

race_id = f"{d.isoformat()}_{v}_{int(rno):02d}R"
st.caption(f"レースID: {race_id}")

conn = get_conn()

st.markdown('</div>', unsafe_allow_html=True)
st.divider()

# ---------------------------
# 出走表（CSV貼り付け）＋保存
# ---------------------------
st.markdown('<div class="jra-card">', unsafe_allow_html=True)

st.subheader("出走表（CSV貼り付け）")
st.write("推奨列：枠,馬番,馬名,騎手（単勝は任意）")

saved_entries_json = db_get(conn, "race_entries", race_id)
if saved_entries_json:
    st.success("このレースの出走表は保存済みです（必要ならCSVを貼り直して上書きできます）。")

sample = "枠,馬番,馬名,騎手,単勝\n1,1,サンプルホース,○○,3.1\n1,2,テストホース,△△,12.4\n2,3,ダミーホース,□□,\n2,4,ミニマムホース,◇◇,5.8"
csv_text = st.text_area("CSV", value=sample if not saved_entries_json else "", height=140)

def parse_entries(csv_text: str):
    df = pd.read_csv(pd.io.common.StringIO(csv_text))
    required_cols = ["枠", "馬番", "馬名", "騎手"]
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"列「{col}」がありません。最低限 {required_cols} が必要です。")
    df["枠"] = df["枠"].astype(int)
    df["馬番"] = df["馬番"].astype(int)
    if "単勝" not in df.columns:
        df["単勝"] = ""
    df["単勝"] = df["単勝"].astype(str).replace({"nan": ""})
    return df

entries_df = None
if saved_entries_json and not csv_text.strip():
    # DBの保存出走表を使う
    entries_df = pd.DataFrame(json.loads(saved_entries_json))
else:
    # 入力されたCSVを使う
    try:
        entries_df = parse_entries(csv_text)
        display_df = entries_df.reset_index(drop=True)

    except Exception as e:
        st.error(f"CSVが読めません：{e}")
        st.stop()
# インデックス（0,1,2,...）を消すための表示用DataFrame
display_df = entries_df.reset_index(drop=True)

st.subheader("出走表（枠色表示）")

sty = style_shutuba(display_df)

# 念のため：pandasのバージョンによっては.hideが無いのでtryで分岐
try:
    sty = sty.hide(axis="index")
except Exception:
    pass

st.markdown(sty.to_html(), unsafe_allow_html=True)


c_save1, c_save2 = st.columns([1, 3])
with c_save1:
    if st.button("出走表を保存", type="primary"):
        db_set(conn, "race_entries", race_id, json.dumps(entries_df.to_dict(orient="records"), ensure_ascii=False))
        st.success("出走表を保存しました。")
with c_save2:
    st.caption("※出走表を保存すると、次回は貼り付けなしでこのレースを開けます。")

st.markdown('</div>', unsafe_allow_html=True)
st.divider()

# ---------------------------
# 評価者（列）管理
# ---------------------------
st.markdown('<div class="jra-card">', unsafe_allow_html=True)

st.subheader("評価者（印の列）を追加・変更")

eval_json = db_get(conn, "race_evaluators", race_id)
evaluators = json.loads(eval_json) if eval_json else []

col_add1, col_add2, col_add3 = st.columns([2, 1, 2])
with col_add1:
    new_eval = st.text_input("評価者名（例：A氏 / B氏 / 自分）", value="")
with col_add2:
    if st.button("追加"):
        name = safe_name(new_eval)
        if name and name not in evaluators:
            evaluators.append(name)
            db_set(conn, "race_evaluators", race_id, json.dumps(evaluators, ensure_ascii=False))
            st.success(f"追加しました：{name}")
        elif not name:
            st.warning("空欄は追加できません。")
        else:
            st.warning("同名が既にあります。")
with col_add3:
    st.caption("評価者は何人でも追加できます。各評価者につき「◯◯_印」列が増えます。")

if evaluators:
    st.write("現在の評価者：")
    # リネーム（わかりやすく）
    new_names = []
    for i, name in enumerate(evaluators):
        cA, cB = st.columns([3, 1])
        with cA:
            nn = st.text_input(f"名前{i+1}", value=name, key=f"rename_{race_id}_{i}")
        with cB:
            if st.button("削除", key=f"del_{race_id}_{i}"):
                evaluators = [x for x in evaluators if x != name]
                db_set(conn, "race_evaluators", race_id, json.dumps(evaluators, ensure_ascii=False))
                st.success(f"削除しました：{name}")
                st.rerun()
        new_names.append(safe_name(nn))
    if st.button("名前の変更を反映"):
        # 重複と空を除去しつつ順序維持
        cleaned = []
        for x in new_names:
            if x and x not in cleaned:
                cleaned.append(x)
        evaluators = cleaned
        db_set(conn, "race_evaluators", race_id, json.dumps(evaluators, ensure_ascii=False))
        st.success("名前を反映しました。")
else:
    st.info("評価者が未登録です。上で追加してください（例：自分 / A氏 / B氏）。")

st.markdown('</div>', unsafe_allow_html=True)
st.divider()

# ---------------------------
# 重み（印は自由入力なので、点数表だけ用意）
# ---------------------------
st.markdown('<div class="jra-card">', unsafe_allow_html=True)

st.subheader("重み設定（印は自由入力 → ここで点数化）")
st.write("印は自由入力です。ここで「印→点数」の対応を作ると、指数と買い目が出せます。")

default_mark_rows = [
    {"印": "", "点": 0},
    {"印": "◎", "点": 6},
    {"印": "○", "点": 4},
    {"印": "▲", "点": 3},
    {"印": "△", "点": 2},
    {"印": "☆", "点": 1},
    {"印": "消", "点": -3},
]
mw_edit = st.data_editor(
    pd.DataFrame(default_mark_rows),
    use_container_width=True,
    hide_index=True,
    num_rows="dynamic"  # 印は無制限に追加可能
)

mark_w = {}
for _, r in mw_edit.iterrows():
    m = (str(r.get("印", "") or "")).strip()
    try:
        p = int(r.get("点", 0))
    except Exception:
        p = 0
    if m not in mark_w:
        mark_w[m] = p
if "" not in mark_w:
    mark_w[""] = 0

train_w = {"": 0, "S": 3, "A": 2, "B": 1}  # 調教は1列・固定
train_options = ["", "S", "A", "B"]
st.markdown('</div>', unsafe_allow_html=True)

st.divider()

# ---------------------------
# 入力表（複数評価者の印を横並び）
# ---------------------------
st.markdown('<div class="jra-card">', unsafe_allow_html=True)

st.subheader("入力（印を横並びで入力）")
st.caption("英語表示が出やすい『行追加/削除』は使わない設定にしています（固定行）。")

# ベース表
base = entries_df[["枠", "馬番", "馬名", "騎手"]].copy()
if "単勝" in entries_df.columns:
    base["単勝"] = entries_df["単勝"]
base["調教"] = ""  # 1列のみ
base["メモ"] = ""

# 評価者の印列を作る
for name in evaluators:
    base[f"{name}_印"] = ""

# 保存済み編集があれば読み込み
edits_json = db_get(conn, "race_edits", race_id)
if edits_json:
    saved = pd.DataFrame(json.loads(edits_json))
    # ある列だけ上書き（将来の評価者増減に対応）
    for col in base.columns:
        if col in saved.columns and len(saved) == len(base):
            base[col] = saved[col]

# data_editor（英語UIを減らす：固定行）
column_config = {
    "調教": st.column_config.SelectboxColumn("調教", options=train_options),
    "単勝": st.column_config.TextColumn("単勝（任意）") if "単勝" in base.columns else None,
    "メモ": st.column_config.TextColumn("メモ（任意）"),
}
# 印列は自由入力（Text）
for name in evaluators:
    column_config[f"{name}_印"] = st.column_config.SelectboxColumn(
        f"{name}_印",
        options=MARK_OPTIONS
    )


# None除去
column_config = {k: v for k, v in column_config.items() if v is not None}

edited = st.data_editor(
    base,
    use_container_width=True,
    hide_index=True,
    num_rows="fixed",
    column_config=column_config
)

# 調教の正規化（あ→A など）
edited["調教"] = edited["調教"].apply(normalize_training)

cE1, cE2 = st.columns([1, 3])
with cE1:
    if st.button("入力を保存", type="primary"):
        db_set(conn, "race_edits", race_id, json.dumps(edited.to_dict(orient="records"), ensure_ascii=False))
        st.success("保存しました。")
with cE2:
    st.caption("保存先：keiba_app フォルダ内の keiba_app.sqlite3")
st.markdown('</div>', unsafe_allow_html=True)

st.divider()

# ---------------------------
# 指数（集計）
# ---------------------------
st.markdown('<div class="jra-card">', unsafe_allow_html=True)

st.subheader("集計（指数ランキング）")

# 合計点＝(全評価者の印点の合計) + (調教点)
score_df = edited.copy()
score_df["印合計点"] = 0

# ◎数 / 上位数(◎○▲) / 消数 をカウントする列を作る
score_df["◎数"] = 0
score_df["上位数(◎○▲)"] = 0
score_df["消数"] = 0

top_marks = {"◎", "○", "▲"}
for name in evaluators:
    col = f"{name}_印"
    if col in score_df.columns:
        s = score_df[col].astype(str).str.strip()
        score_df["◎数"] += (s == "◎").astype(int)
        score_df["上位数(◎○▲)"] += s.isin(top_marks).astype(int)
        score_df["消数"] += (s == "消").astype(int)

for name in evaluators:
    col = f"{name}_印"
    if col in score_df.columns:
        score_df["印合計点"] += score_df[col].apply(lambda x: mark_w.get((str(x or "")).strip(), 0))

score_df["調教点"] = score_df["調教"].apply(lambda x: train_w.get(normalize_training(x), 0))
score_df["総合点"] = score_df["印合計点"] + score_df["調教点"]

ranked = score_df.sort_values(["総合点", "印合計点"], ascending=False).reset_index(drop=True)

show_cols = ["枠", "馬番", "馬名", "騎手"]
if "単勝" in ranked.columns:
    show_cols.append("単勝")

show_cols += ["調教", "◎数", "上位数(◎○▲)", "消数", "印合計点", "調教点", "総合点"]

# 代表として印列も表示（多すぎるなら後で折りたたみUIにする）
show_cols += [f"{name}_印" for name in evaluators]

st.dataframe(ranked[show_cols], use_container_width=True, hide_index=True)
st.markdown('</div>', unsafe_allow_html=True)

st.divider()

# ---------------------------
# 買い目おすすめ（ルールベース）
# ---------------------------
st.markdown('<div class="jra-card">', unsafe_allow_html=True)

st.subheader("買い目おすすめ（モード切替）")

colM1, colM2, colM3 = st.columns(3)
with colM1:
    bet_mode = st.radio(
        "出し方",
        ["フォーメーション（軸流し）", "ボックス", "組み合わせ一覧（上位から羅列）"],
        horizontal=True
    )
with colM2:
    axis_rule = st.selectbox("軸の決め方", ["総合点1位", "◎数最多", "上位数最多"])
with colM3:
    bet_types = st.multiselect("券種", ["ワイド", "馬連", "三連複"], default=["ワイド", "馬連"])
colX1, colX2 = st.columns(2)
with colX1:
    axis_select_mode = st.radio("軸の選び方", ["自動", "手動"], horizontal=True)
with colX2:
    axis_count = st.radio("軸の頭数（フォーメーション）", ["1頭軸", "2頭軸"], horizontal=True)


colA, colB, colC = st.columns(3)
with colA:
    n_top = st.slider("候補に使う上位頭数", 3, min(12, len(ranked)), min(6, len(ranked)))
with colB:
    max_tickets = st.slider("最大点数（目安）", 1, 30, 10)
with colC:
    opponent_n = st.slider("相手頭数（フォーメーション用）", 2, min(12, len(ranked)), min(5, len(ranked)))

# 候補（総合点上位）
cand = ranked.head(n_top).copy()
cand_list = cand["馬番"].astype(int).tolist()
cand_names = cand.set_index("馬番")["馬名"].to_dict()
st.write("候補（総合点上位）:", " / ".join([f"{hn} {cand_names[hn]}" for hn in cand_list]))

# 候補（総合点上位）から選ぶための辞書
cand = ranked.head(n_top).copy()
cand_list = cand["馬番"].astype(int).tolist()
cand_names = cand.set_index("馬番")["馬名"].to_dict()

# 軸を決める（自動 or 手動）
if axis_select_mode == "自動":
    axis1_no, axis1_name, axis_reason = pick_axis(ranked, axis_rule)
    axis2_no = None
    axis2_name = ""
    st.info(f"軸: {axis1_no} {axis1_name}（自動 / {axis_rule}: {axis_reason}）")

else:
    axis1_no = st.selectbox("軸①（候補から選択）", cand_list, format_func=lambda x: f"{x} {cand_names.get(x,'')}")
    axis1_name = cand_names.get(axis1_no, "")
    axis2_no = None
    axis2_name = ""
    if axis_count == "2頭軸":
        axis2_no = st.selectbox("軸②（候補から選択）", [x for x in cand_list if x != axis1_no],
                                format_func=lambda x: f"{x} {cand_names.get(x,'')}")
        axis2_name = cand_names.get(axis2_no, "")
        st.info(f"軸: {axis1_no} {axis1_name} ＆ {axis2_no} {axis2_name}（手動）")
    else:
        st.info(f"軸: {axis1_no} {axis1_name}（手動）")


# フォーメーション相手（候補上位から軸を除外）
opp_pool = [x for x in cand_list if x != axis1_no]

def render_table(title, rows):
    st.markdown(f"### {title}")
    if not rows:
        st.write("該当なし")
        return
    st.table(pd.DataFrame([{"組み合わせ": r} for r in rows]))

# モードごとに出し方を変える
if bet_mode == "フォーメーション（軸流し）":
    # 相手プール（候補上位から軸を除外）
    axes = [axis1_no] + ([axis2_no] if (axis_count == "2頭軸" and axis2_no is not None) else [])
    opp_pool = [x for x in cand_list if x not in axes]
    opp = opp_pool[:opponent_n]

    if "ワイド" in bet_types:
        if axis_count == "1頭軸":
            tickets = [f"{axis1_no}-{b}" for b in opp][:max_tickets]
            render_table(f"ワイド（1頭軸 {axis1_no} → 相手 {len(opp)}頭 / {len(tickets)}点）", tickets)
        else:
            # 2頭軸のワイドは「軸同士」＋「各軸-相手」
            tickets = []
            tickets.append(f"{axis1_no}-{axis2_no}")
            tickets += [f"{axis1_no}-{b}" for b in opp]
            tickets += [f"{axis2_no}-{b}" for b in opp]
            tickets = tickets[:max_tickets]
            render_table(f"ワイド（2頭軸 {axis1_no},{axis2_no} / {len(tickets)}点）", tickets)

    if "馬連" in bet_types:
        if axis_count == "1頭軸":
            tickets = [f"{axis1_no}-{b}" for b in opp][:max_tickets]
            render_table(f"馬連（1頭軸 {axis1_no} → 相手 {len(opp)}頭 / {len(tickets)}点）", tickets)
        else:
            # 2頭軸の馬連は基本「軸同士」＋「各軸-相手」
            tickets = []
            tickets.append(f"{axis1_no}-{axis2_no}")
            tickets += [f"{axis1_no}-{b}" for b in opp]
            tickets += [f"{axis2_no}-{b}" for b in opp]
            tickets = tickets[:max_tickets]
            render_table(f"馬連（2頭軸 {axis1_no},{axis2_no} / {len(tickets)}点）", tickets)

    if "三連複" in bet_types:
        if axis_count == "1頭軸":
            # 1頭軸流し：軸-相手-相手
            k = min(len(opp), opponent_n)
            while k >= 2 and comb2(k) > max_tickets:
                k -= 1
            opp2 = opp[:k]
            combos = list(itertools.combinations(opp2, 2))
            tickets = [f"{axis1_no}-{a}-{b}" for a, b in combos]
            render_table(f"三連複（1頭軸 {axis1_no} / 相手 {k}頭 → {len(tickets)}点）", tickets)
        else:
            # 2頭軸流し：軸1-軸2-相手
            # 点数 = 相手頭数
            k = min(len(opp), opponent_n, max_tickets)
            opp2 = opp[:k]
            tickets = [f"{axis1_no}-{axis2_no}-{c}" for c in opp2]
            render_table(f"三連複（2頭軸 {axis1_no},{axis2_no} / 相手 {k}頭 → {len(tickets)}点）", tickets)


elif bet_mode == "ボックス":
    top = cand_list[:n_top]

    if "ワイド" in bet_types:
        combos = list(itertools.combinations(top, 2))[:max_tickets]
        tickets = [f"{a}-{b}" for a, b in combos]
        render_table(f"ワイドBOX（{len(top)}頭から / {len(tickets)}点）", tickets)

    if "馬連" in bet_types:
        combos = list(itertools.combinations(top, 2))[:max_tickets]
        tickets = [f"{a}-{b}" for a, b in combos]
        render_table(f"馬連BOX（{len(top)}頭から / {len(tickets)}点）", tickets)

    if "三連複" in bet_types:
        combos = list(itertools.combinations(top, 3))[:max_tickets]
        tickets = [f"{a}-{b}-{c}" for a, b, c in combos]
        render_table(f"三連複BOX（{len(top)}頭から / {len(tickets)}点）", tickets)

else:
    # 既存の「上位から羅列」方式（今までのやつに近い）
    top = cand_list
    per_type = max(1, max_tickets // max(1, len(bet_types)))

    if "ワイド" in bet_types:
        combos = list(itertools.combinations(top, 2))[:per_type]
        tickets = [f"{a}-{b}" for a, b in combos]
        render_table(f"ワイド（上位から / {len(tickets)}点）", tickets)

    if "馬連" in bet_types:
        combos = list(itertools.combinations(top, 2))[:per_type]
        tickets = [f"{a}-{b}" for a, b in combos]
        render_table(f"馬連（上位から / {len(tickets)}点）", tickets)

    if "三連複" in bet_types:
        combos = list(itertools.combinations(top, 3))[:per_type]
        tickets = [f"{a}-{b}-{c}" for a, b, c in combos]
        render_table(f"三連複（上位から / {len(tickets)}点）", tickets)
st.markdown('</div>', unsafe_allow_html=True)
