"""
Application configuration and styling constants for ExamPrep AI.
"""

# App branding
APP_NAME = "ExamPrep AI"
APP_VERSION = "v2.4"
GITHUB_REPO_URL = "https://github.com/Sakshideshmukh123/AI-Smart-Study-Assistant"

# CSS Stylesheet
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    background-color: #FAFCFE !important;
    color: #1E293B;
}

/* Hide default streamlit decorations */
#MainMenu, footer, header { visibility: hidden; }
.stDeployButton { display: none; }

/* ── Main container breathing room ── */
.block-container {
    padding-top: 0.75rem !important;
    padding-bottom: 1.5rem !important;
    max-width: 1280px !important;
}

/* ── Universal Website Header ── */
.site-brand {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    padding: 0.35rem 0;
}
.site-brand-mark {
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: linear-gradient(135deg, #0284C7 0%, #0369A1 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 2px 8px rgba(2, 132, 199, 0.25);
    flex-shrink: 0;
}
.site-brand-copy {
    display: flex;
    flex-direction: column;
    line-height: 1.1;
}
.site-brand-name {
    font-size: 1.18rem;
    font-weight: 800;
    color: #0F172A;
    letter-spacing: -0.4px;
}
.site-brand-name span {
    color: #0284C7;
}
.site-brand-sub {
    font-size: 0.68rem;
    font-weight: 500;
    color: #64748B;
    letter-spacing: 0.15px;
    margin-top: 2px;
}

/* ── Underline-Style Global Navigation Links ── */
[data-testid="stSegmentedControl"], [data-testid="stPills"] {
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    padding: 0 !important;
    justify-content: center !important;
    gap: 0.35rem !important;
}

[data-testid="stSegmentedControl"] button, [data-testid="stPills"] button {
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    color: #475569 !important;
    font-size: 0.9rem !important;
    font-weight: 600 !important;
    padding: 0.65rem 0.85rem !important;
    box-shadow: none !important;
    transition: color 0.18s ease, border-color 0.18s ease, background-color 0.18s ease !important;
    white-space: nowrap !important;
}

[data-testid="stSegmentedControl"] button:hover, [data-testid="stPills"] button:hover {
    color: #0F172A !important;
    background: #F1F5F9 !important;
    border-radius: 6px 6px 0 0 !important;
}

[data-testid="stSegmentedControl"] button[aria-selected="true"], [data-testid="stPills"] button[aria-selected="true"] {
    color: #0284C7 !important;
    background: transparent !important;
    border-bottom: 2px solid #0284C7 !important;
    font-weight: 700 !important;
    box-shadow: none !important;
}

/* ── Header Right Action Buttons ── */
.site-header-anchor + div [data-testid="stPopover"] > button {
    height: 36px !important;
    min-height: 36px !important;
    padding: 0 0.95rem !important;
    border-radius: 8px !important;
    background: #0284C7 !important;
    color: #FFFFFF !important;
    border: 1px solid #0284C7 !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
    box-shadow: 0 1px 2px rgba(2, 132, 199, 0.2) !important;
    transition: background-color 0.18s ease, transform 0.15s ease !important;
}
.site-header-anchor + div [data-testid="stPopover"] > button:hover {
    background: #0369A1 !important;
    border-color: #0369A1 !important;
}

/* ── Header Full Divider & Contextual Sub-bar ── */
.site-header-border {
    border-bottom: 1px solid #E2E8F0;
    margin: 0.35rem 0 0 0;
}

.site-subbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.5rem;
    padding: 0.7rem 0.15rem 1.25rem 0.15rem;
    font-size: 0.84rem;
}
.site-breadcrumb {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.4rem;
}
.crumb-root { color: #64748B; font-weight: 500; }
.crumb-sep { color: #CBD5E1; }
.crumb-active { color: #0F172A; font-weight: 700; }
.crumb-desc { color: #64748B; margin-left: 0.35rem; }

.site-status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    color: #475569;
    font-size: 0.78rem;
    font-weight: 600;
    padding: 0.28rem 0.75rem;
    border-radius: 9999px;
}
.status-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
}

/* ── Step number badge ── */
.step-badge {
    display: inline-block;
    background: #E0F2FE;
    color: #0369A1;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 0.2rem 0.65rem;
    border-radius: 9999px;
    text-transform: uppercase;
    letter-spacing: 0.4px;
    margin-bottom: 0.6rem;
}

/* ── Agent highlight banner ── */
.agent-banner {
    background: linear-gradient(135deg, #F0F9FF 0%, #EEF2FF 100%);
    border: 1.5px solid #BAE6FD;
    border-radius: 20px;
    padding: 1.6rem 2rem;
    margin: 1.2rem 0;
}

/* ── Hero Section ── */
.hero-container {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 28px;
    padding: 3.8rem 3.5rem;
    margin-bottom: 2rem;
    box-shadow: 0 10px 40px -10px rgba(2, 132, 199, 0.07);
    position: relative;
    overflow: hidden;
}
.hero-container::before {
    content: '';
    position: absolute;
    top: -100px;
    right: -100px;
    width: 320px;
    height: 320px;
    background: radial-gradient(circle, rgba(56, 189, 248, 0.16) 0%, transparent 70%);
    pointer-events: none;
}
.hero-badge {
    background: #F0F9FF;
    border: 1px solid #BAE6FD;
    color: #0284C7;
    font-size: 0.86rem;
    font-weight: 700;
    padding: 0.42rem 1.15rem;
    border-radius: 9999px;
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 1.4rem;
    letter-spacing: 0.2px;
}
.hero-main-title {
    font-size: 3.2rem;
    font-weight: 800;
    color: #0F172A;
    line-height: 1.12;
    letter-spacing: -1.2px;
    margin-bottom: 1.4rem;
    max-width: 820px;
}
.hero-main-title span {
    color: #0284C7;
}
.hero-main-desc {
    font-size: 1.16rem;
    color: #475569;
    line-height: 1.65;
    max-width: 720px;
    margin-bottom: 0;
}

/* ── Card Styling ── */
.card-saas {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 20px;
    padding: 1.5rem 1.6rem;
    margin-bottom: 0.75rem;
    min-height: 155px;
    box-shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.03);
    transition: all 0.2s ease;
}
.card-saas:hover {
    border-color: #BAE6FD;
    transform: translateY(-2px);
    box-shadow: 0 10px 30px -4px rgba(2, 132, 199, 0.08);
}
.card-saas-title {
    font-size: 1.22rem;
    font-weight: 700;
    color: #0F172A;
    margin-bottom: 0.45rem;
    display: flex;
    align-items: center;
    gap: 0.55rem;
}
.card-saas-desc {
    font-size: 0.95rem;
    color: #64748B;
    line-height: 1.55;
}

/* ── Metrics ── */
.metric-box-clean {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 18px;
    padding: 1.6rem 1.2rem;
    text-align: center;
    box-shadow: 0 2px 10px rgba(0,0,0,0.02);
}
.metric-big-num {
    font-size: 2.5rem;
    font-weight: 800;
    color: #0284C7;
    line-height: 1;
}
.metric-sub-label {
    font-size: 0.82rem;
    font-weight: 600;
    color: #64748B;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-top: 0.45rem;
}

/* ── Buttons ── */
.stButton > button {
    background: #0284C7 !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9999px !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
    padding: 0.6rem 1.6rem !important;
    box-shadow: 0 4px 14px rgba(2, 132, 199, 0.25) !important;
    transition: all 0.2s ease !important;
}
.stButton > button:hover {
    background: #0369A1 !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 18px rgba(2, 132, 199, 0.35) !important;
}

.stDownloadButton > button {
    background: #059669 !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9999px !important;
    font-weight: 700 !important;
    font-size: 0.95rem !important;
    padding: 0.6rem 1.6rem !important;
    box-shadow: 0 4px 14px rgba(5, 150, 105, 0.25) !important;
}
.stDownloadButton > button:hover {
    background: #047857 !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 18px rgba(5, 150, 105, 0.35) !important;
}

/* ── Question Card Row ── */
.question-item-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 1rem;
    border-left: 5px solid #0284C7;
    transition: all 0.15s ease;
}
.question-item-card:hover {
    border-color: #BAE6FD;
    box-shadow: 0 4px 18px rgba(2, 132, 199, 0.06);
}

.badge-priority {
    display: inline-block;
    padding: 0.28rem 0.85rem;
    border-radius: 9999px;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}
.badge-high   { background: #FEE2E2; color: #991B1B; }
.badge-medium { background: #FEF3C7; color: #92400E; }
.badge-low    { background: #E0F2FE; color: #0369A1; }

/* ── Answer Display ── */
.model-answer-view {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 5px solid #0284C7;
    border-radius: 16px;
    padding: 2.2rem;
    margin-top: 1.5rem;
    box-shadow: 0 4px 25px -2px rgba(0, 0, 0, 0.04);
    line-height: 1.75;
    color: #1E293B;
}

/* ── Notice Banners ── */
.notice-info {
    background: #F0F9FF;
    border: 1px solid #BAE6FD;
    border-radius: 14px;
    padding: 1rem 1.3rem;
    color: #0369A1;
    font-size: 0.92rem;
    font-weight: 500;
    margin-bottom: 1.2rem;
}
.notice-success {
    background: #F0FDF4;
    border: 1px solid #BBF7D0;
    border-radius: 14px;
    padding: 1rem 1.3rem;
    color: #15803D;
    font-size: 0.92rem;
    font-weight: 500;
    margin-bottom: 1.2rem;
}

/* ── Responsive Mobile Spacing ── */
@media (max-width: 768px) {
    .block-container {
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }
    .hero-container {
        padding: 1.8rem 1.25rem !important;
        border-radius: 20px !important;
    }
    .hero-main-title {
        font-size: 1.95rem !important;
        letter-spacing: -0.6px !important;
    }
    .hero-main-desc {
        font-size: 0.98rem !important;
    }
    .crumb-desc {
        display: none !important;
    }
    .card-saas {
        min-height: auto !important;
        padding: 1.2rem !important;
    }
}
/* Account page */
.auth-welcome-panel {
    min-height: 435px;
    padding: 2.5rem 2.3rem;
    border: 1px solid #BAE6FD;
    border-radius: 24px;
    background: linear-gradient(145deg, #F0F9FF 0%, #FFFFFF 68%, #E0F2FE 100%);
    box-shadow: 0 12px 36px -18px rgba(2, 132, 199, 0.25);
}
.auth-welcome-kicker {
    color: #0369A1;
    font-size: 0.72rem;
    font-weight: 800;
    letter-spacing: 1.05px;
    margin-bottom: 1.3rem;
}
.auth-welcome-panel h1 {
    color: #0F172A;
    font-size: 2.55rem;
    font-weight: 800;
    letter-spacing: -1.1px;
    line-height: 1.12;
    margin: 0 0 0.8rem;
}
.auth-welcome-panel h1 span { color: #0284C7; }
.auth-welcome-panel > p {
    color: #475569;
    font-size: 1rem;
    line-height: 1.65;
    margin: 0 0 1.7rem;
    max-width: 440px;
}
.auth-benefit {
    display: flex;
    align-items: flex-start;
    gap: 0.85rem;
    padding: 0.72rem 0;
}
.auth-benefit > span {
    color: #0284C7;
    font-size: 0.75rem;
    font-weight: 800;
    letter-spacing: 0.4px;
    padding-top: 0.15rem;
}
.auth-benefit b {
    display: block;
    color: #0F172A;
    font-size: 0.92rem;
}
.auth-benefit small {
    display: block;
    color: #64748B;
    font-size: 0.82rem;
    line-height: 1.45;
    margin-top: 0.15rem;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0 !important;
    border-radius: 24px !important;
    padding: 1.3rem 1.45rem 1rem !important;
    box-shadow: 0 10px 35px -22px rgba(15, 23, 42, 0.22);
}
[data-testid="stTextInput"] input, [data-testid="stSelectbox"] [data-baseweb="select"] > div {
    border-radius: 11px !important;
}
.auth-security-note {
    color: #64748B;
    font-size: 0.76rem;
    line-height: 1.45;
    padding-top: 0.35rem;
    text-align: center;
}

/* Header: keep labels on one line in narrow columns */
.site-brand-sub { white-space: nowrap; font-size: 0.64rem; letter-spacing: 0; }
.st-key-main_nav button { padding-left: 0.7rem !important; padding-right: 0.7rem !important; }
.st-key-open_login button, .st-key-open_signup button {
    padding-left: 0.4rem !important;
    padding-right: 0.4rem !important;
    font-size: 0.86rem !important;
}
.auth-welcome-panel h1 { color: #0F172A !important; }
.auth-admin-panel h1 { color: #FFFFFF !important; }

/* Link between the user and administrator sign-in pages */
.st-key-to_admin_portal button, .st-key-to_user_portal button {
    background: transparent !important;
    color: #0369A1 !important;
    box-shadow: none !important;
    padding-left: 0.25rem !important;
    font-size: 0.88rem !important;
}
.st-key-to_admin_portal button:hover, .st-key-to_user_portal button:hover { background: transparent !important; box-shadow: none !important; text-decoration: underline; }

/* Profile page */
.profile-hero {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 24px;
    overflow: hidden;
    box-shadow: 0 10px 35px -22px rgba(15, 23, 42, 0.22);
}
.profile-cover { height: 116px; background: linear-gradient(120deg, #0C4A6E 0%, #0284C7 60%, #38BDF8 100%); }
.profile-identity { display: flex; align-items: flex-end; flex-wrap: wrap; gap: 1.25rem; padding: 0 2rem 1.6rem; }
.profile-avatar {
    width: 104px;
    height: 104px;
    margin-top: -44px;
    border-radius: 50%;
    border: 4px solid #FFFFFF;
    background: #0F172A;
    color: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 2.1rem;
    font-weight: 800;
    flex-shrink: 0;
}
.profile-heading { flex: 1 1 280px; min-width: 0; padding-top: 1rem; overflow-wrap: anywhere; }
.profile-name { color: #0F172A; font-size: 1.65rem; font-weight: 800; line-height: 1.25; letter-spacing: -0.5px; }
.profile-study { color: #334155; font-size: 0.98rem; margin-top: 0.2rem; }
.profile-meta { color: #64748B; font-size: 0.86rem; margin-top: 0.25rem; }
.profile-chips { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.profile-chip { border-radius: 9999px; padding: 0.3rem 0.85rem; font-size: 0.8rem; font-weight: 700; }
.profile-chip-role { background: #E0F2FE; color: #0369A1; }
.profile-chip-wait { background: #FEF3C7; color: #92400E; }
.profile-section-title { color: #0F172A; font-size: 1.05rem; font-weight: 700; margin: 0.6rem 0 0.7rem; }
.profile-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 0.6rem; }
.profile-stat { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 1.1rem 1.25rem; }
.profile-stat-value { color: #0F172A; font-size: 1.7rem; font-weight: 800; line-height: 1.1; }
.profile-stat-label { color: #64748B; font-size: 0.86rem; margin-top: 0.35rem; }
.profile-progress-head { display: flex; justify-content: space-between; color: #0F172A; font-weight: 700; }
.profile-progress { height: 8px; margin: 0.7rem 0; border-radius: 9999px; background: #E2E8F0; overflow: hidden; }
.profile-progress > div { height: 100%; border-radius: 9999px; background: #0284C7; }
.profile-progress-note { color: #64748B; font-size: 0.86rem; }
.profile-action b { display: block; color: #0F172A; font-size: 0.95rem; }
.profile-action span { color: #64748B; font-size: 0.84rem; }
@media (max-width: 768px) {
    .profile-stats { grid-template-columns: repeat(2, 1fr); }
    .profile-identity { padding: 0 1.2rem 1.3rem; }
}

/* Google and LinkedIn sign-in */
a.auth-oauth-button, a.auth-oauth-button:visited {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.65rem;
    height: 40px;
    margin-bottom: 0.6rem;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    background: #FFFFFF;
    color: #1E293B !important;
    font-size: 0.92rem;
    font-weight: 600;
    text-decoration: none !important;
}
a.auth-oauth-button:hover { background: #F8FAFC; border-color: #94A3B8; }
.auth-divider {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin-top: 1rem;
    color: #64748B;
    font-size: 0.8rem;
}
.auth-divider::before, .auth-divider::after { content: ''; flex: 1; border-top: 1px solid #E2E8F0; }

/* Administrator sign-in page */
.auth-admin-panel {
    background: linear-gradient(145deg, #0F172A 0%, #0C4A6E 100%);
    border-color: #0F172A;
}
.auth-admin-panel .auth-welcome-kicker,
.auth-admin-panel h1 span,
.auth-admin-panel .auth-benefit > span { color: #7DD3FC; }
.auth-admin-panel h1,
.auth-admin-panel .auth-benefit b { color: #FFFFFF; }
.auth-admin-panel > p,
.auth-admin-panel .auth-benefit small { color: #CBD5E1; }

/* Responsive account page */
@media (max-width: 768px) {
    .auth-welcome-panel {
        min-height: auto;
        padding: 1.65rem 1.3rem;
        border-radius: 20px;
    }
    .auth-welcome-panel h1 { font-size: 2rem; }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 20px !important;
        padding: 1rem !important;
    }
}
</style>
"""
