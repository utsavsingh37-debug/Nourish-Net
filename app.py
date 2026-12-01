import streamlit as st
import pandas as pd
import plotly.express as px
import pydeck as pdk

from PIL import Image

from database import (
    initialize_database,
    get_donors,
    get_ngos,
    add_donation,
    update_ngo,
    update_status,
    save_allocations,
    get_allocations,
    get_notifications
)

from optimizer import optimize_food


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="NourishNet | Food Rescue Network",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

initialize_database()


# ==================================================
# PREMIUM DESIGN SYSTEM
# ==================================================

st.markdown("""
<style>

@import url(
'https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap'
);

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: #f4f7f4;
}

[data-testid="stSidebar"] {
    background: #102d22;
}

[data-testid="stSidebar"] * {
    color: #f2faf4;
}

[data-testid="stSidebar"] .stRadio label {
    font-weight: 600;
}

.hero {
    background: linear-gradient(
        120deg,
        #103b2b,
        #176b45,
        #36a269
    );

    padding: 34px;
    border-radius: 23px;
    color: white;
    margin-bottom: 25px;

    box-shadow: 0 12px 30px rgba(16,59,43,.13);
}

.hero-tag {
    color: #bde7cb;
    letter-spacing: 2px;
    font-size: 11px;
    font-weight: 800;
}

.hero h1 {
    color: white;
    font-size: 36px;
    font-weight: 800;
    margin: 8px 0;
}

.hero p {
    color: #e0f3e6;
    font-size: 15px;
}

.metric-card {
    background: white;
    border: 1px solid #e3ece5;
    border-radius: 18px;
    padding: 20px;
    min-height: 125px;
    box-shadow: 0 5px 17px rgba(16,45,34,.04);
}

.metric-title {
    color: #718276;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1px;
}

.metric-number {
    color: #163d2c;
    font-size: 29px;
    font-weight: 800;
    margin-top: 9px;
}

.metric-sub {
    color: #27834f;
    font-size: 11px;
    margin-top: 4px;
}

.panel {
    background: white;
    border: 1px solid #e3ece5;
    padding: 20px;
    border-radius: 18px;
    margin-bottom: 12px;
}

.section-heading {
    font-size: 22px;
    font-weight: 800;
    color: #173e2d;
    margin-top: 20px;
    margin-bottom: 12px;
}

div.stButton > button {
    border-radius: 11px;
    min-height: 43px;
    font-weight: 700;
}

div.stButton > button[kind="primary"] {
    background: #176b45;
    border-color: #176b45;
    color: white;
}

div[data-testid="stForm"] {
    background: white;
    border: 1px solid #e3ece5;
    border-radius: 17px;
    padding: 20px;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e3ece5;
    border-radius: 14px;
    padding: 13px;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# LANGUAGE SUPPORT
# ==================================================

TRANSLATIONS = {

    "English": {
        "overview": "Overview",
        "donor": "Donor Portal",
        "ngo": "NGO Workspace",
        "volunteer": "Volunteer Center",
        "tracking": "Track Donations",
        "matching": "AI Smart Matching",
        "analytics": "Impact Analytics",
        "notifications": "Notifications",
        "easy": "Easy Mode"
    },

    "Hindi": {
        "overview": "मुख्य डैशबोर्ड",
        "donor": "दाता पोर्टल",
        "ngo": "NGO कार्यक्षेत्र",
        "volunteer": "स्वयंसेवक केंद्र",
        "tracking": "दान ट्रैक करें",
        "matching": "AI स्मार्ट मिलान",
        "analytics": "प्रभाव विश्लेषण",
        "notifications": "सूचनाएं",
        "easy": "आसान मोड"
    },

    "Punjabi": {
        "overview": "ਮੁੱਖ ਡੈਸ਼ਬੋਰਡ",
        "donor": "ਦਾਨੀ ਪੋਰਟਲ",
        "ngo": "NGO ਵਰਕਸਪੇਸ",
        "volunteer": "ਵਲੰਟੀਅਰ ਕੇਂਦਰ",
        "tracking": "ਦਾਨ ਟ੍ਰੈਕ ਕਰੋ",
        "matching": "AI ਸਮਾਰਟ ਮੈਚਿੰਗ",
        "analytics": "ਪ੍ਰਭਾਵ ਵਿਸ਼ਲੇਸ਼ਣ",
        "notifications": "ਸੂਚਨਾਵਾਂ",
        "easy": "ਆਸਾਨ ਮੋਡ"
    }
}


# ==================================================
# REUSABLE FUNCTIONS
# ==================================================

def hero(tag, heading, description):

    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-tag">{tag}</div>
            <h1>{heading}</h1>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def section(title):

    st.markdown(
        f'<div class="section-heading">{title}</div>',
        unsafe_allow_html=True
    )


def metric_card(title, value, subtitle):

    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">{title}</div>
            <div class="metric-number">{value}</div>
            <div class="metric-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def get_map(donors, ngos):

    layers = []

    if not donors.empty:

        donor_map = donors.copy()

        donor_map["kind"] = "Food Donor"

        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                data=donor_map,
                get_position="[longitude, latitude]",
                get_radius=300,
                get_fill_color=[33, 145, 83, 220],
                pickable=True
            )
        )

    if not ngos.empty:

        ngo_map = ngos.copy()

        ngo_map["kind"] = "NGO"

        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                data=ngo_map,
                get_position="[longitude, latitude]",
                get_radius=450,
                get_fill_color=[238, 157, 48, 220],
                pickable=True
            )
        )

    if layers:

        st.pydeck_chart(
            pdk.Deck(
                initial_view_state=pdk.ViewState(
                    latitude=28.6139,
                    longitude=77.2090,
                    zoom=9,
                    pitch=25
                ),
                layers=layers,
                tooltip={
                    "text": "{kind}"
                }
            ),
            use_container_width=True
        )

    else:

        st.info("No location information available.")


def get_totals(donors, ngos, allocations):

    food = (
        float(donors["quantity"].sum())
        if not donors.empty else 0
    )

    capacity = (
        float(ngos["capacity"].sum())
        if not ngos.empty else 0
    )

    allocated = (
        float(allocations["Amount_kg"].sum())
        if not allocations.empty else 0
    )

    delivered = (
        float(
            donors.loc[
                donors["status"] == "Delivered",
                "quantity"
            ].sum()
        )
        if not donors.empty else 0
    )

    return food, capacity, allocated, delivered


def chart_style(fig, height=330):

    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=35, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="DM Sans",
            color="#294638"
        ),
        legend_title_text=""
    )

    return fig


# ==================================================
# LOAD DATA
# ==================================================

donors = get_donors()
ngos = get_ngos()
allocations = get_allocations()
notifications = get_notifications()

food, capacity, allocated, delivered = get_totals(
    donors,
    ngos,
    allocations
)


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.markdown("# 🌿 NourishNet")

    st.caption("FOOD RESCUE INTELLIGENCE")

    st.divider()

    language = st.selectbox(
        "Select Language",
        ["English", "Hindi", "Punjabi"]
    )

    labels = TRANSLATIONS[language]

    easy_mode = st.toggle(labels["easy"])

    st.divider()

    page = st.radio(
        "MAIN MENU",
        [
            labels["overview"],
            labels["donor"],
            labels["ngo"],
            labels["volunteer"],
            labels["tracking"],
            labels["matching"],
            labels["analytics"],
            labels["notifications"]
        ]
    )

    st.divider()

    st.markdown("**SYSTEM STATUS**")

    st.success("Database connected")

    st.caption("NourishNet Advanced Edition")


# ==================================================
# PAGE 1: OVERVIEW
# ==================================================

if page == labels["overview"]:

    hero(
        "FOOD RESCUE NETWORK",
        "Rescue More. Waste Less.",
        "Connecting surplus food with communities through intelligent redistribution."
    )

    if easy_mode:

        st.info(
            "Welcome! Use the menu on the left to donate food, "
            "manage NGO capacity and track donations."
        )

    cols = st.columns(4)

    values = [
        ("FOOD AVAILABLE", f"{food:,.0f} kg", "Total listed food"),
        ("NGO CAPACITY", f"{capacity:,.0f} kg", "Receiving capacity"),
        ("FOOD ALLOCATED", f"{allocated:,.1f} kg", "Latest allocation"),
        ("FOOD DELIVERED", f"{delivered:,.1f} kg", "Marked delivered")
    ]

    for col, item in zip(cols, values):

        with col:

            metric_card(*item)

    section("Network Overview")

    left, right = st.columns([1.5, 1])

    with left:

        st.markdown(
            '<div class="panel"><b>📍 Food Rescue Network Map</b>',
            unsafe_allow_html=True
        )

        get_map(donors, ngos)

        st.caption(
            "Green = donor locations | Amber = NGO locations. "
            "Sample locations are illustrative."
        )

        st.markdown("</div>", unsafe_allow_html=True)

    with right:

        st.markdown(
            '<div class="panel"><b>🥗 Food Supply Breakdown</b>',
            unsafe_allow_html=True
        )

        if not donors.empty:

            grouped = donors.groupby(
                "food_type",
                as_index=False
            )["quantity"].sum()

            fig = px.pie(
                grouped,
                names="food_type",
                values="quantity",
                hole=0.60,
                color_discrete_sequence=px.colors.sequential.Greens_r
            )

            st.plotly_chart(
                chart_style(fig, 280),
                use_container_width=True
            )

        else:

            st.info("No donations yet.")

        st.markdown("</div>", unsafe_allow_html=True)

    section("Latest Notifications")

    if not notifications.empty:

        for _, row in notifications.head(5).iterrows():

            st.write(
                "🔔 " + str(row["message"])
            )

    else:

        st.caption("No new notifications.")


# ==================================================
# PAGE 2: DONOR PORTAL
# ==================================================

elif page == labels["donor"]:

    hero(
        "DONOR PORTAL",
        "Your Surplus Can Make a Difference.",
        "Create a food listing and connect with receiving organizations."
    )

    st.markdown(
        "**Donation process:** "
        "Enter food details → Confirm handling → Submit listing → Match with NGO"
    )

    locations = {
        "Connaught Place": (28.6315, 77.2167),
        "Hauz Khas": (28.5494, 77.2001),
        "Noida Sector 18": (28.5708, 77.3261),
        "Gurugram Cyber Hub": (28.4950, 77.0890),
        "Karol Bagh": (28.6519, 77.1909),
        "Saket": (28.5245, 77.2066),
        "Dwarka": (28.5921, 77.0460),
        "Indirapuram": (28.6415, 77.3700)
    }

    with st.form("donation_form"):

        st.subheader("Create New Donation")

        donor_name = st.text_input(
            "Restaurant / Donor Name"
        )

        col1, col2 = st.columns(2)

        with col1:

            food_type = st.selectbox(
                "Food Category",
                [
                    "Cooked Meals",
                    "Rice",
                    "Bread",
                    "Vegetables",
                    "Fruits",
                    "Packaged Food",
                    "Other"
                ]
            )

            quantity = st.number_input(
                "Quantity (kg)",
                min_value=1.0,
                max_value=10000.0,
                value=20.0
            )

            expiry = st.number_input(
                "Pickup Deadline (hours)",
                min_value=1,
                max_value=48,
                value=4
            )

        with col2:

            area = st.selectbox(
                "Pickup Area",
                list(locations.keys())
            )

            urgent = st.checkbox(
                "⚡ Urgent Food Rescue"
            )

            safety = st.checkbox(
                "I confirm appropriate food handling and storage."
            )

        notes = st.text_area(
            "Additional Information"
        )

        submit = st.form_submit_button(
            "＋ Submit Food Donation",
            type="primary",
            use_container_width=True
        )

    st.markdown("**Optional Food Photograph**")

    uploaded_image = st.file_uploader(
        "Upload food image",
        type=["png", "jpg", "jpeg"]
    )

    if uploaded_image:

        image = Image.open(uploaded_image)

        st.image(
            image,
            caption="Uploaded donation photograph",
            width=300
        )

        st.caption(
            "Image preview only. Automatic food recognition "
            "is not connected."
        )

    if submit:

        if not donor_name.strip():

            st.error("Enter your donor name.")

        elif not safety:

            st.error("Please confirm the food-handling checklist.")

        else:

            lat, lon = locations[area]

            donation_id = add_donation(
                donor_name.strip(),
                food_type,
                quantity,
                area,
                lat,
                lon,
                expiry,
                urgent,
                notes
            )

            st.success(
                f"Donation #{donation_id} submitted successfully!"
            )

            st.balloons()

    section("Your Donation Records")

    st.dataframe(
        get_donors(),
        use_container_width=True,
        hide_index=True
    )


# ==================================================
# PAGE 3: NGO WORKSPACE
# ==================================================

elif page == labels["ngo"]:

    hero(
        "NGO PARTNER WORKSPACE",
        "Manage Food Receiving Capacity.",
        "Keep your receiving capacity and accepted food categories updated."
    )

    ngos = get_ngos()

    if not ngos.empty:

        selected_ngo = st.selectbox(
            "Select NGO",
            ngos["id"].tolist(),
            format_func=lambda value: ngos.loc[
                ngos["id"] == value, "name"
            ].iloc[0]
        )

        selected = ngos[
            ngos["id"] == selected_ngo
        ].iloc[0]

        with st.form("ngo_form"):

            st.subheader(selected["name"])

            capacity_value = st.number_input(
                "Receiving Capacity (kg)",
                min_value=0.0,
                value=float(selected["capacity"])
            )

            accepted = st.text_input(
                "Accepted Food Types",
                value=str(selected["accepted_types"]),
                help="Use All or comma-separated types, e.g. Rice,Bread"
            )

            required = st.number_input(
                "Meals Required",
                min_value=0,
                value=int(selected["meals_required"])
            )

            save = st.form_submit_button(
                "Save NGO Details",
                type="primary"
            )

        if save:

            update_ngo(
                selected_ngo,
                capacity_value,
                accepted,
                required
            )

            st.success("NGO information updated.")

    section("NGO Network")

    st.dataframe(
        get_ngos(),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "The initial NGO entries are fictional demonstration records."
    )


# ==================================================
# PAGE 4: VOLUNTEER CENTER
# ==================================================

elif page == labels["volunteer"]:

    hero(
        "VOLUNTEER CENTER",
        "Support the Last Mile.",
        "Review suggested food allocations and manually update delivery progress."
    )

    allocations = get_allocations()

    if allocations.empty:

        st.info(
            "No suggested assignments yet. Run Smart Matching first."
        )

    else:

        st.dataframe(
            allocations,
            use_container_width=True,
            hide_index=True
        )

    donors = get_donors()

    if not donors.empty:

        st.subheader("Update Donation Progress")

        donation_id = st.selectbox(
            "Donation ID",
            donors["id"].tolist()
        )

        new_status = st.selectbox(
            "Current Status",
            [
                "Listed",
                "Accepted by NGO",
                "Volunteer Assigned",
                "Picked Up",
                "Delivered",
                "Cancelled"
            ]
        )

        if st.button(
            "Update Delivery Status",
            type="primary"
        ):

            update_status(
                donation_id,
                new_status
            )

            st.success("Delivery status saved.")

    st.warning(
        "Volunteer assignment and delivery updates are manual. "
        "No real volunteer accounts or GPS tracking are connected."
    )


# ==================================================
# PAGE 5: TRACK DONATIONS
# ==================================================

elif page == labels["tracking"]:

    hero(
        "DONATION TRACKING",
        "Follow Every Food Donation.",
        "See whether a donation is listed, accepted, collected or delivered."
    )

    donors = get_donors()

    if donors.empty:

        st.info("No donations have been submitted yet.")

    else:

        status_filter = st.selectbox(
            "Filter by Status",
            [
                "All",
                "Listed",
                "Accepted by NGO",
                "Volunteer Assigned",
                "Picked Up",
                "Delivered",
                "Cancelled"
            ]
        )

        display = donors.copy()

        if status_filter != "All":

            display = display[
                display["status"] == status_filter
            ]

        st.dataframe(
            display[
                [
                    "id",
                    "name",
                    "food_type",
                    "quantity",
                    "area",
                    "expiry_hours",
                    "urgent",
                    "status"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        status_chart = donors.groupby(
            "status",
            as_index=False
        ).size()

        fig = px.bar(
            status_chart,
            x="status",
            y="size",
            color="status",
            text="size",
            title="Donation Status Overview"
        )

        st.plotly_chart(
            chart_style(fig),
            use_container_width=True
        )

    st.caption(
        "This page tracks saved status updates, not live GPS movement."
    )


# ==================================================
# PAGE 6: AI SMART MATCHING
# ==================================================

elif page == labels["matching"]:

    hero(
        "NOURISHNET AI ENGINE",
        "Intelligent Food Allocation.",
        "Find suitable NGO matches using food compatibility, capacity, urgency and distance."
    )

    donors = get_donors()
    ngos = get_ngos()

    allocations = get_allocations()

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "DONOR RECORDS",
        len(donors)
    )

    c2.metric(
        "NGO PARTNERS",
        len(ngos)
    )

    c3.metric(
        "CURRENT ALLOCATIONS",
        len(allocations)
    )

    if st.button(
        "⚡ RUN SMART FOOD MATCHING",
        type="primary",
        use_container_width=True
    ):

        try:

            result = optimize_food(
                donors,
                ngos
            )

            records = result.to_dict(
                orient="records"
            )

            save_allocations(records)

            st.success(
                f"Matching completed. {len(result)} suggestions generated."
            )

            st.rerun()

        except Exception as error:

            st.error(
                f"Optimization failed: {error}"
            )

    allocations = get_allocations()

    section("Suggested Food Allocations")

    if allocations.empty:

        st.info(
            "No allocation results yet. Click the matching button."
        )

    else:

        st.dataframe(
            allocations,
            use_container_width=True,
            hide_index=True
        )

        chart_data = allocations.groupby(
            "NGO",
            as_index=False
        )["Amount_kg"].sum()

        fig = px.bar(
            chart_data,
            x="NGO",
            y="Amount_kg",
            color="Amount_kg",
            color_continuous_scale="Greens",
            text_auto=".1f",
            title="Food Allocation by NGO"
        )

        st.plotly_chart(
            chart_style(fig, 360),
            use_container_width=True
        )

        st.metric(
            "TOTAL FOOD ALLOCATED",
            f"{allocations['Amount_kg'].sum():,.1f} kg"
        )

    st.info(
        "The matching engine is optimization-based, not a trained "
        "machine-learning prediction model. Its distances are approximate."
    )


# ==================================================
# PAGE 7: IMPACT ANALYTICS
# ==================================================

elif page == labels["analytics"]:

    hero(
        "IMPACT ANALYTICS",
        "Measure the Difference.",
        "Understand food supply, allocation and delivery progress."
    )

    donors = get_donors()
    ngos = get_ngos()
    allocations = get_allocations()

    food, capacity, allocated, delivered = get_totals(
        donors,
        ngos,
        allocations
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "FOOD LISTED",
        f"{food:,.1f} kg"
    )

    c2.metric(
        "NGO CAPACITY",
        f"{capacity:,.1f} kg"
    )

    c3.metric(
        "FOOD ALLOCATED",
        f"{allocated:,.1f} kg"
    )

    c4.metric(
        "FOOD DELIVERED",
        f"{delivered:,.1f} kg"
    )

    section("Food Category Analytics")

    if not donors.empty:

        category = donors.groupby(
            "food_type",
            as_index=False
        )["quantity"].sum()

        fig = px.bar(
            category,
            x="food_type",
            y="quantity",
            color="quantity",
            color_continuous_scale="Greens",
            text_auto=".1f"
        )

        st.plotly_chart(
            chart_style(fig),
            use_container_width=True
        )

    section("NGO Demand Overview")

    if not ngos.empty:

        fig = px.bar(
            ngos,
            x="name",
            y="meals_required",
            color="capacity",
            color_continuous_scale="Greens",
            title="Meal Requirements by NGO"
        )

        st.plotly_chart(
            chart_style(fig),
            use_container_width=True
        )

    st.caption(
        "These are operational demo statistics. Meals supported and "
        "CO₂ avoided are not calculated without a verified methodology."
    )


# ==================================================
# PAGE 8: NOTIFICATIONS
# ==================================================

elif page == labels["notifications"]:

    hero(
        "ACTIVITY CENTER",
        "Stay Updated.",
        "Review donation submissions and status changes."
    )

    notifications = get_notifications()

    if notifications.empty:

        st.info("No notifications available.")

    else:

        for _, item in notifications.iterrows():

            st.markdown(
                f"""
                <div class="panel">
                    <b>🔔 {item['message']}</b><br/>
                    <small>{item['created_at']}</small>
                </div>
                """,
                unsafe_allow_html=True
            )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.markdown(
    """
    <div style="text-align:center; color:#718276; padding:10px;">
        <b>NourishNet</b> · Rescue More. Waste Less.<br/>
        Food Rescue & Redistribution Platform · Advanced Demo Edition
    </div>
    """,
    unsafe_allow_html=True
)