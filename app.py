import streamlit as st
import sqlite3
from datetime import datetime
import uuid

# ============================================================
# DB接続
# ============================================================
conn = sqlite3.connect("safetylink.db", check_same_thread=False)
cur = conn.cursor()

# ============================================================
# テーブル作成
# ============================================================
cur.execute("""
CREATE TABLE IF NOT EXISTS drivers (
    driver_id TEXT PRIMARY KEY,
    name TEXT,
    license_type TEXT,
    license_expiry TEXT,
    health_check TEXT,
    accidents INTEGER,
    last_rest_hours INTEGER
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS vehicles (
    vehicle_id TEXT PRIMARY KEY,
    inspection TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS operations (
    ref_id TEXT PRIMARY KEY,
    driver_id TEXT,
    vehicle_id TEXT,
    date TEXT,
    origin TEXT,
    destination TEXT,
    client TEXT,
    passengers INTEGER,
    category TEXT,
    created_at TEXT
)
""")

conn.commit()

# ============================================================
# 追加：運行ステータス列（なければ追加）
# ============================================================
try:
    cur.execute("ALTER TABLE operations ADD COLUMN status TEXT DEFAULT '未出発'")
except:
    pass

# ============================================================
# 追加：運行完了時刻（なければ追加）
# ============================================================
try:
    cur.execute("ALTER TABLE operations ADD COLUMN completed_at TEXT")
except:
    pass
# ============================================================
# 追加：出発時刻（なければ追加）
# ============================================================
try:
    cur.execute("ALTER TABLE operations ADD COLUMN started_at TEXT")
except:
    pass

# ============================================================
# 追加：点呼ログテーブル
# ============================================================
cur.execute("""
CREATE TABLE IF NOT EXISTS driver_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ref_id TEXT,
    driver_id TEXT,
    health INTEGER,
    drink INTEGER,
    license INTEGER,
    vehicle INTEGER,
    timestamp TEXT
)
""")
# ============================================================
# UIデザイン（カード・バッジ）
# ============================================================
st.markdown("""
<style>
.card {
    padding: 15px;
    margin: 10px 0;
    border-radius: 10px;
    background-color: #ffffff;
    box-shadow: 0 2px 6px rgba(0,0,0,0.15);
}
.badge-ok {
    color: white;
    background-color: #4CAF50;
    padding: 3px 8px;
    border-radius: 5px;
}
.badge-ng {
    color: white;
    background-color: #F44336;
    padding: 3px 8px;
    border-radius: 5px;
}
</style>
""", unsafe_allow_html=True)

# ============================================================
# UIタイトル
# ============================================================
st.title("SafetyLink 管理画面（統合版・ガード付き）")

# ============================================================
# メニュー
# ============================================================
menu = st.sidebar.selectbox(
    "メニュー",
    ["ドライバー管理", "車両管理", "運行管理","依頼者画面","ドライバー画面"]
)

