"""Publication & Policy Watch - dashboard.

Run with:  streamlit run dashboard/app.py

Views:
  - Latest Updates   : member-facing feed; pick your segment to see what affects your firm
  - Quarterly Report : the published entries synthesised into a thematic report
  - Admin            : add publication URLs -> review -> publish (human-curated)
"""

from __future__ import annotations
from policywatch.synthesis import synthesise_quarter
from policywatch.store import PENDING, PUBLISHED
from policywatch.pipeline import get_store, ingest_urls, publish, reject
from policywatch.enrich import Enricher
from policywatch.digest import build_segment_digest
from policywatch.config import load_config
import streamlit as st

import os
import sys
from pathlib import Path

# Make the package importable when launched via `streamlit run dashboard/app.py`.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


st.set_page_config(page_title="FinTech West - Policy Watch",
                   page_icon="📡", layout="wide")

# FinTech West brand colours (keep in sync with .streamlit/config.toml).
BRAND_ORANGE = "#F47920"
BRAND_NAVY = "#0B1E3F"
BRAND_NAVY_LIGHT = "#13294B"
RATING_COLOUR = {"High": "orange", "Medium": "green", "Low": "gray"}


def inject_brand():
    st.markdown(
        f"""
        <style>
          /* Orange trim across the top of the app */
          .stApp {{ border-top: 6px solid {BRAND_ORANGE}; }}
          /* Titles / standout letters in orange */
          h1, h2, h3, h4 {{ color: {BRAND_ORANGE} !important; }}
          h1 {{ border-bottom: 3px solid {BRAND_ORANGE}; padding-bottom: 0.25rem; }}
          /* Body text white */
          .stApp, .stMarkdown, p, li, label, span {{ color: #FFFFFF; }}
          /* Captions: light so they read on navy */
          [data-testid="stCaptionContainer"], .stCaption {{ color: #C9D3E6 !important; }}
          /* Cards: lighter-navy panel with an orange left-accent */
          div[data-testid="stVerticalBlockBorderWrapper"] {{
              border-left: 4px solid {BRAND_ORANGE} !important;
              background: {BRAND_NAVY_LIGHT};
          }}
          /* Orange edge on the sidebar */
          section[data-testid="stSidebar"] {{ border-right: 3px solid {BRAND_ORANGE}; }}
          /* Source links in brand orange */
          a, a:visited {{ color: {BRAND_ORANGE} !important; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


inject_brand()


@st.cache_resource
def get_config():
    return load_config()


cfg = get_config()


def rating_md(rating: str) -> str:
    colour = RATING_COLOUR.get(rating, "gray")
    return f":{colour}[{rating} priority]"


# Public-only mode (for the deployed public site) hides the admin controls entirely.
PUBLIC_ONLY = os.environ.get("POLICYWATCH_PUBLIC_ONLY", "").lower() in {
    "1", "true", "yes"}
ADMIN_PASSWORD = os.environ.get("POLICYWATCH_ADMIN_PASSWORD", "")


def admin_authorised() -> bool:
    """Gate the admin/approval controls behind a password when one is configured."""
    if not ADMIN_PASSWORD:
        st.info(
            "Admin is unprotected (set POLICYWATCH_ADMIN_PASSWORD to require a login).")
        return True
    if st.session_state.get("admin_ok"):
        return True
    entered = st.text_input("Admin password", type="password")
    if entered and entered == ADMIN_PASSWORD:
        st.session_state["admin_ok"] = True
        return True
    if entered:
        st.error("Incorrect password.")
    return False


# --------------------------------------------------------------------------- sidebar
st.sidebar.title("Policy Watch")
st.sidebar.caption("FinTech West - regulatory intelligence")
_views = ["Latest Updates", "Quarterly Report"]
if not PUBLIC_ONLY:
    _views.append("Admin")
page = st.sidebar.radio("View", _views)
mode = "Dry-run (no API key)" if cfg.dry_run else f"Claude ({cfg.llm.get('model')})"
st.sidebar.divider()
store = get_store(cfg)
st.sidebar.caption(
    f"{len(store.list(status=PUBLISHED))} published · {len(store.list(status=PENDING))} pending"
)


# --------------------------------------------------------------------------- feed
def render_feed():
    st.title("Latest regulatory updates")
    st.caption(
        "New, relevant UK financial-regulation publications - what changed and why it matters.")

    published = store.list(status=PUBLISHED)
    if not published:
        st.info(
            "No published updates yet. Use the Admin page to add URLs, review, and publish.")
        return

    # Primary control: pick your segment - see only what affects your kind of firm.
    segments = cfg.vocab.get("segments", [])
    segment = st.selectbox(
        "Your segment", ["All segments"] + segments,
        help="See only publications tagged with this segment. Pick 'Cross-sector' for items "
             "that affect most/all firms, or 'All segments' to see everything.",
    )

    def in_segment(e) -> bool:
        if segment == "All segments":
            return True
        return segment in (e.affected_segments or [])

    # Secondary filter: priority only (segment above is the primary control).
    f_rating = st.multiselect("Priority", ["High", "Medium", "Low"])

    items = [
        e for e in published
        if in_segment(e)
        and (not f_rating or e.relevance_rating in f_rating)
    ]
    seg_note = "" if segment == "All segments" else f" affecting **{segment}**"
    st.caption(f"{len(items)} update(s){seg_note}")

    for e in items:
        with st.container(border=True):
            top = st.columns([6, 2])
            top[0].subheader(e.title)
            top[1].markdown(
                f"**{e.source_org}**  \n{e.date_published or ''}  \n{rating_md(e.relevance_rating)}"
            )
            st.caption(f"{e.primary_theme} · {e.sub_theme} · {e.pub_type}")
            if e.affected_segments:
                st.markdown("**Affects:** " +
                            " · ".join(f"`{s}`" for s in e.affected_segments))
            st.markdown("**Key points**")
            for p in (e.key_points or [e.key_summary]):
                st.markdown(f"- {p}")
            if e.relevance_to_ftw:
                st.markdown(
                    f"**What this means for you:** {e.relevance_to_ftw}")
            if e.trend_signal_flag:
                st.markdown(f"**Signal:** {e.trend_signal_flag}")
            if e.url:
                st.link_button("Read further at the source ↗", e.url)


# --------------------------------------------------------------------------- quarterly
def render_quarterly():
    st.title("Quarterly report")
    st.caption("Synthesise the quarter's published items into a claim-led report. "
               "This runs Claude, so it only builds when you click the button.")
    c1, c2 = st.columns(2)
    year = c1.number_input("Year", min_value=2024,
                           max_value=2030, value=2026, step=1)
    quarter = c2.selectbox("Quarter", [1, 2, 3, 4], index=1)
    if st.button("Build quarterly report", type="primary"):
        with st.spinner("Building the quarterly draft..."):
            st.session_state["report_md"] = synthesise_quarter(
                cfg, int(year), int(quarter))
    md = st.session_state.get("report_md")
    if md:
        st.download_button("Download report (.md)", md,
                           file_name=f"report_{int(year)}-Q{int(quarter)}.md")
        st.markdown(md)
    else:
        st.info("Pick a quarter and click **Build quarterly report** when you're ready "
                "(e.g. once all three months are gathered).")


# --------------------------------------------------------------------------- admin
def render_admin():
    st.title("Admin - add, review, publish")
    if not admin_authorised():
        return
    st.caption(f"Enrichment mode: {mode}")
    approver = st.text_input(
        "Your name (recorded on approvals)", value="admin")
    month = st.text_input("Month (YYYY-MM)", value="2026-04",
                          help="Items you ingest/approve are logged under this month.")

    # --- primary: human-curated URLs ------------------------------------
    st.header("1. Add publications by URL")
    st.caption(
        "Paste the URLs you've chosen - the agent fetches, reads, and drafts each one.")
    urls_text = st.text_area("Publication URLs (one per line)", height=140,
                             placeholder="https://www.fca.org.uk/publication/...")
    if st.button("Ingest URLs → pending queue", type="primary"):
        urls = [u.strip() for u in urls_text.splitlines() if u.strip()]
        if not urls:
            st.warning("Paste at least one URL.")
        else:
            enricher = Enricher(cfg)
            bar = st.progress(0.0, text="Reading and summarising...")
            done = {"n": 0}

            def _tick(msg):
                done["n"] += 1
                bar.progress(min(done["n"] / len(urls), 1.0), text=msg)

            ingest_urls(cfg, urls, month, enricher=enricher, progress=_tick)
            bar.empty()
            st.success(f"Added {len(urls)} item(s) to the pending queue.")
            st.rerun()

    # --- segment digest (newsletter) ------------------------------------
    st.header("2. Segment digest (newsletter)")
    st.caption(
        "Generate the 'what affects your segment' digest to send to members.")
    dc1, dc2, dc3 = st.columns(3)
    seg = dc1.selectbox("Segment", cfg.vocab.get(
        "segments", []), key="dig_seg")
    days = dc2.number_input("Look-back days", 7, 120, 30, key="dig_days")
    minr = dc3.selectbox(
        "Min priority", ["High", "Medium", "Low"], index=1, key="dig_min")
    if st.button("Build digest"):
        st.session_state["digest_md"] = build_segment_digest(
            cfg, seg, since_days=int(days), min_rating=minr)
    if st.session_state.get("digest_md"):
        st.download_button("Download digest (.md)", st.session_state["digest_md"],
                           file_name="segment_digest.md")
        with st.expander("Preview digest"):
            st.markdown(st.session_state["digest_md"])

    # --- review queue ----------------------------------------------------
    st.header("3. Review & publish")
    pending = store.list(status=PENDING)
    if not pending:
        st.info("No pending entries to review.")
        return
    st.caption(f"{len(pending)} pending")

    for e in pending:
        with st.container(border=True):
            st.subheader(e.title)
            st.caption(
                f"{e.source_org} · {e.date_published} · {e.primary_theme} / {e.sub_theme}")
            if e.affected_segments:
                st.markdown("**Affects:** " +
                            " · ".join(f"`{s}`" for s in e.affected_segments))
            st.markdown("**Key points**")
            for p in (e.key_points or [e.key_summary]):
                st.markdown(f"- {p}")
            st.markdown(f"**Priority:** {e.relevance_rating}")
            st.markdown(f"**What this means for you:** {e.relevance_to_ftw}")
            st.markdown(f"**Signal:** {e.trend_signal_flag}")
            if e.url:
                st.link_button("Read further at the source ↗", e.url)
            cols = st.columns([1, 1, 6])
            if cols[0].button("✅ Approve", key=f"ap_{e.id}"):
                publish(cfg, e.id, approver=approver or "admin")
                st.success(f"Published: {e.title}")
                st.rerun()
            if cols[1].button("❌ Reject", key=f"rj_{e.id}"):
                reject(cfg, e.id)
                st.rerun()


if page == "Latest Updates":
    render_feed()
elif page == "Quarterly Report":
    render_quarterly()
else:
    render_admin()
