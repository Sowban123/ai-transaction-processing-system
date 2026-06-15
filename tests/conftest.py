import os
import django
import pytest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")


@pytest.fixture
def sample_csv_content():
    return """txn_id,date,merchant,amount,currency,status,category,account_id,notes
TXN001,01-01-2024,Swiggy,$100,INR,success,Food,ACC001,Lunch
TXN002,2024/01/02,Amazon,$200,usd,SUCCESS,,ACC002,Shopping
TXN003,01-01-2024,Swiggy,$100,INR,success,Food,ACC001,Lunch
TXN004,2024/01/03,IRCTC,5000,USD,pending,,ACC001,Train ticket
TXN005,2024/01/04,Netflix,500,INR,success,Entertainment,ACC002,Subscription
TXN006,2024/01/05,ATM,$50000,INR,SUCCESS,,ACC001,Cash
"""


@pytest.fixture
def sample_csv_file(tmp_path, sample_csv_content):
    f = tmp_path / "test_transactions.csv"
    f.write_text(sample_csv_content)
    return str(f)
