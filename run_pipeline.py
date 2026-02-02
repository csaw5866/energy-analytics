#!/usr/bin/env python3
"""
Master Orchestration Script for Energy Sales Intelligence Platform

Runs the complete pipeline:
1. Data Generation
2. ETL Pipeline (Raw → Cleaned → Curated)
3. Data Governance Checks
4. Advanced Analytics
5. Dashboard Launch (optional)
"""

import sys
from pathlib import Path
import argparse
from datetime import datetime

# Add src to path
sys.path.append(str(Path(__file__).parent / 'src'))

from utils import setup_logger, get_project_root, load_config
from data_generation.generate_data import EnergyDataGenerator
from pipeline.etl_pipeline import DataPipeline
from governance.governance_engine import DataGovernanceEngine
from analytics.analytics_engine import AnalyticsEngine

# Setup logger
logger = setup_logger(get_project_root() / "logs" / "master_pipeline.log")


def print_banner():
    """Print welcome banner"""
    banner = """
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                                                                   ║
    ║   ENERGY SALES INTELLIGENCE & GOVERNANCE PLATFORM          ║
    ║                                                                   ║
    ║   Production-Ready Analytics for Energy Transition Optimization   ║
    ║                                                                   ║
    ╚═══════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def run_data_generation():
    """Step 1: Generate synthetic data"""
    logger.info("STEP 1: Data Generation")
    print("\n" + "=" * 80)
    print("STEP 1: GENERATING SYNTHETIC DATA")
    print("=" * 80)
    
    generator = EnergyDataGenerator()
    datasets = generator.generate_all_datasets(save_to_disk=True)
    
    print("\n✓ Data generation completed successfully")
    print(f"  - Generated {len(datasets)} datasets")
    for name, df in datasets.items():
        print(f"  - {name}: {len(df):,} records")
    
    return datasets


def run_etl_pipeline():
    """Step 2: Run ETL pipeline"""
    logger.info("STEP 2: ETL Pipeline")
    print("\n" + "=" * 80)
    print("STEP 2: RUNNING ETL PIPELINE")
    print("=" * 80)
    
    pipeline = DataPipeline()
    pipeline.run_full_pipeline()
    
    print("\n✓ ETL pipeline completed successfully")
    print("  - Raw data cleaned")
    print("  - Curated tables created")
    print("  - Data loaded to DuckDB database")


def run_governance_checks():
    """Step 3: Run data governance checks"""
    logger.info("STEP 3: Data Governance")
    print("\n" + "=" * 80)
    print("STEP 3: DATA GOVERNANCE & COMPLIANCE CHECKS")
    print("=" * 80)
    
    import duckdb
    
    config = load_config()
    db_path = get_project_root() / config['database']['path']
    
    conn = duckdb.connect(str(db_path))
    
    datasets = {
        'customers': conn.execute("SELECT * FROM customers").df(),
        'consumption': conn.execute("SELECT * FROM consumption").df(),
        'sales': conn.execute("SELECT * FROM sales").df(),
        'governance': conn.execute("SELECT * FROM governance").df()
    }
    
    conn.close()
    
    engine = DataGovernanceEngine()
    report = engine.run_governance_checks(datasets)
    engine.save_governance_report(report)
    
    print("\n✓ Governance checks completed successfully")
    
    # Print summary
    gdpr = report['gdpr_compliance']
    print(f"\n  GDPR Compliance:")
    print(f"  - Status: {gdpr['compliance_status']}")
    print(f"  - Consent Rate: {gdpr['gdpr_consent_rate']:.1%}")
    
    print(f"\n  Data Quality:")
    for dataset_name, quality in report['data_quality'].items():
        print(f"  - {dataset_name}: {quality['overall_quality_score']:.1%} ({quality['quality_status']})")
    
    return report


def run_analytics():
    """Step 4: Run advanced analytics"""
    logger.info("STEP 4: Advanced Analytics")
    print("\n" + "=" * 80)
    print("STEP 4: ADVANCED ANALYTICS")
    print("=" * 80)
    
    engine = AnalyticsEngine()
    results = engine.run_full_analytics()
    
    print("\n✓ Analytics completed successfully")
    
    # Print summary
    kpis = results['kpis']
    print(f"\n  Key Business Metrics:")
    print(f"  - Total Customers: {kpis['total_customers']:,}")
    print(f"  - Active Customers: {kpis['active_customers']:,}")
    print(f"  - Churn Rate: {kpis['churn_rate']:.1%}")
    print(f"  - Total Revenue: €{kpis['total_revenue']:,.2f}")
    print(f"  - Renewable Adoption: {kpis['renewable_adoption_rate']:.1%}")
    
    print(f"\n  Customer Segments:")
    for _, seg in results['segment_profiles'].iterrows():
        print(f"  - {seg['segment_name']}: {int(seg['customer_count'])} customers")
    
    print(f"\n  Sales Opportunities:")
    for _, opp in results['opportunity_summary'].iterrows():
        print(f"  - {opp['opportunity_type']}: {int(opp['total_opportunities'])} opportunities")
    
    return results


def launch_dashboard():
    """Step 5: Launch Streamlit dashboard"""
    logger.info("STEP 5: Launching Dashboard")
    print("\n" + "=" * 80)
    print("STEP 5: LAUNCHING INTERACTIVE DASHBOARD")
    print("=" * 80)
    
    import subprocess
    import os
    
    dashboard_path = get_project_root() / "src" / "dashboard" / "app.py"
    
    print("\n✓ Starting Streamlit dashboard...")
    print(f"\n  Dashboard will open in your browser at: http://localhost:8501")
    print(f"  Press Ctrl+C to stop the dashboard\n")
    
    # Launch dashboard
    subprocess.run([
        sys.executable, "-m", "streamlit", "run", 
        str(dashboard_path),
        "--server.headless", "true"
    ])


def main():
    """Main orchestration"""
    parser = argparse.ArgumentParser(
        description="Energy Sales Intelligence Platform - Master Pipeline"
    )
    parser.add_argument(
        '--skip-data-generation',
        action='store_true',
        help='Skip data generation step (use existing data)'
    )
    parser.add_argument(
        '--skip-dashboard',
        action='store_true',
        help='Skip dashboard launch'
    )
    parser.add_argument(
        '--only-dashboard',
        action='store_true',
        help='Only launch dashboard (skip all other steps)'
    )
    
    args = parser.parse_args()
    
    print_banner()
    
    start_time = datetime.now()
    
    try:
        if args.only_dashboard:
            # Only launch dashboard
            launch_dashboard()
        else:
            # Run full pipeline
            if not args.skip_data_generation:
                run_data_generation()
            
            run_etl_pipeline()
            run_governance_checks()
            run_analytics()
            
            # Final summary
            print("\n" + "=" * 80)
            print("🎉 PIPELINE COMPLETED SUCCESSFULLY")
            print("=" * 80)
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            print(f"\n  Total execution time: {duration:.1f} seconds")
            print(f"\n  ✓ Data generation complete")
            print(f"  ✓ ETL pipeline complete")
            print(f"  ✓ Governance checks complete")
            print(f"  ✓ Advanced analytics complete")
            print(f"\n  All data is ready for analysis!")
            
            # Launch dashboard if requested
            if not args.skip_dashboard:
                print("\n" + "=" * 80)
                response = input("\nWould you like to launch the interactive dashboard? (y/n): ")
                if response.lower() in ['y', 'yes']:
                    launch_dashboard()
                else:
                    print("\nTo launch the dashboard later, run:")
                    print("  python run_pipeline.py --only-dashboard")
                    print("  OR")
                    print("  streamlit run src/dashboard/app.py")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Pipeline interrupted by user")
        sys.exit(1)
    
    except Exception as e:
        logger.error(f"Pipeline failed: {str(e)}", exc_info=True)
        print(f"\n\n❌ Pipeline failed: {str(e)}")
        print(f"Check logs for details: {get_project_root() / 'logs'}")
        sys.exit(1)


if __name__ == "__main__":
    main()
