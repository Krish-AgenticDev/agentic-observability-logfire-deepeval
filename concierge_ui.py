"""Streamlit web portal wired to Logfire HTTPX/Pydantic tracing and structured itineraries."""

import warnings

warnings.filterwarnings("ignore")

from dotenv import load_dotenv

load_dotenv()

import logfire
import streamlit as st

from observable_concierge.agent_pipeline.orchestrator import ObservableItineraryOrchestrator
from observable_concierge.telemetry_log import build_telemetry_logger

logfire.configure()
logfire.instrument_httpx()
logfire.instrument_pydantic()

_ui_logger = build_telemetry_logger(__name__)

st.set_page_config(page_title="Agentic Observability Concierge", layout="wide")
st.title("Observable AI Concierge — Logfire & Structured Reasoning")

MONTH_CHOICES = ["Flexible", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

with st.form("concierge_request_form"):
    destination_city = st.text_input("Target Destination")
    duration_days = st.slider("Trip Length (Days)", min_value=1, max_value=10, value=3)
    raw_interests = st.text_input("Key Interests (comma-delimited)")
    spend_tier = st.selectbox("Spend Tier", ["Budget", "Mid-range", "Luxury"])
    tempo = st.selectbox("Daily Tempo", ["Relaxed", "Balanced", "Packed"])
    selected_month = st.selectbox("Travel Month", MONTH_CHOICES)
    trigger_submit = st.form_submit_button("Generate Observed Itinerary")

if trigger_submit:
    if not destination_city.strip() or not raw_interests.strip():
        st.warning("Provide both destination city and interests to run the agent.")
    else:
        orchestrator = ObservableItineraryOrchestrator()
        interest_list = [tag.strip() for tag in raw_interests.split(",") if tag.strip()]
        execution_out = orchestrator.synthesize_plan(
            destination_city=destination_city.strip(),
            duration_days=duration_days,
            interests=interest_list,
            spend_tier=spend_tier,
            tempo=tempo,
            target_month=None if selected_month == "Flexible" else selected_month,
        )
        schedule = execution_out.plan

        st.subheader(f"{schedule.duration_days}-Day Structured Itinerary: {schedule.destination_city}")
        with st.expander("Local Advisories & Logistics", expanded=True):
            for tip in schedule.local_advisories:
                st.write(f"- {tip}")

        for day_block in schedule.daily_schedules:
            with st.expander(f"Day {day_block.day_index}: {day_block.focus_theme}", expanded=True):
                slot_cols = st.columns(max(1, len(day_block.scheduled_slots)))
                for col, slot in zip(slot_cols, day_block.scheduled_slots):
                    with col:
                        st.markdown(f"**{slot.time_window}**")
                        st.caption(slot.venue_name)
                        st.write(slot.summary)
                st.divider()
                st.markdown("**Dining Picks:** " + ", ".join(day_block.culinary_picks))

        st.success(f"Estimated Tier: {schedule.spend_tier}")
        _ui_logger.info("Structured itinerary rendered for city=%s", schedule.destination_city)
