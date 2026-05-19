"""
app.py — SmartPrice AI | Main Streamlit Application
Run: streamlit run app.py
"""

import os
import sys
import time
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, os.path.dirname(__file__))

# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="SmartPrice AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

from utils.database import init_db, authenticate_user, create_user
from utils.scheduler import start_scheduler, get_scheduler_status

# ── Init DB & scheduler once ──────────────────────────────────────────────────
init_db()
if "scheduler_started" not in st.session_state:
    start_scheduler()
    st.session_state.scheduler_started = True

# ── Session defaults ──────────────────────────────────────────────────────────
for key, default in [
    ("logged_in", False), ("user", None), ("dark_mode", False),
    ("active_page", "dashboard"),
]:
    if key not in st.session_state:
        st.session_state[key] = default


# ══════════════════════════════════════════════════════════════════════════════
# STYLES
# ══════════════════════════════════════════════════════════════════════════════

def inject_css(dark: bool):
    bg         = "#0F0F1A" if dark else "#F0F2F6"
    card_bg    = "#1A1A2E" if dark else "#FFFFFF"
    sidebar_bg = "#16213E" if dark else "#1E293B"
    text       = "#EAEAEA" if dark else "#1A202C"
    sub_text   = "#A0AEC0" if dark else "#718096"
    border     = "#2D3748" if dark else "#E2E8F0"
    input_bg   = "#0D0D1A" if dark else "#F7FAFC"

    st.markdown(f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    * {{ font-family: 'Inter', sans-serif !important; }}

    .stApp {{ background-color: {bg}; color: {text}; }}

    section[data-testid="stSidebar"] {{
        background: {sidebar_bg} !important;
        border-right: 1px solid {border};
    }}
    section[data-testid="stSidebar"] * {{ color: #EAEAEA !important; }}

    .block-container {{ padding: 1.5rem 2rem !important; }}

    /* Cards */
    .sp-card {{
        background: {card_bg};
        border: 1px solid {border};
        border-radius: 16px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
        transition: transform 0.2s, box-shadow 0.2s;
    }}
    .sp-card:hover {{ transform: translateY(-2px); box-shadow: 0 6px 20px rgba(0,0,0,0.12); }}

    /* Metric cards */
    .metric-card {{
        background: {card_bg};
        border: 1px solid {border};
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
    }}
    .metric-value {{
        font-size: 2rem;
        font-weight: 800;
        color: #FF6B35;
        line-height: 1;
    }}
    .metric-label {{
        font-size: 0.78rem;
        color: {sub_text};
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-top: 4px;
    }}

    /* Product cards */
    .product-card {{
        background: {card_bg};
        border: 1px solid {border};
        border-left: 4px solid #FF6B35;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        margin-bottom: 0.75rem;
    }}
    .product-title {{ font-size: 0.95rem; font-weight: 600; color: {text}; }}
    .product-price {{ font-size: 1.6rem; font-weight: 800; color: #FF6B35; }}
    .product-target {{ font-size: 0.85rem; color: {sub_text}; }}

    /* Status badges */
    .badge {{ display: inline-block; padding: 3px 10px; border-radius: 99px; font-size: 0.72rem; font-weight: 600; }}
    .badge-green  {{ background: #C6F6D5; color: #276749; }}
    .badge-red    {{ background: #FED7D7; color: #9B2C2C; }}
    .badge-orange {{ background: #FEEBC8; color: #9C4221; }}
    .badge-blue   {{ background: #BEE3F8; color: #2A4365; }}
    .badge-gray   {{ background: #E2E8F0; color: #4A5568; }}

    /* Alert box */
    .alert-box {{
        background: linear-gradient(135deg, #FF6B35 0%, #F7C59F 100%);
        border-radius: 12px; padding: 1rem 1.5rem; color: white; margin-bottom: 1rem;
    }}
    .alert-box h3 {{ margin: 0 0 4px; font-size: 1rem; }}
    .alert-box p  {{ margin: 0; font-size: 0.85rem; opacity: 0.9; }}

    /* Sidebar nav buttons */
    .stButton > button {{
        width: 100%; border-radius: 8px; border: none;
        background: transparent; color: #EAEAEA;
        text-align: left; padding: 0.6rem 1rem;
        font-size: 0.9rem; transition: background 0.15s;
        cursor: pointer;
    }}
    .stButton > button:hover {{ background: rgba(255,107,53,0.2); color: white; }}

    /* Form inputs */
    .stTextInput input, .stNumberInput input, .stSelectbox select {{
        background: {input_bg} !important;
        border: 1px solid {border} !important;
        border-radius: 8px !important;
        color: {text} !important;
    }}

    /* Primary button */
    .stFormSubmitButton > button, div[data-testid="stButton"] > button[kind="primary"] {{
        background: linear-gradient(135deg, #FF6B35, #FF8C5A) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.6rem 2rem !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        transition: opacity 0.2s !important;
    }}
    .stFormSubmitButton > button:hover {{ opacity: 0.9 !important; }}

    /* Hero banner */
    .hero-banner {{
        background: linear-gradient(135deg, #FF6B35 0%, #FF8C5A 50%, #F7C59F 100%);
        border-radius: 20px; padding: 2.5rem 3rem; color: white; margin-bottom: 2rem;
    }}
    .hero-banner h1 {{ font-size: 2.2rem; font-weight: 800; margin: 0 0 8px; }}
    .hero-banner p  {{ font-size: 1rem; opacity: 0.9; margin: 0; }}

    /* Divider */
    hr {{ border: none; border-top: 1px solid {border}; margin: 1rem 0; }}

    /* Progress / prediction bar */
    .prob-bar-outer {{
        background: {border}; border-radius: 99px; height: 10px; overflow: hidden; margin: 6px 0;
    }}
    .prob-bar-inner {{ height: 100%; border-radius: 99px; transition: width 0.6s ease; }}

    /* Hide Streamlit branding */
    #MainMenu {{ visibility: hidden; }}
    footer    {{ visibility: hidden; }}
    header    {{ visibility: hidden; }}
    </style>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# AUTH PAGES
# ══════════════════════════════════════════════════════════════════════════════

def page_login():
    inject_css(False)
    st.markdown("""
    <div style="text-align:center; padding: 3rem 0 1rem;">
        <div style="font-size:3.5rem;">🎯</div>
        <h1 style="font-size:2.2rem; font-weight:800; background:linear-gradient(135deg,#FF6B35,#F7C59F);
                   -webkit-background-clip:text; -webkit-text-fill-color:transparent; margin:0;">
            SmartPrice AI
        </h1>
        <p style="color:#718096; margin:6px 0 0; font-size:1rem;">
            E-Commerce Price Tracker & Smart Alert System
        </p>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🔐 Login", "📝 Sign Up"])

    with tab1:
        with st.form("login_form"):
            st.markdown("### Welcome back!")
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submitted = st.form_submit_button("Login →", use_container_width=True)

            if submitted:
                if not username or not password:
                    st.error("Please fill in all fields.")
                else:
                    with st.spinner("Authenticating..."):
                        user = authenticate_user(username, password)
                    if user:
                        st.session_state.logged_in = True
                        st.session_state.user = user
                        st.success(f"Welcome back, {user['username']}! 🎉")
                        time.sleep(0.8)
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")

    with tab2:
        with st.form("signup_form"):
            st.markdown("### Create your account")
            col1, col2 = st.columns(2)
            with col1:
                new_user = st.text_input("Username *", placeholder="Choose a username")
                new_email = st.text_input("Email *", placeholder="your@email.com")
            with col2:
                new_phone = st.text_input("WhatsApp Number", placeholder="+91XXXXXXXXXX")
                new_pass = st.text_input("Password *", type="password", placeholder="Min 6 characters")
            confirm_pass = st.text_input("Confirm Password *", type="password")
            submitted = st.form_submit_button("Create Account →", use_container_width=True)

            if submitted:
                if not all([new_user, new_email, new_pass, confirm_pass]):
                    st.error("Please fill in all required fields.")
                elif new_pass != confirm_pass:
                    st.error("Passwords do not match.")
                elif len(new_pass) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    ok, msg = create_user(new_user, new_email, new_pass, new_phone)
                    if ok:
                        st.success(f"✅ {msg} Please log in.")
                    else:
                        st.error(msg)


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════

def render_sidebar():
    with st.sidebar:
        st.markdown("""
        <div style="text-align:center; padding: 1.5rem 0 1rem;">
            <div style="font-size:2.5rem;">🎯</div>
            <div style="font-size:1.2rem; font-weight:800; color:white;">SmartPrice AI</div>
            <div style="font-size:0.75rem; color:#94A3B8; margin-top:2px;">Price Tracker & Alert System</div>
        </div>
        """, unsafe_allow_html=True)

        user = st.session_state.user
        st.markdown(f"""
        <div style="background:rgba(255,107,53,0.15); border-radius:10px;
                    padding:10px 14px; margin-bottom:1rem; text-align:center;">
            <div style="font-size:1.5rem;">👤</div>
            <div style="font-size:0.85rem; font-weight:600; color:white;">{user['username']}</div>
            <div style="font-size:0.72rem; color:#94A3B8;">{user['email']}</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("**Navigation**")
        nav_items = [
            ("🏠", "Dashboard", "dashboard"),
            ("➕", "Add Product", "add_product"),
            ("📊", "Price Charts", "charts"),
            ("🤖", "AI Prediction", "ai"),
            ("🔔", "Alerts", "alerts"),
            ("📥", "Export Reports", "export"),
            ("🛡️", "Admin", "admin"),
            ("⚙️", "Settings", "settings"),
        ]

        for icon, label, key in nav_items:
            if st.button(f"{icon}  {label}", key=f"nav_{key}", use_container_width=True):
                st.session_state.active_page = key

        st.markdown("---")

        # Scheduler status
        status = get_scheduler_status()
        dot = "🟢" if status["running"] else "🔴"
        st.markdown(f"""
        <div style="font-size:0.72rem; color:#94A3B8; text-align:center;">
            {dot} Scheduler {'running' if status['running'] else 'stopped'}<br>
            Interval: every {status['interval_min']} min
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # Dark mode
        dark = st.toggle("🌙 Dark Mode", value=st.session_state.dark_mode)
        if dark != st.session_state.dark_mode:
            st.session_state.dark_mode = dark
            st.rerun()

        if st.button("🚪  Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user = None
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# DASHBOARD PAGE
# ══════════════════════════════════════════════════════════════════════════════

def page_dashboard():
    from utils.database import get_products_by_user
    from utils.scheduler import trigger_manual_scrape

    user = st.session_state.user
    dark = st.session_state.dark_mode
    products = get_products_by_user(user["id"])

    st.markdown(f"""
    <div class="hero-banner">
        <h1>👋 Welcome, {user['username']}!</h1>
        <p>Track Amazon & Flipkart prices. Get instant WhatsApp & email alerts when prices drop.</p>
    </div>
    """, unsafe_allow_html=True)

    # Summary metrics
    total = len(products)
    targets_hit = sum(1 for p in products if p.get("current_price") and p["current_price"] <= p["target_price"])
    tracked_value = sum(p.get("current_price") or 0 for p in products)
    saved = sum(
        max(0, (p.get("original_price") or 0) - (p.get("current_price") or 0))
        for p in products
    )

    c1, c2, c3, c4 = st.columns(4)
    metrics = [
        (c1, total, "Products Tracked"),
        (c2, targets_hit, "Targets Hit 🎯"),
        (c3, f"₹{tracked_value:,.0f}", "Portfolio Value"),
        (c4, f"₹{saved:,.0f}", "Total Saved 💰"),
    ]
    for col, val, label in metrics:
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{val}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Manual scrape
    col_a, col_b = st.columns([3, 1])
    with col_a:
        st.markdown("### 📦 Your Tracked Products")
    with col_b:
        if st.button("🔄 Scrape Now", type="primary", use_container_width=True):
            with st.spinner("Scraping prices..."):
                trigger_manual_scrape()
            st.success("✅ Prices updated!")
            time.sleep(0.5)
            st.rerun()

    if not products:
        st.info("📭 No products tracked yet. Click **Add Product** to get started!")
        return

    # Product cards
    for p in products:
        render_product_card(p, dark)


def render_product_card(p: dict, dark: bool = False):
    from utils.database import delete_product, get_price_history
    from utils.ai_predictor import calculate_drop_probability, get_price_statistics

    curr = p.get("current_price")
    target = p.get("target_price", 0)
    hist = get_price_history(p["id"])

    # Status badge
    if curr is None:
        badge_cls, badge_txt = "badge-gray", "Not Scraped"
    elif curr <= target:
        badge_cls, badge_txt = "badge-green", "✅ Target Hit!"
    else:
        badge_cls, badge_txt = "badge-orange", "Tracking"

    platform_color = {"Amazon": "#FF9900", "Flipkart": "#2874F0"}.get(p.get("platform"), "#718096")

    with st.container():
        col_img, col_info, col_action = st.columns([1, 5, 1])

        with col_img:
            img = p.get("image_url", "")
            if img:
                st.image(img, width=80)
            else:
                st.markdown(
                    f'<div style="width:80px;height:80px;background:#E2E8F0;border-radius:10px;'
                    f'display:flex;align-items:center;justify-content:center;font-size:2rem;">🛒</div>',
                    unsafe_allow_html=True
                )

        with col_info:
            title = p.get("title") or p.get("nickname", "Product")
            st.markdown(f"""
            <div style="margin-bottom:4px;">
                <span style="font-size:0.72rem;background:{platform_color}20;color:{platform_color};
                             padding:2px 8px;border-radius:99px;font-weight:600;">
                    {p.get('platform','—')}
                </span>
                <span class="badge {badge_cls}" style="margin-left:6px;">{badge_txt}</span>
            </div>
            <div class="product-title">{p.get('nickname')} — <span style="font-weight:400;opacity:0.6">{title[:80]}…</span></div>
            """, unsafe_allow_html=True)

            pc1, pc2, pc3, pc4 = st.columns(4)
            with pc1:
                price_color = "#38A169" if curr and curr <= target else "#FF6B35"
                st.markdown(f"""
                <div>
                    <div style="font-size:0.7rem;color:#718096;text-transform:uppercase;">Current</div>
                    <div style="font-size:1.4rem;font-weight:800;color:{price_color};">
                        {"₹" + f"{curr:,.0f}" if curr else "—"}
                    </div>
                </div>
                """, unsafe_allow_html=True)
            with pc2:
                st.markdown(f"""
                <div>
                    <div style="font-size:0.7rem;color:#718096;text-transform:uppercase;">Target</div>
                    <div style="font-size:1.4rem;font-weight:700;color:#38A169;">₹{target:,.0f}</div>
                </div>
                """, unsafe_allow_html=True)
            with pc3:
                prices = [h["price"] for h in hist]
                lo = f"₹{min(prices):,.0f}" if prices else "—"
                st.markdown(f"""
                <div>
                    <div style="font-size:0.7rem;color:#718096;text-transform:uppercase;">Lowest</div>
                    <div style="font-size:1.2rem;font-weight:600;color:#4299E1;">{lo}</div>
                </div>
                """, unsafe_allow_html=True)
            with pc4:
                if hist:
                    prob = calculate_drop_probability(hist, target)
                    st.markdown(f"""
                    <div>
                        <div style="font-size:0.7rem;color:#718096;text-transform:uppercase;">Drop Chance</div>
                        <div style="font-size:1.2rem;font-weight:700;">{prob['emoji']} {prob['probability']}%</div>
                    </div>
                    """, unsafe_allow_html=True)

        with col_action:
            if st.button("🗑️", key=f"del_{p['id']}", help="Remove product"):
                delete_product(p["id"], st.session_state.user["id"])
                st.rerun()

    st.markdown("<hr>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# ADD PRODUCT PAGE
# ══════════════════════════════════════════════════════════════════════════════

def page_add_product():
    from utils.database import add_product, update_product_price, add_price_record
    from utils.scraper import scrape_product, detect_platform

    # Session state for holding scrape failure info (to show manual form outside main form)
    if "scrape_failed_info" not in st.session_state:
        st.session_state.scrape_failed_info = None

    st.markdown("## ➕ Add Product to Track")

    # ── Main add form ──────────────────────────────────────────────────────────
    with st.form("add_product_form"):
        st.markdown("### Product Details")
        col1, col2 = st.columns(2)

        with col1:
            nickname = st.text_input("📛 Product Nickname *",
                                      placeholder="e.g. iPhone 15 Pro, Samsung TV 55")
            url = st.text_input("🔗 Product URL *",
                                placeholder="Paste Amazon or Flipkart product URL here")
        with col2:
            target_price = st.number_input("🎯 Target Price (₹) *",
                                            min_value=1.0, value=5000.0, step=100.0,
                                            help="Get alerted when price drops to this or below")
            st.markdown("**Supported Platforms:**")
            st.markdown("🟠 Amazon.in &nbsp;&nbsp; 🔵 Flipkart.com")

        submitted = st.form_submit_button("🚀 Start Tracking", use_container_width=True)

        if submitted:
            if not nickname or not url:
                st.error("Please fill in the product nickname and URL.")
            elif "amazon" not in url.lower() and "flipkart" not in url.lower():
                st.error("⚠️ Only Amazon.in and Flipkart.com URLs are supported.")
            else:
                platform = detect_platform(url)
                with st.spinner(f"🔍 Fetching product details from {platform}..."):
                    result = scrape_product(url)

                if result["success"]:
                    # Clear any previous failure state
                    st.session_state.scrape_failed_info = None
                    pid = add_product(
                        st.session_state.user["id"],
                        nickname, url, platform, target_price
                    )
                    update_product_price(
                        pid, result["price"],
                        title=result.get("title"),
                        image_url=result.get("image_url"),
                        rating=result.get("rating"),
                        availability=result.get("availability"),
                    )
                    add_price_record(pid, result["price"])
                    price_emoji = "🎉" if result["price"] <= target_price else "📊"
                    st.success(f"✅ **{nickname}** is now being tracked!")
                    st.markdown(f"""
                    <div class="sp-card">
                        <h3>{price_emoji} {result.get('title', nickname)[:100]}</h3>
                        <p>
                            <b>Current Price:</b> ₹{result['price']:,.0f} &nbsp;|&nbsp;
                            <b>Your Target:</b> ₹{target_price:,.0f} &nbsp;|&nbsp;
                            <b>Platform:</b> {platform}
                        </p>
                        {"<div class='alert-box'><h3>🎯 Already at your target!</h3><p>You will receive an alert right away.</p></div>" if result['price'] <= target_price else ""}
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    err = result.get("error", "Unknown error")
                    st.error(f"❌ Could not fetch product: {err}")
                    if "flipkart" in url.lower():
                        # Store info in session state — manual form rendered OUTSIDE this form below
                        st.session_state.scrape_failed_info = {
                            "nickname": nickname,
                            "url": url,
                            "platform": platform,
                            "target_price": target_price,
                        }
                        st.warning("⚠️ **Flipkart blocked the request (HTTP 403).** Scroll down to enter the price manually — tracking will still work!")
                    else:
                        st.info("💡 Make sure the URL is a direct product page, not a search or category page.")

    # ── Manual price form — rendered OUTSIDE the main form to avoid nesting ────
    info = st.session_state.get("scrape_failed_info")
    if info:
        st.markdown("---")
        st.markdown("""
        <div style="background:rgba(255,107,53,0.08);border:1px solid rgba(255,107,53,0.3);
                    border-radius:12px;padding:1rem 1.5rem;margin-bottom:1rem;">
            <b>📝 Manual Price Entry</b><br>
            <span style="font-size:0.85rem;color:#718096;">
            Flipkart uses JavaScript to load prices which our scraper can't read directly.
            Enter the current price from the Flipkart page — the system will track it from here.
            </span>
        </div>
        """, unsafe_allow_html=True)

        col_mp1, col_mp2, col_mp3 = st.columns([2, 2, 1])
        with col_mp1:
            manual_price = st.number_input(
                "Current price on Flipkart (₹) *",
                min_value=1.0, step=50.0,
                value=float(info["target_price"]),
                key="manual_price_input"
            )
        with col_mp2:
            manual_title = st.text_input(
                "Product title (optional)",
                placeholder="e.g. Safari Hue Trolley 8 Wheels 55cm",
                key="manual_title_input"
            )
        with col_mp3:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("✅ Add Product", type="primary", use_container_width=True, key="manual_add_btn"):
                pid = add_product(
                    st.session_state.user["id"],
                    info["nickname"], info["url"], info["platform"], info["target_price"]
                )
                update_product_price(
                    pid, manual_price,
                    title=manual_title or info["nickname"],
                    availability="Manual entry"
                )
                add_price_record(pid, manual_price)
                st.session_state.scrape_failed_info = None
                st.success(f"✅ **{info['nickname']}** added at ₹{manual_price:,.0f}! Auto-scraping will update this every cycle.")
                time.sleep(0.8)
                st.rerun()

    # Tips section
    with st.expander("💡 How to get the best Amazon/Flipkart URLs"):
        st.markdown("""
        **Amazon:**
        1. Open the product page on amazon.in
        2. Copy the URL from the address bar
        3. It should look like: `https://www.amazon.in/dp/XXXXXXXXXX`

        **Flipkart:**
        1. Open the product page on flipkart.com
        2. Copy the URL — it should contain `/p/`
        3. e.g. `https://www.flipkart.com/product-name/p/itm123456`

        **Note:** Category pages, search pages, and sponsored links may not work correctly.
        """)


# ══════════════════════════════════════════════════════════════════════════════
# CHARTS PAGE
# ══════════════════════════════════════════════════════════════════════════════

def page_charts():
    from utils.database import get_products_by_user, get_price_history
    from utils.charts import (
        price_history_chart, price_comparison_chart,
        price_drop_gauge, price_distribution_histogram
    )
    from utils.ai_predictor import predict_future_prices

    dark = st.session_state.dark_mode
    user = st.session_state.user
    products = get_products_by_user(user["id"])

    st.markdown("## 📊 Price Analytics")

    if not products:
        st.info("📭 No products tracked yet.")
        return

    # Comparison chart
    st.markdown("### 🔄 Current vs Target Price Comparison")
    fig_comp = price_comparison_chart(products, dark)
    st.plotly_chart(fig_comp, use_container_width=True)

    st.markdown("---")

    # Per-product deep dive
    st.markdown("### 🔍 Product Deep Dive")
    product_names = {p["nickname"]: p for p in products}
    selected_name = st.selectbox("Select a product", list(product_names.keys()))

    if selected_name:
        p = product_names[selected_name]
        history = get_price_history(p["id"])

        if not history:
            st.warning("No price history yet. Come back after the first scrape.")
            return

        # Prediction
        prediction = predict_future_prices(history)

        col_gauge, col_hist = st.columns([1, 2])
        with col_gauge:
            fig_gauge = price_drop_gauge(
                p.get("current_price") or history[-1]["price"],
                p["target_price"],
                p.get("original_price") or history[0]["price"],
                dark
            )
            st.plotly_chart(fig_gauge, use_container_width=True)

        with col_hist:
            fig_dist = price_distribution_histogram(history, p["target_price"], dark)
            st.plotly_chart(fig_dist, use_container_width=True)

        # Main history chart
        st.markdown("#### 📈 Full Price History + AI Prediction")
        fig_hist = price_history_chart(history, p, prediction, dark)
        st.plotly_chart(fig_hist, use_container_width=True)

        # Prediction info
        if prediction["success"]:
            trend_emoji = {"decreasing": "📉", "increasing": "📈", "stable": "➡️"}.get(
                prediction["trend"], "📊"
            )
            st.info(
                f"{trend_emoji} **AI Trend:** {prediction['trend'].capitalize()} · "
                f"**Confidence:** {prediction['confidence']}% · "
                f"**7-day forecast:** ₹{prediction['predicted_prices'][-1]:,.0f}"
            )


# ══════════════════════════════════════════════════════════════════════════════
# AI PREDICTION PAGE
# ══════════════════════════════════════════════════════════════════════════════

def page_ai():
    from utils.database import get_products_by_user, get_price_history
    from utils.ai_predictor import (
        predict_future_prices, calculate_drop_probability, get_price_statistics
    )

    user = st.session_state.user
    dark = st.session_state.dark_mode
    products = get_products_by_user(user["id"])

    st.markdown("## 🤖 AI Price Prediction")
    st.markdown("*Uses Linear Regression trained on your product's price history to forecast future prices and estimate drop probability.*")

    if not products:
        st.info("📭 No products tracked yet.")
        return

    for p in products:
        history = get_price_history(p["id"])
        if len(history) < 2:
            continue

        pred = predict_future_prices(history)
        prob = calculate_drop_probability(history, p["target_price"])
        stats = get_price_statistics(history)

        trend_emoji = {"decreasing": "📉", "increasing": "📈", "stable": "➡️"}.get(
            pred.get("trend", ""), "❓"
        )
        trend_color = {"decreasing": "#38A169", "increasing": "#E53E3E", "stable": "#4299E1"}.get(
            pred.get("trend", ""), "#718096"
        )

        with st.expander(f"🎯 {p['nickname']} — {prob['emoji']} {prob['category']}"):
            c1, c2, c3 = st.columns(3)

            with c1:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value" style="color:{trend_color};">{trend_emoji}</div>
                    <div style="font-size:1.1rem;font-weight:600;color:{trend_color};">{pred.get('trend','Unknown').capitalize()}</div>
                    <div class="metric-label">Price Trend</div>
                </div>
                """, unsafe_allow_html=True)

            with c2:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{pred.get('confidence', 0)}%</div>
                    <div class="metric-label">Model Confidence (R²)</div>
                </div>
                """, unsafe_allow_html=True)

            with c3:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{stats.get('data_points', 0)}</div>
                    <div class="metric-label">Data Points</div>
                </div>
                """, unsafe_allow_html=True)

            # Drop probability
            st.markdown(f"#### {prob['emoji']} Drop Probability to ₹{p['target_price']:,.0f}")
            bar_color = {"green": "#38A169", "orange": "#ED8936", "red": "#E53E3E"}.get(
                prob["color"], "#718096"
            )
            st.markdown(f"""
            <div style="display:flex;align-items:center;gap:12px;">
                <div class="prob-bar-outer" style="flex:1;">
                    <div class="prob-bar-inner"
                         style="width:{prob['probability']}%;background:{bar_color};">
                    </div>
                </div>
                <div style="font-size:1.2rem;font-weight:700;color:{bar_color};">{prob['probability']}%</div>
            </div>
            <div style="font-size:0.8rem;color:#718096;margin-top:4px;">{prob['category']}</div>
            """, unsafe_allow_html=True)

            # 7-day forecast table
            if pred["success"]:
                st.markdown("#### 📅 7-Day Price Forecast")
                cols = st.columns(7)
                for i, (date, price) in enumerate(
                    zip(pred["predicted_dates"], pred["predicted_prices"])
                ):
                    hit = price <= p["target_price"]
                    with cols[i]:
                        st.markdown(f"""
                        <div style="text-align:center;background:{'rgba(56,161,105,0.15)' if hit else 'rgba(100,100,100,0.1)'};
                                    border-radius:10px;padding:10px 4px;">
                            <div style="font-size:0.65rem;color:#718096;">{date[5:]}</div>
                            <div style="font-size:0.9rem;font-weight:700;color:{'#38A169' if hit else '#FF6B35'};">
                                ₹{price:,.0f}
                            </div>
                            {"<div style='font-size:0.65rem;color:#38A169;'>🎯 Target!</div>" if hit else ""}
                        </div>
                        """, unsafe_allow_html=True)

            # Stats
            st.markdown("#### 📊 Price Statistics")
            s_cols = st.columns(4)
            for col, (label, val) in zip(s_cols, [
                ("Current", f"₹{stats.get('current',0):,.0f}"),
                ("Average", f"₹{stats.get('average',0):,.0f}"),
                ("Lowest",  f"₹{stats.get('lowest',0):,.0f}"),
                ("Volatility", stats.get("volatility", "—")),
            ]):
                with col:
                    st.metric(label, val)


# ══════════════════════════════════════════════════════════════════════════════
# ALERTS PAGE
# ══════════════════════════════════════════════════════════════════════════════

def page_alerts():
    from utils.database import get_products_by_user, get_price_history
    from utils.notifications import send_price_alert, build_whatsapp_message

    user = st.session_state.user
    products = get_products_by_user(user["id"])

    st.markdown("## 🔔 Alerts & Notifications")

    # Test notification section
    with st.expander("🧪 Send Test Alert"):
        if not products:
            st.info("Add a product first.")
        else:
            sel = st.selectbox("Pick a product to test", [p["nickname"] for p in products])
            product = next(p for p in products if p["nickname"] == sel)
            col1, col2 = st.columns(2)
            with col1:
                if st.button("📲 Test WhatsApp"):
                    phone = user.get("phone", "")
                    if not phone:
                        st.error("No WhatsApp number in your profile. Update in Settings.")
                    else:
                        from utils.notifications import send_whatsapp, build_whatsapp_message
                        msg = build_whatsapp_message({**product,
                            "current_price": product.get("current_price") or product["target_price"]})
                        ok, res = send_whatsapp(phone, msg)
                        if ok:
                                st.success(f"✅ Sent! SID: {res}")
                        else:
                                st.error(f"❌ {str(res)}")

                        
            with col2:
                if st.button("📧 Test Email"):
                    from utils.notifications import send_email, build_email_html
                    prod_mock = {**product,
                        "current_price": product.get("current_price") or product["target_price"]}
                    subj, html = build_email_html(prod_mock)
                    ok, res = send_email(user["email"], subj, html)
                    st.success("✅ Email sent!") if ok else st.error(f"❌ {res}")

    # Alert history
    import sqlite3, os
    DB_PATH = os.getenv("DB_PATH", "data/smartprice.db")
    if os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        alerts = conn.execute(
            """SELECT a.*, p.nickname FROM alerts a
               JOIN products p ON a.product_id=p.id
               WHERE a.user_id=? ORDER BY a.sent_at DESC LIMIT 50""",
            (user["id"],)
        ).fetchall()
        conn.close()
    else:
        alerts = []

    st.markdown(f"### 📋 Alert History ({len(alerts)} alerts)")

    if not alerts:
        st.info("No alerts sent yet. Alerts fire automatically when prices drop to your target!")
    else:
        for a in alerts:
            a = dict(a)
            ch_emoji = {"whatsapp": "📲", "email": "📧"}.get(a.get("channel"), "🔔")
            st.markdown(f"""
            <div class="product-card" style="border-left-color:#4299E1;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <span style="font-weight:600;">{ch_emoji} {a.get('channel','').upper()}</span>
                        &nbsp;→&nbsp;
                        <span style="color:#FF6B35;">{a.get('nickname','')}</span>
                    </div>
                    <div style="font-size:0.75rem;color:#718096;">{a.get('sent_at','')}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# EXPORT PAGE
# ══════════════════════════════════════════════════════════════════════════════

def page_export():
    from utils.database import get_products_by_user, get_price_history
    from utils.exporter import export_products_csv, export_price_history_csv, export_pdf_report

    user = st.session_state.user
    products = get_products_by_user(user["id"])

    st.markdown("## 📥 Export Reports")

    if not products:
        st.info("📭 No products tracked yet.")
        return

    history_map = {p["id"]: get_price_history(p["id"]) for p in products}

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="sp-card" style="text-align:center;">
            <div style="font-size:3rem;">📊</div>
            <h3>Products Summary</h3>
            <p>All your tracked products with current, target, high/low prices.</p>
        </div>
        """, unsafe_allow_html=True)
        csv_data = export_products_csv(products, history_map)
        st.download_button(
            "📥 Download CSV",
            data=csv_data,
            file_name="smartprice_products.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with col2:
        st.markdown("""
        <div class="sp-card" style="text-align:center;">
            <div style="font-size:3rem;">📈</div>
            <h3>Price History CSV</h3>
            <p>Full price history for a specific product with timestamps.</p>
        </div>
        """, unsafe_allow_html=True)
        sel_p = st.selectbox("Choose product", [p["nickname"] for p in products], key="hist_sel")
        if sel_p:
            p_sel = next(p for p in products if p["nickname"] == sel_p)
            hist_csv = export_price_history_csv(p_sel, history_map.get(p_sel["id"], []))
            st.download_button(
                "📥 Download History CSV",
                data=hist_csv,
                file_name=f"price_history_{sel_p}.csv",
                mime="text/csv",
                use_container_width=True,
            )

    with col3:
        st.markdown("""
        <div class="sp-card" style="text-align:center;">
            <div style="font-size:3rem;">📄</div>
            <h3>Full PDF Report</h3>
            <p>Professional PDF with all products and price history tables.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("📄 Generate & Download PDF", use_container_width=True):
            with st.spinner("Generating PDF..."):
                pdf_data = export_pdf_report(products, history_map, user["username"])
            st.download_button(
                "📥 Download PDF Report",
                data=pdf_data,
                file_name="smartprice_report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )


# ══════════════════════════════════════════════════════════════════════════════
# ADMIN PAGE
# ══════════════════════════════════════════════════════════════════════════════

def page_admin():
    from utils.database import get_admin_stats

    st.markdown("## 🛡️ Admin Analytics")
    stats = get_admin_stats()

    c1, c2, c3, c4 = st.columns(4)
    admin_metrics = [
        (c1, stats["total_users"],         "👤 Total Users"),
        (c2, stats["total_products"],       "📦 Active Products"),
        (c3, stats["total_alerts"],         "🔔 Alerts Sent"),
        (c4, stats["total_price_records"],  "📊 Price Records"),
    ]
    for col, val, label in admin_metrics:
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{val}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    mm = stats.get("most_monitored", {})
    if mm:
        st.info(f"🏆 **Most Monitored Product:** {mm.get('nickname','—')} ({mm.get('cnt',0)} checks)")

    # Scheduler status
    from utils.scheduler import get_scheduler_status, trigger_manual_scrape
    sch = get_scheduler_status()
    st.markdown("### ⏰ Scheduler Status")
    st.json(sch)

    if st.button("▶️ Trigger Manual Scrape Now", type="primary"):
        with st.spinner("Scraping all products..."):
            trigger_manual_scrape()
        st.success("✅ Manual scrape complete!")


# ══════════════════════════════════════════════════════════════════════════════
# SETTINGS PAGE
# ══════════════════════════════════════════════════════════════════════════════

def page_settings():
    import sqlite3, os
    user = st.session_state.user
    DB_PATH = os.getenv("DB_PATH", "data/smartprice.db")

    st.markdown("## ⚙️ Settings")

    with st.form("settings_form"):
        st.markdown("### 👤 Profile")
        col1, col2 = st.columns(2)
        with col1:
            new_phone = st.text_input("WhatsApp Number", value=user.get("phone",""),
                                       placeholder="+91XXXXXXXXXX")
        with col2:
            st.text_input("Email", value=user.get("email",""), disabled=True,
                          help="Email cannot be changed")

        st.markdown("### 🔔 Notification Preferences")
        notif_wa    = st.checkbox("Enable WhatsApp Alerts", value=True)
        notif_email = st.checkbox("Enable Email Alerts", value=True)

        submitted = st.form_submit_button("💾 Save Settings", use_container_width=True)
        if submitted:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("UPDATE users SET phone=? WHERE id=?", (new_phone, user["id"]))
            conn.commit()
            conn.close()
            st.session_state.user["phone"] = new_phone
            st.success("✅ Settings saved!")

    st.markdown("### 🔧 API Configuration Status")
    env_checks = {
        "Twilio WhatsApp": bool(os.getenv("TWILIO_ACCOUNT_SID")),
        "SMTP Email":      bool(os.getenv("SMTP_USER")),
        "Database":        True,
        "Scheduler":       True,
    }
    for service, ok in env_checks.items():
        badge = "badge-green" if ok else "badge-red"
        text  = "✅ Configured" if ok else "❌ Not configured"
        st.markdown(f"""
        <div style="display:flex;justify-content:space-between;align-items:center;
                    padding:8px 0;border-bottom:1px solid rgba(100,100,100,0.2);">
            <span>{service}</span>
            <span class="badge {badge}">{text}</span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <br>
    <div style="background:rgba(255,107,53,0.08);border-radius:12px;padding:1rem 1.5rem;">
        <b>💡 Setup Instructions:</b><br>
        1. Copy <code>.env.example</code> → <code>.env</code><br>
        2. Add your Twilio credentials for WhatsApp alerts<br>
        3. Add Gmail App Password for email alerts<br>
        4. Restart the app after changing <code>.env</code>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# MAIN ROUTER
# ══════════════════════════════════════════════════════════════════════════════

def main():
    inject_css(st.session_state.dark_mode)

    if not st.session_state.logged_in:
        page_login()
        return

    render_sidebar()

    page = st.session_state.active_page
    {
        "dashboard":   page_dashboard,
        "add_product": page_add_product,
        "charts":      page_charts,
        "ai":          page_ai,
        "alerts":      page_alerts,
        "export":      page_export,
        "admin":       page_admin,
        "settings":    page_settings,
    }.get(page, page_dashboard)()


if __name__ == "__main__":
    main()