# ============================================================
# 🟦 ドライバー管理
# ============================================================
if menu == "ドライバー管理":
    st.header("ドライバー管理")
    sub = st.radio("操作を選択", ["一覧表示", "新規登録", "編集", "削除"])

    # 一覧表示
    if sub == "一覧表示":
        st.subheader("ドライバー一覧")
        cur.execute("SELECT * FROM drivers")
        for r in cur.fetchall():
            st.write(r)

    # 新規登録
    elif sub == "新規登録":
        st.subheader("新規ドライバー登録")
        driver_id = st.text_input("ドライバーID（例：DRV003）")
        name = st.text_input("氏名")
        license_type = st.selectbox("免許種別", ["一種免許", "二種免許"])
        license_expiry = st.date_input("免許有効期限")
        health_check = st.date_input("健康診断日")
        accidents = st.number_input("事故件数", min_value=0, step=1)
        last_rest_hours = st.number_input("休息時間（h）", min_value=0, step=1)

        if st.button("登録"):
            cur.execute("""
                INSERT INTO drivers VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (driver_id, name, license_type, str(license_expiry),
                  str(health_check), accidents, last_rest_hours))
            conn.commit()
            st.success("登録しました")

    # 編集
    elif sub == "編集":
        st.subheader("ドライバー編集")
        cur.execute("SELECT driver_id FROM drivers")
        ids = [r[0] for r in cur.fetchall()]

        if not ids:
            st.warning("ドライバーが登録されていません。")
            st.stop()

        target = st.selectbox("編集するドライバーID", ids)

        cur.execute("SELECT * FROM drivers WHERE driver_id=?", (target,))
        d = cur.fetchone()

        # ---- ガード ----
        if d is None:
            st.error("選択したドライバーIDのデータが存在しません。")
            st.stop()

        name = st.text_input("氏名", d[1])
        license_type = st.selectbox("免許種別", ["一種免許", "二種免許"], index=0 if d[2]=="一種免許" else 1)
        license_expiry = st.date_input("免許有効期限", datetime.strptime(d[3], "%Y-%m-%d"))
        health_check = st.date_input("健康診断日", datetime.strptime(d[4], "%Y-%m-%d"))
        accidents = st.number_input("事故件数", min_value=0, step=1, value=d[5])
        last_rest_hours = st.number_input("休息時間（h）", min_value=0, step=1, value=d[6])

        if st.button("更新"):
            cur.execute("""
                UPDATE drivers SET name=?, license_type=?, license_expiry=?, 
                health_check=?, accidents=?, last_rest_hours=? WHERE driver_id=?
            """, (name, license_type, str(license_expiry), str(health_check),
                  accidents, last_rest_hours, target))
            conn.commit()
            st.success("更新しました")

    # 削除
    elif sub == "削除":
        st.subheader("ドライバー削除")
        cur.execute("SELECT driver_id FROM drivers")
        ids = [r[0] for r in cur.fetchall()]

        if not ids:
            st.warning("削除できるドライバーがいません。")
            st.stop()

        target = st.selectbox("削除するドライバーID", ids)

        if st.button("削除"):
            cur.execute("DELETE FROM drivers WHERE driver_id=?", (target,))
            conn.commit()
            st.success("削除しました")

# ============================================================
# 🟩 車両管理
# ============================================================
elif menu == "車両管理":
    st.header("車両管理")
    sub = st.radio("操作を選択", ["一覧表示", "新規登録", "編集", "削除"])

    # 一覧表示
    if sub == "一覧表示":
        st.subheader("車両一覧")
        cur.execute("SELECT * FROM vehicles")
        for r in cur.fetchall():
            st.write(r)

    # 新規登録
    elif sub == "新規登録":
        st.subheader("新規車両登録")
        vehicle_id = st.text_input("車両ID（例：BUS003）")
        inspection = st.date_input("点検日")

        if st.button("登録"):
            cur.execute("INSERT INTO vehicles VALUES (?, ?)",
                        (vehicle_id, str(inspection)))
            conn.commit()
            st.success("登録しました")

    # 編集
    elif sub == "編集":
        st.subheader("車両編集")
        cur.execute("SELECT vehicle_id FROM vehicles")
        ids = [r[0] for r in cur.fetchall()]

        if not ids:
            st.warning("車両が登録されていません。")
            st.stop()

        target = st.selectbox("編集する車両ID", ids)

        cur.execute("SELECT * FROM vehicles WHERE vehicle_id=?", (target,))
        v = cur.fetchone()

        # ---- ガード ----
        if v is None:
            st.error("選択した車両IDのデータが存在しません。")
            st.stop()

        inspection = st.date_input("点検日", datetime.strptime(v[1], "%Y-%m-%d"))

        if st.button("更新"):
            cur.execute("UPDATE vehicles SET inspection=? WHERE vehicle_id=?",
                        (str(inspection), target))
            conn.commit()
            st.success("更新しました")

    # 削除
    elif sub == "削除":
        st.subheader("車両削除")
        cur.execute("SELECT vehicle_id FROM vehicles")
        ids = [r[0] for r in cur.fetchall()]

        if not ids:
            st.warning("削除できる車両がありません。")
            st.stop()

        target = st.selectbox("削除する車両ID", ids)

        if st.button("削除"):
            cur.execute("DELETE FROM vehicles WHERE vehicle_id=?", (target,))
            conn.commit()
            st.success("削除しました")

# ============================================================
# 🟥 運行管理（operations CRUD）
# ============================================================
elif menu == "運行管理":
    st.header("運行管理")
    sub = st.radio("操作を選択", ["一覧表示", "新規登録（照会番号発行）", "編集", "削除"])

    # 一覧表示
    if sub == "一覧表示":
        st.subheader("運行一覧")
        cur.execute("SELECT * FROM operations")
        rows = cur.fetchall()

        for r in rows:
            st.write(
                f"照会番号：{r[0]} / "
                f"ドライバー：{r[1]} / "
                f"日付：{r[3]} / "
                f"ステータス：{r[10]} / "
                f"出発時刻：{r[12] if len(r) > 12 and r[12] else '---'} / "
                f"完了時刻：{r[11] if len(r) > 11 and r[11] else '---'}"
            )




    # 新規登録
    elif sub == "新規登録（照会番号発行）":
        st.subheader("運行新規登録")

        cur.execute("SELECT driver_id FROM drivers")
        drivers_list = [r[0] for r in cur.fetchall()]

        cur.execute("SELECT vehicle_id FROM vehicles")
        vehicles_list = [r[0] for r in cur.fetchall()]

        if not drivers_list or not vehicles_list:
            st.error("ドライバーまたは車両が登録されていません。")
            st.stop()

        driver_id = st.selectbox("ドライバーID", drivers_list)
        vehicle_id = st.selectbox("車両ID", vehicles_list)

        date = st.date_input("運行日")
        origin = st.text_input("出発地")
        destination = st.text_input("目的地")
        client = st.text_input("依頼側（学校・企業名）")
        passengers = st.number_input("乗車人数", min_value=0, step=1)
        category = st.selectbox("運行種別", ["送迎", "貸切", "部活遠征", "その他"])

        if st.button("照会番号を発行して登録"):
            ref_id = str(uuid.uuid4())[:8]
            cur.execute("""
                INSERT INTO operations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ref_id, driver_id, vehicle_id,
                date.strftime("%Y-%m-%d"),
                origin, destination, client,
                passengers, category,
                datetime.now().strftime("%Y-%m-%d %H:%M")
            ))
            conn.commit()
            st.success(f"登録完了！照会番号：{ref_id}")

    # 編集
    elif sub == "編集":
        st.subheader("運行編集")

        cur.execute("SELECT ref_id FROM operations")
        ops = [r[0] for r in cur.fetchall()]

        if not ops:
            st.warning("運行データがありません。")
            st.stop()

        target = st.selectbox("編集する運行（照会番号）", ops)

        cur.execute("SELECT * FROM operations WHERE ref_id=?", (target,))
        op = cur.fetchone()

        # ---- ガード ----
        if op is None:
            st.error("選択した運行データが存在しません。")
            st.stop()

        cur.execute("SELECT driver_id FROM drivers")
        drivers_list = [r[0] for r in cur.fetchall()]

        cur.execute("SELECT vehicle_id FROM vehicles")
        vehicles_list = [r[0] for r in cur.fetchall()]

        driver_id = st.selectbox("ドライバーID", drivers_list, index=drivers_list.index(op[1]))
        vehicle_id = st.selectbox("車両ID", vehicles_list, index=vehicles_list.index(op[2]))

        date = st.date_input("運行日", datetime.strptime(op[3][:10], "%Y-%m-%d"))
        origin = st.text_input("出発地", op[4])
        destination = st.text_input("目的地", op[5])
        client = st.text_input("依頼側", op[6])
        passengers = st.number_input("乗車人数", min_value=0, step=1, value=op[7])
        category = st.selectbox("運行種別", ["送迎", "貸切", "部活遠征", "その他"],
                                index=["送迎","貸切","部活遠征","その他"].index(op[8]))

        if st.button("更新"):
            cur.execute("""
                UPDATE operations SET driver_id=?, vehicle_id=?, date=?, origin=?, 
                destination=?, client=?, passengers=?, category=? WHERE ref_id=?
            """, (
                driver_id, vehicle_id,
                date.strftime("%Y-%m-%d"),
                origin, destination, client,
                passengers, category, target
            ))
            conn.commit()
            st.success("更新しました")

    # 削除
    elif sub == "削除":
        st.subheader("運行削除")
        cur.execute("SELECT ref_id FROM operations")
        ops = [r[0] for r in cur.fetchall()]

        if not ops:
            st.warning("削除できる運行データがありません。")
            st.stop()

        target = st.selectbox("削除する運行（照会番号）", ops)

        if st.button("削除"):
            cur.execute("DELETE FROM operations WHERE ref_id=?", (target,))
            conn.commit()
            st.success("削除しました")
