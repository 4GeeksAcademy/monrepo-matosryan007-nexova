"""Backoffice category: two endpoint groups, Suppliers and Incidents.

Like test_auth_logic.py, these call the endpoint functions directly against an in-memory TinyDB
store (no HTTP, no JSON). A rejected request is the HTTPException / TransitionError / ValidationError
raised by the logic.

Per endpoint: one happy-path test, one edge-case test, one failure-mode test.
"""
import logging

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import incidents_router as ir
import suppliers_router as sr
from incident_models import IncidentIn, StatusUpdate as IncidentStatus, TransitionError, check_transition
from incident_store import IncidentStore
from supplier_models import RateUpdate, StatusUpdate as SupplierStatus, SupplierIn
from supplier_store import SupplierStore


# ================================================================ Suppliers
def supplier(**over):
    base = {"name": "Acme", "country": "Spain", "categories": ["job_boards"], "monthly_rate": 100.0, "currency": "EUR", "status": "active"}
    return SupplierIn(**{**base, **over})


@pytest.fixture
def suppliers():
    s = SupplierStore.in_memory()
    yield s
    s.close()


@pytest.fixture
def directory(suppliers):
    """Three suppliers: two Spanish (one suspended), one American with two categories."""
    suppliers.create(supplier(name="Alpha"))
    suppliers.create(supplier(name="Beta", categories=["ats_software"], status="suspended"))
    suppliers.create(supplier(name="Gamma", country="USA", currency="USD", categories=["ats_software", "video_interview"]))
    return suppliers


def names(rows):
    return [s.name for s in rows]


# ---- GET /api/suppliers
def test_list_suppliers_returns_everyone_ordered_by_id(directory):
    assert names(sr.list_suppliers(store=directory)) == ["Alpha", "Beta", "Gamma"]


def test_list_suppliers_combines_filters(directory):
    out = sr.list_suppliers(country="Spain", category="ats_software", status="suspended", store=directory)
    assert names(out) == ["Beta"]
    assert sr.list_suppliers(country="USA", status="suspended", store=directory) == []  # no match is an empty list, not an error


def test_list_suppliers_skips_a_damaged_record_and_logs_it(directory, caplog):
    directory._table.insert({"name": "Broken"})  # missing required fields
    with caplog.at_level(logging.ERROR, logger="nexova.suppliers"):
        assert names(sr.list_suppliers(store=directory)) == ["Alpha", "Beta", "Gamma"]
    assert "Skipping supplier" in caplog.text


# ---- GET /api/suppliers/country/{country}
def test_by_country_returns_only_that_country(directory):
    assert names(sr.by_country("USA", store=directory)) == ["Gamma"]


def test_by_country_can_be_narrowed_by_status(directory):
    assert names(sr.by_country("Spain", status="active", store=directory)) == ["Alpha"]


def test_by_country_on_an_empty_directory_is_an_empty_list(suppliers):
    assert sr.by_country("Spain", store=suppliers) == []


# ---- GET /api/suppliers/category/{category}
def test_by_category_matches_suppliers_with_that_category_among_several(directory):
    assert names(sr.by_category("video_interview", store=directory)) == ["Gamma"]
    assert names(sr.by_category("ats_software", store=directory)) == ["Beta", "Gamma"]


def test_by_category_with_status_answers_which_active_ats_tools_we_have(directory):
    assert names(sr.by_category("ats_software", status="active", store=directory)) == ["Gamma"]


def test_by_category_with_no_suppliers_is_empty(directory):
    assert sr.by_category("background_check", store=directory) == []


# ---- GET /api/suppliers/{id}
def test_get_supplier_returns_the_supplier(directory):
    assert sr.get_supplier(1, store=directory).name == "Alpha"


def test_get_supplier_returns_a_deleted_supplier_no_more(directory):
    directory.delete(1)
    with pytest.raises(HTTPException) as exc:
        sr.get_supplier(1, store=directory)
    assert exc.value.status_code == 404


@pytest.mark.parametrize("supplier_id", [0, -1, 9999])
def test_get_supplier_unknown_ids_are_404(directory, supplier_id):
    with pytest.raises(HTTPException) as exc:
        sr.get_supplier(supplier_id, store=directory)
    assert exc.value.status_code == 404


# ---- POST /api/suppliers
def test_create_supplier_stores_it_with_an_id_and_timestamp(suppliers):
    out = sr.create_supplier(supplier(), store=suppliers)
    assert out.id and out.updated_at and suppliers.count() == 1


def test_create_supplier_trims_whitespace_and_accepts_optional_fields(suppliers):
    out = sr.create_supplier(supplier(name="  Padded  ", contact_email="a@b.co", contract_renewal_date="2027-01-31"), store=suppliers)
    assert out.name == "Padded" and out.contract_renewal_date.isoformat() == "2027-01-31"


