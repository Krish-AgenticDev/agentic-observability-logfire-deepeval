"""Multi-region scenario suite testing live research tool routing and structured itinerary accuracy."""

BENCHMARK_DESTINATIONS: tuple[dict, ...] = (
    {
        "scenario_label": "Kyoto Cultural Shrines & Matcha Craft",
        "params": {
            "destination_city": "Kyoto",
            "duration_days": 3,
            "interests": ["Zen Temples", "Gion Historic Lanes", "Uji Matcha Tastings"],
            "spend_tier": "Mid-range",
            "tempo": "Balanced",
            "target_month": "April",
        },
        "expected_tools": ["query_tavily_research"],
    },
    {
        "scenario_label": "Reykjavik Geothermal & Coastal Loop",
        "params": {
            "destination_city": "Reykjavik",
            "duration_days": 4,
            "interests": ["Golden Circle Geology", "Geothermal Lagoons", "Aurora Viewing"],
            "spend_tier": "Luxury",
            "tempo": "Relaxed",
            "target_month": "November",
        },
        "expected_tools": ["query_tavily_research"],
    },
    {
        "scenario_label": "Jaipur Heritage Architecture & Bazaars",
        "params": {
            "destination_city": "Jaipur",
            "duration_days": 3,
            "interests": ["Amber Fort", "Astronomical Jantar Mantar", "Rajasthani Thali"],
            "spend_tier": "Budget",
            "tempo": "Balanced",
            "target_month": "January",
        },
        "expected_tools": ["query_tavily_research"],
    },
    {
        "scenario_label": "Zurich Alpine Rail & Precision Horology",
        "params": {
            "destination_city": "Zurich",
            "duration_days": 3,
            "interests": ["Lakefront Promenades", "Swiss Railway Excursions", "Old Town Galleries"],
            "spend_tier": "Luxury",
            "tempo": "Packed",
            "target_month": "July",
        },
        "expected_tools": ["query_tavily_research", "query_google_serper"],
    },
)
