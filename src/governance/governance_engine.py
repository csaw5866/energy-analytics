"""
Data Governance & Compliance Module

Implements GDPR compliance, PII handling, data quality monitoring,
and audit logging for the Energy platform.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import hashlib
import json
from typing import Dict, List, Tuple
import sys
sys.path.append(str(Path(__file__).parent.parent))
from utils import load_config, setup_logger, get_project_root

logger = setup_logger(get_project_root() / "logs" / "governance.log")


class DataGovernanceEngine:
    """Handle data governance and compliance requirements"""
    
    def __init__(self, config: Dict = None):
        """
        Initialize governance engine
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or load_config()
        self.project_root = get_project_root()
        
        # Audit log
        self.audit_log = []
        
        logger.info("Initialized DataGovernanceEngine")
    
    def anonymize_pii(self, df: pd.DataFrame, pii_columns: List[str]) -> pd.DataFrame:
        """
        Anonymize PII fields using hashing
        
        Args:
            df: Input dataframe
            pii_columns: List of columns containing PII
            
        Returns:
            DataFrame with anonymized PII
        """
        logger.info("Anonymizing PII fields...")
        
        df_anon = df.copy()
        
        for col in pii_columns:
            if col in df_anon.columns:
                # Hash PII fields
                df_anon[f'{col}_anonymized'] = df_anon[col].apply(
                    lambda x: hashlib.sha256(str(x).encode()).hexdigest()[:16] if pd.notna(x) else None
                )
                # Drop original PII
                df_anon = df_anon.drop(columns=[col])
                
                logger.info(f"  - Anonymized {col}")
        
        # Log audit event
        self._log_audit_event(
            action="PII_ANONYMIZATION",
            details=f"Anonymized {len(pii_columns)} PII fields",
            affected_records=len(df_anon)
        )
        
        return df_anon
    
    def mask_pii(self, df: pd.DataFrame, pii_columns: List[str]) -> pd.DataFrame:
        """
        Mask PII fields (partial visibility)
        
        Args:
            df: Input dataframe
            pii_columns: List of columns to mask
            
        Returns:
            DataFrame with masked PII
        """
        logger.info("Masking PII fields...")
        
        df_masked = df.copy()
        
        for col in pii_columns:
            if col in df_masked.columns:
                if col == 'email':
                    # Mask email: j***@example.com
                    df_masked[col] = df_masked[col].apply(
                        lambda x: f"{x[0]}***{x.split('@')[1]}" if pd.notna(x) and '@' in str(x) else x
                    )
                elif col == 'phone':
                    # Mask phone: +352 ***-***-XX
                    df_masked[col] = df_masked[col].apply(
                        lambda x: f"***-***-{str(x)[-4:]}" if pd.notna(x) else x
                    )
                elif col == 'customer_name':
                    # Mask name: John D***
                    df_masked[col] = df_masked[col].apply(
                        lambda x: f"{str(x).split()[0]} {str(x).split()[-1][0]}***" if pd.notna(x) and len(str(x).split()) > 1 else f"{str(x)[0]}***" if pd.notna(x) else x
                    )
                
                logger.info(f"  - Masked {col}")
        
        self._log_audit_event(
            action="PII_MASKING",
            details=f"Masked {len(pii_columns)} PII fields",
            affected_records=len(df_masked)
        )
        
        return df_masked
    
    def check_gdpr_compliance(self, customers_df: pd.DataFrame) -> Dict[str, any]:
        """
        Check GDPR compliance status
        
        Args:
            customers_df: Customer dataframe
            
        Returns:
            Compliance report dictionary
        """
        logger.info("Checking GDPR compliance...")
        
        total_customers = len(customers_df)
        
        # Check consent
        gdpr_consent = customers_df['gdpr_consent'].sum() if 'gdpr_consent' in customers_df.columns else 0
        gdpr_consent_rate = gdpr_consent / total_customers if total_customers > 0 else 0
        
        marketing_consent = customers_df['marketing_consent'].sum() if 'marketing_consent' in customers_df.columns else 0
        marketing_consent_rate = marketing_consent / total_customers if total_customers > 0 else 0
        
        # Check for customers without consent (compliance risk)
        no_consent = total_customers - gdpr_consent
        
        # Data retention check
        if 'contract_start_date' in customers_df.columns:
            retention_days = self.config['governance']['data_retention_days']
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            
            customers_df_temp = customers_df.copy()
            customers_df_temp['contract_start_date'] = pd.to_datetime(customers_df_temp['contract_start_date'])
            
            old_data = (customers_df_temp['contract_start_date'] < cutoff_date).sum()
        else:
            old_data = 0
        
        compliance_report = {
            'total_customers': total_customers,
            'gdpr_consent_count': int(gdpr_consent),
            'gdpr_consent_rate': round(gdpr_consent_rate, 3),
            'marketing_consent_count': int(marketing_consent),
            'marketing_consent_rate': round(marketing_consent_rate, 3),
            'customers_without_consent': int(no_consent),
            'records_exceeding_retention': int(old_data),
            'compliance_status': 'COMPLIANT' if gdpr_consent_rate > 0.90 and old_data == 0 else 'REVIEW_REQUIRED',
            'check_timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"  - GDPR compliance rate: {gdpr_consent_rate:.1%}")
        logger.info(f"  - Compliance status: {compliance_report['compliance_status']}")
        
        self._log_audit_event(
            action="GDPR_COMPLIANCE_CHECK",
            details=json.dumps(compliance_report),
            affected_records=total_customers
        )
        
        return compliance_report
    
    def assess_data_quality(self, df: pd.DataFrame, dataset_name: str) -> Dict[str, any]:
        """
        Assess data quality metrics
        
        Args:
            df: Input dataframe
            dataset_name: Name of dataset
            
        Returns:
            Quality assessment report
        """
        logger.info(f"Assessing data quality for {dataset_name}...")
        
        total_records = len(df)
        total_cells = df.size
        
        # Completeness: % of non-null values
        missing_cells = df.isna().sum().sum()
        completeness = 1 - (missing_cells / total_cells) if total_cells > 0 else 0
        
        # Uniqueness: check for duplicates
        duplicate_records = df.duplicated().sum()
        uniqueness = 1 - (duplicate_records / total_records) if total_records > 0 else 1
        
        # Consistency: check data types
        type_errors = 0
        for col in df.columns:
            if df[col].dtype == 'object':
                # Check for mixed types
                if df[col].notna().any():
                    unique_types = df[col].dropna().apply(type).nunique()
                    if unique_types > 1:
                        type_errors += 1
        
        consistency = 1 - (type_errors / len(df.columns)) if len(df.columns) > 0 else 1
        
        # Timeliness: check for timestamp fields
        timestamp_cols = [col for col in df.columns if 'timestamp' in col.lower() or 'date' in col.lower()]
        if timestamp_cols:
            recent_data = 0
            for col in timestamp_cols:
                try:
                    df_temp = df.copy()
                    df_temp[col] = pd.to_datetime(df_temp[col], errors='coerce')
                    recent = (df_temp[col] > datetime.now() - timedelta(days=90)).sum()
                    recent_data += recent
                except:
                    pass
            
            timeliness = min(1.0, recent_data / total_records) if total_records > 0 else 1.0
        else:
            timeliness = 1.0
        
        # Overall quality score
        overall_quality = (completeness + uniqueness + consistency + timeliness) / 4
        
        # Thresholds from config
        thresholds = self.config['data_quality']['quality_thresholds']
        
        quality_report = {
            'dataset_name': dataset_name,
            'total_records': total_records,
            'total_cells': total_cells,
            'missing_cells': int(missing_cells),
            'duplicate_records': int(duplicate_records),
            'completeness_score': round(completeness, 4),
            'completeness_threshold': thresholds['completeness'],
            'completeness_status': 'PASS' if completeness >= thresholds['completeness'] else 'FAIL',
            'uniqueness_score': round(uniqueness, 4),
            'consistency_score': round(consistency, 4),
            'consistency_threshold': thresholds['consistency'],
            'consistency_status': 'PASS' if consistency >= thresholds['consistency'] else 'FAIL',
            'timeliness_score': round(timeliness, 4),
            'timeliness_threshold': thresholds['timeliness'],
            'timeliness_status': 'PASS' if timeliness >= thresholds['timeliness'] else 'FAIL',
            'overall_quality_score': round(overall_quality, 4),
            'quality_status': 'EXCELLENT' if overall_quality >= 0.98 else 'GOOD' if overall_quality >= 0.95 else 'NEEDS_IMPROVEMENT',
            'assessment_timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"  - Overall quality score: {overall_quality:.1%}")
        logger.info(f"  - Completeness: {completeness:.1%}")
        logger.info(f"  - Uniqueness: {uniqueness:.1%}")
        logger.info(f"  - Consistency: {consistency:.1%}")
        logger.info(f"  - Timeliness: {timeliness:.1%}")
        
        self._log_audit_event(
            action="DATA_QUALITY_ASSESSMENT",
            details=f"{dataset_name}: Quality={overall_quality:.1%}",
            affected_records=total_records
        )
        
        return quality_report
    
    def apply_data_retention_policy(self, df: pd.DataFrame, date_column: str) -> Tuple[pd.DataFrame, int]:
        """
        Apply data retention policy
        
        Args:
            df: Input dataframe
            date_column: Column containing dates
            
        Returns:
            Tuple of (filtered dataframe, number of records removed)
        """
        logger.info("Applying data retention policy...")
        
        retention_days = self.config['governance']['data_retention_days']
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        
        df_temp = df.copy()
        df_temp[date_column] = pd.to_datetime(df_temp[date_column], errors='coerce')
        
        original_count = len(df_temp)
        df_retained = df_temp[df_temp[date_column] >= cutoff_date]
        removed_count = original_count - len(df_retained)
        
        logger.info(f"  - Removed {removed_count} records older than {retention_days} days")
        
        self._log_audit_event(
            action="DATA_RETENTION_POLICY",
            details=f"Removed {removed_count} old records (cutoff: {cutoff_date.date()})",
            affected_records=removed_count
        )
        
        return df_retained, removed_count
    
    def classify_data_sensitivity(self, df: pd.DataFrame, dataset_name: str) -> str:
        """
        Classify data sensitivity level
        
        Args:
            df: Input dataframe
            dataset_name: Name of dataset
            
        Returns:
            Sensitivity classification
        """
        pii_fields = self.config['governance']['pii_fields']
        
        # Check for PII
        has_pii = any(col in df.columns for col in pii_fields)
        
        # Check for financial data
        has_financial = any('revenue' in col.lower() or 'price' in col.lower() or 'cost' in col.lower() 
                           for col in df.columns)
        
        # Classification logic
        if has_pii and has_financial:
            sensitivity = "Restricted"
        elif has_pii or has_financial:
            sensitivity = "Confidential"
        elif 'customer_id' in df.columns:
            sensitivity = "Internal"
        else:
            sensitivity = "Public"
        
        logger.info(f"  - Dataset '{dataset_name}' classified as: {sensitivity}")
        
        return sensitivity
    
    def generate_audit_report(self) -> pd.DataFrame:
        """
        Generate audit trail report
        
        Returns:
            DataFrame with audit log
        """
        logger.info("Generating audit report...")
        
        audit_df = pd.DataFrame(self.audit_log)
        
        if len(audit_df) > 0:
            logger.info(f"  - Generated audit report with {len(audit_df)} events")
        else:
            logger.info("  - No audit events to report")
        
        return audit_df
    
    def _log_audit_event(self, action: str, details: str, affected_records: int = 0):
        """
        Log governance audit event
        
        Args:
            action: Action performed
            details: Event details
            affected_records: Number of records affected
        """
        event = {
            'timestamp': datetime.now().isoformat(),
            'action': action,
            'details': details,
            'affected_records': affected_records,
            'user': 'system',
            'system': 'energy_analytics_platform'
        }
        
        self.audit_log.append(event)
    
    def run_governance_checks(self, datasets: Dict[str, pd.DataFrame]) -> Dict[str, any]:
        """
        Run complete governance checks on all datasets
        
        Args:
            datasets: Dictionary of dataframes
            
        Returns:
            Comprehensive governance report
        """
        logger.info("=" * 80)
        logger.info("Running comprehensive governance checks")
        logger.info("=" * 80)
        
        governance_report = {
            'execution_timestamp': datetime.now().isoformat(),
            'gdpr_compliance': {},
            'data_quality': {},
            'sensitivity_classification': {},
            'audit_log': []
        }
        
        # GDPR compliance check
        if 'customers' in datasets:
            logger.info("\n1. GDPR Compliance Check")
            governance_report['gdpr_compliance'] = self.check_gdpr_compliance(datasets['customers'])
        
        # Data quality assessment
        logger.info("\n2. Data Quality Assessment")
        for dataset_name, df in datasets.items():
            quality_report = self.assess_data_quality(df, dataset_name)
            governance_report['data_quality'][dataset_name] = quality_report
        
        # Sensitivity classification
        logger.info("\n3. Data Sensitivity Classification")
        for dataset_name, df in datasets.items():
            sensitivity = self.classify_data_sensitivity(df, dataset_name)
            governance_report['sensitivity_classification'][dataset_name] = sensitivity
        
        # Generate audit log
        logger.info("\n4. Audit Trail Generation")
        audit_df = self.generate_audit_report()
        governance_report['audit_log'] = audit_df.to_dict('records') if len(audit_df) > 0 else []
        
        logger.info("=" * 80)
        logger.info("Governance checks completed")
        logger.info("=" * 80)
        
        return governance_report
    
    def save_governance_report(self, report: Dict[str, any], filename: str = None):
        """
        Save governance report to disk
        
        Args:
            report: Governance report dictionary
            filename: Output filename
        """
        if filename is None:
            filename = f"governance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        output_path = self.project_root / "logs" / filename
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        logger.info(f"Governance report saved to {output_path}")


def main():
    """Main execution"""
    import duckdb
    
    # Load data from database
    config = load_config()
    db_path = get_project_root() / config['database']['path']
    
    if not db_path.exists():
        logger.error("Database not found. Please run ETL pipeline first.")
        return
    
    conn = duckdb.connect(str(db_path))
    
    datasets = {
        'customers': conn.execute("SELECT * FROM customers").df(),
        'consumption': conn.execute("SELECT * FROM consumption").df(),
        'sales': conn.execute("SELECT * FROM sales").df(),
        'governance': conn.execute("SELECT * FROM governance").df()
    }
    
    conn.close()
    
    # Run governance checks
    engine = DataGovernanceEngine()
    report = engine.run_governance_checks(datasets)
    engine.save_governance_report(report)
    
    print("\n" + "=" * 80)
    print("GOVERNANCE REPORT SUMMARY")
    print("=" * 80)
    
    # GDPR
    gdpr = report['gdpr_compliance']
    print(f"\nGDPR Compliance:")
    print(f"  - Status: {gdpr['compliance_status']}")
    print(f"  - Consent Rate: {gdpr['gdpr_consent_rate']:.1%}")
    print(f"  - Records without consent: {gdpr['customers_without_consent']}")
    
    # Quality
    print(f"\nData Quality:")
    for dataset_name, quality in report['data_quality'].items():
        print(f"  - {dataset_name}: {quality['overall_quality_score']:.1%} ({quality['quality_status']})")
    
    # Sensitivity
    print(f"\nData Sensitivity:")
    for dataset_name, sensitivity in report['sensitivity_classification'].items():
        print(f"  - {dataset_name}: {sensitivity}")
    
    print(f"\nAudit Events: {len(report['audit_log'])}")


if __name__ == "__main__":
    main()