@pytest.mark.parametrize("change", [
    {"name": ""}, {"name": "   "}, {"monthly_rate": 0}, {"monthly_rate": -5}, {"categories": []},
    {"categories": ["not_a_category"]}, {"country": "France"}, {"status": "deleted"},
    {"currency": "USD"},                       # Spain must be EUR
    {"contact_email": "not-an-email"}, {"contract_renewal_date": "31/01/2027"}, {"unknown": 1},
])
def test_create_supplier_rejects_invalid_input_before_storing(suppliers, change):
    with pytest.raises(ValidationError):
        supplier(**change)
    assert suppliers.count() == 0


# ---- PATCH /api/suppliers/{id}/rate
def test_update_rate_changes_the_rate_and_records_when(directory):
    before = directory.get(1).updated_at
    out = sr.update_rate(1, RateUpdate(monthly_rate=250.5), store=directory)
    assert out.monthly_rate == 250.5 and out.updated_at >= before


def test_update_rate_leaves_the_other_suppliers_untouched(directory):
    sr.update_rate(1, RateUpdate(monthly_rate=1.0), store=directory)
    assert directory.get(2).monthly_rate == 100.0


@pytest.mark.parametrize("rate", [0, -1, "abc", None])
def test_update_rate_rejects_non_positive_or_non_numeric_rates(rate):
    with pytest.raises(ValidationError):
        RateUpdate(monthly_rate=rate)


def test_update_rate_for_an_unknown_supplier_is_a_404(directory):
    with pytest.raises(HTTPException) as exc:
        sr.update_rate(9999, RateUpdate(monthly_rate=10), store=directory)
    assert exc.value.status_code == 404


# ---- PATCH /api/suppliers/{id}/status
def test_update_status_suspends_and_reactivates(directory):
    assert sr.update_status(1, SupplierStatus(status="suspended"), store=directory).status == "suspended"
    assert sr.update_status(1, SupplierStatus(status="active"), store=directory).status == "active"


def test_update_status_does_not_touch_the_rate_timestamp(directory):
    before = directory.get(1).updated_at
    assert sr.update_status(1, SupplierStatus(status="suspended"), store=directory).updated_at == before


def test_update_status_rejects_unknown_statuses_and_unknown_suppliers(directory):
    with pytest.raises(ValidationError):
        SupplierStatus(status="paused")
    with pytest.raises(HTTPException) as exc:
        sr.update_status(9999, SupplierStatus(status="active"), store=directory)
    assert exc.value.status_code == 404


# ---- DELETE /api/suppliers/{id}
def test_delete_supplier_removes_it_and_returns_it(directory):
    out = sr.delete_supplier(2, store=directory)
    assert out.name == "Beta" and directory.get(2) is None and directory.count() == 2


def test_delete_supplier_keeps_ids_of_the_others_stable(directory):
    sr.delete_supplier(1, store=directory)
    assert names(sr.list_suppliers(store=directory)) == ["Beta", "Gamma"]
    assert sr.get_supplier(3, store=directory).name == "Gamma"


def test_delete_supplier_twice_is_a_404_the_second_time(directory):
    sr.delete_supplier(1, store=directory)
    with pytest.raises(HTTPException) as exc:
        sr.delete_supplier(1, store=directory)
    assert exc.value.status_code == 404


# ================================================================ Incidents
def incident(**over):
    base = {"title": "ATS will not load", "description": "Times out in Valencia.", "category": "technical_failure",
            "origin": "internal", "branch": "valencia_operations"}
    return IncidentIn(**{**base, **over})


@pytest.fixture
def incidents():
    s = IncidentStore.in_memory()
    yield s
    s.close()


@pytest.fixture
def register(incidents):
    def add(**over):
        return ir.create_incident(incident(**over), {"uuid": "11111111-1111-1111-1111-111111111111"}, store=incidents)
    return add


# ---- POST /api/incidents
def test_create_incident_starts_open_with_matching_timestamps(register):
    out = register()
    assert out.id and out.status == "open" and out.created_at == out.updated_at


def test_create_incident_may_start_in_progress_and_trims_text(register):
    out = register(status="in_progress", title="  Spaced  ")
    assert out.status == "in_progress" and out.title == "Spaced"


@pytest.mark.parametrize("change", [
    {"title": ""}, {"title": "x" * 201}, {"description": " "}, {"category": "nope"}, {"origin": "alien"},
    {"branch": "mars"}, {"status": "resolved"}, {"status": "discarded"}, {"id": 5},
])
def test_create_incident_rejects_invalid_input(change):
    with pytest.raises(ValidationError):
        incident(**change)


# ---- GET /api/incidents
def test_list_incidents_is_newest_first(incidents, register):
    first, second = register(title="first"), register(title="second")
    assert [i.id for i in ir.list_incidents(store=incidents)] == [second.id, first.id]


