"""Tests du nettoyage : python -m pytest scripts"""
from datetime import date, datetime

import pytest

from clean_data import (normalize_amount, normalize_client, normalize_date, normalize_jour,
                        normalize_numero, normalize_relances, normalize_status, normalize_tva,
                        parse_nombre_fr)


@pytest.mark.parametrize("brut, propre", [
    ("D2026-001", "D2026-001"), ("D2", "D2026-002"), ("2026/7", "D2026-007"), (None, None)])
def test_numero(brut, propre):
    assert normalize_numero(brut) == propre


@pytest.mark.parametrize("brut, propre", [
    (datetime(2026, 11, 28), date(2026, 11, 28)),
    ("11/10", date(2026, 10, 11)),
    ("17-10-26", date(2026, 10, 17)),
    ("17/02/2026", date(2026, 2, 17)),
    ("31/02", None), ("n'importe quoi", None), (None, None)])
def test_date(brut, propre):
    assert normalize_date(brut) == propre


@pytest.mark.parametrize("brut, propre", [
    (7920, 7920.0), ("2910", 2910.0), ("8 330€", 8330.0), ("8600 €", 8600.0),
    ("1 470,00 €", 1470.0), ("abc", None), (None, None)])
def test_montant(brut, propre):
    assert normalize_amount(brut) == propre


@pytest.mark.parametrize("brut, propre", [
    ("5,5 RGE", 5.5), ("5.5%", 5.5), ("10%", 10.0), ("10", 10.0), ("20", 20.0), ("?", None), (None, None)])
def test_tva(brut, propre):
    assert normalize_tva(brut) == propre


@pytest.mark.parametrize("brut, propre", [
    ("SIGNE", "signé"), ("signé", "signé"), ("ok", "signé"), ("envoyé", "en attente"),
    ("relancé 2x", "en attente"), ("en attente", "en attente"), ("perdu", "perdu"),
    ("à refaire", "à refaire"), (None, "inconnu"), ("???", "inconnu")])
def test_statut(brut, propre):
    assert normalize_status(brut) == propre


@pytest.mark.parametrize("brut, propre", [("2", 2), ("oui", 1), ("x", 1), (None, 0)])
def test_relances(brut, propre):
    assert normalize_relances(brut) == propre


@pytest.mark.parametrize("brut, propre", [
    ("MME PASQUIER", "Mme Pasquier"), ("MME BERTRAND-LEMOINE", "Mme Bertrand-Lemoine"),
    ("M. DROUET", "M. Drouet"), ("SCI Les Tilleuls", "SCI Les Tilleuls"), ("Mme Nguyen", "Mme Nguyen")])
def test_client(brut, propre):
    assert normalize_client(brut) == propre


@pytest.mark.parametrize("brut, propre", [("lun", "lundi"), ("Mardi", "mardi"), ("ven", "vendredi")])
def test_jour(brut, propre):
    assert normalize_jour(brut) == propre


def test_nombre_fr():
    assert parse_nombre_fr("2,5 h") == 2.5
    assert parse_nombre_fr("420,00 €") == 420.0
