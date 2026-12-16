# DataToDecision
Upload data, clean it, explore it, and (for the Telco demo) get actions you can test.

## Run (Python 3.10+)
    pip install -r requirements.txt
    python core.py          # downloads demo data once; do this before the venue
    streamlit run app.py

Test: `python test_app.py`. Download link if needed (save as data/telco.csv):
https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv

Files: `app.py` (screens), `core.py` (cleaning and calculations).


