# Quick Start Guide - Enovos Energy Sales Intelligence Platform

## 5-Minute Setup

### Step 1: Installation (2 minutes)

```bash
# Clone repository
cd /path/to/your/projects
git clone <repository-url>
cd energy-analytics

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Run Pipeline (2 minutes)

```bash
# Run complete pipeline
python run_pipeline.py

# Wait for completion (about 90 seconds)
# You'll see:
#   ✓ Data generation (15,000 customers)
#   ✓ ETL pipeline (450K+ records processed)
#   ✓ Governance checks (94.9% GDPR compliance)
#   ✓ Advanced analytics (€83M+ opportunities)
```

### Step 3: Launch Dashboard (1 minute)

```bash
# When prompted, type 'y' to launch dashboard
# OR run manually:
streamlit run src/dashboard/app.py

# Dashboard opens at: http://localhost:8501
```

## Dashboard Navigation

Once the dashboard opens, explore these 6 views:

1. **📊 Overview** - Executive KPIs and monthly trends
2. **👥 Customer Segmentation** - 4 customer personas with characteristics  
3. **⚠️ Churn Analysis** - Risk categories and retention strategies
4. **🌱 Energy Transition** - Renewable adoption by region and time
5. **💼 Sales Opportunities** - €83M+ pipeline with prioritization
6. **🔒 Data Governance** - GDPR compliance and data quality

## Key Metrics You'll See

- **15,000** customers across Luxembourg
- **455,771** monthly consumption records
- **68.7%** renewable energy adoption rate
- **0.5%** customer churn rate
- **99.7%** data quality score
- **94.9%** GDPR compliance rate
- **€83M+** in identified sales opportunities

## What Each Module Does

### Data Generation (`src/data_generation/`)
Creates realistic synthetic data:
- Customer profiles (residential, SME, industrial)
- 60 months of energy consumption (2021-2025)
- Sales and revenue data
- Governance metadata
- **Includes intentional quality issues** for demonstration

### ETL Pipeline (`src/pipeline/`)
Three-layer data processing:
- **Raw**: Original data with issues
- **Cleaned**: Quality fixes applied
- **Curated**: Business-ready tables

### Governance Engine (`src/governance/`)
Compliance and quality:
- GDPR compliance monitoring
- PII anonymization/masking
- Data quality scoring
- Audit logging

### Analytics Engine (`src/analytics/`)
Advanced insights:
- K-Means customer segmentation
- Churn risk scoring
- Renewable adoption trends
- Sales opportunity identification

### Dashboard (`src/dashboard/`)
Interactive visualization:
- Real-time KPI monitoring
- 6 specialized analytical views
- Export-ready charts
- Business insights

## Command-Line Options

```bash
# Skip data generation (use existing)
python run_pipeline.py --skip-data-generation

# Run without launching dashboard
python run_pipeline.py --skip-dashboard

# Only launch dashboard (after running once)
python run_pipeline.py --only-dashboard
```

## File Locations

After running the pipeline:

```
energy-analytics/
├── data/
│   ├── raw/                    # Generated synthetic data
│   ├── cleaned/                # Quality-fixed data
│   ├── curated/                # Business tables
│   └── analytics.db     # DuckDB database
│
└── logs/                       # Execution logs
    ├── data_generation.log
    ├── pipeline.log
    ├── governance.log
    └── analytics.log
```

## Troubleshooting

### Issue: Import errors
```bash
# Solution: Make sure virtual environment is activated
source .venv/bin/activate
pip install -r requirements.txt
```

### Issue: Port 8501 already in use
```bash
# Solution: Stop other Streamlit instances or use different port
streamlit run src/dashboard/app.py --server.port 8502
```

### Issue: Out of memory
```bash
# Solution: Reduce dataset size in config/config.yaml
# Change: num_customers: 15000 → num_customers: 5000
```

## Next Steps

1. **Explore the Dashboard**: Click through all 6 views to see different analyses
2. **Review the Code**: Start with `run_pipeline.py` to understand the flow
3. **Check the Logs**: See detailed execution logs in the `logs/` directory
4. **Modify Configuration**: Edit `config/config.yaml` to customize parameters
5. **Read Full Documentation**: See `README.md` for complete details

## Project Statistics

| Metric | Value |
|--------|-------|
| Lines of Python Code | ~2,000 |
| Modules | 8 |
| Functions | 50+ |
| Data Records Generated | 505,000+ |
| Dashboard Views | 6 |
| Execution Time | ~90 seconds |

## Demo Highlights for Interviews

**Show this to demonstrate:**

✅ **Data Engineering**: Three-layer ETL with automated quality fixes  
✅ **Machine Learning**: K-Means segmentation with 4 customer personas  
✅ **Data Governance**: GDPR compliance tracking and PII protection  
✅ **Business Intelligence**: Interactive dashboard with actionable insights  
✅ **Energy Expertise**: Renewable adoption tracking and transition metrics  
✅ **Code Quality**: Modular architecture, logging, error handling  

## Performance Benchmarks

Tested on MacBook Pro (M1):
- Data generation: ~70 seconds
- ETL pipeline: ~10 seconds
- Governance checks: ~5 seconds
- Analytics: ~7 seconds
- **Total**: ~92 seconds

## Extending the Project

Want to add more features? Here are ideas:

1. **Add forecasting**: Implement Prophet for consumption prediction
2. **Real-time streaming**: Add Kafka for live data ingestion
3. **ML model deployment**: Create FastAPI endpoints for predictions
4. **Additional dashboards**: Add executive summary, team performance
5. **Advanced ML**: XGBoost for churn prediction, recommendation engine

## Support

For questions or issues:
1. Check logs in `logs/` directory
2. Review `README.md` for detailed documentation
3. See `docs/CV_BULLET_POINTS.md` for interview preparation

---

**Ready to impress recruiters with production-ready data analytics skills!** 🚀
