"""MAILSHIELD // Email Threat Intelligence & Spam Classification SaaS.

A portfolio-grade cybersecurity analytics web interface powered by
TF-IDF feature extraction and Multinomial Naive Bayes probabilistic triage.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple
import streamlit as st
import pandas as pd
import numpy as np

from src.data_loader import (
    load_data,
    split_data,
    get_dataset_summary,
    DEFAULT_DATA_PATH,
)
from src.model import SpamClassifier

# --- Application Configuration ---
st.set_page_config(
    page_title="MAILSHIELD // Email Threat Intelligence",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- Design System & Cybersecurity SaaS Stylesheet ---
CUSTOM_CSS = """
<style>
/* CSS Variables & Global Theme */
:root {
    --bg-page: #0b0f19;
    --bg-card: #111827;
    --bg-card-elevated: #151e33;
    --bg-card-hover: #1a2642;
    --border-subtle: rgba(255, 255, 255, 0.08);
    --border-accent: rgba(99, 102, 241, 0.35);
    --accent-indigo: #6366f1;
    --accent-indigo-light: #818cf8;
    --accent-cyan: #06b6d4;
    --threat-red: #f43f5e;
    --threat-red-dark: #881337;
    --threat-bg: rgba(244, 63, 94, 0.12);
    --threat-border: rgba(244, 63, 94, 0.4);
    --safe-green: #10b981;
    --safe-green-dark: #064e3b;
    --safe-bg: rgba(16, 185, 129, 0.12);
    --safe-border: rgba(16, 185, 129, 0.4);
    --text-primary: #f8fafc;
    --text-secondary: #94a3b8;
    --text-muted: #64748b;
}

/* Typography & Layout Spacing */
html, body, [class*="st-"] {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    color: var(--text-primary);
}

/* Main Container Padding */
.main .block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1400px;
}

/* Product Header */
.brand-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 1.25rem;
    margin-bottom: 1.5rem;
    border-bottom: 1px solid var(--border-subtle);
}

.brand-identity {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
}

.brand-logo-row {
    display: flex;
    align-items: center;
    gap: 0.75rem;
}

.brand-title {
    font-size: 1.5rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #ffffff;
    margin: 0;
    line-height: 1.2;
}

.brand-subtitle {
    font-size: 0.875rem;
    color: var(--text-secondary);
    margin: 0;
    line-height: 1.4;
}

.engine-status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.35rem 0.85rem;
    border-radius: 9999px;
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.3);
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    color: #34d399;
}

.status-dot-active {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background-color: #10b981;
    box-shadow: 0 0 8px #10b981;
}

/* Section Subheader */
.section-headline {
    font-size: 1.15rem;
    font-weight: 600;
    color: #ffffff;
    margin-top: 0;
    margin-bottom: 0.25rem;
    letter-spacing: -0.01em;
}

.section-desc {
    font-size: 0.875rem;
    color: var(--text-secondary);
    margin-bottom: 1.25rem;
}

/* Premium KPI Card */
.kpi-card {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: 10px;
    padding: 1.25rem 1.5rem;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
    transition: border-color 0.2s ease, transform 0.2s ease;
}

.kpi-card:hover {
    border-color: var(--border-accent);
    transform: translateY(-1px);
}

.kpi-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.kpi-title {
    font-size: 0.775rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-secondary);
}

.kpi-badge {
    font-size: 0.7rem;
    padding: 0.15rem 0.5rem;
    border-radius: 4px;
    font-weight: 500;
    background: rgba(99, 102, 241, 0.15);
    color: #a5b4fc;
    border: 1px solid rgba(99, 102, 241, 0.25);
}

.kpi-value {
    font-size: 2rem;
    font-weight: 700;
    color: #ffffff;
    line-height: 1;
    letter-spacing: -0.03em;
}

.kpi-caption {
    font-size: 0.775rem;
    color: var(--text-muted);
    line-height: 1.35;
}

/* Result Banners */
.result-banner-threat {
    background: linear-gradient(135deg, rgba(244, 63, 94, 0.15) 0%, rgba(136, 19, 55, 0.25) 100%);
    border: 1px solid var(--threat-border);
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 4px 20px rgba(244, 63, 94, 0.1);
}

.result-banner-safe {
    background: linear-gradient(135deg, rgba(16, 185, 129, 0.15) 0%, rgba(6, 78, 59, 0.25) 100%);
    border: 1px solid var(--safe-border);
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 4px 20px rgba(16, 185, 129, 0.08);
}

.result-tag-threat {
    display: inline-block;
    background: #e11d48;
    color: #ffffff;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 0.25rem 0.6rem;
    border-radius: 4px;
    margin-bottom: 0.5rem;
}

.result-tag-safe {
    display: inline-block;
    background: #059669;
    color: #ffffff;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 0.25rem 0.6rem;
    border-radius: 4px;
    margin-bottom: 0.5rem;
}

.result-heading-threat {
    font-size: 1.35rem;
    font-weight: 700;
    color: #fecdd3;
    margin: 0 0 0.5rem 0;
    letter-spacing: -0.01em;
}

