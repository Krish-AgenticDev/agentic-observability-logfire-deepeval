"""Strict Pydantic output schemas enforced via Logfire-instrumented structured extraction."""

from pydantic import BaseModel, Field


class SlotActivity(BaseModel):
    """Single scheduled attraction or experience inside a daily itinerary."""

    time_window: str = Field(description="Part of the day, such as Morning, Afternoon, or Evening.")
    venue_name: str = Field(description="Specific destination venue or landmark name.")
    summary: str = Field(description="Concise practical overview of the scheduled experience.")


class DaySchedule(BaseModel):
    """Complete chronological schedule and culinary highlights for one trip day."""

    day_index: int = Field(description="Sequential day number starting at 1.")
    focus_theme: str = Field(description="Overarching motif characterizing this day's plan.")
    scheduled_slots: list[SlotActivity] = Field(description="Ordered chronological activity blocks.")
    culinary_picks: list[str] = Field(description="Local signature dishes or notable dining spots.")


class StructuredItinerary(BaseModel):
    """Top-level schema guaranteeing deterministic UI rendering and DeepEval schema verification."""

    destination_city: str = Field(description="Target destination city name.")
    duration_days: int = Field(description="Exact length of itinerary in days.")
    daily_schedules: list[DaySchedule] = Field(description="Ordered list of daily schedules.")
    local_advisories: list[str] = Field(description="Transit, cultural, and seasonal guidance.")
    spend_tier: str = Field(description="Cost bracket classification (Budget, Mid-range, Luxury).")
