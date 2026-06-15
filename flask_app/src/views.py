"""
views.py — Route Handlers
==========================
All Flask view functions for the Annuities web app.
Registered via register_routes(app) called from app.py.

Routes:
  GET /                          → portfolio dashboard (summary cards + charts data)
  GET /clients                   → paginated client list with inline filters
  GET /client/<client_id>        → contract detail page
  GET /search                    → search/filter form + results
  GET /api/client/<client_id>    → JSON: single contract (for MCP integration)
  GET /api/portfolio             → JSON: full portfolio summary
  GET /api/clients               → JSON: filtered client list
"""
import math
from flask import render_template, request, jsonify, abort, current_app
from models import (
    load_contracts,
    get_contract,
    filter_contracts,
    build_portfolio_summary,
    get_filter_options,
)

PAGE_SIZE = 20


# ── Helpers ───────────────────────────────────────────────────────────────────

def _data_file():
    return current_app.config["DATA_FILE"]


# ── HTML Views ────────────────────────────────────────────────────────────────

def index():
    """Dashboard — portfolio summary cards and breakdown tables."""
    contracts = load_contracts(_data_file())
    summary = build_portfolio_summary(contracts)
    opts = get_filter_options(_data_file())

    # Prepare chart-ready data (sorted by count desc)
    product_chart = sorted(
        summary.by_product.items(), key=lambda x: x[1]["count"], reverse=True
    )
    risk_chart = [
        (k, summary.by_risk.get(k, {"count": 0}))
        for k in ["Conservative", "Moderate", "Aggressive"]
    ]
    state_chart = sorted(
        summary.by_state.items(), key=lambda x: x[1]["count"], reverse=True
    )[:10]

    return render_template(
        "index.html",
        summary=summary,
        product_chart=product_chart,
        risk_chart=risk_chart,
        state_chart=state_chart,
        opts=opts,
        total_contracts=len(contracts),
    )


def clients():
    """Paginated client list with quick filter."""
    page = max(1, request.args.get("page", 1, type=int))
    product_type = request.args.get("product_type", "")
    risk_profile = request.args.get("risk_profile", "")
    state = request.args.get("state", "")
    sort_by = request.args.get("sort", "client_id")
    order = request.args.get("order", "asc")

    all_clients = filter_contracts(
        _data_file(),
        product_type=product_type,
        risk_profile=risk_profile,
        state=state,
    )

    # Sort
    reverse = order == "desc"
    sort_key = {
        "client_id": lambda c: c.client_id,
        "premium": lambda c: c.premium_amount,
        "age": lambda c: c.age,
        "rate": lambda c: c.crediting_rate_pct,
        "value": lambda c: c.current_account_value,
    }.get(sort_by, lambda c: c.client_id)
    all_clients.sort(key=sort_key, reverse=reverse)

    total = len(all_clients)
    pages = max(1, math.ceil(total / PAGE_SIZE))
    page = min(page, pages)
    offset = (page - 1) * PAGE_SIZE
    page_clients = all_clients[offset: offset + PAGE_SIZE]

    opts = get_filter_options(_data_file())
    return render_template(
        "clients.html",
        clients=page_clients,
        page=page,
        pages=pages,
        total=total,
        product_type=product_type,
        risk_profile=risk_profile,
        state=state,
        sort_by=sort_by,
        order=order,
        opts=opts,
    )


def client_detail(client_id):
    """Contract detail page for one client."""
    contract = get_contract(_data_file(), client_id)
    if not contract:
        abort(404)

    # Calculate projected payout at 65 if client is under 65
    projected_payout = None
    if contract.age < 65:
        years = 65 - contract.age
        monthly_rate = (contract.crediting_rate_pct / 100) / 12
        n = years * 12 * 12          # monthly payments over remaining term
        future_value = contract.current_account_value * ((1 + monthly_rate) ** (years * 12))
        if monthly_rate > 0 and contract.term_years > 0:
            n_pay = contract.term_years * 12
            projected_payout = round(
                future_value * monthly_rate / (1 - (1 + monthly_rate) ** (-n_pay)), 2
            )

    return render_template(
        "client.html",
        contract=contract,
        projected_payout=projected_payout,
    )


