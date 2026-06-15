"""
tests/test_app.py — Annuities Flask App Test Suite
====================================================
Tests cover:
  - All HTML routes return 200 (with and without filters)
  - 404 for unknown client
  - All JSON API routes return valid JSON
  - Filter logic in models.py
  - PortfolioSummary aggregation
  - AnnuityContract derived properties

Run:
    cd annuities-flask-app
    python -m pytest tests/ -v
  or
    python -m unittest discover -s tests
"""
import sys, os, json, unittest, pathlib

# Make src/ importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from app import create_app
from models import (
    AnnuityContract,
    PortfolioSummary,
    build_portfolio_summary,
    filter_contracts,
    load_contracts,
)

# ── Fixtures ──────────────────────────────────────────────────────────────────

DATA_FILE = str((pathlib.Path(__file__).parent.parent.parent / 'data' / 'annuities.csv').resolve())

def _make_contract(**kwargs) -> AnnuityContract:
    defaults = dict(
        client_id="CLIENT_TEST",
        date_of_birth="1970-01-01",
        age=54,
        product_type="Fixed",
        premium_amount=100_000.0,
        crediting_rate_pct=4.5,
        term_years=10,
        monthly_payment=1_036.38,
        surrender_charge_pct=3.0,
        rider="None",
        risk_profile="Conservative",
        state="CA",
        payment_frequency="Monthly",
        contract_start_date="2015-06-01",
        current_account_value=115_000.0,
    )
    defaults.update(kwargs)
    return AnnuityContract(**defaults)


# ── Flask client ─────────────────────────────────────────────────────────────

class FlaskTestBase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.app.config["DATA_FILE"] = DATA_FILE
        self.client = self.app.test_client()


# ── HTML route tests ─────────────────────────────────────────────────────────

class TestHTMLRoutes(FlaskTestBase):

    def test_index_returns_200(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)

    def test_index_contains_dashboard_text(self):
        r = self.client.get("/")
        self.assertIn(b"Portfolio Dashboard", r.data)
        self.assertIn(b"Total contracts", r.data)

    def test_clients_returns_200(self):
        r = self.client.get("/clients")
        self.assertEqual(r.status_code, 200)

    def test_clients_with_product_filter(self):
        r = self.client.get("/clients?product_type=Fixed")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Fixed", r.data)

    def test_clients_with_risk_filter(self):
        r = self.client.get("/clients?risk_profile=Conservative")
        self.assertEqual(r.status_code, 200)

    def test_clients_with_state_filter(self):
        r = self.client.get("/clients?state=CA")
        self.assertEqual(r.status_code, 200)

    def test_clients_pagination(self):
        r = self.client.get("/clients?page=2")
        self.assertEqual(r.status_code, 200)

    def test_clients_sort_by_premium(self):
        r = self.client.get("/clients?sort=premium&order=desc")
        self.assertEqual(r.status_code, 200)

    def test_client_detail_returns_200(self):
        # Use first contract from dataset
        contracts = load_contracts(DATA_FILE)
        if contracts:
            cid = contracts[0].client_id
            r = self.client.get(f"/client/{cid}")
            self.assertEqual(r.status_code, 200)
            self.assertIn(cid.encode(), r.data)

    def test_client_detail_404_for_unknown(self):
        r = self.client.get("/client/CLIENT_DOES_NOT_EXIST")
        self.assertEqual(r.status_code, 404)

    def test_search_page_loads(self):
        r = self.client.get("/search")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Search", r.data)

    def test_search_with_product_type(self):
        r = self.client.get("/search?product_type=Variable")
        self.assertEqual(r.status_code, 200)

    def test_search_with_multiple_filters(self):
        r = self.client.get("/search?risk_profile=Aggressive&state=TX")
        self.assertEqual(r.status_code, 200)

    def test_search_with_keyword(self):
        r = self.client.get("/search?q=CLIENT_0001")
        self.assertEqual(r.status_code, 200)


# ── JSON API tests ────────────────────────────────────────────────────────────

class TestJSONAPI(FlaskTestBase):

    def test_api_portfolio_returns_200(self):
        r = self.client.get("/api/portfolio")
        self.assertEqual(r.status_code, 200)

    def test_api_portfolio_json_structure(self):
        r = self.client.get("/api/portfolio")
        data = json.loads(r.data)
        self.assertIn("total_contracts", data)
        self.assertIn("total_premium", data)
        self.assertIn("total_account_value", data)
        self.assertIn("avg_premium", data)
        self.assertIn("avg_rate", data)
        self.assertIn("total_growth_pct", data)
        self.assertIn("by_product", data)
        self.assertIn("by_risk", data)

    def test_api_portfolio_contract_count(self):
        r = self.client.get("/api/portfolio")
        data = json.loads(r.data)
        self.assertGreater(data["total_contracts"], 0)

    def test_api_client_valid(self):
        contracts = load_contracts(DATA_FILE)
        if contracts:
            cid = contracts[0].client_id
            r = self.client.get(f"/api/client/{cid}")
            self.assertEqual(r.status_code, 200)
            data = json.loads(r.data)
            self.assertEqual(data["client_id"], cid)
            self.assertIn("premium_amount", data)
            self.assertIn("growth_pct", data)

    def test_api_client_404(self):
        r = self.client.get("/api/client/CLIENT_MISSING")
        self.assertEqual(r.status_code, 404)
        data = json.loads(r.data)
        self.assertIn("error", data)

    def test_api_clients_returns_list(self):
        r = self.client.get("/api/clients")
        self.assertEqual(r.status_code, 200)
        data = json.loads(r.data)
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)

    def test_api_clients_filter(self):
        r = self.client.get("/api/clients?risk_profile=Aggressive&limit=10")
        self.assertEqual(r.status_code, 200)
        data = json.loads(r.data)
        for item in data:
            self.assertEqual(item["risk_profile"], "Aggressive")

    def test_api_clients_limit(self):
        r = self.client.get("/api/clients?limit=5")
        data = json.loads(r.data)
        self.assertLessEqual(len(data), 5)


