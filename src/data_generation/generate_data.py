"""
Synthetic Data Generator for Energy Energy Sales Platform

Generates realistic energy company data including:
- Customer master data
- Energy consumption time series
- Sales and revenue data
- Governance metadata

All data includes intentional quality issues for demonstration.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from faker import Faker
from pathlib import Path
from typing import Dict, Tuple
import sys
sys.path.append(str(Path(__file__).parent.parent))
from utils import load_config, setup_logger, get_project_root

# Setup logger
logger = setup_logger(get_project_root() / "logs" / "data_generation.log")


class EnergyDataGenerator:
    """Generate realistic synthetic data for Energy analytics platform"""
    
    def __init__(self, config: Dict = None):
        """
        Initialize data generator
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or load_config()
        self.faker = Faker(['fr_FR', 'de_DE', 'en_GB'])  # Luxembourg language mix
        
        # Set seed for reproducibility
        seed = self.config['data_generation']['seed']
        np.random.seed(seed)
        Faker.seed(seed)
        
        logger.info("Initialized EnergyDataGenerator")
        
    def generate_customer_master_data(self) -> pd.DataFrame:
        """
        Generate customer master data with intentional quality issues
        
        Returns:
            DataFrame with customer information
        """
        logger.info("Generating customer master data...")
        
        num_customers = self.config['data_generation']['num_customers']
        regions = self.config['data_generation']['regions']
        
        customers = []
        
        for i in range(1, num_customers + 1):
            # Determine customer type
            rand_val = np.random.random()
            if rand_val < 0.70:
                customer_type = "Residential"
            elif rand_val < 0.95:
                customer_type = "SME"
            else:
                customer_type = "Industrial"
            
            # Generate customer data
            customer = {
                'customer_id': f"CUST{i:06d}",
                'customer_name': self.faker.company() if customer_type != "Residential" else self.faker.name(),
                'customer_type': customer_type,
                'region': np.random.choice(regions),
                'contract_start_date': self.faker.date_between(
                    start_date='-5y', 
                    end_date='today'
                ),
                'contract_type': np.random.choice(['Fixed', 'Variable', 'Mixed'], p=[0.5, 0.3, 0.2]),
                'language_preference': np.random.choice(['French', 'German', 'English'], p=[0.5, 0.3, 0.2]),
                'email': self.faker.email(),
                'phone': self.faker.phone_number(),
                'gdpr_consent': np.random.choice([True, False], p=[0.95, 0.05]),
                'marketing_consent': np.random.choice([True, False], p=[0.6, 0.4]),
                'data_source': 'CRM_SYSTEM',
                'created_at': datetime.now() - timedelta(days=np.random.randint(1, 1800)),
                'updated_at': datetime.now() - timedelta(days=np.random.randint(0, 30))
            }
            
            customers.append(customer)
        
        df = pd.DataFrame(customers)
        
        # Introduce data quality issues
        df = self._introduce_quality_issues(df, 'customers')
        
        logger.info(f"Generated {len(df)} customer records")
        return df
    
    def generate_energy_consumption_data(self, customers_df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate time-series energy consumption data
        
        Args:
            customers_df: Customer master data
            
        Returns:
            DataFrame with consumption records
        """
        logger.info("Generating energy consumption data...")
        
        start_date = pd.to_datetime(self.config['data_generation']['start_date'])
        end_date = pd.to_datetime(self.config['data_generation']['end_date'])
        
        # Generate monthly consumption records
        consumption_records = []
        
        for _, customer in customers_df.iterrows():
            customer_type = customer['customer_type']
            contract_start = pd.to_datetime(customer['contract_start_date'])
            
            # Determine base consumption based on customer type
            if customer_type == 'Residential':
                base_elec = self.config['customer_segments']['residential']['avg_consumption_kwh']
                base_gas = base_elec * 0.7
            elif customer_type == 'SME':
                base_elec = self.config['customer_segments']['sme']['avg_consumption_kwh']
                base_gas = base_elec * 0.5
            else:  # Industrial
                base_elec = self.config['customer_segments']['industrial']['avg_consumption_kwh']
                base_gas = base_elec * 0.4
            
            # Generate monthly records from contract start to end date
            # Handle NaT contract_start dates
            if pd.isna(contract_start):
                contract_start = start_date
            
            current_date = max(pd.Timestamp(contract_start), start_date)
            
            while current_date <= end_date:
                # Seasonal variation
                month = current_date.month
                seasonal_factor = 1.0 + 0.3 * np.cos((month - 1) * np.pi / 6)
                
                # Random variation
                variation = np.random.normal(1.0, 0.15)
                
                # Trend (slight increase over time for electricity, decrease for gas)
                years_since_start = (current_date - start_date).days / 365.25
                elec_trend = 1.0 + 0.02 * years_since_start
                gas_trend = 1.0 - 0.03 * years_since_start
                
                # Calculate consumption
                electricity_kwh = max(0, base_elec / 12 * seasonal_factor * variation * elec_trend)
                gas_kwh = max(0, base_gas / 12 * seasonal_factor * variation * gas_trend)
                
                # Determine renewable energy mix (increasing over time)
                renewable_adoption_factor = min(0.9, 0.2 + 0.15 * years_since_start)
                renewable_kwh = electricity_kwh * renewable_adoption_factor
                
                # Peak vs off-peak (60% peak, 40% off-peak)
                peak_kwh = electricity_kwh * 0.6
                off_peak_kwh = electricity_kwh * 0.4
                
                record = {
                    'customer_id': customer['customer_id'],
                    'consumption_date': current_date,
                    'electricity_kwh': round(electricity_kwh, 2),
                    'gas_kwh': round(gas_kwh, 2),
                    'renewable_kwh': round(renewable_kwh, 2),
                    'peak_kwh': round(peak_kwh, 2),
                    'off_peak_kwh': round(off_peak_kwh, 2),
                    'meter_reading_quality': np.random.choice(['Actual', 'Estimated', 'Customer'], p=[0.85, 0.12, 0.03]),
                    'data_source': 'METER_SYSTEM',
                    'ingestion_timestamp': datetime.now()
                }
                
                consumption_records.append(record)
                
                # Move to next month
                current_date += pd.DateOffset(months=1)
        
        df = pd.DataFrame(consumption_records)
        
        # Introduce quality issues
        df = self._introduce_quality_issues(df, 'consumption')
        
        logger.info(f"Generated {len(df)} consumption records")
        return df
    
    def generate_sales_revenue_data(self, 
                                     customers_df: pd.DataFrame, 
                                     consumption_df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate sales and revenue data
        
        Args:
            customers_df: Customer master data
            consumption_df: Consumption data
            
        Returns:
            DataFrame with sales records
        """
        logger.info("Generating sales and revenue data...")
        
        # Aggregate consumption by customer
        customer_consumption = consumption_df.groupby('customer_id').agg({
            'electricity_kwh': 'sum',
            'gas_kwh': 'sum',
            'renewable_kwh': 'sum'
        }).reset_index()
        
        # Merge with customer data
        merged = customers_df.merge(customer_consumption, on='customer_id', how='left')
        merged = merged.fillna(0)
        
        sales_records = []
        
        for _, row in merged.iterrows():
            # Determine product mix
            renewable_ratio = row['renewable_kwh'] / row['electricity_kwh'] if row['electricity_kwh'] > 0 else 0
            
            if renewable_ratio > 0.7:
                elec_product = 'Green Electricity'
                elec_price = self.config['energy_products']['green_electricity']['base_price_eur_kwh']
            else:
                elec_product = 'Standard Electricity'
                elec_price = self.config['energy_products']['standard_electricity']['base_price_eur_kwh']
            
            if row['gas_kwh'] > 0:
                if np.random.random() > 0.8:
                    gas_product = 'Biogas'
                    gas_price = self.config['energy_products']['biogas']['base_price_eur_kwh']
                else:
                    gas_product = 'Standard Gas'
                    gas_price = self.config['energy_products']['standard_gas']['base_price_eur_kwh']
            else:
                gas_product = None
                gas_price = 0
            
            # Calculate revenue
            electricity_revenue = row['electricity_kwh'] * elec_price
            gas_revenue = row['gas_kwh'] * gas_price
            total_revenue = electricity_revenue + gas_revenue
            
            # Apply discounts for high-value customers
            discount_pct = 0
            if row['customer_type'] == 'Industrial':
                discount_pct = np.random.uniform(0.05, 0.15)
            elif row['customer_type'] == 'SME':
                discount_pct = np.random.uniform(0.02, 0.08)
            
            discount_amount = total_revenue * discount_pct
            net_revenue = total_revenue - discount_amount
            
            # Churn indicator (customers with low consumption or old contracts)
            contract_age_years = (datetime.now() - pd.to_datetime(row['contract_start_date'])).days / 365.25
            churn_risk_score = min(1.0, 0.1 + 0.05 * contract_age_years + (0.3 if row['electricity_kwh'] < 1000 else 0))
            is_churned = churn_risk_score > 0.7 and np.random.random() < 0.2
            
            # Upsell opportunity
            upsell_opportunity = (
                renewable_ratio < 0.5 and 
                total_revenue > 2000 and 
                not is_churned
            )
            
            record = {
                'customer_id': row['customer_id'],
                'electricity_product': elec_product,
                'gas_product': gas_product,
                'total_consumption_kwh': row['electricity_kwh'] + row['gas_kwh'],
                'electricity_revenue_eur': round(electricity_revenue, 2),
                'gas_revenue_eur': round(gas_revenue, 2),
                'total_revenue_eur': round(total_revenue, 2),
                'discount_pct': round(discount_pct * 100, 2),
                'discount_amount_eur': round(discount_amount, 2),
                'net_revenue_eur': round(net_revenue, 2),
                'renewable_ratio': round(renewable_ratio, 3),
                'churn_risk_score': round(churn_risk_score, 3),
                'is_churned': is_churned,
                'upsell_opportunity': upsell_opportunity,
                'cross_sell_opportunity': gas_product is None and row['customer_type'] != 'Residential',
                'customer_lifetime_value_eur': round(net_revenue * (1 - churn_risk_score) * 3, 2),
                'data_source': 'BILLING_SYSTEM',
                'calculation_timestamp': datetime.now()
            }
            
            sales_records.append(record)
        
        df = pd.DataFrame(sales_records)
        
        # Introduce quality issues
        df = self._introduce_quality_issues(df, 'sales')
        
        logger.info(f"Generated {len(df)} sales records")
        return df
    
    def generate_governance_metadata(self, 
                                      customers_df: pd.DataFrame,
                                      consumption_df: pd.DataFrame,
                                      sales_df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate data governance and compliance metadata
        
        Args:
            customers_df: Customer data
            consumption_df: Consumption data
            sales_df: Sales data
            
        Returns:
            DataFrame with governance metadata
        """
        logger.info("Generating governance metadata...")
        
        metadata_records = []
        
        # Metadata for each data source
        datasets = [
            {
                'dataset_name': 'customer_master',
                'table_name': 'customers',
                'record_count': len(customers_df),
                'data_owner': 'Customer Success Team',
                'business_owner': 'Head of Sales',
                'technical_contact': 'data-team@enovos.lu',
                'contains_pii': True,
                'gdpr_relevant': True,
                'sensitivity_level': 'Confidential',
                'retention_period_days': self.config['governance']['data_retention_days'],
                'data_source_system': 'CRM_SYSTEM',
                'update_frequency': 'Daily'
            },
            {
                'dataset_name': 'energy_consumption',
                'table_name': 'consumption',
                'record_count': len(consumption_df),
                'data_owner': 'Operations Team',
                'business_owner': 'Head of Operations',
                'technical_contact': 'data-team@enovos.lu',
                'contains_pii': False,
                'gdpr_relevant': True,
                'sensitivity_level': 'Internal',
                'retention_period_days': self.config['governance']['data_retention_days'],
                'data_source_system': 'METER_SYSTEM',
                'update_frequency': 'Monthly'
            },
            {
                'dataset_name': 'sales_revenue',
                'table_name': 'sales',
                'record_count': len(sales_df),
                'data_owner': 'Finance Team',
                'business_owner': 'CFO',
                'technical_contact': 'data-team@enovos.lu',
                'contains_pii': False,
                'gdpr_relevant': True,
                'sensitivity_level': 'Restricted',
                'retention_period_days': self.config['governance']['data_retention_days'],
                'data_source_system': 'BILLING_SYSTEM',
                'update_frequency': 'Monthly'
            }
        ]
        
        for ds in datasets:
            # Calculate data quality scores
            completeness_score = np.random.uniform(0.92, 0.99)
            accuracy_score = np.random.uniform(0.95, 0.99)
            consistency_score = np.random.uniform(0.93, 0.99)
            timeliness_score = np.random.uniform(0.96, 1.0)
            
            record = {
                **ds,
                'completeness_score': round(completeness_score, 4),
                'accuracy_score': round(accuracy_score, 4),
                'consistency_score': round(consistency_score, 4),
                'timeliness_score': round(timeliness_score, 4),
                'overall_quality_score': round((completeness_score + accuracy_score + consistency_score + timeliness_score) / 4, 4),
                'last_quality_check': datetime.now(),
                'last_updated': datetime.now(),
                'compliance_status': 'Compliant' if all([
                    completeness_score > 0.95,
                    accuracy_score > 0.95,
                    timeliness_score > 0.95
                ]) else 'Review Required',
                'audit_log_enabled': True,
                'encryption_enabled': True if ds['contains_pii'] else False,
                'access_level': 'Restricted' if ds['sensitivity_level'] in ['Confidential', 'Restricted'] else 'Internal'
            }
            
            metadata_records.append(record)
        
        df = pd.DataFrame(metadata_records)
        
        logger.info(f"Generated {len(df)} governance metadata records")
        return df
    
    def _introduce_quality_issues(self, df: pd.DataFrame, dataset_type: str) -> pd.DataFrame:
        """
        Introduce intentional data quality issues for demonstration
        
        Args:
            df: Input dataframe
            dataset_type: Type of dataset (for specific issues)
            
        Returns:
            DataFrame with quality issues
        """
        df_copy = df.copy()
        
        # Missing values
        missing_ratio = self.config['data_quality']['missing_value_ratio']
        for col in df_copy.columns:
            if col not in ['customer_id', 'data_source']:  # Don't break keys
                if df_copy[col].dtype in ['object', 'string']:
                    mask = np.random.random(len(df_copy)) < missing_ratio
                    df_copy.loc[mask, col] = None
                elif df_copy[col].dtype in ['float64', 'int64']:
                    mask = np.random.random(len(df_copy)) < missing_ratio
                    df_copy.loc[mask, col] = np.nan
        
        # Duplicates
        duplicate_ratio = self.config['data_quality']['duplicate_ratio']
        num_duplicates = int(len(df_copy) * duplicate_ratio)
        if num_duplicates > 0:
            duplicate_indices = np.random.choice(df_copy.index, num_duplicates, replace=True)
            duplicates = df_copy.loc[duplicate_indices].copy()
            df_copy = pd.concat([df_copy, duplicates], ignore_index=True)
        
        # Outliers (for numeric columns)
        outlier_ratio = self.config['data_quality']['outlier_ratio']
        numeric_cols = df_copy.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if col not in ['customer_id']:
                mask = np.random.random(len(df_copy)) < outlier_ratio
                df_copy.loc[mask, col] = df_copy[col].mean() + 5 * df_copy[col].std()
        
        return df_copy
    
    def generate_all_datasets(self, save_to_disk: bool = True) -> Dict[str, pd.DataFrame]:
        """
        Generate all datasets
        
        Args:
            save_to_disk: Whether to save to disk
            
        Returns:
            Dictionary of dataframes
        """
        logger.info("=" * 80)
        logger.info("Starting full data generation process")
        logger.info("=" * 80)
        
        # Generate datasets in order
        customers_df = self.generate_customer_master_data()
        consumption_df = self.generate_energy_consumption_data(customers_df)
        sales_df = self.generate_sales_revenue_data(customers_df, consumption_df)
        governance_df = self.generate_governance_metadata(customers_df, consumption_df, sales_df)
        
        datasets = {
            'customers': customers_df,
            'consumption': consumption_df,
            'sales': sales_df,
            'governance': governance_df
        }
        
        if save_to_disk:
            self._save_datasets(datasets)
        
        logger.info("=" * 80)
        logger.info("Data generation completed successfully")
        logger.info("=" * 80)
        
        return datasets
    
    def _save_datasets(self, datasets: Dict[str, pd.DataFrame]):
        """Save datasets to disk"""
        logger.info("Saving datasets to disk...")
        
        raw_data_dir = get_project_root() / self.config['paths']['data_raw']
        raw_data_dir.mkdir(parents=True, exist_ok=True)
        
        for name, df in datasets.items():
            filepath = raw_data_dir / f"{name}_raw.csv"
            df.to_csv(filepath, index=False)
            logger.info(f"Saved {name} to {filepath} ({len(df)} records)")


def main():
    """Main execution function"""
    generator = EnergyDataGenerator()
    datasets = generator.generate_all_datasets(save_to_disk=True)
    
    # Print summary
    print("\n" + "=" * 80)
    print("DATA GENERATION SUMMARY")
    print("=" * 80)
    for name, df in datasets.items():
        print(f"\n{name.upper()}:")
        print(f"  - Records: {len(df):,}")
        print(f"  - Columns: {len(df.columns)}")
        print(f"  - Memory: {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")


if __name__ == "__main__":
    main()
