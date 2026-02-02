"""
Analytics Engine - Advanced Business Intelligence for Energy

Implements:
- Customer segmentation (clustering)
- Churn prediction and risk scoring
- Renewable energy adoption analysis
- Sales opportunity identification
- Revenue optimization insights
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
import duckdb

# ML & Analytics
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import warnings
warnings.filterwarnings('ignore')

import sys
sys.path.append(str(Path(__file__).parent.parent))
from utils import load_config, setup_logger, get_project_root

logger = setup_logger(get_project_root() / "logs" / "analytics.log")


class AnalyticsEngine:
    """Advanced analytics for energy sales intelligence"""
    
    def __init__(self, config: Dict = None):
        """
        Initialize analytics engine
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or load_config()
        self.project_root = get_project_root()
        self.db_path = self.project_root / self.config['database']['path']
        
        logger.info("Initialized AnalyticsEngine")
    
    def load_data_from_db(self) -> Dict[str, pd.DataFrame]:
        """
        Load data from DuckDB database
        
        Returns:
            Dictionary of dataframes
        """
        logger.info("Loading data from database...")
        
        conn = duckdb.connect(str(self.db_path))
        
        datasets = {
            'customer_360': conn.execute("SELECT * FROM customer_360").df(),
            'sales_performance': conn.execute("SELECT * FROM sales_performance").df(),
            'energy_transition': conn.execute("SELECT * FROM energy_transition").df(),
            'monthly_kpis': conn.execute("SELECT * FROM monthly_kpis").df(),
            'customers': conn.execute("SELECT * FROM customers").df(),
            'consumption': conn.execute("SELECT * FROM consumption").df(),
            'sales': conn.execute("SELECT * FROM sales").df()
        }
        
        conn.close()
        
        logger.info(f"Loaded {len(datasets)} datasets from database")
        return datasets
    
    def perform_customer_segmentation(self, customer_360: pd.DataFrame) -> pd.DataFrame:
        """
        Perform customer segmentation using K-Means clustering
        
        Args:
            customer_360: Customer 360 dataframe
            
        Returns:
            DataFrame with segment assignments
        """
        logger.info("Performing customer segmentation...")
        
        # Select features for clustering
        features = self.config['analytics']['segmentation_features']
        
        # Prepare data
        df = customer_360.copy()
        
        # Handle missing values
        df = df.fillna({
            'total_consumption_kwh': 0,
            'avg_monthly_spend': 0,
            'renewable_ratio': 0,
            'tenure_months': 0
        })
        
        # Add product count feature
        df['product_count'] = (
            (df['electricity_product'].notna()).astype(int) + 
            (df['gas_product'].notna()).astype(int)
        )
        
        # Select features that exist
        available_features = [f for f in features if f in df.columns]
        
        X = df[available_features].copy()
        
        # Handle any remaining missing values
        X = X.fillna(0)
        
        # Standardize features
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Determine optimal number of clusters (3-5 segments typical for business)
        n_clusters = 4
        
        # Perform K-Means clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        df['segment_id'] = kmeans.fit_predict(X_scaled)
        
        # Analyze segments and assign business labels
        segment_profiles = df.groupby('segment_id').agg({
            'customer_id': 'count',
            'total_consumption_kwh': 'mean',
            'avg_monthly_spend': 'mean',
            'renewable_ratio': 'mean',
            'tenure_months': 'mean',
            'customer_lifetime_value_eur': 'mean',
            'churn_risk_score': 'mean'
        }).reset_index()
        
        # Assign meaningful labels based on characteristics
        segment_labels = {}
        
        for _, seg in segment_profiles.iterrows():
            seg_id = seg['segment_id']
            
            if seg['avg_monthly_spend'] > df['avg_monthly_spend'].quantile(0.75):
                if seg['renewable_ratio'] > 0.5:
                    label = "Green Champions"
                else:
                    label = "High Value Traditional"
            elif seg['renewable_ratio'] > 0.6:
                label = "Eco-Conscious"
            elif seg['churn_risk_score'] > 0.5:
                label = "At Risk"
            else:
                label = "Standard Customers"
            
            segment_labels[seg_id] = label
        
        df['segment_name'] = df['segment_id'].map(segment_labels)
        
        # Add segment insights
        segment_profiles['segment_name'] = segment_profiles['segment_id'].map(segment_labels)
        segment_profiles = segment_profiles.rename(columns={'customer_id': 'customer_count'})
        
        logger.info(f"  - Created {n_clusters} customer segments")
        for _, seg in segment_profiles.iterrows():
            logger.info(f"    • {seg['segment_name']}: {seg['customer_count']} customers "
                       f"(avg spend: €{seg['avg_monthly_spend']:.2f}/mo, "
                       f"renewable: {seg['renewable_ratio']:.1%})")
        
        return df, segment_profiles
    
    def analyze_churn_risk(self, customer_360: pd.DataFrame) -> pd.DataFrame:
        """
        Analyze churn risk and identify retention opportunities
        
        Args:
            customer_360: Customer 360 dataframe
            
        Returns:
            DataFrame with churn analysis
        """
        logger.info("Analyzing churn risk...")
        
        df = customer_360.copy()
        
        # Ensure churn_risk_score exists
        if 'churn_risk_score' not in df.columns:
            df['churn_risk_score'] = 0.3
        
        # Categorize churn risk
        df['churn_risk_category'] = pd.cut(
            df['churn_risk_score'],
            bins=[0, 0.3, 0.6, 1.0],
            labels=['Low', 'Medium', 'High']
        )
        
        # Identify retention actions
        df['retention_action'] = 'Monitor'
        
        df.loc[df['churn_risk_score'] > 0.6, 'retention_action'] = 'Immediate Outreach'
        df.loc[
            (df['churn_risk_score'] > 0.4) & (df['is_high_value'] == True),
            'retention_action'
        ] = 'Priority Retention'
        
        # Calculate retention value
        df['retention_value_eur'] = df['customer_lifetime_value_eur'] * df['churn_risk_score']
        
        # Aggregate churn insights
        churn_summary = df.groupby('churn_risk_category').agg({
            'customer_id': 'count',
            'customer_lifetime_value_eur': 'sum',
            'retention_value_eur': 'sum',
            'avg_monthly_spend': 'mean'
        }).reset_index()
        
        churn_summary = churn_summary.rename(columns={'customer_id': 'customer_count'})
        
        logger.info(f"  - High risk customers: {len(df[df['churn_risk_category'] == 'High'])}")
        logger.info(f"  - Total retention value at risk: €{df['retention_value_eur'].sum():,.2f}")
        
        return df, churn_summary
    
    def analyze_renewable_adoption(self, consumption: pd.DataFrame, 
                                   customers: pd.DataFrame) -> pd.DataFrame:
        """
        Analyze renewable energy adoption trends
        
        Args:
            consumption: Consumption dataframe
            customers: Customers dataframe
            
        Returns:
            DataFrame with adoption analysis
        """
        logger.info("Analyzing renewable energy adoption...")
        
        # Merge with customer data
        cons_with_type = consumption.merge(
            customers[['customer_id', 'customer_type', 'region']],
            on='customer_id',
            how='left'
        )
        
        # Calculate renewable ratio by period
        cons_with_type['consumption_date'] = pd.to_datetime(cons_with_type['consumption_date'])
        cons_with_type['year'] = cons_with_type['consumption_date'].dt.year
        cons_with_type['quarter'] = cons_with_type['consumption_date'].dt.quarter
        cons_with_type['year_quarter'] = (
            cons_with_type['year'].astype(str) + '-Q' + 
            cons_with_type['quarter'].astype(str)
        )
        
        # Aggregate by period and customer type
        adoption_trends = cons_with_type.groupby(['year_quarter', 'customer_type']).agg({
            'customer_id': 'nunique',
            'electricity_kwh': 'sum',
            'renewable_kwh': 'sum'
        }).reset_index()
        
        adoption_trends['renewable_adoption_rate'] = (
            adoption_trends['renewable_kwh'] / adoption_trends['electricity_kwh']
        ).round(4)
        
        adoption_trends = adoption_trends.rename(columns={'customer_id': 'active_customers'})
        
        # Calculate growth rates
        adoption_trends = adoption_trends.sort_values(['customer_type', 'year_quarter'])
        adoption_trends['adoption_growth_rate'] = (
            adoption_trends.groupby('customer_type')['renewable_adoption_rate']
            .pct_change()
            .round(4)
        )
        
        # Regional adoption
        regional_adoption = cons_with_type.groupby('region').agg({
            'customer_id': 'nunique',
            'electricity_kwh': 'sum',
            'renewable_kwh': 'sum'
        }).reset_index()
        
        regional_adoption['renewable_ratio'] = (
            regional_adoption['renewable_kwh'] / regional_adoption['electricity_kwh']
        ).round(4)
        
        regional_adoption = regional_adoption.sort_values('renewable_ratio', ascending=False)
        
        logger.info(f"  - Overall renewable adoption rate: "
                   f"{(cons_with_type['renewable_kwh'].sum() / cons_with_type['electricity_kwh'].sum()):.1%}")
        logger.info(f"  - Top region: {regional_adoption.iloc[0]['region']} "
                   f"({regional_adoption.iloc[0]['renewable_ratio']:.1%})")
        
        return adoption_trends, regional_adoption
    
    def identify_sales_opportunities(self, customer_360: pd.DataFrame) -> pd.DataFrame:
        """
        Identify upsell, cross-sell, and green transition opportunities
        
        Args:
            customer_360: Customer 360 dataframe
            
        Returns:
            DataFrame with opportunity scoring
        """
        logger.info("Identifying sales opportunities...")
        
        df = customer_360.copy()
        
        # Ensure required columns exist
        if 'upsell_opportunity' not in df.columns:
            df['upsell_opportunity'] = False
        if 'cross_sell_opportunity' not in df.columns:
            df['cross_sell_opportunity'] = False
        
        # Calculate opportunity scores (0-100)
        
        # Upsell score: based on consumption, tenure, and non-green adoption
        df['upsell_score'] = 0
        df.loc[df['upsell_opportunity'], 'upsell_score'] = (
            (1 - df.loc[df['upsell_opportunity'], 'renewable_ratio']) * 40 +
            (df.loc[df['upsell_opportunity'], 'tenure_months'] / 60) * 30 +
            (df.loc[df['upsell_opportunity'], 'total_consumption_kwh'] / 
             df['total_consumption_kwh'].max()) * 30
        ).clip(0, 100).round(0)
        
        # Cross-sell score
        df['cross_sell_score'] = 0
        df.loc[df['cross_sell_opportunity'], 'cross_sell_score'] = (
            (df.loc[df['cross_sell_opportunity'], 'customer_lifetime_value_eur'] / 
             df['customer_lifetime_value_eur'].max()) * 50 +
            (df.loc[df['cross_sell_opportunity'], 'tenure_months'] / 60) * 50
        ).clip(0, 100).round(0)
        
        # Green transition opportunity: non-green customers with high consumption
        df['green_transition_opportunity'] = (
            (df['renewable_ratio'] < 0.5) & 
            (df['total_consumption_kwh'] > df['total_consumption_kwh'].median()) &
            (df['churn_risk_score'] < 0.6)
        )
        
        df['green_transition_score'] = 0
        df.loc[df['green_transition_opportunity'], 'green_transition_score'] = (
            (1 - df.loc[df['green_transition_opportunity'], 'renewable_ratio']) * 60 +
            (df.loc[df['green_transition_opportunity'], 'total_consumption_kwh'] / 
             df['total_consumption_kwh'].max()) * 40
        ).clip(0, 100).round(0)
        
        # Combined opportunity score
        df['opportunity_score'] = (
            df['upsell_score'] * 0.3 +
            df['cross_sell_score'] * 0.3 +
            df['green_transition_score'] * 0.4
        ).round(0)
        
        # Prioritize opportunities
        df['opportunity_priority'] = 'Low'
        df.loc[df['opportunity_score'] >= 50, 'opportunity_priority'] = 'Medium'
        df.loc[df['opportunity_score'] >= 75, 'opportunity_priority'] = 'High'
        
        # Summary
        opportunity_summary = pd.DataFrame({
            'opportunity_type': ['Upsell', 'Cross-sell', 'Green Transition'],
            'total_opportunities': [
                df['upsell_opportunity'].sum(),
                df['cross_sell_opportunity'].sum(),
                df['green_transition_opportunity'].sum()
            ],
            'high_priority_count': [
                ((df['upsell_score'] >= 75) & df['upsell_opportunity']).sum(),
                ((df['cross_sell_score'] >= 75) & df['cross_sell_opportunity']).sum(),
                ((df['green_transition_score'] >= 75) & df['green_transition_opportunity']).sum()
            ],
            'potential_revenue_eur': [
                df.loc[df['upsell_opportunity'], 'customer_lifetime_value_eur'].sum() * 0.15,
                df.loc[df['cross_sell_opportunity'], 'customer_lifetime_value_eur'].sum() * 0.20,
                df.loc[df['green_transition_opportunity'], 'customer_lifetime_value_eur'].sum() * 0.10
            ]
        })
        
        logger.info(f"  - Total opportunities: {opportunity_summary['total_opportunities'].sum()}")
        logger.info(f"  - High priority: {opportunity_summary['high_priority_count'].sum()}")
        logger.info(f"  - Potential revenue: €{opportunity_summary['potential_revenue_eur'].sum():,.2f}")
        
        return df, opportunity_summary
    
    def calculate_business_kpis(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, any]:
        """
        Calculate key business KPIs
        
        Args:
            datasets: Dictionary of dataframes
            
        Returns:
            Dictionary of KPIs
        """
        logger.info("Calculating business KPIs...")
        
        customer_360 = datasets['customer_360']
        sales = datasets['sales']
        consumption = datasets['consumption']
        
        kpis = {
            # Customer metrics
            'total_customers': len(customer_360),
            'active_customers': customer_360['is_churned'].eq(False).sum(),
            'churned_customers': customer_360['is_churned'].sum(),
            'churn_rate': (customer_360['is_churned'].sum() / len(customer_360)),
            
            # Revenue metrics
            'total_revenue': sales['total_revenue_eur'].sum(),
            'total_net_revenue': sales['net_revenue_eur'].sum(),
            'avg_revenue_per_customer': sales['net_revenue_eur'].mean(),
            'total_clv': customer_360['customer_lifetime_value_eur'].sum(),
            
            # Consumption metrics
            'total_electricity_kwh': consumption['electricity_kwh'].sum(),
            'total_gas_kwh': consumption['gas_kwh'].sum(),
            'total_renewable_kwh': consumption['renewable_kwh'].sum(),
            'renewable_adoption_rate': (
                consumption['renewable_kwh'].sum() / consumption['electricity_kwh'].sum()
            ),
            
            # Segmentation
            'high_value_customers': customer_360['is_high_value'].sum(),
            'green_adopters': customer_360['green_energy_adopter'].sum(),
            
            # Opportunities
            'upsell_opportunities': sales['upsell_opportunity'].sum(),
            'cross_sell_opportunities': sales['cross_sell_opportunity'].sum(),
            
            # Compliance
            'gdpr_consent_rate': customer_360['gdpr_consent'].mean()
        }
        
        # Format for display
        kpis_formatted = {
            k: f"{v:,.2f}" if isinstance(v, float) else f"{v:,}" 
            for k, v in kpis.items()
        }
        
        logger.info(f"  - Calculated {len(kpis)} KPIs")
        
        return kpis, kpis_formatted
    
    def run_full_analytics(self) -> Dict[str, any]:
        """
        Run complete analytics suite
        
        Returns:
            Dictionary with all analytics results
        """
        logger.info("=" * 80)
        logger.info("Running full analytics suite")
        logger.info("=" * 80)
        
        # Load data
        datasets = self.load_data_from_db()
        
        # 1. Customer Segmentation
        logger.info("\n1. Customer Segmentation")
        customer_360_segmented, segment_profiles = self.perform_customer_segmentation(
            datasets['customer_360']
        )
        
        # 2. Churn Analysis
        logger.info("\n2. Churn Risk Analysis")
        customer_360_churn, churn_summary = self.analyze_churn_risk(customer_360_segmented)
        
        # 3. Renewable Adoption
        logger.info("\n3. Renewable Energy Adoption")
        adoption_trends, regional_adoption = self.analyze_renewable_adoption(
            datasets['consumption'],
            datasets['customers']
        )
        
        # 4. Sales Opportunities
        logger.info("\n4. Sales Opportunity Identification")
        customer_360_final, opportunity_summary = self.identify_sales_opportunities(
            customer_360_churn
        )
        
        # 5. Business KPIs
        logger.info("\n5. Business KPI Calculation")
        kpis, kpis_formatted = self.calculate_business_kpis(datasets)
        
        # Save enriched customer 360
        logger.info("\n6. Saving enriched analytics data")
        conn = duckdb.connect(str(self.db_path))
        conn.execute("DROP TABLE IF EXISTS customer_360_enriched")
        conn.execute("CREATE TABLE customer_360_enriched AS SELECT * FROM customer_360_final")
        conn.close()
        logger.info("  - Saved customer_360_enriched to database")
        
        # Save analytics results
        curated_dir = self.project_root / self.config['paths']['data_curated']
        segment_profiles.to_csv(curated_dir / 'segment_profiles.csv', index=False)
        churn_summary.to_csv(curated_dir / 'churn_summary.csv', index=False)
        adoption_trends.to_csv(curated_dir / 'adoption_trends.csv', index=False)
        regional_adoption.to_csv(curated_dir / 'regional_adoption.csv', index=False)
        opportunity_summary.to_csv(curated_dir / 'opportunity_summary.csv', index=False)
        
        results = {
            'customer_360_enriched': customer_360_final,
            'segment_profiles': segment_profiles,
            'churn_summary': churn_summary,
            'adoption_trends': adoption_trends,
            'regional_adoption': regional_adoption,
            'opportunity_summary': opportunity_summary,
            'kpis': kpis,
            'kpis_formatted': kpis_formatted
        }
        
        logger.info("=" * 80)
        logger.info("Analytics suite completed successfully")
        logger.info("=" * 80)
        
        return results


def main():
    """Main execution"""
    engine = AnalyticsEngine()
    results = engine.run_full_analytics()
    
    print("\n" + "=" * 80)
    print("ANALYTICS SUMMARY")
    print("=" * 80)
    
    print("\nKEY BUSINESS METRICS:")
    kpis = results['kpis_formatted']
    print(f"  • Total Customers: {kpis['total_customers']}")
    print(f"  • Active Customers: {kpis['active_customers']}")
    print(f"  • Churn Rate: {float(kpis['churn_rate'].replace(',', '')):.1%}")
    print(f"  • Total Revenue: €{kpis['total_revenue']}")
    print(f"  • Renewable Adoption: {float(kpis['renewable_adoption_rate'].replace(',', '')):.1%}")
    
    print("\nCUSTOMER SEGMENTS:")
    for _, seg in results['segment_profiles'].iterrows():
        print(f"  • {seg['segment_name']}: {int(seg['customer_count'])} customers")
    
    print("\nSALES OPPORTUNITIES:")
    for _, opp in results['opportunity_summary'].iterrows():
        print(f"  • {opp['opportunity_type']}: {int(opp['total_opportunities'])} total, "
              f"{int(opp['high_priority_count'])} high priority")


if __name__ == "__main__":
    main()