def test_list_incidents_combines_filters_and_an_empty_database_gives_an_empty_list(incidents, register):
    assert ir.list_incidents(store=incidents) == []
    register(branch="miami_office")
    register(branch="miami_office", category="sla_breach")
    register(branch="remote")
    out = ir.list_incidents(branch="miami_office", category="sla_breach", store=incidents)
    assert len(out) == 1 and out[0].category == "sla_breach"


def test_the_database_refuses_an_incident_with_a_value_outside_the_allowed_lists(incidents, register):
    """CHECK constraints: even code that bypasses the API cannot store a damaged incident."""
    from sqlalchemy.exc import IntegrityError
    register()
    with incidents._session() as session:
        with pytest.raises(IntegrityError):
            session.connection().exec_driver_sql(
                "INSERT INTO incidents (title, description, category, status, origin, branch, created_at, updated_at) "
                "VALUES ('t', 'd', 'other', 'banana', 'internal', 'central', '2024-01-01', '2024-01-01')")
    assert len(ir.list_incidents(store=incidents)) == 1


# ---- GET /api/incidents/summary
def test_summary_counts_by_every_dimension(incidents, register):
    register(origin="customer")
    register(origin="customer", branch="remote")
    register(origin="branch", category="sla_breach")
    out = ir.incident_summary(store=incidents)
    assert out.total == 3 and out.by_origin["customer"] == 2 and out.by_status["open"] == 3
    assert out.by_category["sla_breach"] == 1 and out.by_branch["remote"] == 1


def test_summary_on_an_empty_database_lists_every_value_as_zero(incidents):
    out = ir.incident_summary(store=incidents)
    assert out.total == 0 and out.by_status == {"open": 0, "in_progress": 0, "resolved": 0, "discarded": 0}
    assert len(out.by_category) == 8 and set(out.by_branch.values()) == {0}


# ---- GET /api/incidents/{id}
def test_get_incident_returns_it(incidents, register):
    created = register(title="find me")
    assert ir.get_incident(created.id, store=incidents).title == "find me"


def test_get_incident_after_a_status_change_shows_the_new_status(incidents, register):
    created = register()
    ir.update_incident_status(created.id, IncidentStatus(status="in_progress"), store=incidents)
    assert ir.get_incident(created.id, store=incidents).status == "in_progress"


@pytest.mark.parametrize("incident_id", [0, -3, 9999])
def test_get_incident_unknown_ids_are_404(incidents, incident_id):
    with pytest.raises(HTTPException) as exc:
        ir.get_incident(incident_id, store=incidents)
    assert exc.value.status_code == 404


# ---- PATCH /api/incidents/{id}/status
def test_update_status_follows_the_lifecycle_and_touches_updated_at(incidents, register):
    created = register()
    step1 = ir.update_incident_status(created.id, IncidentStatus(status="in_progress"), store=incidents)
    step2 = ir.update_incident_status(created.id, IncidentStatus(status="resolved"), store=incidents)
    assert (step1.status, step2.status) == ("in_progress", "resolved")
    assert step2.updated_at >= step1.updated_at >= created.updated_at and step2.created_at == created.created_at


def test_an_open_incident_may_be_discarded_directly(incidents, register):
    created = register()
    assert ir.update_incident_status(created.id, IncidentStatus(status="discarded"), store=incidents).status == "discarded"


@pytest.mark.parametrize("final", ["resolved", "discarded"])
def test_final_states_cannot_change_any_more(incidents, register, final):
    created = register(status="in_progress")
    ir.update_incident_status(created.id, IncidentStatus(status=final), store=incidents)
    with pytest.raises(HTTPException) as exc:
        ir.update_incident_status(created.id, IncidentStatus(status="open"), store=incidents)
    assert exc.value.status_code == 400 and "final state" in exc.value.detail["message"]
    assert exc.value.detail["errors"][0]["field"] == "status"


def test_skipping_a_step_is_refused_and_the_status_is_unchanged(incidents, register):
    created = register()
    with pytest.raises(HTTPException) as exc:
        ir.update_incident_status(created.id, IncidentStatus(status="resolved"), store=incidents)
    assert exc.value.status_code == 400 and incidents.get(created.id).status == "open"


def test_update_status_for_an_unknown_incident_is_a_404_and_unknown_status_is_invalid(incidents):
    with pytest.raises(HTTPException) as exc:
        ir.update_incident_status(9999, IncidentStatus(status="in_progress"), store=incidents)
    assert exc.value.status_code == 404
    with pytest.raises(ValidationError):
        IncidentStatus(status="done")


# ---- lifecycle rule on its own
def test_check_transition_allows_and_refuses():
    check_transition("open", "in_progress")
    with pytest.raises(TransitionError):
        check_transition("resolved", "open")
