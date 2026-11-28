import streamlit as st

st.set_page_config(page_title="Cost Monitoring – OSF Zona 12", page_icon="📊", layout="wide")

import auth  # noqa: E402
import views  # noqa: E402

public = bool(st.secrets.get("app", {}).get("public_view", False))
admin = auth.is_admin()

pages = []
if public or admin:
    pages += [
        st.Page(views.dashboard, title="Dashboard", icon="📊", url_path="dashboard", default=True),
        st.Page(views.data, title="Data Vendor", icon="🗂️", url_path="data"),
    ]
if admin:
    pages.append(st.Page(views.admin, title="Kelola Data", icon="🛠️", url_path="kelola"))
else:
    pages.append(st.Page(views.login, title="Login Admin", icon="🔐", url_path="login", default=not public))

nav = st.navigation(pages)
st.sidebar.markdown("**Cost Monitoring**  \nFungsi OSF Zona 12")
if admin:
    st.sidebar.caption(f"Masuk sebagai {st.session_state.get('nama', '')}")
    st.sidebar.button("Keluar", on_click=auth.logout)
nav.run()
