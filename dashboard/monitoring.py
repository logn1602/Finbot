"""
Observability monitoring dashboard — visible only when FINBOT_DEBUG=1.
Renders inside the Streamlit sidebar as a collapsible expander.
"""

import plotly.graph_objects as go
import streamlit as st

from observability import MetricsCollector
from observability.store import LogStore
from styles.tokens import ACCENT, DANGER, SUCCESS, TEXT_SECONDARY, TEXT_TERTIARY, WARNING


def render_monitoring_dashboard() -> None:
    """Render the observability panel inside the sidebar."""
    metrics = MetricsCollector()
    snap = metrics.snapshot()
    counters = snap["counters"]
    latencies = snap["latencies"]

    with st.expander("Monitoring", expanded=False):
        # Counters row
        total = counters.get("requests_total", 0)
        blocked = counters.get("requests_blocked", 0)
        errors = counters.get("errors_total", 0)
        voice = counters.get("voice_requests", 0)
        passed = total - blocked

        st.markdown(
            f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:6px;margin-bottom:10px">'
            f'<div style="text-align:center;padding:6px;border-radius:8px;background:rgba(255,255,255,0.03)">'
            f'<div style="font-size:18px;font-weight:700;color:{ACCENT}">{total}</div>'
            f'<div style="font-size:9px;color:{TEXT_TERTIARY}">requests</div></div>'
            f'<div style="text-align:center;padding:6px;border-radius:8px;background:rgba(255,255,255,0.03)">'
            f'<div style="font-size:18px;font-weight:700;color:{SUCCESS}">{passed}</div>'
            f'<div style="font-size:9px;color:{TEXT_TERTIARY}">passed</div></div>'
            f'<div style="text-align:center;padding:6px;border-radius:8px;background:rgba(255,255,255,0.03)">'
            f'<div style="font-size:18px;font-weight:700;color:{DANGER}">{blocked}</div>'
            f'<div style="font-size:9px;color:{TEXT_TERTIARY}">blocked</div></div>'
            f'<div style="text-align:center;padding:6px;border-radius:8px;background:rgba(255,255,255,0.03)">'
            f'<div style="font-size:18px;font-weight:700;color:{WARNING}">{errors}</div>'
            f'<div style="font-size:9px;color:{TEXT_TERTIARY}">errors</div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Latency stats
        req_stats = latencies.get("request", {})
        if req_stats and req_stats.get("count", 0) > 0:
            st.markdown(
                f'<div style="font-size:10px;color:{TEXT_SECONDARY};margin-bottom:4px">Request latency</div>'
                f'<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:4px;margin-bottom:8px">'
                f'<div style="text-align:center;font-size:11px;color:{TEXT_SECONDARY}">'
                f'p50 <span style="color:{ACCENT}">{req_stats["p50_ms"]:.0f}ms</span></div>'
                f'<div style="text-align:center;font-size:11px;color:{TEXT_SECONDARY}">'
                f'p95 <span style="color:{WARNING}">{req_stats["p95_ms"]:.0f}ms</span></div>'
                f'<div style="text-align:center;font-size:11px;color:{TEXT_SECONDARY}">'
                f'p99 <span style="color:{DANGER}">{req_stats["p99_ms"]:.0f}ms</span></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

        # Stage latency bars
        stage_names = [k for k in latencies if k != "request"]
        if stage_names:
            means = []
            labels = []
            colors = []
            palette = [ACCENT, SUCCESS, WARNING, DANGER, "#94a8c4", "#e8be82", "#c49a5e", "#b8864a"]
            for i, name in enumerate(stage_names):
                stats = latencies[name]
                if stats.get("count", 0) > 0:
                    labels.append(name.replace("_", " "))
                    means.append(stats["mean_ms"])
                    colors.append(palette[i % len(palette)])

            if labels:
                fig = go.Figure(go.Bar(
                    y=labels, x=means,
                    orientation="h",
                    marker_color=colors,
                    text=[f"{v:.0f}ms" for v in means],
                    textposition="auto",
                    textfont=dict(size=9, color="#e8e6e1"),
                ))
                fig.update_layout(
                    height=max(80, len(labels) * 28),
                    margin=dict(l=0, r=0, t=0, b=0),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(visible=False, fixedrange=True),
                    yaxis=dict(
                        tickfont=dict(size=9, color=TEXT_TERTIARY),
                        fixedrange=True,
                    ),
                    showlegend=False,
                )
                st.markdown(
                    f'<div style="font-size:10px;color:{TEXT_SECONDARY};margin-bottom:2px">'
                    f'Avg stage latency</div>',
                    unsafe_allow_html=True,
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

        # Recent requests table
        store = LogStore()
        recent = store.query(limit=10)
        if recent:
            st.markdown(
                f'<div style="font-size:10px;color:{TEXT_SECONDARY};margin-bottom:4px">'
                f'Recent requests</div>',
                unsafe_allow_html=True,
            )
            rows_html = ""
            for entry in reversed(recent):
                meta = entry.get("metadata", {})
                intent = meta.get("intent", meta.get("blocked_reason", "—"))
                total_ms = entry.get("total_ms", 0)
                mode = meta.get("mode", "?")
                err = meta.get("blocked_reason")
                color = DANGER if err else TEXT_SECONDARY
                rows_html += (
                    f'<tr>'
                    f'<td style="color:{TEXT_TERTIARY};font-size:9px">{entry.get("request_id", "")[:8]}</td>'
                    f'<td style="color:{color};font-size:9px">{intent}</td>'
                    f'<td style="color:{TEXT_TERTIARY};font-size:9px">{mode}</td>'
                    f'<td style="color:{ACCENT};font-size:9px;text-align:right">{total_ms:.0f}ms</td>'
                    f'</tr>'
                )
            st.markdown(
                f'<table style="width:100%;border-collapse:collapse">'
                f'<thead><tr>'
                f'<th style="font-size:8px;color:{TEXT_TERTIARY};text-align:left;padding:2px 4px">ID</th>'
                f'<th style="font-size:8px;color:{TEXT_TERTIARY};text-align:left;padding:2px 4px">Intent</th>'
                f'<th style="font-size:8px;color:{TEXT_TERTIARY};text-align:left;padding:2px 4px">Mode</th>'
                f'<th style="font-size:8px;color:{TEXT_TERTIARY};text-align:right;padding:2px 4px">Latency</th>'
                f'</tr></thead><tbody>{rows_html}</tbody></table>',
                unsafe_allow_html=True,
            )

        # Uptime
        st.markdown(
            f'<div style="font-size:9px;color:{TEXT_TERTIARY};margin-top:8px;text-align:center">'
            f'uptime {snap["uptime_s"]:.0f}s · {voice} voice</div>',
            unsafe_allow_html=True,
        )
