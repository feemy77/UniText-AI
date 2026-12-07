import streamlit as st


def inject_custom_css():
    """Inject modern workspace CSS for DocSmart AI."""
    st.markdown(
        """
        <style>
        /* Global Layout & Typography */
        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1440px !important;
        }

        /* Top Workspace Header */
        .workspace-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 1rem;
            padding: 1rem 1.35rem;
            border-radius: 14px;
            background: linear-gradient(135deg, rgba(79, 70, 229, 0.10) 0%, rgba(14, 165, 233, 0.08) 100%);
            border: 1px solid rgba(79, 70, 229, 0.22);
            margin-bottom: 1.25rem;
        }
        .brand-wrap {
            display: flex;
            align-items: center;
            gap: 0.85rem;
        }
        .brand-logo {
            width: 42px;
            height: 42px;
            border-radius: 11px;
            background: linear-gradient(135deg, #4F46E5, #0EA5E9);
            display: flex;
            align-items: center;
            justify-content: center;
            color: #FFFFFF;
            font-weight: 800;
            font-size: 1.15rem;
            letter-spacing: -0.5px;
            box-shadow: 0 4px 12px rgba(79, 70, 229, 0.28);
        }
        .brand-title {
            font-size: 1.3rem;
            font-weight: 700;
            margin: 0;
            line-height: 1.2;
        }
        .brand-subtitle {
            font-size: 0.84rem;
            opacity: 0.78;
            margin: 0.15rem 0 0 0;
        }

        /* Status Badges */
        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.35rem 0.8rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            border: 1px solid transparent;
        }
        .status-online {
            background: rgba(16, 185, 129, 0.14);
            color: #10B981;
            border-color: rgba(16, 185, 129, 0.35);
        }
        .status-offline {
            background: rgba(239, 68, 68, 0.14);
            color: #EF4444;
            border-color: rgba(239, 68, 68, 0.35);
        }
        .status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
        }
        .dot-online { background: #10B981; box-shadow: 0 0 0 3px rgba(16,185,129,0.22); }
        .dot-offline { background: #EF4444; box-shadow: 0 0 0 3px rgba(239,68,68,0.22); }

        /* Section / Panel Headers */
        .panel-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.75rem;
            padding-bottom: 0.5rem;
            border-bottom: 1px solid rgba(128, 128, 128, 0.2);
        }
        .panel-title {
            font-size: 1.05rem;
            font-weight: 700;
            margin: 0;
        }
        .category-badge {
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            padding: 0.2rem 0.6rem;
            border-radius: 6px;
            background: rgba(79, 70, 229, 0.14);
            color: #6366F1;
            border: 1px solid rgba(79, 70, 229, 0.25);
        }

        /* Result & Metric Cards */
        .result-card {
            padding: 1.15rem 1.25rem;
            border-radius: 12px;
            background: rgba(128, 128, 128, 0.05);
            border: 1px solid rgba(128, 128, 128, 0.2);
            margin-bottom: 1rem;
            line-height: 1.65;
        }
        .rtl-card {
            direction: rtl !important;
            text-align: right !important;
            font-family: 'Jameel Noori Nastaleeq', 'Urdu Typesetting', 'Arabic Typesetting', 'Segoe UI', 'Tahoma', sans-serif !important;
            font-size: 1.12rem !important;
            line-height: 1.95 !important;
        }
        .rtl-card table {
            direction: rtl !important;
            text-align: right !important;
            width: 100%;
        }
        .rtl-card th, .rtl-card td {
            text-align: right !important;
        }

        /* Classification KPI Cards */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 0.75rem;
            margin-bottom: 1rem;
        }
        .kpi-card {
            padding: 0.8rem 0.95rem;
            border-radius: 10px;
            background: rgba(79, 70, 229, 0.06);
            border: 1px solid rgba(79, 70, 229, 0.18);
        }
        .kpi-label {
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            opacity: 0.72;
            margin-bottom: 0.25rem;
            font-weight: 600;
        }
        .kpi-value {
            font-size: 0.96rem;
            font-weight: 700;
        }

        /* Tag & Entity Pills */
        .pill-wrap {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin: 0.4rem 0 0.9rem 0;
        }
        .tag-pill {
            display: inline-block;
            padding: 0.25rem 0.68rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            background: rgba(14, 165, 233, 0.12);
            color: #0284C7;
            border: 1px solid rgba(14, 165, 233, 0.28);
        }
        .pii-pill {
            display: inline-block;
            padding: 0.25rem 0.68rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            background: rgba(239, 68, 68, 0.12);
            color: #DC2626;
            border: 1px solid rgba(239, 68, 68, 0.28);
        }
        .topic-pill {
            display: inline-block;
            padding: 0.25rem 0.68rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            background: rgba(16, 185, 129, 0.12);
            color: #059669;
            border: 1px solid rgba(16, 185, 129, 0.28);
        }

        /* Overview Capability Cards */
        .cap-card {
            padding: 1rem 1.1rem;
            border-radius: 12px;
            border: 1px solid rgba(128, 128, 128, 0.2);
            background: rgba(128, 128, 128, 0.04);
            height: 100%;
        }
        .cap-title {
            font-weight: 700;
            font-size: 0.96rem;
            margin-bottom: 0.3rem;
        }
        .cap-desc {
            font-size: 0.82rem;
            opacity: 0.8;
            line-height: 1.45;
        }

        /* Sidebar Group Headers */
        .nav-group-label {
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            opacity: 0.65;
            margin: 0.9rem 0 0.35rem 0;
        }

        /* Primary Button Polish */
        div.stButton > button[kind="primary"] {
            border-radius: 10px;
            font-weight: 600;
            padding: 0.5rem 1rem;
        }
        div.stDownloadButton > button {
            border-radius: 10px;
            font-weight: 600;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
