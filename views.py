import html
import re
import time
import uuid
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import auth
import db

ALLOWED = ["pdf", "png", "jpg", "jpeg", "xlsx", "docx", "zip"]
PAL = ["#0b5fff", "#14b8a6", "#f59e0b", "#8b5cf6", "#ef4444", "#64748b"]
COLS = ["id", "vendor", "tahun", "no_spk", "nilai_spk", "no_ro", "nilai_ro", "realisasi", "no_invoice", "invoice_file", "invoice_name"]
NUM = ["nilai_spk", "nilai_ro", "realisasi"]


# ---------- util ----------
def rp(n) -> str:
    return "Rp " + f"{round(float(n or 0)):,}".replace(",", ".")


def pct(a, b) -> int:
    return round(a / b * 100) if b else 0


def storage_dir() -> Path:
    p = Path(st.secrets.get("app", {}).get("storage_dir", "storage/invoices"))
    p.mkdir(parents=True, exist_ok=True)
    return p


def file_path(name):
    if name and re.fullmatch(r"[a-f0-9]{32}\.[a-z0-9]{2,5}", name):
        return storage_dir() / name
    return None


def delete_file(name):
    p = file_path(name)
    if p and p.exists():
        p.unlink()


@st.cache_data(ttl=30)
def load_costs() -> pd.DataFrame:
    rows = db.query(f"SELECT {', '.join(COLS)} FROM costs ORDER BY tahun DESC, vendor")
    df = pd.DataFrame(rows, columns=COLS)
    df[NUM] = df[NUM].astype(float)
    df["tahun"] = df["tahun"].astype(int)
    return df


def year_filter(df, key):
    years = sorted(df["tahun"].unique().tolist(), reverse=True)
    opts = ["Semua Tahun"] + years
    pick = st.selectbox("Tahun", opts, index=1 if years else 0, key=key)
    return df if pick == "Semua Tahun" else df[df["tahun"] == pick]


def kpi(col, label, value, sub):
    with col:
        with st.container(border=True):
            st.caption(label)
            st.markdown(f"#### {value}")
            st.caption(sub)


def donut(title, items, top, sub, key):
    """items: list of (label, value, color)."""
    total = sum(v for _, v, _ in items)
    with st.container(border=True):
        st.markdown(f"**{title}**")
        if total <= 0:
            st.info("Belum ada data.")
            return
        fig = go.Figure(go.Pie(
            labels=[i[0] for i in items], values=[i[1] for i in items], hole=0.64, sort=False,
            marker=dict(colors=[i[2] for i in items], line=dict(color="white", width=2)),
            textinfo="percent", customdata=[rp(i[1]) for i in items],
            hovertemplate="<b>%{label}</b><br>%{customdata}<br>%{percent}<extra></extra>",
        ))
        fig.update_layout(
            height=300, margin=dict(l=10, r=10, t=10, b=10), showlegend=False,
            annotations=[dict(text=f"<b>{html.escape(str(top))}</b><br>{html.escape(sub)}", x=0.5, y=0.5, showarrow=False, font=dict(size=20))],
        )
        st.plotly_chart(fig, use_container_width=True, key=key)
        lines = [
            f'<span style="color:{c}">●</span> {html.escape(str(l))} — <b>{rp(v)}</b> ({pct(v, total)}%)'
            for l, v, c in items
        ]
        st.markdown("<br>".join(lines), unsafe_allow_html=True)


