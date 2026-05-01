import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from src.models.travel_model import TravelPreferences, TravelStyle, AccommodationPreference, FlightClass, MealPlan
from src.crew.travel_crew import TravelCrew
import json
from src.utils.pdf_generator import PDFGenerator
import asyncio

# Page configuration
st.set_page_config(
    page_title="Touri AI Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .plan-card {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    .day-card {
        background-color: white;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .budget-warning {
        color: #ff4b4b;
        font-weight: bold;
    }
    .success-message {
        background-color: #d4edda;
        color: #155724;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'travel_plan' not in st.session_state:
    st.session_state.travel_plan = None
if 'adjustment_mode' not in st.session_state:
    st.session_state.adjustment_mode = False

def main():
    # Header
    st.markdown('<h1 class="main-header">Touri</h1>', unsafe_allow_html=True)
    st.markdown("### Your Personal AI-Powered Travel Planner")
    
    # Sidebar for inputs
    with st.sidebar:
        st.header("📝 Travel Details")
        
        # Basic travel info
        departure_city = st.text_input("Departure City", value="New York")
        destination_city = st.text_input("Destination City", value="Paris")
        
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("Departure Date", min_value=datetime.now().date())
        with col2:
            end_date = st.date_input("Return Date", min_value=datetime.now().date() + timedelta(days=1))
        
        # Budget
        budget = st.number_input("Total Budget", min_value=100, value=3000, step=100)
        currency = st.selectbox("Currency", [
            "USD", "EUR", "GBP", "JPY", "CAD", "AUD", "CHF", "CNY", "HKD", "NZD",
            "SEK", "KRW", "SGD", "NOK", "MXN", "INR", "RUB", "ZAR", "BRL", "AED",
            "SAR", "MYR", "THB", "IDR", "TRY", "PLN", "DKK", "HUF", "CZK", "ILS",
            "CLP", "PHP", "ARS", "COP", "PEN", "VND", "EGP", "NGN", "PKR", "BDT",
            "UAH", "KWD", "QAR", "OMR", "BHD", "JOD", "LBP", "MAD", "TND", "GHS",
            "KES", "TZS", "UGX", "ETB", "XOF", "XAF", "DZD", "LYD", "SDG", "AOA",
            "MZN", "ZMW", "BWP", "NAD", "MUR", "SCR", "MDL", "GEL", "AMD", "AZN",
            "KZT", "UZS", "TMT", "KGS", "TJS", "MNT", "BYN", "RSD", "HRK", "BGN",
            "RON", "ALL", "MKD", "BAM", "ISK", "HNL", "GTQ", "CRC", "PAB", "DOP",
            "TTD", "JMD", "BBD", "BSD", "BZD", "GYD", "SRD", "AWG", "ANG", "HTG",
            "CUP", "NIO", "SVC", "BOB", "PYG", "UYU", "VES", "FJD", "PGK", "WST",
            "TOP", "VUV", "SBD", "KID", "MMK", "KHR", "LAK", "BND", "MVR", "NPR",
            "LKR", "AFN", "IRR", "IQD", "SYP", "YER", "DJF", "SOS", "ERN", "STN",
            "CVE", "GMD", "GNF", "SLL", "LRD", "MWK", "RWF", "BIF", "KMF", "MGA",
        ])
        
        # Preferences
        st.subheader("Travel Preferences")
        
        travel_style = st.select_slider(
            "Travel Style",
            options=["budget", "comfort", "luxury", "adventure", "cultural"],
            value="comfort"
        )
        
        accommodation = st.selectbox(
            "Accommodation Preference",
            ["hotel", "apartment", "hostel", "resort", "boutique"]
        )
        
        flight_class = st.selectbox(
            "Flight Class",
            ["economy", "premium_economy", "business", "first"]
        )
        
        meal_plan = st.selectbox(
            "Meal Plan Preference",
            ["room_only", "breakfast", "half_board", "full_board", "all_inclusive"]
        )
        
        # Interests
        interests = st.multiselect(
            "Interests",
            ["Museums", "Food & Dining", "Nature", "Adventure", "Shopping", 
             "Nightlife", "History", "Art", "Beaches", "Mountains"],
            default=["Museums", "Food & Dining"]
        )
        
        # Generate plan button
        generate_button = st.button("Plan My Trip", type="primary", width='stretch')
    
    # Main content area
    if generate_button:
        with st.spinner("Touri is planning your perfect trip..."):
            # Create preferences object
            preferences = TravelPreferences(
                travel_style=TravelStyle(travel_style),
                accommodation_preference=AccommodationPreference(accommodation),
                flight_class=FlightClass(flight_class),
                meal_plan=MealPlan(meal_plan),
                interests=interests
            )
            
            # Initialize travel crew
            travel_crew = TravelCrew()
            
            # Generate travel plan
            try:
                travel_plan = travel_crew.plan_trip(
                    departure_city=departure_city,
                    destination_city=destination_city,
                    start_date=start_date.strftime("%Y-%m-%d"),
                    end_date=end_date.strftime("%Y-%m-%d"),
                    budget=budget,
                    currency=currency,
                    preferences=preferences
                )
                
                st.session_state.travel_plan = travel_plan
                st.rerun()
                
            except Exception as e:
                st.error(f"Error generating travel plan: {str(e)}")
    
    # Display travel plan if available
    if st.session_state.travel_plan:
        display_travel_plan(st.session_state.travel_plan)
    
def display_travel_plan(plan):
    """Display the generated travel plan"""
    
    # Top section with tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📋 Overview", "✈️ Flight", "🏨 Accommodation", "🗓️ Itinerary"])
    
    with tab1:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Destination", f"{plan['destination_city']}")
            st.metric("Duration", f"{plan['total_days']} days")
        
        with col2:
            st.metric("Total Budget", f"{plan['currency']} {plan['budget']:,.2f}")
            if plan['total_cost'] > plan['budget']:
                st.markdown(f'<p class="budget-warning">⚠️ Total cost exceeds budget by {plan["currency"]} {plan["total_cost"] - plan["budget"]:,.2f}</p>', unsafe_allow_html=True)
            else:
                remaining = plan['budget'] - plan['total_cost']
                st.metric("Remaining Budget", f"{plan['currency']} {remaining:,.2f}", delta=f"{remaining/plan['budget']*100:.0f}%")
        
        with col3:
            st.metric("Travel Style", plan['preferences']['travel_style'].capitalize())
        
        # Budget breakdown chart
        st.subheader("💰 Budget Breakdown")
        budget_data = plan.get('budget_summary')
        if not budget_data:
            flight_cost = sum(f.get('price', 0) for f in plan.get('flights', []))
            acc_cost = sum(a.get('total_price', 0) for a in plan.get('accommodations', []))
            act_cost = sum(d.get('total_cost', 0) for d in plan.get('daily_itinerary', []))
            budget_data = {"Flights": flight_cost, "Accommodation": acc_cost, "Activities": act_cost}
        
        if any(v > 0 for v in budget_data.values()):
            fig = px.pie(
                values=list(budget_data.values()),
                names=list(budget_data.keys()),
                # title="Budget Distribution"
            )
            st.plotly_chart(fig, width='stretch')
        
        # Weather forecast
        if plan.get('weather_forecast') and plan['weather_forecast'].get('forecast'):
            st.subheader("🌤️ Weather Forecast")
            try:
                weather_df = pd.DataFrame(plan['weather_forecast']['forecast']).T
                st.dataframe(weather_df)
            except Exception:
                st.info("Weather forecast data unavailable for the selected dates.")
        
        # Travel tips
        if plan.get('tips'):
            st.subheader("💡 Travel Tips")
            for tip in plan['tips']:
                st.info(tip)
    
    with tab2:        
        for i, flight in enumerate(plan['flights']):
            with st.expander(f"{flight.get('airline','Unknown')} - ${flight.get('price', 0)}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Departure:** {flight.get('departure_time', 'N/A')}")
                    st.write(f"**Duration:** {flight.get('duration', 'N/A')}")
                with col2:
                    st.write(f"**Stops:** {flight.get('stops', 0)}")
                    if flight.get('booking_url'):
                        st.markdown(f"[Book Now]({flight['booking_url']})")
    
    with tab3:
        for i, acc in enumerate(plan['accommodations']):
            with st.expander(f"{acc.get('name','Unknown')} - ⭐ {acc.get('rating', 0)}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Type:** {acc.get('type', 'N/A')}")
                    st.write(f"**Address:** {acc.get('address', 'N/A')}")
                    st.write(f"**Price per night:** ${acc.get('price_per_night', 0)}")
                with col2:
                    st.write(f"**Total:** ${acc.get('total_price', 0)}")
                    st.write(f"**Amenities:** {', '.join(acc.get('amenities', [])[:3])}")
                    if acc.get('booking_url'):
                        st.markdown(f"[Book Now]({acc['booking_url']})")
    
    with tab4:
        st.subheader("🗓️ Daily Itinerary")
        
        for day in plan['daily_itinerary']:
            with st.expander(f"Day {day['day_number']}: {day['date']}"):
                st.write("**Activities:**")
                for activity in day['activities']:
                    col1, col2, col3 = st.columns([3,1,1])
                    with col1:
                        st.write(f"📍 **{activity['name']}**")
                        st.write(f"   {activity['description']}")
                    with col2:
                        st.write(f"⏱️ {activity['duration_hours']} hrs")
                    with col3:
                        st.write(f"� ${activity['cost']}")
                    st.divider()
                
                if day.get('meals'):
                    st.write("**Meal Suggestions:**")
                    for meal_type, suggestion in day['meals'].items():
                        st.write(f"- {meal_type}: {suggestion}")
                
                st.write(f"**Daily Total:** ${day['total_cost']}")

        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            with st.spinner("Preparing PDF..."):
                pdf = PDFGenerator.generate_travel_plan(plan)
            st.download_button(
                label="📥 Download PDF Plan",
                data=pdf,
                file_name=f"travel_plan_{plan['destination_city']}.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        with col2:
            if st.button("✨ New Plan", use_container_width=True):
                st.session_state.travel_plan = None
                st.rerun()

if __name__ == "__main__":
    main()