# ============================================================
# 🟦 依頼者用画面（照会番号で安全チェック）
# ============================================================

elif menu == "依頼者画面":
    st.header("依頼者用 安全確認画面")

    ref_id = st.text_input("照会番号を入力してください")

    if st.button("確認する"):
        cur.execute("SELECT * FROM operations WHERE ref_id=?", (ref_id,))
        op = cur.fetchone()

        if op is None:
            st.error("この照会番号の運行は存在しません。")
            st.stop()

        # 運行情報
        st.subheader("運行情報")
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.write(f"出発地：{op[4]}")
        st.write(f"目的地：{op[5]}")
        st.write(f"運行日：{op[3]}")
        st.write(f"ドライバーID：{op[1]}")
        st.write(f"車両ID：{op[2]}")
        st.write(f"出発時刻：{op[12] if len(op) > 12 and op[12] else '---'}")
        st.write(f"完了時刻：{op[11] if len(op) > 11 and op[11] else '---'}")
        st.markdown("</div>", unsafe_allow_html=True)



        # ドライバー情報
        cur.execute("SELECT * FROM drivers WHERE driver_id=?", (op[1],))
        d = cur.fetchone()

        st.subheader("ドライバー安全情報")
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.write(f"氏名：{d[1]}")
        st.write(f"免許種別：{d[2]}")
        st.write(f"免許有効期限：{d[3]}")
        st.write(f"健康診断日：{d[4]}")
        st.write(f"事故件数：{d[5]}")
        st.write(f"休息時間：{d[6]} 時間")
        st.markdown("</div>", unsafe_allow_html=True)

        # 車両情報
        cur.execute("SELECT * FROM vehicles WHERE vehicle_id=?", (op[2],))
        v = cur.fetchone()

        st.subheader("車両安全情報")
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.write(f"点検日：{v[1]}")
        st.markdown("</div>", unsafe_allow_html=True)

        # ============================================================
        # 点呼ログ表示（ここも if の中）
        # ============================================================
        st.subheader("点呼ログ")

        cur.execute("SELECT * FROM driver_logs WHERE ref_id=?", (ref_id,))
        logs = cur.fetchall()

        if logs:
            for log in logs:
                st.markdown("<div class='card'>", unsafe_allow_html=True)
                st.write(f"点呼日時：{log[7]}")

                st.markdown(
                    f"体調：{'<span class=\"badge-ok\">OK</span>' if log[3] else '<span class=\"badge-ng\">NG</span>'} / "
                    f"飲酒：{'<span class=\"badge-ok\">OK</span>' if log[4] else '<span class=\"badge-ng\">NG</span>'} / "
                    f"免許：{'<span class=\"badge-ok\">OK</span>' if log[5] else '<span class=\"badge-ng\">NG</span>'} / "
                    f"車両点検：{'<span class=\"badge-ok\">OK</span>' if log[6] else '<span class=\"badge-ng\">NG</span>'}",
                    unsafe_allow_html=True
                )

                st.markdown("</div>", unsafe_allow_html=True)

        else:
            st.info("点呼はまだ行われていません。")

   

