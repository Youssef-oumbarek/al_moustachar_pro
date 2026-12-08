"""Tests for the deterministic Moudawana inheritance engine."""

import importlib.util
from pathlib import Path

from agents.inheritance_agent.calculator import calculate_inheritance


def _shares_sum(res):
    return sum(s.share_ratio for s in res.heir_shares)


def _amounts_sum(res):
    return round(sum(s.net_amount_mad for s in res.heir_shares), 2)


def test_inheritance_case_from_video_demo():
    """Demo case: 100 MAD gross, 10 MAD debts, 1 wife, 3 sons, 2 daughters."""
    res = calculate_inheritance(
        deceased_gender="M",
        total_assets=100.0,
        debts=10.0,
        num_wives_married=1,
        num_wives_divorced=1,
        num_sons=3,
        num_daughters=2,
    )
    assert res.is_valid is True
    assert res.net_estate == 90.0
    assert res.problem_base == 8
    assert res.case_type_code == "equitable"

    wife = next(s for s in res.heir_shares if s.relation == "épouse")
    assert wife.net_amount_mad == 11.25
    assert _shares_sum(res) == 1.0
    assert _amounts_sum(res) == 90.0


def test_zero_or_negative_net_estate_is_invalid():
    """An empty estate cannot satisfy Σ parts = 1."""
    res = calculate_inheritance(deceased_gender="M", total_assets=50.0, debts=60.0)
    assert res.net_estate == 0.0
    assert res.heir_shares == []
    assert res.is_valid is False


def test_father_receives_full_residue_without_descendants():
    """No children and no other heir: the father takes 100% as ta'asib."""
    res = calculate_inheritance(
        deceased_gender="M", total_assets=100_000.0, has_father=True
    )
    assert res.is_valid is True
    assert res.case_type_code == "equitable"
    assert len(res.heir_shares) == 1
    father = res.heir_shares[0]
    assert father.relation == "père"
    assert father.share_ratio == 1.0
    assert father.net_amount_mad == 100_000.0
    assert _shares_sum(res) == 1.0


def test_father_is_residuary_with_wife_and_parents():
    """Father receives the whole residue after fixed shares (no descendants)."""
    res = calculate_inheritance(
        deceased_gender="M",
        total_assets=240_000.0,
        num_wives_married=1,
        has_father=True,
        has_mother=True,
    )
    ratios = {s.relation: s.share_ratio for s in res.heir_shares}
    assert ratios["épouse"] == 0.25
    assert ratios["mère"] == 1 / 3
    assert abs(ratios["père"] - 5 / 12) < 1e-9
    assert _shares_sum(res) == 1.0
    assert _amounts_sum(res) == 240_000.0


def test_female_deceased_has_no_husband_by_default():
    """A husband must never be invented for a deceased woman."""
    res = calculate_inheritance(
        deceased_gender="F", total_assets=100_000.0, has_father=True
    )
    assert all(s.relation != "époux" for s in res.heir_shares)
    assert res.heir_shares[0].relation == "père"
    assert res.heir_shares[0].share_ratio == 1.0
    assert res.is_valid is True


def test_explicit_husband_gets_fard_share():
    """With an explicit husband, he gets 1/2 without children, 1/4 with them."""
    without_children = calculate_inheritance(
        deceased_gender="F",
        total_assets=100_000.0,
        has_surviving_husband=True,
        has_father=True,
    )
    husband = next(s for s in without_children.heir_shares if s.relation == "époux")
    father = next(s for s in without_children.heir_shares if s.relation == "père")
    assert husband.share_ratio == 0.5
    assert father.share_ratio == 0.5
    assert _shares_sum(without_children) == 1.0

    with_child = calculate_inheritance(
        deceased_gender="F",
        total_assets=100_000.0,
        has_surviving_husband=True,
        num_sons=1,
    )
    ratios = {s.relation: s.share_ratio for s in with_child.heir_shares}
    assert ratios["époux"] == 0.25
    assert ratios["fils"] == 0.75
    assert _shares_sum(with_child) == 1.0