# ---------- halaman ----------
def dashboard():
    st.title("Ringkasan Biaya")
    st.caption("Pantau SPK, Rilis Order (RO), dan realisasi biaya per vendor.")
    df = load_costs()
    d = year_filter(df, "yr_dash")
    ns, nr, re_ = d["nilai_spk"].sum(), d["nilai_ro"].sum(), d["realisasi"].sum()

    c = st.columns(4)
    kpi(c[0], "Total Nilai SPK", rp(ns), f"{len(d)} SPK")
    kpi(c[1], "Total Rilis Order (RO)", rp(nr), f"{pct(nr, ns)}% dari SPK")
    kpi(c[2], "Total Realisasi", rp(re_), f"Sisa RO {rp(nr - re_)}")
    kpi(c[3], "Serapan Anggaran", f"{pct(re_, ns)}%", "Realisasi / SPK")

    g = d.groupby("vendor")["nilai_spk"].sum().sort_values(ascending=False)
    vs = list(g.items())
    if len(vs) > 6:
        vs = vs[:5] + [("Lainnya", sum(v for _, v in vs[5:]))]
    items1 = [(n, v, PAL[i]) for i, (n, v) in enumerate(vs)]
    items2 = [
        ("Realisasi", re_, "#0b5fff"),
        ("Sisa RO (belum terealisasi)", max(0, nr - re_), "#f59e0b"),
        ("SPK belum di-RO", max(0, ns - nr), "#cbd5e1"),
    ]
    a, b = st.columns(2)
    with a:
        donut("Komposisi Nilai SPK per Vendor", items1, len(g), "Vendor", "dn1")
    with b:
        donut("Serapan terhadap Nilai SPK", items2, f"{pct(re_, ns)}%", "Serapan", "dn2")


def data():
    st.title("Data Vendor")
    st.caption("Rincian SPK, RO, realisasi, dan dokumen invoice.")
    df = load_costs()
    c1, c2 = st.columns([1, 3])
    with c1:
        d = year_filter(df, "yr_data")
    with c2:
        q = st.text_input("Cari", placeholder="Cari vendor, SPK, atau RO…").strip().lower()
    if q:
        hay = (d["vendor"] + " " + d["no_spk"] + " " + d["no_ro"]).str.lower()
        d = d[hay.str.contains(q, regex=False)]
    view = d.reset_index(drop=True)

    show = pd.DataFrame({
        "Nama Vendor": view["vendor"], "Tahun": view["tahun"], "No. SPK": view["no_spk"],
        "Nilai SPK": view["nilai_spk"].map(rp), "No. RO": view["no_ro"].replace("", "–"),
        "Nilai RO": view["nilai_ro"].map(rp), "Realisasi": view["realisasi"].map(rp),
        "Serapan": [min(pct(r, s), 100) for r, s in zip(view["realisasi"], view["nilai_spk"])],
        "Invoice": [("📎 " + (n or "ada file")) if f else ((n + " · " if n else "") + "belum ada file")
                    for n, f in zip(view["no_invoice"], view["invoice_file"])],
    })
    ev = st.dataframe(
        show, hide_index=True, use_container_width=True, on_select="rerun", selection_mode="single-row",
        column_config={"Serapan": st.column_config.ProgressColumn("Serapan", min_value=0, max_value=100, format="%d%%")},
    )
    st.caption(f"Total: SPK {rp(view['nilai_spk'].sum())} · RO {rp(view['nilai_ro'].sum())} · Realisasi {rp(view['realisasi'].sum())}")

    rows = ev.selection.rows
    if not rows:
        st.caption("Klik satu baris pada tabel untuk mengunduh file invoice-nya.")
        return
    r = view.iloc[rows[0]]
    p = file_path(r["invoice_file"]) if r["invoice_file"] else None
    if p is None:
        st.info("Data ini belum punya file invoice.")
    elif not p.exists():
        st.warning("File invoice tidak ditemukan di server.")
    else:
        st.download_button(f"⬇ Unduh {r['invoice_name']}", data=p.read_bytes(), file_name=r["invoice_name"] or p.name, mime="application/octet-stream")