# ============================================================
# 🟥 ドライバー用画面（出発前点呼）
# ============================================================

elif menu == "ドライバー画面":
    st.header("ドライバー用 出発前チェック")

    # --- セッション状態 ---
    if "driver_id" not in st.session_state:
        st.session_state.driver_id = ""
    if "ops" not in st.session_state:
        st.session_state.ops = []
    if "selected_ref" not in st.session_state:
        st.session_state.selected_ref = None

    # --- ドライバーID入力 ---
    st.session_state.driver_id = st.text_input(
        "あなたのドライバーIDを入力してください",
        value=st.session_state.driver_id
    )

    if st.button("運行を表示"):
        today = datetime.now().strftime("%Y-%m-%d")
        cur.execute("SELECT * FROM operations WHERE driver_id=? AND date=?", 
                    (st.session_state.driver_id, today))
        st.session_state.ops = cur.fetchall()

    # --- 運行一覧表示 ---
    if st.session_state.ops:
        st.subheader("本日の運行一覧")
        for op in st.session_state.ops:
            st.markdown(
                f"<div class='card'>"
                f"<b>照会番号：</b>{op[0]}<br>"
                f"<b>出発地：</b>{op[4]} → <b>目的地：</b>{op[5]}<br>"
                f"<b>依頼側：</b>{op[6]}<br>"
                f"<b>乗車人数：</b>{op[7]} 名<br>"
                f"<b>ステータス：</b>{op[9]}"
                f"</div>",
                unsafe_allow_html=True
             )


        # 運行選択
        ref_ids = [op[0] for op in st.session_state.ops]
        st.session_state.selected_ref = st.selectbox(
            "点呼する運行を選択",
            ref_ids,
            index=ref_ids.index(st.session_state.selected_ref)
            if st.session_state.selected_ref in ref_ids else 0
        )
        # 選択した運行の詳細表示
        cur.execute("SELECT * FROM operations WHERE ref_id=?", (st.session_state.selected_ref,))
        selected_op = cur.fetchone()

        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.write(f"出発地：{selected_op[4]}")
        st.write(f"目的地：{selected_op[5]}")
        st.write(f"依頼側：{selected_op[6]}")
        st.write(f"乗車人数：{selected_op[7]} 名")
        st.markdown("</div>", unsafe_allow_html=True)

        # 点呼項目
        st.subheader("出発前チェック（点呼）")
        cond_health = st.checkbox("体調は良好です")
        cond_drink = st.checkbox("飲酒していません")
        cond_license = st.checkbox("免許証を携帯しています")
        cond_vehicle = st.checkbox("車両点検を実施しました")

        if st.button("出発する"):
            # 点呼ログ記録
            cur.execute("""
                INSERT INTO driver_logs 
                (ref_id, driver_id, health, drink, license, vehicle, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                st.session_state.selected_ref,
                st.session_state.driver_id,
                int(cond_health), int(cond_drink),
                int(cond_license), int(cond_vehicle),
                datetime.now().strftime("%Y-%m-%d %H:%M")
            ))

           # 出発時刻を記録
            cur.execute("""
                UPDATE operations 
                SET status='出発済み', started_at=?
                WHERE ref_id=?
            """, (
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                st.session_state.selected_ref
            ))


            conn.commit()
            st.success("出発前チェックを記録しました。安全運転で行ってらっしゃい！")

           # --- 運行完了ボタン ---
        if st.button("運行完了を報告する"):
            cur.execute("""
                UPDATE operations 
                SET status='完了', completed_at=?
                WHERE ref_id=?
            """, (
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                st.session_state.selected_ref
            ))
            conn.commit()
            st.success("運行完了を報告しました。お疲れさまでした！")
