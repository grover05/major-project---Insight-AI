"""Sidebar navigation shared by every page.

Only 'Dashboard' and 'Ask Insight AI' are always visible; the six investigation pages sit in a dropdown.
Streamlit's own automatic page list is switched off in .streamlit/config.toml (and hidden with CSS below
as a fallback for older versions), so every page must call render_nav() right after st.set_page_config().

    from nav import render_nav
    render_nav()                      # Dashboard and Ask Insight AI pages
    render_nav(group_open=True)       # the investigation pages (keeps the dropdown open on those pages)
"""
import streamlit as st

# (label, file path). To add a page to the dropdown, add one line here.
INVESTIGATION_PAGES = [
    ("🚚 Delivery Investigation", "pages/1_Delivery_Investigation.py"),
    ("🧭 Root Cause and Fixes", "pages/1_Root_Cause_and_Fixes.py"),
    ("🔁 Repeat Purchase", "pages/2_Repeat_Purchase.py"),
    ("⭐ Low Review Drivers", "pages/3_Low_Review_Drivers.py"),
    ("📦 Freight Impact", "pages/4_Freight_Impact.py"),
    ("🏪 Seller Performance", "pages/5_Seller_Performance.py"),
]

_HIDE_DEFAULT_NAV = """
<style>
[data-testid="stSidebarNav"], [data-testid="stSidebarNavItems"],
[data-testid="stSidebarNavSeparator"], [data-testid="stSidebarNavLink"] { display: none !important; }
</style>
"""


def render_nav(group_open: bool = False):
    with st.sidebar:
        st.markdown(_HIDE_DEFAULT_NAV, unsafe_allow_html=True)
        st.page_link("app.py", label="Dashboard", icon="🏠")
        st.page_link("pages/6_Ask_Insight_AI.py", label="Ask Insight AI", icon="💬")
        with st.expander("🔎 Investigation pages", expanded=group_open):
            for label, path in INVESTIGATION_PAGES:
                st.page_link(path, label=label)
        st.divider()