def admin():
    if not auth.is_admin():
        st.stop()
    st.title("Kelola Data")
    st.caption("Tambah, ubah, atau hapus data vendor dan file invoice.")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))

    df = load_costs()
    labels = {int(r.id): f"{r.tahun} · {r.vendor} · {r.no_spk}" for r in df.itertuples()}
    sel = st.selectbox("Pilih data", [0] + list(labels), format_func=lambda i: "➕ Tambah data baru" if i == 0 else labels[i])
    cur = df[df["id"] == sel].iloc[0] if sel else None
    k = f"{sel}_{st.session_state.get('nonce', 0)}"
    g = (lambda col, default: cur[col] if cur is not None else default)

    with st.form(f"form_{k}"):
        vendor = st.text_input("Nama Vendor", value=g("vendor", ""), key=f"v_{k}")
        c1, c2 = st.columns(2)
        tahun = c1.number_input("Tahun", min_value=2000, max_value=2100, step=1, value=int(g("tahun", pd.Timestamp.now().year)), key=f"y_{k}")
        no_spk = c2.text_input("No. SPK", value=g("no_spk", ""), key=f"s_{k}")
        c3, c4 = st.columns(2)
        ns = c3.number_input("Nilai SPK (Rp)", min_value=0.0, step=1_000_000.0, format="%.0f", value=float(g("nilai_spk", 0.0)), key=f"ns_{k}")
        no_ro = c4.text_input("No. RO", value=g("no_ro", ""), key=f"r_{k}")
        c5, c6 = st.columns(2)
        nr = c5.number_input("Nilai RO (Rp)", min_value=0.0, step=1_000_000.0, format="%.0f", value=float(g("nilai_ro", 0.0)), key=f"nr_{k}")
        re_ = c6.number_input("Realisasi (Rp)", min_value=0.0, step=1_000_000.0, format="%.0f", value=float(g("realisasi", 0.0)), key=f"re_{k}")
        no_inv = st.text_input("No. Invoice", value=g("no_invoice", ""), key=f"i_{k}")
        up = st.file_uploader("File Invoice (maks. 20 MB)", type=ALLOWED, key=f"f_{k}")
        if cur is not None and cur["invoice_file"]:
            st.caption(f"File saat ini: {cur['invoice_name']}. Pilih file baru untuk menggantinya.")
        ok = st.form_submit_button("Simpan", type="primary")

    if ok:
        if not vendor.strip() or not no_spk.strip():
            st.error("Nama vendor dan No. SPK wajib diisi.")
        else:
            try:
                fname = cur["invoice_file"] if cur is not None else None
                oname = cur["invoice_name"] if cur is not None else None
                old = None
                if up is not None:
                    ext = Path(up.name).suffix.lower().lstrip(".")
                    if ext not in ALLOWED:
                        raise ValueError("Tipe file tidak diizinkan.")
                    new = f"{uuid.uuid4().hex}.{ext}"
                    (storage_dir() / new).write_bytes(up.getvalue())
                    old, fname, oname = fname, new, Path(up.name).name[:200]
                args = (vendor.strip(), int(tahun), no_spk.strip(), ns, no_ro.strip(), nr, re_, no_inv.strip(), fname, oname)
                if sel:
                    db.execute("UPDATE costs SET vendor=%s, tahun=%s, no_spk=%s, nilai_spk=%s, no_ro=%s, nilai_ro=%s, realisasi=%s, no_invoice=%s, invoice_file=%s, invoice_name=%s WHERE id=%s", args + (sel,))
                    delete_file(old)
                else:
                    db.execute("INSERT INTO costs (vendor, tahun, no_spk, nilai_spk, no_ro, nilai_ro, realisasi, no_invoice, invoice_file, invoice_name) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", args)
                load_costs.clear()
                st.session_state["nonce"] = st.session_state.get("nonce", 0) + 1
                st.session_state["flash"] = "Data tersimpan."
                st.rerun()
            except (ValueError, OSError) as e:
                st.error(f"Gagal menyimpan: {e}")

    if sel:
        with st.expander("Hapus data ini"):
            yakin = st.checkbox("Ya, hapus data ini beserta file invoicenya", key=f"del_{k}")
            if st.button("Hapus", disabled=not yakin, key=f"delbtn_{k}"):
                db.execute("DELETE FROM costs WHERE id=%s", (sel,))
                delete_file(cur["invoice_file"])
                load_costs.clear()
                st.session_state["nonce"] = st.session_state.get("nonce", 0) + 1
                st.session_state["flash"] = "Data dihapus."
                st.rerun()

    st.divider()
    st.subheader("Semua Data")
    if df.empty:
        st.caption("Belum ada data.")
    else:
        st.dataframe(pd.DataFrame({
            "Vendor": df["vendor"], "Tahun": df["tahun"], "No. SPK": df["no_spk"],
            "Nilai SPK": df["nilai_spk"].map(rp), "Realisasi": df["realisasi"].map(rp),
            "Invoice": df["invoice_name"].fillna("–"),
        }), hide_index=True, use_container_width=True)


def login():
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.title("Login Admin")
        with st.form("login"):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            ok = st.form_submit_button("Masuk", type="primary")
        if ok:
            if auth.login(u.strip(), p):
                st.rerun()
            time.sleep(1)
            st.error("Username atau password salah.")
