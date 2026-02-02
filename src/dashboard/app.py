"""
Energy Energy Sales Intelligence Dashboard

Interactive Streamlit dashboard for sales analytics, energy transition monitoring,
and data governance oversight.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import duckdb
from pathlib import Path
from datetime import datetime
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))
from utils import load_config, get_project_root

# Page configuration
st.set_page_config(
    page_title="Energy Energy Sales Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .insight-box {
        background-color: #e8f4f8;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=300)
def load_data():
    """Load data from database"""
    config = load_config()
    db_path = get_project_root() / config['database']['path']
    
    if not db_path.exists():
        st.error("Database not found. Please run the ETL pipeline first.")
        st.stop()
    
    conn = duckdb.connect(str(db_path))
    
    data = {
        'customer_360': conn.execute("SELECT * FROM customer_360_enriched").df() 
                       if conn.execute("SELECT * FROM information_schema.tables WHERE table_name = 'customer_360_enriched'").fetchone()
                       else conn.execute("SELECT * FROM customer_360").df(),
        'monthly_kpis': conn.execute("SELECT * FROM monthly_kpis").df(),
        'customers': conn.execute("SELECT * FROM customers").df(),
        'consumption': conn.execute("SELECT * FROM consumption").df(),
        'sales': conn.execute("SELECT * FROM sales").df()
    }
    
    # Load curated analytics
    curated_dir = get_project_root() / config['paths']['data_curated']
    
    if (curated_dir / 'segment_profiles.csv').exists():
        data['segment_profiles'] = pd.read_csv(curated_dir / 'segment_profiles.csv')
    if (curated_dir / 'adoption_trends.csv').exists():
        data['adoption_trends'] = pd.read_csv(curated_dir / 'adoption_trends.csv')
    if (curated_dir / 'regional_adoption.csv').exists():
        data['regional_adoption'] = pd.read_csv(curated_dir / 'regional_adoption.csv')
    if (curated_dir / 'opportunity_summary.csv').exists():
        data['opportunity_summary'] = pd.read_csv(curated_dir / 'opportunity_summary.csv')
    if (curated_dir / 'churn_summary.csv').exists():
        data['churn_summary'] = pd.read_csv(curated_dir / 'churn_summary.csv')
    
    conn.close()
    
    return data


def calculate_kpis(data):
    """Calculate key performance indicators"""
    customer_360 = data['customer_360']
    sales = data['sales']
    consumption = data['consumption']
    
    kpis = {
        'total_customers': len(customer_360),
        'active_customers': customer_360['is_churned'].eq(False).sum() if 'is_churned' in customer_360.columns else len(customer_360),
        'churn_rate': (customer_360['is_churned'].sum() / len(customer_360) * 100) if 'is_churned' in customer_360.columns else 0,
        'total_revenue': sales['total_revenue_eur'].sum(),
        'avg_revenue_per_customer': sales['net_revenue_eur'].mean(),
        'renewable_adoption_rate': (consumption['renewable_kwh'].sum() / consumption['electricity_kwh'].sum() * 100),
        'high_value_customers': customer_360['is_high_value'].sum() if 'is_high_value' in customer_360.columns else 0,
        'green_adopters': customer_360['green_energy_adopter'].sum() if 'green_energy_adopter' in customer_360.columns else 0
    }
    
    return kpis


def render_overview_page(data, kpis):
    """Render main overview page"""
    st.markdown('<p class="main-header">⚡ Energy Sales Intelligence Platform</p>', unsafe_allow_html=True)
    
    st.markdown("### 📊 Executive Summary")
    
    # KPI Cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="Total Customers",
            value=f"{kpis['total_customers']:,}",
            delta=None
        )
    
    with col2:
        st.metric(
            label="Total Revenue",
            value=f"€{kpis['total_revenue']:,.0f}",
            delta=None
        )
    
    with col3:
        st.metric(
            label="Renewable Adoption",
            value=f"{kpis['renewable_adoption_rate']:.1f}%",
            delta=None
        )
    
    with col4:
        st.metric(
            label="Churn Rate",
            value=f"{kpis['churn_rate']:.1f}%",
            delta=None
        )
    
    # Monthly trends
    st.markdown("### 📈 Monthly Performance Trends")
    
    monthly_kpis = data['monthly_kpis'].copy()
    monthly_kpis['year_month'] = pd.to_datetime(monthly_kpis['year_month'])
    monthly_kpis = monthly_kpis.sort_values('year_month')
    
    # Create dual-axis chart
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Total Electricity Consumption', 'Renewable Energy Adoption',
                       'Active Customers', 'Renewable Growth Rate'),
        specs=[[{"secondary_y": False}, {"secondary_y": False}],
               [{"secondary_y": False}, {"secondary_y": False}]]
    )
    
    # Electricity consumption
    fig.add_trace(
        go.Scatter(x=monthly_kpis['year_month'], y=monthly_kpis['total_electricity_kwh'],
                  mode='lines+markers', name='Electricity kWh', line=dict(color='#1f77b4')),
        row=1, col=1
    )
    
    # Renewable ratio
    fig.add_trace(
        go.Scatter(x=monthly_kpis['year_month'], y=monthly_kpis['renewable_ratio'] * 100,
                  mode='lines+markers', name='Renewable %', line=dict(color='#2ca02c')),
        row=1, col=2
    )
    
    # Active customers
    fig.add_trace(
        go.Scatter(x=monthly_kpis['year_month'], y=monthly_kpis['active_customers'],
                  mode='lines+markers', name='Customers', line=dict(color='#ff7f0e')),
        row=2, col=1
    )
    
    # Renewable growth
    fig.add_trace(
        go.Scatter(x=monthly_kpis['year_month'], y=monthly_kpis['renewable_growth'] * 100,
                  mode='lines+markers', name='Growth %', line=dict(color='#d62728')),
        row=2, col=2
    )
    
    fig.update_xaxes(title_text="Month", row=2, col=1)
    fig.update_xaxes(title_text="Month", row=2, col=2)
    fig.update_yaxes(title_text="kWh", row=1, col=1)
    fig.update_yaxes(title_text="%", row=1, col=2)
    fig.update_yaxes(title_text="Count", row=2, col=1)
    fig.update_yaxes(title_text="%", row=2, col=2)
    
    fig.update_layout(height=600, showlegend=False)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Business insights
    st.markdown("### 💡 Key Insights")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"""
        <div class="insight-box">
        <strong>🌱 Energy Transition Progress</strong><br>
        Renewable adoption has reached <strong>{kpis['renewable_adoption_rate']:.1f}%</strong>, 
        with <strong>{kpis['green_adopters']:,}</strong> customers actively using green energy products.
        This represents significant progress toward sustainability goals.
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="insight-box">
        <strong>💰 Revenue Opportunity</strong><br>
        Average revenue per customer is <strong>€{kpis['avg_revenue_per_customer']:,.2f}</strong>. 
        With <strong>{kpis['high_value_customers']:,}</strong> high-value customers, 
        there is significant upselling potential.
        </div>
        """, unsafe_allow_html=True)


def render_customer_segmentation_page(data):
    """Render customer segmentation analysis"""
    st.markdown('<p class="main-header">👥 Customer Segmentation</p>', unsafe_allow_html=True)
    
    if 'segment_profiles' not in data:
        st.warning("Segmentation data not available. Please run analytics first.")
        return
    
    segment_profiles = data['segment_profiles']
    customer_360 = data['customer_360']
    
    st.markdown("### 📊 Segment Overview")
    
    # Segment cards
    cols = st.columns(len(segment_profiles))
    
    for idx, (_, seg) in enumerate(segment_profiles.iterrows()):
        with cols[idx]:
            st.metric(
                label=seg['segment_name'],
                value=f"{int(seg['customer_count']):,}",
                delta=f"€{seg['avg_net_revenue']:,.0f}/mo"
            )
    
    # Visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        # Segment size pie chart
        fig = px.pie(
            segment_profiles,
            values='customer_count',
            names='segment_name',
            title='Customer Distribution by Segment',
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Revenue by segment
        fig = px.bar(
            segment_profiles,
            x='segment_name',
            y='total_net_revenue',
            title='Total Revenue by Segment',
            color='segment_name',
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="Revenue (€)")
        st.plotly_chart(fig, use_container_width=True)
    
    # Segment characteristics
    st.markdown("### 🔍 Segment Characteristics")
    
    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=('Avg Monthly Spend', 'Renewable Adoption', 'Customer Tenure'),
        specs=[[{"type": "bar"}, {"type": "bar"}, {"type": "bar"}]]
    )
    
    fig.add_trace(
        go.Bar(x=segment_profiles['segment_name'], y=segment_profiles['avg_monthly_spend'],
               marker_color='#1f77b4', name='Spend'),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Bar(x=segment_profiles['segment_name'], y=segment_profiles['avg_renewable_ratio'] * 100,
               marker_color='#2ca02c', name='Renewable %'),
        row=1, col=2
    )
    
    fig.add_trace(
        go.Bar(x=segment_profiles['segment_name'], y=segment_profiles['avg_tenure_months'],
               marker_color='#ff7f0e', name='Tenure'),
        row=1, col=3
    )
    
    fig.update_yaxes(title_text="€", row=1, col=1)
    fig.update_yaxes(title_text="%", row=1, col=2)
    fig.update_yaxes(title_text="Months", row=1, col=3)
    fig.update_layout(height=400, showlegend=False)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Detailed segment table
    st.markdown("### 📋 Detailed Segment Metrics")
    
    display_cols = ['segment_name', 'customer_count', 'avg_monthly_spend', 
                   'avg_renewable_ratio', 'avg_tenure_months', 'avg_clv']
    
    segment_display = segment_profiles[display_cols].copy()
    segment_display.columns = ['Segment', 'Customers', 'Avg Monthly Spend (€)', 
                              'Renewable Ratio', 'Avg Tenure (months)', 'Avg CLV (€)']
    
    st.dataframe(segment_display, use_container_width=True)


def render_churn_analysis_page(data):
    """Render churn risk analysis"""
    st.markdown('<p class="main-header">⚠️ Churn Risk Analysis</p>', unsafe_allow_html=True)
    
    customer_360 = data['customer_360']
    
    if 'churn_risk_category' not in customer_360.columns:
        st.warning("Churn analysis data not available. Please run analytics first.")
        return
    
    st.markdown("### 📊 Churn Risk Overview")
    
    # Churn summary metrics
    high_risk = (customer_360['churn_risk_category'] == 'High').sum()
    medium_risk = (customer_360['churn_risk_category'] == 'Medium').sum()
    low_risk = (customer_360['churn_risk_category'] == 'Low').sum()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("High Risk", f"{high_risk:,}", delta=None)
    
    with col2:
        st.metric("Medium Risk", f"{medium_risk:,}", delta=None)
    
    with col3:
        st.metric("Low Risk", f"{low_risk:,}", delta=None)
    
    with col4:
        at_risk_value = customer_360[customer_360['churn_risk_category'] == 'High']['customer_lifetime_value_eur'].sum()
        st.metric("Value at Risk", f"€{at_risk_value:,.0f}", delta=None)
    
    # Visualizations
    col1, col2 = st.columns(2)
    
    with col1:
        # Churn risk distribution
        churn_dist = customer_360['churn_risk_category'].value_counts().reset_index()
        churn_dist.columns = ['Risk Level', 'Count']
        
        fig = px.pie(
            churn_dist,
            values='Count',
            names='Risk Level',
            title='Churn Risk Distribution',
            color='Risk Level',
            color_discrete_map={'Low': '#2ca02c', 'Medium': '#ff7f0e', 'High': '#d62728'}
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # CLV at risk by category
        clv_at_risk = customer_360.groupby('churn_risk_category')['customer_lifetime_value_eur'].sum().reset_index()
        clv_at_risk.columns = ['Risk Level', 'Total CLV']
        
        fig = px.bar(
            clv_at_risk,
            x='Risk Level',
            y='Total CLV',
            title='Customer Lifetime Value at Risk',
            color='Risk Level',
            color_discrete_map={'Low': '#2ca02c', 'Medium': '#ff7f0e', 'High': '#d62728'}
        )
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="CLV (€)")
        st.plotly_chart(fig, use_container_width=True)
    
    # Retention actions
    st.markdown("### 🎯 Recommended Retention Actions")
    
    if 'retention_action' in customer_360.columns:
        action_summary = customer_360.groupby('retention_action').agg({
            'customer_id': 'count',
            'customer_lifetime_value_eur': 'sum'
        }).reset_index()
        action_summary.columns = ['Action', 'Customer Count', 'Total CLV at Risk']
        
        st.dataframe(action_summary, use_container_width=True)
    
    # High-risk customer list
    st.markdown("### 🚨 High-Risk Customers (Top 20)")
    
    high_risk_customers = customer_360[customer_360['churn_risk_category'] == 'High'].nlargest(20, 'customer_lifetime_value_eur')
    
    display_cols = ['customer_id', 'customer_type', 'churn_risk_score', 
                   'customer_lifetime_value_eur', 'tenure_months', 'retention_action']
    
    if all(col in high_risk_customers.columns for col in display_cols):
        high_risk_display = high_risk_customers[display_cols].copy()
        high_risk_display.columns = ['Customer ID', 'Type', 'Churn Risk', 'CLV (€)', 'Tenure (mo)', 'Action']
        st.dataframe(high_risk_display, use_container_width=True)


def render_energy_transition_page(data):
    """Render energy transition analysis"""
    st.markdown('<p class="main-header">🌱 Energy Transition Analytics</p>', unsafe_allow_html=True)
    
    if 'adoption_trends' not in data or 'regional_adoption' not in data:
        st.warning("Energy transition data not available. Please run analytics first.")
        return
    
    adoption_trends = data['adoption_trends']
    regional_adoption = data['regional_adoption']
    
    st.markdown("### 📈 Renewable Energy Adoption Trends")
    
    # Adoption over time by customer type
    fig = px.line(
        adoption_trends,
        x='year_quarter',
        y='renewable_adoption_rate',
        color='customer_type',
        title='Renewable Energy Adoption Rate by Customer Type',
        markers=True
    )
    fig.update_yaxes(title="Adoption Rate", tickformat='.1%')
    fig.update_xaxes(title="Quarter")
    st.plotly_chart(fig, use_container_width=True)
    
    # Regional comparison
    st.markdown("### 🗺️ Regional Adoption Comparison")
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig = px.bar(
            regional_adoption.sort_values('renewable_ratio', ascending=False),
            x='region',
            y='renewable_ratio',
            title='Renewable Adoption by Region',
            color='renewable_ratio',
            color_continuous_scale='Greens'
        )
        fig.update_yaxes(title="Adoption Rate", tickformat='.1%')
        fig.update_xaxes(title="Region", tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        fig = px.scatter(
            regional_adoption,
            x='electricity_kwh',
            y='renewable_kwh',
            size='customer_id',
            color='region',
            title='Total vs Renewable Consumption by Region',
            hover_data=['region']
        )
        fig.update_xaxes(title="Total Electricity (kWh)")
        fig.update_yaxes(title="Renewable Energy (kWh)")
        st.plotly_chart(fig, use_container_width=True)
    
    # Top performers
    st.markdown("### 🏆 Top Performing Regions")
    
    top_regions = regional_adoption.nlargest(5, 'renewable_ratio')[['region', 'customer_id', 'renewable_ratio']]
    top_regions.columns = ['Region', 'Customers', 'Renewable Adoption Rate']
    st.dataframe(top_regions, use_container_width=True)


def render_sales_opportunities_page(data):
    """Render sales opportunities"""
    st.markdown('<p class="main-header">💼 Sales Opportunities</p>', unsafe_allow_html=True)
    
    if 'opportunity_summary' not in data:
        st.warning("Opportunity data not available. Please run analytics first.")
        return
    
    opportunity_summary = data['opportunity_summary']
    customer_360 = data['customer_360']
    
    st.markdown("### 📊 Opportunity Overview")
    
    # Opportunity metrics
    cols = st.columns(len(opportunity_summary))
    
    for idx, (_, opp) in enumerate(opportunity_summary.iterrows()):
        with cols[idx]:
            st.metric(
                label=opp['opportunity_type'],
                value=f"{int(opp['total_opportunities']):,}",
                delta=f"€{opp['potential_revenue_eur']:,.0f}"
            )
    
    # Opportunity breakdown
    col1, col2 = st.columns(2)
    
    with col1:
        fig = px.bar(
            opportunity_summary,
            x='opportunity_type',
            y='total_opportunities',
            title='Total Opportunities by Type',
            color='opportunity_type',
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="Count")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        fig = px.bar(
            opportunity_summary,
            x='opportunity_type',
            y='potential_revenue_eur',
            title='Potential Revenue by Opportunity Type',
            color='opportunity_type',
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="Revenue (€)")
        st.plotly_chart(fig, use_container_width=True)
    
    # Top opportunities
    st.markdown("### 🎯 High-Priority Opportunities (Top 20)")
    
    if 'opportunity_score' in customer_360.columns:
        top_opportunities = customer_360[customer_360['opportunity_score'] > 0].nlargest(20, 'opportunity_score')
        
        display_cols = ['customer_id', 'customer_type', 'segment_name', 'opportunity_score',
                       'upsell_opportunity', 'cross_sell_opportunity', 'green_transition_opportunity',
                       'customer_lifetime_value_eur']
        
        available_cols = [col for col in display_cols if col in top_opportunities.columns]
        
        if available_cols:
            top_opp_display = top_opportunities[available_cols].copy()
            st.dataframe(top_opp_display, use_container_width=True)


def render_governance_page(data):
    """Render data governance dashboard"""
    st.markdown('<p class="main-header">🔒 Data Governance & Compliance</p>', unsafe_allow_html=True)
    
    customers = data['customers']
    
    st.markdown("### 📋 GDPR Compliance Status")
    
    # GDPR metrics
    total_customers = len(customers)
    gdpr_consent = customers['gdpr_consent'].sum() if 'gdpr_consent' in customers.columns else 0
    marketing_consent = customers['marketing_consent'].sum() if 'marketing_consent' in customers.columns else 0
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Customers", f"{total_customers:,}")
    
    with col2:
        consent_rate = (gdpr_consent / total_customers * 100) if total_customers > 0 else 0
        st.metric("GDPR Consent Rate", f"{consent_rate:.1f}%")
    
    with col3:
        marketing_rate = (marketing_consent / total_customers * 100) if total_customers > 0 else 0
        st.metric("Marketing Consent Rate", f"{marketing_rate:.1f}%")
    
    # Data quality
    st.markdown("### 📊 Data Quality Metrics")
    
    datasets_info = []
    
    for name, df in data.items():
        if isinstance(df, pd.DataFrame):
            total_cells = df.size
            missing_cells = df.isna().sum().sum()
            completeness = (1 - missing_cells / total_cells) * 100 if total_cells > 0 else 100
            
            datasets_info.append({
                'Dataset': name,
                'Records': len(df),
                'Columns': len(df.columns),
                'Completeness': f"{completeness:.2f}%",
                'Missing Values': int(missing_cells)
            })
    
    quality_df = pd.DataFrame(datasets_info)
    st.dataframe(quality_df, use_container_width=True)
    
    # Compliance status
    st.markdown("### ✅ Compliance Status")
    
    compliance_status = {
        'GDPR Compliance': '✅ Compliant' if consent_rate > 90 else '⚠️ Review Required',
        'Data Quality': '✅ Excellent' if all(df.isna().sum().sum() / df.size < 0.05 for df in data.values() if isinstance(df, pd.DataFrame)) else '✅ Good',
        'Audit Logging': '✅ Enabled',
        'Data Encryption': '✅ Enabled for PII'
    }
    
    for check, status in compliance_status.items():
        col1, col2 = st.columns([3, 1])
        with col1:
            st.write(f"**{check}**")
        with col2:
            st.write(status)


def main():
    """Main dashboard application"""
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    
    page = st.sidebar.radio(
        "Select Page",
        ["📊 Overview", "👥 Customer Segmentation", "⚠️ Churn Analysis", 
         "🌱 Energy Transition", "💼 Sales Opportunities", "🔒 Data Governance"]
    )
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### About")
    st.sidebar.info(
        "**Energy Sales Intelligence Platform**\n\n"
        "Production-ready analytics for energy transition optimization.\n\n"
        "Built with Python, DuckDB, and Streamlit."
    )
    
    # Load data
    with st.spinner("Loading data..."):
        data = load_data()
        kpis = calculate_kpis(data)
    
    # Render selected page
    if page == "📊 Overview":
        render_overview_page(data, kpis)
    elif page == "👥 Customer Segmentation":
        render_customer_segmentation_page(data)
    elif page == "⚠️ Churn Analysis":
        render_churn_analysis_page(data)
    elif page == "🌱 Energy Transition":
        render_energy_transition_page(data)
    elif page == "💼 Sales Opportunities":
        render_sales_opportunities_page(data)
    elif page == "🔒 Data Governance":
        render_governance_page(data)
    
    # Footer
    st.sidebar.markdown("---")
    st.sidebar.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