.result-heading-safe {
    font-size: 1.35rem;
    font-weight: 700;
    color: #a7f3d0;
    margin: 0 0 0.5rem 0;
    letter-spacing: -0.01em;
}

.result-description {
    font-size: 0.875rem;
    color: #cbd5e1;
    margin: 0;
    line-height: 1.5;
}

/* Dual Probability Meter */
.meter-card {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: 10px;
    padding: 1.25rem 1.5rem;
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
}

.meter-row {
    display: flex;
    justify-content: space-between;
    font-size: 0.825rem;
    font-weight: 500;
    color: var(--text-secondary);
}

.meter-track {
    width: 100%;
    height: 10px;
    background: #1e293b;
    border-radius: 9999px;
    overflow: hidden;
    display: flex;
}

.meter-fill-threat {
    background: linear-gradient(90deg, #f43f5e, #fb7185);
    height: 100%;
    transition: width 0.4s ease;
}

.meter-fill-safe {
    background: linear-gradient(90deg, #059669, #10b981);
    height: 100%;
    transition: width 0.4s ease;
}

/* Disclaimer Pill */
.telemetry-disclaimer {
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid var(--border-subtle);
    border-radius: 8px;
    padding: 0.75rem 1rem;
    font-size: 0.75rem;
    color: var(--text-muted);
    line-height: 1.45;
    margin-top: 1rem;
}

/* Explainable AI Word Cards */
.feature-card {
    background: var(--bg-card-elevated);
    border: 1px solid var(--border-subtle);
    border-radius: 8px;
    padding: 0.75rem 0.85rem;
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
    transition: border-color 0.2s ease;
}

.feature-card:hover {
    border-color: rgba(255, 255, 255, 0.15);
}

.feature-card.threat-bias {
    border-left: 3px solid var(--threat-red);
}

.feature-card.safe-bias {
    border-left: 3px solid var(--safe-green);
}

.feature-word {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.925rem;
    font-weight: 700;
    color: #ffffff;
}

.feature-tag {
    font-size: 0.675rem;
    text-transform: uppercase;
    font-weight: 600;
    letter-spacing: 0.05em;
}

.feature-tag.threat {
    color: #fda4af;
}

.feature-tag.safe {
    color: #6ee7b7;
}

.feature-metric {
    font-size: 0.725rem;
    color: var(--text-muted);
}

/* Confusion Matrix Grid */
.matrix-grid {
    width: 100%;
    border-collapse: separate;
    border-spacing: 8px;
}

.matrix-header-cell {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    color: var(--text-secondary);
    padding: 0.65rem;
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    border-radius: 6px;
    text-align: center;
}

.matrix-label-cell {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    color: var(--text-secondary);
    padding: 0.65rem 0.85rem;
    font-size: 0.75rem;
    font-weight: 600;
    border-radius: 6px;
    text-align: left;
    width: 20%;
}

.matrix-cell {
    padding: 1.15rem 0.85rem;
    border-radius: 8px;
    text-align: center;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    gap: 0.25rem;
}

.cell-tn {
    background: rgba(16, 185, 129, 0.1);
    border: 1px solid rgba(16, 185, 129, 0.35);
}

.cell-tn .matrix-num { color: #6ee7b7; }
.cell-tn .matrix-role { color: #a7f3d0; }

.cell-fp {
    background: rgba(244, 63, 94, 0.1);
    border: 1px solid rgba(244, 63, 94, 0.35);
}

.cell-fp .matrix-num { color: #fda4af; }
.cell-fp .matrix-role { color: #fecdd3; }

.cell-fn {
    background: rgba(245, 158, 11, 0.1);
    border: 1px solid rgba(245, 158, 11, 0.35);
}

.cell-fn .matrix-num { color: #fcd34d; }
.cell-fn .matrix-role { color: #fde68a; }

.cell-tp {
    background: rgba(99, 102, 241, 0.1);
    border: 1px solid rgba(99, 102, 241, 0.35);
}

.cell-tp .matrix-num { color: #a5b4fc; }
.cell-tp .matrix-role { color: #c7d2fe; }

.matrix-num {
    font-size: 1.75rem;
    font-weight: 700;
    line-height: 1;
}

.matrix-role {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

.matrix-subtext {
    font-size: 0.7rem;
    color: var(--text-muted);
}

/* Sidebar Custom Styling */
section[data-testid="stSidebar"] {
    background-color: #0d1322 !important;
    border-right: 1px solid var(--border-subtle);
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}

/* Styled Streamlit Native Elements */
div[data-baseweb="tab-list"] {
    background-color: var(--bg-card);
    border-radius: 10px;
    padding: 4px;
    border: 1px solid var(--border-subtle);
    gap: 4px;
}

button[data-baseweb="tab"] {
    border-radius: 6px !important;
    padding: 0.5rem 1.25rem !important;
    font-size: 0.85rem !important;
    font-weight: 600 !important;
    color: var(--text-secondary) !important;
    border: none !important;
    transition: all 0.2s ease !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    background-color: var(--accent-indigo) !important;
    color: #ffffff !important;
    box-shadow: 0 2px 8px rgba(99, 102, 241, 0.4);
}

/* Text Area Style */
textarea[data-testid="stTextArea"] {
    background-color: #0e1628 !important;
    border: 1px solid rgba(255, 255, 255, 0.12) !important;
    border-radius: 8px !important;
    color: #f8fafc !important;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace !important;
    font-size: 0.875rem !important;
    line-height: 1.5 !important;
}

textarea[data-testid="stTextArea"]:focus {
    border-color: var(--accent-indigo) !important;
    box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.25) !important;
}

/* Custom Dataframe Container */
[data-testid="stDataFrame"] {
    border: 1px solid var(--border-subtle);
    border-radius: 8px;
    overflow: hidden;
}

/* Buttons */
button[kind="primary"] {
    background-color: var(--accent-indigo) !important;
    border-color: var(--accent-indigo) !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    border-radius: 6px !important;
    padding: 0.45rem 1.25rem !important;
    box-shadow: 0 2px 8px rgba(99, 102, 241, 0.35);
    transition: background-color 0.2s ease, transform 0.15s ease !important;
}

button[kind="primary"]:hover {
    background-color: #4f46e5 !important;
    transform: translateY(-1px);
}

button[kind="secondary"] {
    background-color: var(--bg-card-elevated) !important;
    border: 1px solid var(--border-subtle) !important;
    color: var(--text-secondary) !important;
    border-radius: 6px !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
}

button[kind="secondary"]:hover {
    border-color: rgba(255, 255, 255, 0.2) !important;
    color: #ffffff !important;
}
</style>
"""

# Realistic Threat & Benign Preset Scenarios
PRESET_SCENARIOS = {
    "Phishing: Credential Harvest": (
        "URGENT: Security Incident Alert for your Corporate Single Sign-On account. "
        "Suspicious login activity was detected from an unrecognized IP address in Moscow, Russia. "
        "Your access will be quarantined within 60 minutes unless you verify your identity, "
        "current password, and multi-factor token at our secure incident response portal: "
        "http://sso-auth-remediation-service.net/login"
    ),
    "Scam: Wire Transfer Urgency": (
        "Final Notice: Overdue Invoice #INV-948291. "
        "The outstanding balance of $14,850.00 is past due. To prevent legal escalation and "
        "immediate credit bureau reporting, execute payment immediately via wire transfer "
        "to the offshore escrow coordinates provided in the attached document. "
        "Contact the finance legal department immediately."
    ),
    "Benign: Engineering Standup": (
        "Hi team, please find attached the architecture review document and sprint planning notes "
        "from our morning sync. We finalized the API schema for the authentication microservice "
        "and scheduled the staging deployment for Thursday at 2:00 PM EST. Let me know if you have "
        "any blockers before tomorrow's standup."
    ),
    "Benign: Logistics Tracking": (
        "Your order #402-9812938 from Industrial Supplies Direct has shipped via FedEx Ground. "
        "Tracking Number: 984729104829. Estimated delivery is Friday, November 2nd before 4:30 PM. "
        "A signature is required upon delivery at your facility's receiving dock."
    ),
}


@st.cache_resource(show_spinner="Initializing cybersecurity ML pipeline...")
def load_and_train_pipeline(
    df: pd.DataFrame,
    test_size: float = 0.20,
    alpha: float = 1.0,
    ngram_max: int = 2,
    max_features: int = 3000,
    random_state: int = 42,
) -> Tuple[SpamClassifier, Dict[str, Any], int, int]:
    """Train and evaluate the classification pipeline, returning classifier and live metrics."""
    X_train, X_test, y_train, y_test = split_data(
        df, test_size=test_size, random_state=random_state
    )

    classifier = SpamClassifier(
        alpha=alpha,
        ngram_range=(1, ngram_max),
        max_features=max_features,
    )
    classifier.train(X_train, y_train)
    evaluation = classifier.evaluate(X_test, y_test)

    return classifier, evaluation, len(X_train), len(X_test)


def render_brand_header(dataset_name: str):
    """Render the top SaaS navigation shell and product identity."""
    st.markdown(
        f"""
        <div class="brand-header">
            <div class="brand-identity">
                <div class="brand-logo-row">
                    <span style="font-size:1.6rem;">🛡️</span>
                    <h1 class="brand-title">MAILSHIELD // MAIL THREAT INTELLIGENCE</h1>
                </div>
                <p class="brand-subtitle">
                    Autonomous NLP threat classification, Bayesian likelihood estimation, and explainable feature telemetry.
                </p>
            </div>
            <div>
                <span class="engine-status-pill">
                    <span class="status-dot-active"></span>
                    ENGINE ACTIVE • TF-IDF + MULTINOMIAL NAIVE BAYES
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main():
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    # Sidebar hidden from UI (code intact). Set to False to show it again.
    HIDE_SIDEBAR = True
    if HIDE_SIDEBAR:
        st.markdown(
            "<style>[data-testid=\"stSidebar\"], [data-testid=\"collapsedControl\"], [data-testid=\"stSidebarCollapsedControl\"] {display: none !important;}</style>",
            unsafe_allow_html=True,
        )

    # --- Sidebar: Configuration & Telemetry ---
    with st.sidebar:
        st.markdown(
            """
            <div style="display:flex; align-items:center; gap:0.5rem; margin-bottom:1rem;">
                <span style="font-size:1.25rem;">⚙️</span>
                <span style="font-size:1rem; font-weight:700; letter-spacing:0.02em; color:#ffffff;">
                    SYSTEM CONFIGURATION
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        data_source_mode = st.radio(
            "Threat Telemetry Corpus",
            options=["Curated Baseline Corpus (80 Emails)", "Upload Custom Threat CSV"],
            index=0,
            help="Choose between the built-in verified threat corpus or import an enterprise CSV payload file.",
        )

        df = None
        corpus_label = "Curated Baseline (80 Labeled Emails)"

        if data_source_mode == "Upload Custom Threat CSV":
            uploaded_file = st.file_uploader(
                "Import CSV Payload",
                type=["csv"],
                help="CSV must contain email text and labels ('spam' and 'ham'). Column aliases (Category/Message, v1/v2) are supported.",
            )
            if uploaded_file is not None:
                try:
                    df = load_data(uploaded_file)
                    corpus_label = f"Uploaded: {uploaded_file.name}"
                    st.success(f"✓ Parsed {len(df)} validated records.")
                except Exception as ex:
                    st.error(f"Ingestion Error: {ex}")
                    st.info("Reverting to baseline sample corpus.")
                    df = load_data()
            else:
                st.info("Upload a CSV file to train on custom payloads. Currently utilizing baseline corpus.")
                df = load_data()
        else:
            df = load_data()

        st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin: 1.25rem 0;'>", unsafe_allow_html=True)

        st.markdown(
            """
            <div style="font-size:0.8rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#94a3b8; margin-bottom:0.75rem;">
                ENGINE HYPERPARAMETERS
            </div>
            """,
            unsafe_allow_html=True,
        )

        test_ratio = st.slider(
            "Evaluation Split Ratio",
            min_value=0.15,
            max_value=0.35,
            value=0.20,
            step=0.05,
            help="Proportion of corpus held out for unbiased model evaluation.",
        )

        alpha_val = st.slider(
            "Laplace Smoothing (α)",
            min_value=0.1,
            max_value=2.0,
            value=1.0,
            step=0.1,
            help="Prevents zero-probability penalties for tokens unseen during training.",
        )

        ngram_choice = st.selectbox(
            "N-Gram Feature Extraction",
            options=["Unigrams + Bigrams (1, 2) [Recommended]", "Unigrams Only (1, 1)"],
            index=0,
            help="Bigrams capture high-risk phrases such as 'claim prize' or 'account suspended'.",
        )
        ngram_max = 2 if "Bigrams" in ngram_choice else 1

        max_features = st.slider(
            "Max Vocabulary Size",
            min_value=1000,
            max_value=5000,
            value=3000,
            step=500,
            help="Maximum top-frequency tokens retained in the TF-IDF feature matrix.",
        )

        if st.button("🔄 Retrain Engine Pipeline", use_container_width=True, type="primary"):
            st.cache_resource.clear()
            st.toast("Retraining pipeline with updated parameters...", icon="🔄")
            st.rerun()

        st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin: 1.25rem 0;'>", unsafe_allow_html=True)

        # Corpus Telemetry
        summary = get_dataset_summary(df)
        st.markdown(
            f"""
            <div style="font-size:0.8rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#94a3b8; margin-bottom:0.75rem;">
                CORPUS TELEMETRY
            </div>
            <div style="background:#151e33; border:1px solid rgba(255,255,255,0.08); border-radius:8px; padding:0.85rem; font-size:0.8rem; display:flex; flex-direction:column; gap:0.4rem;">
                <div style="display:flex; justify-content:space-between;">
                    <span style="color:#94a3b8;">Source</span>
                    <span style="font-weight:600; color:#f8fafc; text-align:right; max-width:140px; text-overflow:ellipsis; overflow:hidden; white-space:nowrap;">{corpus_label}</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                    <span style="color:#94a3b8;">Total Records</span>
                    <span style="font-weight:600; color:#f8fafc;">{summary['total']}</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                    <span style="color:#94a3b8;">Threat Vectors</span>
                    <span style="font-weight:600; color:#fda4af;">{summary['spam_count']} ({summary['spam_ratio']*100:.1f}%)</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                    <span style="color:#94a3b8;">Benign Inbound</span>
                    <span style="font-weight:600; color:#6ee7b7;">{summary['ham_count']} ({summary['ham_ratio']*100:.1f}%)</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                    <span style="color:#94a3b8;">Mean Token Count (Threat)</span>
                    <span style="font-weight:600; color:#f8fafc;">{summary['avg_words_spam']}</span>
                </div>
                <div style="display:flex; justify-content:space-between;">
                    <span style="color:#94a3b8;">Mean Token Count (Benign)</span>
                    <span style="font-weight:600; color:#f8fafc;">{summary['avg_words_ham']}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Train model pipeline
    try:
        classifier, eval_results, train_count, test_count = load_and_train_pipeline(
            df=df,
            test_size=test_ratio,
            alpha=alpha_val,
            ngram_max=ngram_max,
            max_features=max_features,
        )
    except Exception as ex:
        st.error(f"Pipeline Initialization Failed: {ex}")
        return

    # Render main dashboard navigation
    render_brand_header(corpus_label)

    tab_inspect, tab_analytics, tab_corpus, tab_architecture = st.tabs([
        "🔍 Threat Payload Inspection",
        "📊 Telemetry & Model Performance",
        "📁 Threat Corpus Explorer",
        "🧠 Architecture & Mechanics",
    ])

    # =========================================================================
    # TAB 1: Live Payload Analysis
    # =========================================================================
    with tab_inspect:
        st.markdown('<div class="section-headline">Inbound Email Payload Analysis</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="section-desc">Submit raw message text to evaluate threat probability, Bayesian log-odds distribution, and token influence.</div>',
            unsafe_allow_html=True,
        )

        # Quick threat scenario presets
        st.markdown(
            """
            <div style="font-size:0.775rem; font-weight:600; text-transform:uppercase; letter-spacing:0.05em; color:#94a3b8; margin-bottom:0.5rem;">
                SIMULATE PRESET SCENARIO
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_p1, col_p2, col_p3, col_p4 = st.columns(4)
        preset_content = None

        with col_p1:
            if st.button("🎣 Phishing: Credential Harvest", use_container_width=True):
                preset_content = PRESET_SCENARIOS["Phishing: Credential Harvest"]
        with col_p2:
            if st.button("💸 Scam: Wire Transfer Urgency", use_container_width=True):
                preset_content = PRESET_SCENARIOS["Scam: Wire Transfer Urgency"]
        with col_p3:
            if st.button("💼 Benign: Engineering Standup", use_container_width=True):
                preset_content = PRESET_SCENARIOS["Benign: Engineering Standup"]
        with col_p4:
            if st.button("📦 Benign: Logistics Tracking", use_container_width=True):
                preset_content = PRESET_SCENARIOS["Benign: Logistics Tracking"]

        if preset_content:
            st.session_state["email_payload_input"] = preset_content

        current_input = st.session_state.get(
            "email_payload_input",
            PRESET_SCENARIOS["Phishing: Credential Harvest"],
        )

        email_text = st.text_area(
            "Raw Email Header & Body Content",
            value=current_input,
            height=140,
            placeholder="Paste raw email content for threat evaluation...",
            key="email_payload_input_area",
            label_visibility="collapsed",
        )

        # Action bar
        col_act1, col_act2, col_meta = st.columns([1.5, 1, 3.5])
        with col_act1:
            analyze_clicked = st.button("⚡ Inspect Email Payload", type="primary", use_container_width=True)
        with col_act2:
            if st.button("🧹 Clear Workspace", use_container_width=True):
                st.session_state["email_payload_input"] = ""
                st.rerun()
        with col_meta:
            char_count = len(email_text)
            word_count = len(email_text.split()) if email_text.strip() else 0
            st.markdown(
                f"""
                <div style="display:flex; justify-content:flex-end; align-items:center; height:100%; font-size:0.8rem; color:#64748b; gap:1rem;">
                    <span>Characters: <strong style="color:#94a3b8;">{char_count}</strong></span>
                    <span>Tokens: <strong style="color:#94a3b8;">{word_count}</strong></span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin: 1.5rem 0;'>", unsafe_allow_html=True)

        # Run inference
        if email_text.strip():
            prediction = classifier.predict(email_text)

            res_col_left, res_col_right = st.columns([1.1, 1])

            with res_col_left:
                if prediction["label"] == "spam":
                    st.markdown(
                        f"""
                        <div class="result-banner-threat">
                            <span class="result-tag-threat">HIGH RISK THREAT VECTOR</span>
                            <h2 class="result-heading-threat">🚨 CLASSIFIED AS SPAM / MALICIOUS</h2>
                            <p class="result-description">
                                Lexical patterns correlate with unsolicited promotional, phishing, or social engineering threat vectors.
                                Recommended operational posture: <strong>Quarantine & Flag for Audit</strong>.
                            </p>
                            <div style="margin-top:1rem; display:flex; gap:1.5rem; font-size:0.8rem;">
                                <span>Threat Probability: <strong style="color:#fda4af;">{prediction['confidence']*100:.2f}%</strong></span>
                                <span>Engine Verdict: <strong style="color:#fda4af;">SPAM</strong></span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""
                        <div class="result-banner-safe">
                            <span class="result-tag-safe">BENIGN INBOX TRAFFIC</span>
                            <h2 class="result-heading-safe">✓ CLASSIFIED AS HAM / LEGITIMATE</h2>
                            <p class="result-description">
                                Message aligns with verified standard transactional, collaborative, or personal correspondence patterns.
                                Recommended operational posture: <strong>Clear for Inbox Delivery</strong>.
                            </p>
                            <div style="margin-top:1rem; display:flex; gap:1.5rem; font-size:0.8rem;">
                                <span>Benign Probability: <strong style="color:#6ee7b7;">{prediction['confidence']*100:.2f}%</strong></span>
                                <span>Engine Verdict: <strong style="color:#6ee7b7;">HAM</strong></span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with res_col_right:
                spam_prob = prediction["probabilities"]["spam"]
                ham_prob = prediction["probabilities"]["ham"]

                st.markdown(
                    f"""
                    <div class="meter-card">
                        <div style="font-size:0.775rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#94a3b8;">
                            BAYESIAN PROBABILITY DISTRIBUTION
                        </div>
                        <div style="display:flex; flex-direction:column; gap:0.5rem; margin-top:0.25rem;">
                            <div class="meter-row">
                                <span>Malicious Threat (Spam)</span>
                                <span style="color:#fda4af; font-weight:700;">{spam_prob*100:.2f}%</span>
                            </div>
                            <div class="meter-track">
                                <div class="meter-fill-threat" style="width: {max(spam_prob*100, 1.0):.1f}%;"></div>
                            </div>
                            <div class="meter-row" style="margin-top:0.5rem;">
                                <span>Legitimate Correspondence (Ham)</span>
                                <span style="color:#6ee7b7; font-weight:700;">{ham_prob*100:.2f}%</span>
                            </div>
                            <div class="meter-track">
                                <div class="meter-fill-safe" style="width: {max(ham_prob*100, 1.0):.1f}%;"></div>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown(
                    """
                    <div class="telemetry-disclaimer">
                        <strong>🛡️ Probabilistic Assessment Notice:</strong> Confidence metrics reflect statistical conditional likelihood
                        under the Multinomial Naive Bayes model based on observed n-gram frequencies. Outputs serve as an automated triage classification aid,
                        not an absolute guarantee of email safety.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # Explainable AI: Feature Influence Matrix
            indicators = prediction["top_indicators"]
            if indicators:
                st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)
                st.markdown(
                    """
                    <div class="section-headline">Explainable AI // Token Influence Telemetry</div>
                    <div class="section-desc">Key tokens within the submitted payload exerting the strongest log-likelihood impact on the classifier's verdict:</div>
                    """,
                    unsafe_allow_html=True,
                )

                card_cols = st.columns(min(len(indicators), 5))
                for idx, ind in enumerate(indicators[:5]):
                    with card_cols[idx]:
                        is_threat = ind["inclination"] == "spam"
                        bias_class = "threat-bias" if is_threat else "safe-bias"
                        tag_class = "threat" if is_threat else "safe"
                        tag_label = "Pushes Threat" if is_threat else "Pushes Benign"
                        st.markdown(
                            f"""
                            <div class="feature-card {bias_class}">
                                <div class="feature-word">"{ind['word']}"</div>
                                <div class="feature-tag {tag_class}">{tag_label}</div>
                                <div class="feature-metric">Impact Score: <strong>{ind['score']:.3f}</strong></div>
                                <div class="feature-metric">TF-IDF Weight: <strong>{ind['tfidf_weight']:.3f}</strong></div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
        else:
            st.info("Please enter email text above or select a preset scenario to inspect threat status.")

    # =========================================================================
    # TAB 2: Model Evaluation & Metrics
    # =========================================================================
    with tab_analytics:
        st.markdown('<div class="section-headline">Validation Telemetry & Engine Diagnostics</div>', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="section-desc">
                Validation metrics computed strictly on <strong>{eval_results['total_samples']} held-out test emails</strong>
                using a stratified {int((1-test_ratio)*100)}/{int(test_ratio*100)} train/test split ({train_count} training samples, {test_count} evaluation samples).
                <em>Scores represent ground-truth scikit-learn evaluations without invented or simulated metrics.</em>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 4 Core KPI Cards
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)

        with kpi1:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header">
                        <span class="kpi-title">Overall Accuracy</span>
                        <span class="kpi-badge">GLOBAL</span>
                    </div>
                    <div class="kpi-value">{eval_results['accuracy'] * 100:.1f}%</div>
                    <div class="kpi-caption">Overall proportion of test samples correctly classified as Spam or Ham.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi2:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header">
                        <span class="kpi-title">Threat Precision</span>
                        <span class="kpi-badge">CRITICAL</span>
                    </div>
                    <div class="kpi-value">{eval_results['precision'] * 100:.1f}%</div>
                    <div class="kpi-caption">Fraction of flagged spam emails that were genuinely malicious. Prevents False Alarms.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi3:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header">
                        <span class="kpi-title">Threat Recall</span>
                        <span class="kpi-badge">SAFETY</span>
                    </div>
                    <div class="kpi-value">{eval_results['recall'] * 100:.1f}%</div>
                    <div class="kpi-caption">Fraction of actual spam emails successfully caught. Minimizes inbox infiltration.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with kpi4:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-header">
                        <span class="kpi-title">F1-Score</span>
                        <span class="kpi-badge">HARMONIC</span>
                    </div>
                    <div class="kpi-value">{eval_results['f1_score'] * 100:.1f}%</div>
                    <div class="kpi-caption">Balanced harmonic mean between Precision and Recall: 2 · (P · R) / (P + R).</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin: 2rem 0;'>", unsafe_allow_html=True)

        # Confusion Matrix & Operational Trade-offs
        col_cm, col_insights = st.columns([1.2, 1])
        bd = eval_results["breakdown"]

        with col_cm:
            st.markdown(
                """
                <div style="font-size:0.95rem; font-weight:700; color:#f8fafc; margin-bottom:0.75rem;">
                    CONFUSION MATRIX // TEST SAMPLE CLASSIFICATION
                </div>
                <table class="matrix-grid">
                    <tr>
                        <th style="width:22%;"></th>
                        <th class="matrix-header-cell">PREDICTED BENIGN (HAM)</th>
                        <th class="matrix-header-cell">PREDICTED THREAT (SPAM)</th>
                    </tr>
                    <tr>
                        <td class="matrix-label-cell">ACTUAL BENIGN</td>
                        <td>
                            <div class="matrix-cell cell-tn">
                                <span class="matrix-num">{tn}</span>
                                <span class="matrix-role">TRUE NEGATIVE (TN)</span>
                                <span class="matrix-subtext">Legitimate emails correctly delivered</span>
                            </div>
                        </td>
                        <td>
                            <div class="matrix-cell cell-fp">
                                <span class="matrix-num">{fp}</span>
                                <span class="matrix-role">FALSE POSITIVE (FP)</span>
                                <span class="matrix-subtext">False Alarm: Benign sent to Spam!</span>
                            </div>
                        </td>
                    </tr>
                    <tr>
                        <td class="matrix-label-cell">ACTUAL THREAT</td>
                        <td>
                            <div class="matrix-cell cell-fn">
                                <span class="matrix-num">{fn}</span>
                                <span class="matrix-role">FALSE NEGATIVE (FN)</span>
                                <span class="matrix-subtext">Infiltration: Threat reached inbox</span>
                            </div>
                        </td>
                        <td>
                            <div class="matrix-cell cell-tp">
                                <span class="matrix-num">{tp}</span>
                                <span class="matrix-role">TRUE POSITIVE (TP)</span>
                                <span class="matrix-subtext">Threat successfully intercepted</span>
                            </div>
                        </td>
                    </tr>
                </table>
                """.format(
                    tn=bd["true_negative"],
                    fp=bd["false_positive"],
                    fn=bd["false_negative"],
                    tp=bd["true_positive"],
                ),
                unsafe_allow_html=True,
            )

        with col_insights:
            st.markdown(
                """
                <div style="font-size:0.95rem; font-weight:700; color:#f8fafc; margin-bottom:0.75rem;">
                    OPERATIONAL ERROR TRADE-OFFS
                </div>
                <div style="background:#151e33; border:1px solid rgba(255,255,255,0.08); border-radius:10px; padding:1.25rem; display:flex; flex-direction:column; gap:0.75rem; font-size:0.825rem; line-height:1.5;">
                    <div>
                        <strong style="color:#fda4af;">Type I Error (False Positive):</strong>
                        A legitimate client or team email is misclassified as spam. In an enterprise setting, this could mean missed customer invoices or lost contracts. High <em>Precision</em> protects against this.
                    </div>
                    <div>
                        <strong style="color:#fcd34d;">Type II Error (False Negative):</strong>
                        A malicious phishing email evades detection and lands in an employee's inbox. High <em>Recall</em> ensures threats are caught before employees can interact with them.
                    </div>
                    <div style="color:#94a3b8; border-top:1px solid rgba(255,255,255,0.08); padding-top:0.5rem; font-size:0.75rem;">
                        💡 Laplace smoothing (α) and probability thresholds can be tuned to skew sensitivity towards higher Precision or higher Recall based on organizational risk tolerance.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<hr style='border-color: rgba(255,255,255,0.08); margin: 2rem 0;'>", unsafe_allow_html=True)

        # Classification Report Table
        st.markdown(
            """
            <div style="font-size:0.95rem; font-weight:700; color:#f8fafc; margin-bottom:0.75rem;">
                PER-CLASS METRIC BREAKDOWN (SCIKIT-LEARN REPORT)
            </div>
            """,
            unsafe_allow_html=True,
        )

        rep_df = pd.DataFrame({
            "Classification Class": ["Benign Traffic (Ham)", "Malicious Threat (Spam)"],
            "Precision": [
                f"{eval_results['per_class']['ham']['precision'] * 100:.1f}%",
                f"{eval_results['per_class']['spam']['precision'] * 100:.1f}%",
            ],
            "Recall": [
                f"{eval_results['per_class']['ham']['recall'] * 100:.1f}%",
                f"{eval_results['per_class']['spam']['recall'] * 100:.1f}%",
            ],
            "F1-Score": [
                f"{eval_results['per_class']['ham']['f1'] * 100:.1f}%",
                f"{eval_results['per_class']['spam']['f1'] * 100:.1f}%",
            ],
            "Evaluation Support": [
                f"{eval_results['per_class']['ham']['support']} samples",
                f"{eval_results['per_class']['spam']['support']} samples",
            ],
        })
        st.dataframe(rep_df, hide_index=True, use_container_width=True)

    # =========================================================================
    # TAB 3: Threat Corpus Explorer
    # =========================================================================
    with tab_corpus:
        st.markdown('<div class="section-headline">Threat Intelligence Corpus Repository</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="section-desc">Search, filter, and inspect labeled training records currently active in the pipeline memory ({len(df)} total verified records).</div>',
            unsafe_allow_html=True,
        )

        filter_c1, filter_c2 = st.columns([1, 2.5])
        with filter_c1:
            class_filter = st.selectbox(
                "Filter Category",
                options=["All Records", "Spam / Threats Only", "Ham / Benign Only"],
                index=0,
            )
        with filter_c2:
            search_term = st.text_input(
                "Corpus Keyword Query",
                placeholder="Search email body or headers for tokens (e.g., 'invoice', 'lottery', 'meeting')...",
            )

        filtered_data = df.copy()
        if class_filter == "Spam / Threats Only":
            filtered_data = filtered_data[filtered_data["label"] == "spam"]
        elif class_filter == "Ham / Benign Only":
            filtered_data = filtered_data[filtered_data["label"] == "ham"]

        if search_term.strip():
            filtered_data = filtered_data[
                filtered_data["text"].str.contains(search_term.strip(), case=False, na=False)
            ]

        # Display result counter
        st.markdown(
            f"""
            <div style="font-size:0.8rem; color:#94a3b8; margin-bottom:0.5rem;">
                Showing <strong>{len(filtered_data)}</strong> of <strong>{len(df)}</strong> active corpus records.
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Format dataframe with styled labels
        display_df = filtered_data.copy()
        display_df["label"] = display_df["label"].map({
            "spam": "🚨 SPAM",
            "ham": "✓ HAM",
        })

        st.dataframe(
            display_df,
            column_config={
                "label": st.column_config.TextColumn("Verdict Label", width="small"),
                "text": st.column_config.TextColumn("Email Payload Body", width="large"),
            },
            hide_index=True,
            use_container_width=True,
            height=380,
        )

    # =========================================================================
    # TAB 4: Architecture & Mechanics
    # =========================================================================
    with tab_architecture:
        st.markdown('<div class="section-headline">Classification Architecture & Algorithmic Foundation</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="section-desc">Technical breakdown of the mathematical principles underpinning the TF-IDF and Naive Bayes triage pipeline.</div>',
            unsafe_allow_html=True,
        )

        arch_col1, arch_col2 = st.columns(2)

        with arch_col1:
            st.markdown(
                """
                <div class="kpi-card" style="height:100%;">
                    <div style="font-size:0.85rem; font-weight:700; color:#a5b4fc; text-transform:uppercase; letter-spacing:0.05em;">
                        PHASE 1 // LEXICAL VECTORIZATION (TF-IDF)
                    </div>
                    <div style="font-size:0.825rem; color:#cbd5e1; line-height:1.55; margin-top:0.5rem;">
                        Machine learning classifiers operate on numeric matrices. The pipeline ingests unstructured email strings
                        and projects them into a sparse vector space via <strong>Term Frequency - Inverse Document Frequency</strong>:
                        <ul style="margin:0.5rem 0 0 1rem; padding:0; color:#94a3b8;">
                            <li><strong>Sublinear Scaling:</strong> Replaces raw frequency <em>tf</em> with <code>1 + log(tf)</code> to temper the influence of high-repetition words.</li>
                            <li><strong>Inverse Document Frequency:</strong> Down-weights ubiquitous common tokens and boosts high-information tokens.</li>
                            <li><strong>N-Gram Collocations:</strong> Captures contiguous word pairs (e.g. <em>"claim prize"</em> or <em>"account locked"</em>).</li>
                        </ul>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with arch_col2:
            st.markdown(
                """
                <div class="kpi-card" style="height:100%;">
                    <div style="font-size:0.85rem; font-weight:700; color:#a5b4fc; text-transform:uppercase; letter-spacing:0.05em;">
                        PHASE 2 // BAYESIAN INFERENCE & LAPLACE DEFENSE
                    </div>
                    <div style="font-size:0.825rem; color:#cbd5e1; line-height:1.55; margin-top:0.5rem;">
                        <strong>Multinomial Naive Bayes</strong> computes the posterior probability of class <em>C</em> given document tokens:
                        <div style="background:#0e1628; border:1px solid rgba(255,255,255,0.08); border-radius:6px; padding:0.6rem; margin:0.5rem 0; font-family:monospace; color:#38bdf8; font-size:0.8rem;">
                            P(Spam | Tokens) ∝ P(Spam) · ∏ P(w_i | Spam)
                        </div>
                        <ul style="margin:0.5rem 0 0 1rem; padding:0; color:#94a3b8;">
                            <li><strong>Conditional Independence:</strong> Models word probabilities assuming token conditional independence.</li>
                            <li><strong>Laplace Smoothing (α = 1.0):</strong> Adds pseudo-counts to ensure tokens unobserved during training do not zero-out the entire joint probability.</li>
                            <li><strong>Log-Odds Decision Rule:</strong> Compares log-likelihoods to decide whether an email exceeds the threat threshold.</li>
                        </ul>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


if __name__ == "__main__":
    main()