# ── Model tests ──────────────────────────────────────────────────────────────

class TestModels(unittest.TestCase):

    def test_contract_growth_pct(self):
        c = _make_contract(premium_amount=100_000, current_account_value=115_000)
        self.assertAlmostEqual(c.growth_pct, 15.0)

    def test_contract_growth_pct_zero_premium(self):
        c = _make_contract(premium_amount=0, current_account_value=1000)
        self.assertEqual(c.growth_pct, 0.0)

    def test_contract_surrender_risk_high(self):
        c = _make_contract(surrender_charge_pct=8.5)
        self.assertEqual(c.surrender_risk_level, "High")

    def test_contract_surrender_risk_medium(self):
        c = _make_contract(surrender_charge_pct=5.0)
        self.assertEqual(c.surrender_risk_level, "Medium")

    def test_contract_surrender_risk_low(self):
        c = _make_contract(surrender_charge_pct=1.5)
        self.assertEqual(c.surrender_risk_level, "Low")

    def test_contract_risk_color_conservative(self):
        c = _make_contract(risk_profile="Conservative")
        self.assertEqual(c.risk_color, "success")

    def test_contract_risk_color_aggressive(self):
        c = _make_contract(risk_profile="Aggressive")
        self.assertEqual(c.risk_color, "danger")

    def test_portfolio_summary_totals(self):
        contracts = [
            _make_contract(premium_amount=100_000, current_account_value=110_000, product_type="Fixed", risk_profile="Conservative"),
            _make_contract(client_id="C2", premium_amount=200_000, current_account_value=220_000, product_type="Variable", risk_profile="Aggressive"),
        ]
        s = build_portfolio_summary(contracts)
        self.assertEqual(s.total_contracts, 2)
        self.assertAlmostEqual(s.total_premium, 300_000.0)
        self.assertAlmostEqual(s.total_account_value, 330_000.0)
        self.assertAlmostEqual(s.avg_premium, 150_000.0)
        self.assertIn("Fixed", s.by_product)
        self.assertIn("Variable", s.by_product)

    def test_portfolio_summary_empty(self):
        s = build_portfolio_summary([])
        self.assertEqual(s.total_contracts, 0)
        self.assertEqual(s.total_growth_pct, 0.0)

    def test_filter_by_product(self):
        results = filter_contracts(DATA_FILE, product_type="Fixed")
        for c in results:
            self.assertEqual(c.product_type, "Fixed")

    def test_filter_by_risk(self):
        results = filter_contracts(DATA_FILE, risk_profile="Aggressive")
        for c in results:
            self.assertEqual(c.risk_profile, "Aggressive")

    def test_filter_by_state(self):
        results = filter_contracts(DATA_FILE, state="CA")
        for c in results:
            self.assertEqual(c.state, "CA")

    def test_filter_by_min_premium(self):
        results = filter_contracts(DATA_FILE, min_premium=400_000)
        for c in results:
            self.assertGreaterEqual(c.premium_amount, 400_000)

    def test_filter_combined(self):
        results = filter_contracts(DATA_FILE, product_type="Fixed", risk_profile="Conservative")
        for c in results:
            self.assertEqual(c.product_type, "Fixed")
            self.assertEqual(c.risk_profile, "Conservative")

    def test_load_contracts_returns_list(self):
        contracts = load_contracts(DATA_FILE)
        self.assertIsInstance(contracts, list)
        self.assertGreater(len(contracts), 0)

    def test_contract_from_csv_row(self):
        row = {
            "client_id": "CLIENT_0099", "date_of_birth": "1968-03-15",
            "age": "56", "product_type": "Indexed", "premium_amount": "150000.00",
            "crediting_rate_pct": "5.10", "term_years": "10",
            "monthly_payment": "1550.00", "surrender_charge_pct": "4.5",
            "rider": "GLWB", "risk_profile": "Moderate", "state": "TX",
            "payment_frequency": "Monthly", "contract_start_date": "2019-01-01",
            "current_account_value": "162000.00",
        }
        c = AnnuityContract.from_csv_row(row)
        self.assertEqual(c.client_id, "CLIENT_0099")
        self.assertEqual(c.age, 56)
        self.assertAlmostEqual(c.premium_amount, 150_000.0)
        self.assertEqual(c.product_type, "Indexed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
