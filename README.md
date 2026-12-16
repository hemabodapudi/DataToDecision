# DataToDecision
Upload data, clean it, explore it, and (for the Telco demo) get actions you can test.

## Run (Python 3.10+)
    pip install -r requirements.txt
    python core.py          # downloads demo data once; do this before the venue
    streamlit run app.py

Test: `python test_app.py`. Download link if needed (save as data/telco.csv):
https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv

Files: `app.py` (screens), `core.py` (cleaning and calculations).

## 2-minute demo script
- 0:00 "Companies have plenty of data but still argue about what to do next." Load the demo data.
- 0:15 Cleaning: "11 bills were blank text. These are new customers, so we set them to 0, and we log every change."
- 0:30 Explore: filter Contract to Month-to-month and show the distribution of Churn.
- 0:45 Insights: "26.5% of customers left. Contract type shows a large gap. This is a link, not proof of cause."
- 1:05 Decisions: "Each action has evidence, money, assumptions and a test. The contract action is about $267k a year if it closes 25% of the gap." Move the slider.
- 1:35 What-if: "970 current customers are month-to-month in their first year. Keeping 20% of expected leavers protects about $59k a year."
- 1:50 "From raw CSV to a testable decision."

## 8 likely judge questions
1. **Does the contract cause churn?** We don't know. Loyal people may choose long contracts. That is why each action has a randomised test.
2. **Where does the money figure come from?** Customers in the group x churn gap x share closed x average fee of those who left x 12.
3. **Why 25%?** It is an assumption, not a finding. It is a slider, and the test would replace it with a measured value.
4. **Why no machine learning?** Group comparisons are easy to explain and check. A predictive model is a next step.
5. **Can it use my data?** Cleaning and exploring take any normal CSV. Churn advice is demo-only, because actions need business knowledge.
6. **What can cleaning get wrong?** Median or "Unknown" filling can distort results. Every change is listed so a user can challenge it.
7. **Is it net profit?** No. Offer and programme costs are not subtracted.
8. **Does it scale, and is data private?** It works in memory on a laptop, so very large files need a database. Run locally, the data stays on the machine.
