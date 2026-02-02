"""
Data Pipeline - ETL Process for Energy Analytics Platform

Transforms data through three layers:
1. Raw: Original data with quality issues
2. Cleaned: Data quality issues resolved
3. Curated: Business-ready analytics tables
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import duckdb
from typing import Dict, List
import sys
sys.path.append(str(Path(__file__).parent.parent))
from utils import load_config, setup_logger, get_project_root

logger = setup_logger(get_project_root() / "logs" / "pipeline.log")


class DataPipeline:
    """ETL pipeline for transforming raw data to curated analytics tables"""
    
    def __init__(self, config: Dict = None):
        """
        Initialize pipeline
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or load_config()
        self.project_root = get_project_root()
        
        # Setup paths
        self.raw_dir = self.project_root / self.config['paths']['data_raw']
        self.cleaned_dir = self.project_root / self.config['paths']['data_cleaned']
        self.curated_dir = self.project_root / self.config['paths']['data_curated']
        
        # Database connection
        self.db_path = self.project_root / self.config['database']['path']
        
        logger.info("Initialized DataPipeline")
    
    def run_full_pipeline(self):
        """Execute complete ETL pipeline"""
        logger.info("=" * 80)
        logger.info("Starting full ETL pipeline")
        logger.info("=" * 80)
        
        # Step 1: Clean raw data
        logger.info("STEP 1: Cleaning raw data")
        cleaned_data = self.clean_raw_data()
        
        # Step 2: Create curated tables
        logger.info("STEP 2: Creating curated tables")
        curated_data = self.create_curated_tables(cleaned_data)
        
        # Step 3: Load to database
        logger.info("STEP 3: Loading to database")
        self.load_to_database(cleaned_data, curated_data)
        
        logger.info("=" * 80)
        logger.info("Pipeline completed successfully")
        logger.info("=" * 80)
    
    def clean_raw_data(self) -> Dict[str, pd.DataFrame]:
        """
        Clean raw data - remove quality issues
        
        Returns:
            Dictionary of cleaned dataframes
        """
        cleaned_data = {}
        
        # Clean customers
        logger.info("Cleaning customer data...")
        customers = pd.read_csv(self.raw_dir / "customers_raw.csv")
        customers_clean = self._clean_customers(customers)
        cleaned_data['customers'] = customers_clean
        self._save_cleaned(customers_clean, 'customers_cleaned.csv')
        
        # Clean consumption
        logger.info("Cleaning consumption data...")
        consumption = pd.read_csv(self.raw_dir / "consumption_raw.csv")
        consumption_clean = self._clean_consumption(consumption)
        cleaned_data['consumption'] = consumption_clean
        self._save_cleaned(consumption_clean, 'consumption_cleaned.csv')
        
        # Clean sales
        logger.info("Cleaning sales data...")
        sales = pd.read_csv(self.raw_dir / "sales_raw.csv")
        sales_clean = self._clean_sales(sales)
        cleaned_data['sales'] = sales_clean
        self._save_cleaned(sales_clean, 'sales_cleaned.csv')
        
        # Governance (no cleaning needed)
        logger.info("Loading governance metadata...")
        governance = pd.read_csv(self.raw_dir / "governance_raw.csv")
        cleaned_data['governance'] = governance
        self._save_cleaned(governance, 'governance_cleaned.csv')
        
        return cleaned_data
    
    def _clean_customers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean customer data"""
        df_clean = df.copy()
        
        # Remove exact duplicates
        original_count = len(df_clean)
        df_clean = df_clean.drop_duplicates(subset=['customer_id'], keep='first')
        duplicates_removed = original_count - len(df_clean)
        logger.info(f"  - Removed {duplicates_removed} duplicate customers")
        
        # Handle missing values
        # Fill missing language preferences with most common
        if df_clean['language_preference'].isna().any():
            mode_lang = df_clean['language_preference'].mode()[0]
            df_clean['language_preference'].fillna(mode_lang, inplace=True)
        
        # Fill missing contract types
        if df_clean['contract_type'].isna().any():
            mode_contract = df_clean['contract_type'].mode()[0]
            df_clean['contract_type'].fillna(mode_contract, inplace=True)
        
        # Fill missing GDPR consent with False (conservative approach)
        df_clean['gdpr_consent'].fillna(False, inplace=True)
        df_clean['marketing_consent'].fillna(False, inplace=True)
        
        # Standardize customer types
        df_clean['customer_type'] = df_clean['customer_type'].str.strip().str.title()
        
        # Validate dates
        df_clean['contract_start_date'] = pd.to_datetime(df_clean['contract_start_date'], errors='coerce')
        df_clean['created_at'] = pd.to_datetime(df_clean['created_at'], errors='coerce')
        df_clean['updated_at'] = pd.to_datetime(df_clean['updated_at'], errors='coerce')
        
        # Remove records with invalid customer_id
        df_clean = df_clean[df_clean['customer_id'].notna()]
        
        missing_before = df.isna().sum().sum()
        missing_after = df_clean.isna().sum().sum()
        logger.info(f"  - Reduced missing values from {missing_before} to {missing_after}")
        
        return df_clean
    
    def _clean_consumption(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean consumption data"""
        df_clean = df.copy()
        
        # Remove duplicates (same customer, same date)
        original_count = len(df_clean)
        df_clean = df_clean.drop_duplicates(subset=['customer_id', 'consumption_date'], keep='first')
        duplicates_removed = original_count - len(df_clean)
        logger.info(f"  - Removed {duplicates_removed} duplicate consumption records")
        
        # Validate dates
        df_clean['consumption_date'] = pd.to_datetime(df_clean['consumption_date'], errors='coerce')
        df_clean['ingestion_timestamp'] = pd.to_datetime(df_clean['ingestion_timestamp'], errors='coerce')
        
        # Handle missing numeric values - use 0 for consumption
        numeric_cols = ['electricity_kwh', 'gas_kwh', 'renewable_kwh', 'peak_kwh', 'off_peak_kwh']
        for col in numeric_cols:
            df_clean[col].fillna(0, inplace=True)
        
        # Remove outliers (values > 99th percentile replaced with 99th percentile)
        for col in numeric_cols:
            p99 = df_clean[col].quantile(0.99)
            outliers = (df_clean[col] > p99).sum()
            df_clean[col] = df_clean[col].clip(upper=p99)
            if outliers > 0:
                logger.info(f"  - Capped {outliers} outliers in {col}")
        
        # Ensure non-negative values
        for col in numeric_cols:
            df_clean[col] = df_clean[col].clip(lower=0)
        
        # Fill missing meter reading quality
        if df_clean['meter_reading_quality'].isna().any():
            df_clean['meter_reading_quality'].fillna('Estimated', inplace=True)
        
        # Remove records without customer_id or date
        df_clean = df_clean[df_clean['customer_id'].notna() & df_clean['consumption_date'].notna()]
        
        logger.info(f"  - Final record count: {len(df_clean):,}")
        
        return df_clean
    
    def _clean_sales(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean sales data"""
        df_clean = df.copy()
        
        # Remove duplicates
        original_count = len(df_clean)
        df_clean = df_clean.drop_duplicates(subset=['customer_id'], keep='first')
        duplicates_removed = original_count - len(df_clean)
        logger.info(f"  - Removed {duplicates_removed} duplicate sales records")
        
        # Handle missing numeric values
        numeric_cols = ['total_consumption_kwh', 'electricity_revenue_eur', 'gas_revenue_eur', 
                       'total_revenue_eur', 'discount_amount_eur', 'net_revenue_eur',
                       'renewable_ratio', 'churn_risk_score', 'customer_lifetime_value_eur']
        
        for col in numeric_cols:
            df_clean[col].fillna(0, inplace=True)
        
        # Fill missing boolean values
        df_clean['is_churned'].fillna(False, inplace=True)
        df_clean['upsell_opportunity'].fillna(False, inplace=True)
        df_clean['cross_sell_opportunity'].fillna(False, inplace=True)
        
        # Validate percentages and ratios
        df_clean['discount_pct'] = df_clean['discount_pct'].clip(0, 100)
        df_clean['renewable_ratio'] = df_clean['renewable_ratio'].clip(0, 1)
        df_clean['churn_risk_score'] = df_clean['churn_risk_score'].clip(0, 1)
        
        # Ensure non-negative revenues
        revenue_cols = ['electricity_revenue_eur', 'gas_revenue_eur', 'total_revenue_eur', 
                       'net_revenue_eur', 'customer_lifetime_value_eur']
        for col in revenue_cols:
            df_clean[col] = df_clean[col].clip(lower=0)
        
        # Validate timestamps
        df_clean['calculation_timestamp'] = pd.to_datetime(df_clean['calculation_timestamp'], errors='coerce')
        
        # Remove records without customer_id
        df_clean = df_clean[df_clean['customer_id'].notna()]
        
        logger.info(f"  - Final record count: {len(df_clean):,}")
        
        return df_clean
    
    def create_curated_tables(self, cleaned_data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """
        Create business-ready curated tables
        
        Args:
            cleaned_data: Dictionary of cleaned dataframes
            
        Returns:
            Dictionary of curated dataframes
        """
        curated_data = {}
        
        # Customer 360 view
        logger.info("Creating customer_360 table...")
        customer_360 = self._create_customer_360(
            cleaned_data['customers'],
            cleaned_data['consumption'],
            cleaned_data['sales']
        )
        curated_data['customer_360'] = customer_360
        self._save_curated(customer_360, 'customer_360.csv')
        
        # Sales performance metrics
        logger.info("Creating sales_performance table...")
        sales_perf = self._create_sales_performance(
            cleaned_data['sales'],
            cleaned_data['customers']
        )
        curated_data['sales_performance'] = sales_perf
        self._save_curated(sales_perf, 'sales_performance.csv')
        
        # Energy transition metrics
        logger.info("Creating energy_transition_metrics table...")
        transition = self._create_energy_transition_metrics(
            cleaned_data['consumption'],
            cleaned_data['customers']
        )
        curated_data['energy_transition'] = transition
        self._save_curated(transition, 'energy_transition_metrics.csv')
        
        # Monthly KPIs
        logger.info("Creating monthly_kpis table...")
        monthly_kpis = self._create_monthly_kpis(
            cleaned_data['consumption'],
            cleaned_data['sales'],
            cleaned_data['customers']
        )
        curated_data['monthly_kpis'] = monthly_kpis
        self._save_curated(monthly_kpis, 'monthly_kpis.csv')
        
        return curated_data
    
    def _create_customer_360(self, customers: pd.DataFrame, 
                             consumption: pd.DataFrame, 
                             sales: pd.DataFrame) -> pd.DataFrame:
        """Create comprehensive customer 360 view"""
        
        # Start with customer base
        customer_360 = customers.copy()
        
        # Add sales metrics
        sales_cols = ['customer_id', 'total_consumption_kwh', 'total_revenue_eur', 
                     'net_revenue_eur', 'renewable_ratio', 'churn_risk_score',
                     'is_churned', 'upsell_opportunity', 'cross_sell_opportunity',
                     'customer_lifetime_value_eur', 'electricity_product', 'gas_product']
        
        customer_360 = customer_360.merge(
            sales[sales_cols],
            on='customer_id',
            how='left'
        )
        
        # Add consumption aggregates
        consumption_agg = consumption.groupby('customer_id').agg({
            'electricity_kwh': ['sum', 'mean'],
            'gas_kwh': ['sum', 'mean'],
            'renewable_kwh': 'sum',
            'consumption_date': ['min', 'max', 'count']
        }).reset_index()
        
        consumption_agg.columns = ['customer_id', 'total_electricity_kwh', 'avg_monthly_electricity_kwh',
                                   'total_gas_kwh', 'avg_monthly_gas_kwh', 'total_renewable_kwh',
                                   'first_consumption_date', 'last_consumption_date', 'months_of_data']
        
        customer_360 = customer_360.merge(consumption_agg, on='customer_id', how='left')
        
        # Calculate derived metrics
        customer_360['tenure_months'] = (
            (pd.Timestamp.now() - pd.to_datetime(customer_360['contract_start_date'])).dt.days / 30.44
        ).round(1)
        
        customer_360['avg_monthly_spend'] = (
            customer_360['net_revenue_eur'] / customer_360['tenure_months']
        ).round(2)
        
        customer_360['is_high_value'] = customer_360['customer_lifetime_value_eur'] > self.config['analytics']['high_value_customer_threshold_eur']
        
        customer_360['green_energy_adopter'] = customer_360['renewable_ratio'] > 0.5
        
        logger.info(f"  - Created customer_360 with {len(customer_360)} records")
        
        return customer_360
    
    def _create_sales_performance(self, sales: pd.DataFrame, 
                                  customers: pd.DataFrame) -> pd.DataFrame:
        """Create sales performance summary"""
        
        # Merge with customer type
        sales_perf = sales.merge(
            customers[['customer_id', 'customer_type', 'region']],
            on='customer_id',
            how='left'
        )
        
        # Aggregate by customer type
        perf_by_type = sales_perf.groupby('customer_type').agg({
            'customer_id': 'count',
            'total_revenue_eur': ['sum', 'mean', 'median'],
            'net_revenue_eur': ['sum', 'mean'],
            'renewable_ratio': 'mean',
            'is_churned': 'sum',
            'upsell_opportunity': 'sum',
            'cross_sell_opportunity': 'sum',
            'customer_lifetime_value_eur': ['sum', 'mean']
        }).reset_index()
        
        perf_by_type.columns = [
            'customer_type', 'customer_count', 
            'total_revenue', 'avg_revenue', 'median_revenue',
            'total_net_revenue', 'avg_net_revenue',
            'avg_renewable_ratio',
            'churned_customers', 'upsell_opportunities', 'cross_sell_opportunities',
            'total_clv', 'avg_clv'
        ]
        
        # Add metrics
        perf_by_type['churn_rate'] = (
            perf_by_type['churned_customers'] / perf_by_type['customer_count']
        ).round(3)
        
        perf_by_type['revenue_per_customer'] = (
            perf_by_type['total_revenue'] / perf_by_type['customer_count']
        ).round(2)
        
        logger.info(f"  - Created sales_performance with {len(perf_by_type)} segments")
        
        return perf_by_type
    
    def _create_energy_transition_metrics(self, consumption: pd.DataFrame,
                                          customers: pd.DataFrame) -> pd.DataFrame:
        """Create energy transition tracking metrics"""
        
        # Add customer type
        cons_with_type = consumption.merge(
            customers[['customer_id', 'customer_type']],
            on='customer_id',
            how='left'
        )
        
        # Extract year-month
        cons_with_type['year_month'] = pd.to_datetime(cons_with_type['consumption_date']).dt.to_period('M')
        
        # Calculate monthly metrics
        monthly_metrics = cons_with_type.groupby(['year_month', 'customer_type']).agg({
            'customer_id': 'nunique',
            'electricity_kwh': 'sum',
            'gas_kwh': 'sum',
            'renewable_kwh': 'sum'
        }).reset_index()
        
        monthly_metrics.columns = ['year_month', 'customer_type', 'active_customers',
                                   'total_electricity_kwh', 'total_gas_kwh', 'total_renewable_kwh']
        
        # Calculate renewable ratio
        monthly_metrics['renewable_adoption_rate'] = (
            monthly_metrics['total_renewable_kwh'] / monthly_metrics['total_electricity_kwh']
        ).round(3)
        
        # Calculate growth rates
        monthly_metrics = monthly_metrics.sort_values(['customer_type', 'year_month'])
        monthly_metrics['renewable_growth_rate'] = monthly_metrics.groupby('customer_type')['total_renewable_kwh'].pct_change().round(3)
        
        monthly_metrics['year_month'] = monthly_metrics['year_month'].astype(str)
        
        logger.info(f"  - Created energy_transition_metrics with {len(monthly_metrics)} records")
        
        return monthly_metrics
    
    def _create_monthly_kpis(self, consumption: pd.DataFrame,
                            sales: pd.DataFrame,
                            customers: pd.DataFrame) -> pd.DataFrame:
        """Create monthly KPI dashboard"""
        
        # Add dates
        cons_with_dates = consumption.copy()
        cons_with_dates['year_month'] = pd.to_datetime(cons_with_dates['consumption_date']).dt.to_period('M')
        
        # Monthly aggregates
        monthly = cons_with_dates.groupby('year_month').agg({
            'customer_id': 'nunique',
            'electricity_kwh': 'sum',
            'gas_kwh': 'sum',
            'renewable_kwh': 'sum'
        }).reset_index()
        
        monthly.columns = ['year_month', 'active_customers', 'total_electricity_kwh',
                          'total_gas_kwh', 'total_renewable_kwh']
        
        # Add sales metrics (aggregate from customer level)
        total_revenue = sales['total_revenue_eur'].sum()
        total_net_revenue = sales['net_revenue_eur'].sum()
        total_customers = len(sales)
        
        monthly['avg_revenue_per_customer'] = (total_revenue / total_customers / len(monthly)).round(2)
        monthly['renewable_ratio'] = (monthly['total_renewable_kwh'] / monthly['total_electricity_kwh']).round(3)
        
        # Calculate growth metrics
        monthly = monthly.sort_values('year_month')
        monthly['electricity_growth'] = monthly['total_electricity_kwh'].pct_change().round(3)
        monthly['renewable_growth'] = monthly['total_renewable_kwh'].pct_change().round(3)
        monthly['customer_growth'] = monthly['active_customers'].pct_change().round(3)
        
        monthly['year_month'] = monthly['year_month'].astype(str)
        
        logger.info(f"  - Created monthly_kpis with {len(monthly)} records")
        
        return monthly
    
    def load_to_database(self, cleaned_data: Dict[str, pd.DataFrame], 
                        curated_data: Dict[str, pd.DataFrame]):
        """
        Load all data to DuckDB database
        
        Args:
            cleaned_data: Cleaned dataframes
            curated_data: Curated dataframes
        """
        logger.info("Loading data to DuckDB database...")
        
        conn = duckdb.connect(str(self.db_path))
        
        try:
            # Load cleaned data
            for table_name, df in cleaned_data.items():
                conn.execute(f"DROP TABLE IF EXISTS {table_name}")
                conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM df")
                logger.info(f"  - Loaded {table_name} ({len(df)} records)")
            
            # Load curated data
            for table_name, df in curated_data.items():
                conn.execute(f"DROP TABLE IF EXISTS {table_name}")
                conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM df")
                logger.info(f"  - Loaded {table_name} ({len(df)} records)")
            
            # Create indexes for performance
            logger.info("Creating indexes...")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_customers_id ON customers(customer_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_consumption_id ON consumption(customer_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_consumption_date ON consumption(consumption_date)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_sales_id ON sales(customer_id)")
            
            logger.info("Database load completed successfully")
            
        finally:
            conn.close()
    
    def _save_cleaned(self, df: pd.DataFrame, filename: str):
        """Save cleaned data to disk"""
        filepath = self.cleaned_dir / filename
        df.to_csv(filepath, index=False)
        logger.info(f"  - Saved to {filepath}")
    
    def _save_curated(self, df: pd.DataFrame, filename: str):
        """Save curated data to disk"""
        filepath = self.curated_dir / filename
        df.to_csv(filepath, index=False)
        logger.info(f"  - Saved to {filepath}")


def main():
    """Main execution"""
    pipeline = DataPipeline()
    pipeline.run_full_pipeline()
    
    print("\n" + "=" * 80)
    print("ETL PIPELINE COMPLETED")
    print("=" * 80)
    print("\nData has been processed through all layers:")
    print("  ✓ Raw → Cleaned (quality issues resolved)")
    print("  ✓ Cleaned → Curated (business-ready tables)")
    print("  ✓ All data loaded to DuckDB database")


if __name__ == "__main__":
    main()
