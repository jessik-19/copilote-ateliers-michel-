"""Tests P1 : lecture des devis dans PostgreSQL (la base est simulée)."""
from contextlib import contextmanager
from datetime import date
from decimal import Decimal

import psycopg

from app import db
from app.services import activite


class Colonne:
    def __init__(self, nom):
        self.name = nom


class FauxCurseur:
    """Renvoie deux devis, comme le ferait la requête SQL_DEVIS."""
    description = [Colonne(n) for n in ("numero", "client", "ville", "date_devis", "montant_ht",
                                        "taux_tva", "statut", "nb_relances", "remarque")]

    def execute(self, requete):
        pass

    def fetchall(self):
        return [("D2026-001", "Mme Pasquier", "Caen", date(2026, 1, 6), Decimal("1000.00"),
                 None, "signé", 0, None),
                ("D2026-002", "M. Rouxel", "Caen", date(2026, 11, 1), Decimal("500.00"),
                 None, "en attente", 1, None)]


def test_taux_transformation():
    assert activite.taux_transformation(30, 67) == Decimal("44.8")
    assert activite.taux_transformation(0, 0) == Decimal(0)


def test_kpis_lus_dans_la_base(monkeypatch):
    @contextmanager
    def faux():
        yield FauxCurseur()

    monkeypatch.setattr(db, "est_configuree", lambda: True)
    monkeypatch.setattr(db, "curseur", faux)
    kpis = activite.get_kpis()
    assert kpis.origine == "sql"
    assert kpis.devis_en_cours == 1
    assert kpis.ca_signe_ht == Decimal("1000.00")
    assert kpis.taux_transformation_pct == Decimal("50.0")
    assert activite.get_devis_sans_reponse(date(2026, 12, 14))[0]["numero"] == "D2026-002"


def test_base_injoignable_lit_le_csv(monkeypatch):
    @contextmanager
    def en_panne():
        raise psycopg.OperationalError("injoignable")
        yield

    monkeypatch.setattr(db, "est_configuree", lambda: True)
    monkeypatch.setattr(db, "curseur", en_panne)
    kpis = activite.get_kpis()
    assert kpis.origine == "csv"
    assert kpis.nb_devis == 95