def search():
    """Search / filter contracts form + results."""
    query = request.args.get("q", "")
    product_type = request.args.get("product_type", "")
    risk_profile = request.args.get("risk_profile", "")
    state = request.args.get("state", "")
    rider = request.args.get("rider", "")

    try:
        min_premium = float(request.args.get("min_premium", 0) or 0)
        max_premium = float(request.args.get("max_premium", 9_999_999) or 9_999_999)
    except ValueError:
        min_premium, max_premium = 0, 9_999_999

    results = []
    searched = any([query, product_type, risk_profile, state, rider,
                    min_premium > 0, max_premium < 9_999_999])

    if searched:
        results = filter_contracts(
            _data_file(),
            product_type=product_type,
            risk_profile=risk_profile,
            state=state,
            rider=rider,
            min_premium=min_premium,
            max_premium=max_premium,
            search=query,
        )

    opts = get_filter_options(_data_file())
    return render_template(
        "search.html",
        results=results,
        searched=searched,
        query=query,
        product_type=product_type,
        risk_profile=risk_profile,
        state=state,
        rider=rider,
        min_premium=min_premium if min_premium else "",
        max_premium=max_premium if max_premium < 9_999_999 else "",
        opts=opts,
    )


# ── JSON API Views ────────────────────────────────────────────────────────────

def api_client(client_id):
    """Return one contract as JSON — consumed by the MCP server."""
    contract = get_contract(_data_file(), client_id)
    if not contract:
        return jsonify({"error": f"Client {client_id} not found"}), 404
    return jsonify({
        "client_id": contract.client_id,
        "date_of_birth": contract.date_of_birth,
        "age": contract.age,
        "product_type": contract.product_type,
        "premium_amount": contract.premium_amount,
        "crediting_rate_pct": contract.crediting_rate_pct,
        "term_years": contract.term_years,
        "monthly_payment": contract.monthly_payment,
        "surrender_charge_pct": contract.surrender_charge_pct,
        "rider": contract.rider,
        "risk_profile": contract.risk_profile,
        "state": contract.state,
        "payment_frequency": contract.payment_frequency,
        "contract_start_date": contract.contract_start_date,
        "current_account_value": contract.current_account_value,
        "growth_pct": contract.growth_pct,
    })


def api_portfolio():
    """Return portfolio summary as JSON."""
    contracts = load_contracts(_data_file())
    summary = build_portfolio_summary(contracts)
    return jsonify({
        "total_contracts": summary.total_contracts,
        "total_premium": summary.total_premium,
        "total_account_value": summary.total_account_value,
        "avg_premium": summary.avg_premium,
        "avg_rate": summary.avg_rate,
        "total_growth_pct": summary.total_growth_pct,
        "by_product": summary.by_product,
        "by_risk": summary.by_risk,
        "by_state": summary.by_state,
        "by_rider": summary.by_rider,
    })


def api_clients():
    """Return filtered client list as JSON."""
    product_type = request.args.get("product_type", "")
    risk_profile = request.args.get("risk_profile", "")
    state = request.args.get("state", "")
    limit = min(int(request.args.get("limit", 50)), 200)

    results = filter_contracts(
        _data_file(),
        product_type=product_type,
        risk_profile=risk_profile,
        state=state,
    )
    return jsonify([{
        "client_id": c.client_id,
        "age": c.age,
        "product_type": c.product_type,
        "premium_amount": c.premium_amount,
        "current_account_value": c.current_account_value,
        "risk_profile": c.risk_profile,
        "state": c.state,
        "crediting_rate_pct": c.crediting_rate_pct,
    } for c in results[:limit]])


# ── Route Registration ────────────────────────────────────────────────────────

def register_routes(app):
    app.add_url_rule("/",                      endpoint="index",        view_func=index)
    app.add_url_rule("/clients",               endpoint="clients",      view_func=clients)
    app.add_url_rule("/client/<client_id>",    endpoint="client",       view_func=client_detail)
    app.add_url_rule("/search",                endpoint="search",       view_func=search)
    app.add_url_rule("/api/client/<client_id>",endpoint="api_client",   view_func=api_client)
    app.add_url_rule("/api/portfolio",         endpoint="api_portfolio",view_func=api_portfolio)
    app.add_url_rule("/api/clients",           endpoint="api_clients",  view_func=api_clients)