def test_father_fard_plus_residue_with_daughters_only():
    """With daughters but no sons, the father gets 1/6 + the whole residue."""
    res = calculate_inheritance(
        deceased_gender="M",
        total_assets=240_000.0,
        num_daughters=1,
        has_father=True,
        has_mother=True,
    )
    ratios = {s.relation: s.share_ratio for s in res.heir_shares}
    assert ratios["fille"] == 0.5
    assert ratios["mère"] == 1 / 6
    assert abs(ratios["père"] - 1 / 3) < 1e-9
    assert res.case_type_code == "equitable"
    assert _shares_sum(res) == 1.0
    assert _amounts_sum(res) == 240_000.0


def test_awl_reduces_shares_when_fixed_sum_exceeds_estate():
    """Wife 1/8 + 2 daughters 2/3 + father 1/6 + mother 1/6 = 9/8 → awl."""
    res = calculate_inheritance(
        deceased_gender="M",
        total_assets=270_000.0,
        num_wives_married=1,
        num_daughters=2,
        has_father=True,
        has_mother=True,
    )
    assert res.case_type_code == "awl"
    assert res.case_type == "awl"
    assert res.problem_base == 27
    assert res.is_valid is True
    assert _shares_sum(res) == 1.0
    assert _amounts_sum(res) == 270_000.0


def test_radd_returns_residue_when_no_residuary_heir():
    """Husband 1/2 + mother 1/3 → the 1/6 residue returns to the mother."""
    res = calculate_inheritance(
        deceased_gender="F",
        total_assets=120_000.0,
        has_surviving_husband=True,
        has_mother=True,
    )
    assert res.case_type_code == "radd"
    ratios = {s.relation: s.share_ratio for s in res.heir_shares}
    assert ratios["époux"] == 0.5
    assert ratios["mère"] == 0.5
    assert res.is_valid is True
    assert _shares_sum(res) == 1.0
    assert _amounts_sum(res) == 120_000.0


def test_no_heir_is_an_invalid_result():
    res = calculate_inheritance(deceased_gender="M", total_assets=10_000.0)
    assert res.heir_shares == []
    assert res.is_valid is False
    assert res.validation_message is not None


def test_bilingual_labels_case_type_and_utf8():
    fr = calculate_inheritance(
        deceased_gender="F", total_assets=1000.0, has_surviving_husband=True
    )
    ar = calculate_inheritance(
        deceased_gender="F",
        total_assets=1000.0,
        has_surviving_husband=True,
        language="ar",
    )
    assert fr.language == "fr"
    assert ar.language == "ar"
    assert fr.case_type in {"équitable", "awl", "radd"}
    assert ar.case_type in {"عدل", "عول", "رد"}
    assert ar.case_type_code == fr.case_type_code
    assert ar.heir_shares[0].heir_title == "الزوج"
    assert all("ال" in (s.notes or "") for s in ar.heir_shares)
    # No mojibake: the Arabic payload round-trips through UTF-8.
    assert "الزوج".encode("utf-8").decode("utf-8") == "الزوج"
    assert ar.disclaimer.encode("utf-8").decode("utf-8") == ar.disclaimer


def test_api_exposes_explicit_husband_flag_and_language():
    """FastAPI layer forwards the new explicit flag and language parameter."""
    spec = importlib.util.spec_from_file_location(
        "inheritance_route_test",
        Path(__file__).resolve().parents[1] / "backend" / "routes" / "inheritance.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    payload = module.InheritanceRequest(
        deceased_gender="F", total_assets=10_000.0, language="ar"
    )
    assert payload.has_surviving_husband is False
    result = module.calculate_estate_distribution(payload)
    assert result.language == "ar"
    assert all(s.relation != "époux" for s in result.heir_shares)
    assert result.is_valid is False
