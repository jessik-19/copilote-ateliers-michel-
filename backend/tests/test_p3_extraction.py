"""Tests P3-02 (hors ligne) : le LLM est simulé, on vérifie ce que le CODE garantit.

La qualité réelle du LLM est vérifiée avec scripts/check_extraction_live.py
(les 4 notes de data/raw/05-Notes-de-chantier comparées à tests/data/extraction_attendu.json).
Les textes des notes ci-dessous sont les 4 notes fictives du projet ; le catalogue est un catalogue de test.
"""
import json
from pathlib import Path

import pytest

from app.ia import agent as agent_mod
from app.ia import extraction as ex
from app.ia.agent import LLMError
from app.ia.prompts import load_prompt

ATTENDU = json.loads((Path(__file__).parent / "data" / "extraction_attendu.json").read_text(encoding="utf-8"))

NOTES = {
    "note_01": "visite Gaudin 14/10\nsalon : baie 240 alu RAL 7016 (anthracite) remplace ancienne bois, dépose ok\n"
               "cuisine fenetre 2v pvc blanc 115x125 env.\nmaison 1978 -> tva réduite normalement\n"
               "3 VR élec, motorisation somfy demandée\nattention accès jardin étroit, prévoir 2 pers",
    "note_02": "Pasquier - appart 3e étage SANS ascenseur !!\n4 fenêtres pvc 2v, dont 1 cintrée (?? demander kpro)\n"
               "veut tout pour fin janvier\nbudget max 6000 dit-elle",
    "note_03": "SCI Tilleuls : 6 logements, 12 fen alu 1v + 6 PE\nlocal commercial au RDC -> TVA 20 sur cette partie ?\n"
               "facturer en 2 fois\ncontact syndic M. ??? numéro perdu",
    "note_04": 'Rouxel mémo vocal transcrit :\n"donc euh la porte d\'entrée en alu gris comme chez le voisin, et puis les '
               'volets battants en bois, il veut garder le bois, et euh pour la cuisine on verra plus tard"',
}

CATALOGUE = ex.Catalogue([ex.Produit(r, d) for r, d in [
    ("KL-FEN-ALU-01", "Fenêtre alu 2 vantaux"), ("KL-BAIE-ALU-02", "Baie vitrée alu 215 cm"),
    ("KL-PORTE-ALU-03", "Porte d'entrée alu"), ("PVC-FEN-CONF-04", "Fenêtre PVC 2 vantaux"),
    ("PVC-PORTE-FEN-05", "Porte-fenêtre PVC"), ("BOIS-FEN-CHENE-06", "Fenêtre bois chêne"),
    ("VR-ELEC-SOMFY-09", "Volet roulant électrique Somfy")]])
CLIENTS = ["M. et Mme Gaudin", "Mme Pasquier", "SCI Les Tilleuls", "M. Rouxel"]

# Ce qu'un LLM correct renvoie pour chaque note (sortie brute, avant validation par le code)
BRUT = {
    "note_01": {"client": "Gaudin", "annee_construction": 1978, "age_logement_ans": None, "usage": "logement",
                "etage": 0, "ascenseur": None, "hyper_centre": None, "date_visite": "14/10", "ville_chantier": None,
                "lignes": [{"ref_produit": "KL-BAIE-ALU-02", "quantite": 1, "depose_totale": True, "description": None},
                           {"ref_produit": "PVC-FEN-CONF-04", "quantite": 1, "depose_totale": None, "description": None},
                           {"ref_produit": "VR-ELEC-SOMFY-09", "quantite": 3, "depose_totale": None, "description": None}],
                "informations_manquantes": ["dépose totale pour la fenêtre de cuisine"],
                "remarques": "tva réduite normalement (indice de Bruno), RAL 7016, prévoir 2 personnes"},
    "note_02": {"client": "Pasquier", "annee_construction": None, "age_logement_ans": None, "usage": "logement",
                "etage": 3, "ascenseur": False, "hyper_centre": None, "date_visite": None, "ville_chantier": None,
                "lignes": [{"ref_produit": "PVC-FEN-CONF-04", "quantite": 3, "depose_totale": None, "description": None},
                           {"ref_produit": None, "quantite": 1, "depose_totale": None,
                            "description": "fenêtre PVC 2 vantaux cintrée, hors catalogue"}],
                "informations_manquantes": ["dépose totale ou pose en rénovation"],
                "remarques": "veut tout pour fin janvier, budget max 6000"},
    "note_03": {"client": "SCI Tilleuls", "annee_construction": None, "age_logement_ans": None, "usage": "mixte",
                "etage": None, "ascenseur": None, "hyper_centre": None, "date_visite": None, "ville_chantier": None,
                "lignes": [{"ref_produit": None, "quantite": 12, "depose_totale": None,
                            "description": "fenêtre alu 1 vantail, hors catalogue"},
                           {"ref_produit": None, "quantite": 6, "depose_totale": None,
                            "description": "porte-fenêtre, matériau non précisé"}],
                "informations_manquantes": ["coordonnées du syndic"],
                "remarques": "6 logements + local commercial au RDC, facturer en 2 fois"},
    "note_04": {"client": "Rouxel", "annee_construction": None, "age_logement_ans": None, "usage": "logement",
                "etage": None, "ascenseur": None, "hyper_centre": None, "date_visite": None, "ville_chantier": None,
                "lignes": [{"ref_produit": "KL-PORTE-ALU-03", "quantite": 1, "depose_totale": None, "description": None}],
                "informations_manquantes": ["volets battants bois : garder les anciens ?"],
                "remarques": "cuisine reportée à plus tard, ne pas la chiffrer"},
}


class FakeAgent:
    def __init__(self, sortie, exc=None):
        self.sortie, self.exc, self.vu = sortie, exc, None

    def extract(self, note, texte_catalogue):
        self.vu = (note, texte_catalogue)
        if self.exc:
            raise self.exc
        return self.sortie if isinstance(self.sortie, str) else json.dumps(self.sortie)


def extracteur(sortie, exc=None, clients=CLIENTS):
    return ex.Extracteur(FakeAgent(sortie, exc), CATALOGUE, clients)


def champs(f):
    return {k: f[k] for k in ("client", "age_logement_ans", "usage", "etage", "ascenseur", "hyper_centre")}


def lignes(f):
    return [(l["ref_produit"], l["quantite"], l["depose_totale"]) for l in f["lignes"]]


# ---------- les 4 notes d'Ange Muriel : champs structurés identiques à la vérité de terrain ----------
@pytest.mark.parametrize("cle", sorted(NOTES))
def test_vrai_terrain_champs_et_lignes(cle):
    fiche = extracteur(BRUT[cle]).extraire(NOTES[cle])
    att = ATTENDU[cle]
    assert champs(fiche) == {k: att[k] for k in champs(fiche)}
    assert lignes(fiche) == [(l["ref_produit"], l["quantite"], l["depose_totale"]) for l in att["lignes"]]
    assert fiche["statut"] == "a_valider"


def test_age_calcule_par_le_code():
    f = extracteur(BRUT["note_01"]).extraire(NOTES["note_01"])
    assert f["age_logement_ans"] == 2026 - 1978 == 48
    assert f["date_visite"] == "14/10"


def test_informations_manquantes_completees_par_le_code():
    f = extracteur(BRUT["note_02"]).extraire(NOTES["note_02"])
    txt = " | ".join(f["informations_manquantes"]).lower()
    for mot in ("âge", "hyper-centre", "ville", "dépose totale ou pose en rénovation", "cintrée"):
        assert mot in txt


# ---------- garde-fous : rien d'inventé ----------
def test_client_invente_rejete():
    brut = dict(BRUT["note_04"], client="Dupont")
    note = NOTES["note_04"].replace("Rouxel", "mémo")  # aucun client connu dans la note
    f = extracteur(brut).extraire(note)
    assert f["client"] is None and "nom du client" in f["informations_manquantes"]


def test_annee_absente_de_la_note_rejetee():
    f = extracteur(dict(BRUT["note_04"], annee_construction=1990)).extraire(NOTES["note_04"])
    assert f["age_logement_ans"] is None


def test_age_explicite_garde_seulement_si_ecrit():
    note = "Martin, logement de 12 ans, 2 fen pvc 2v"
    brut = dict(BRUT["note_04"], client="Martin", age_logement_ans=12)
    assert extracteur(brut).extraire(note)["age_logement_ans"] == 12
    assert extracteur(dict(brut, age_logement_ans=30)).extraire(note)["age_logement_ans"] is None


def test_reference_inconnue_remplacee_par_null_et_description():
    brut = dict(BRUT["note_04"], lignes=[{"ref_produit": "XX-INVENTE-99", "quantite": 2,
                                          "depose_totale": None, "description": None}])
    f = extracteur(brut).extraire(NOTES["note_04"])
    assert f["lignes"][0]["ref_produit"] is None and f["lignes"][0]["description"]
    assert any("XX-INVENTE-99" in i for i in f["informations_manquantes"])


@pytest.mark.parametrize("q", [0, -1, 101, "abc", None, True, 2.5])
def test_quantite_invalide_devient_null(q):
    brut = dict(BRUT["note_04"], lignes=[{"ref_produit": "KL-PORTE-ALU-03", "quantite": q,
                                          "depose_totale": None, "description": None}])
    f = extracteur(brut).extraire(NOTES["note_04"])
    assert f["lignes"][0]["quantite"] is None
    assert any("quantité non précisée" in i for i in f["informations_manquantes"])


def test_booleens_stricts():
    brut = dict(BRUT["note_02"], ascenseur="non", hyper_centre="true")
    f = extracteur(brut).extraire(NOTES["note_02"])
    assert f["ascenseur"] is None and f["hyper_centre"] is None


def test_usage_invalide_null():
    f = extracteur(dict(BRUT["note_04"], usage="industriel")).extraire(NOTES["note_04"])
    assert f["usage"] is None


def test_date_et_ville_absentes_de_la_note_rejetees():
    f = extracteur(dict(BRUT["note_04"], date_visite="01/01", ville_chantier="Angers")).extraire(NOTES["note_04"])
    assert f["date_visite"] is None and f["ville_chantier"] is None


def test_ligne_vide_ignoree_et_description_retiree_si_ref():
    brut = dict(BRUT["note_04"], lignes=[
        {"ref_produit": None, "quantite": 1, "depose_totale": None, "description": None},
        {"ref_produit": "KL-PORTE-ALU-03", "quantite": 1, "depose_totale": None, "description": "porte"}])
    f = extracteur(brut).extraire(NOTES["note_04"])
    assert len(f["lignes"]) == 1 and "description" not in f["lignes"][0]


# ---------- client ramené à la base ----------
def test_client_hors_base_garde_avec_alerte():
    f = extracteur(BRUT["note_04"], clients=["M. et Mme Gaudin"]).extraire(NOTES["note_04"])
    assert f["client"] == "Rouxel" and any("absent de la base" in i for i in f["informations_manquantes"])


def test_client_ambigu():
    f = extracteur(BRUT["note_04"], clients=["M. Rouxel", "Mme Rouxel"]).extraire(NOTES["note_04"])
    assert f["client"] == "Rouxel" and any("ambigu" in i for i in f["informations_manquantes"])


def test_sans_liste_de_clients_nom_tel_quel():
    assert extracteur(BRUT["note_04"], clients=()).extraire(NOTES["note_04"])["client"] == "Rouxel"


# ---------- sortie du LLM ----------
def test_json_dans_bloc_code_ou_entoure_de_texte():
    brut = json.dumps(BRUT["note_04"])
    for sortie in (f"```json\n{brut}\n```", f"Voici la fiche :\n{brut}\nBonne journée"):
        assert extracteur(sortie).extraire(NOTES["note_04"])["client"] == "M. Rouxel"


@pytest.mark.parametrize("sortie", ["", "pas de json", "{cassé", "[1, 2]"])
def test_json_invalide(sortie):
    with pytest.raises(ex.ExtractionError) as e:
        extracteur(sortie).extraire(NOTES["note_04"])
    assert e.value.code == "INVALID_LLM_OUTPUT"


@pytest.mark.parametrize("exc", [LLMError("HTTP 401"), OSError("x"), ValueError("x"), KeyError("x")])
def test_panne_llm(exc):
    with pytest.raises(ex.ExtractionError) as e:
        extracteur("", exc=exc).extraire(NOTES["note_04"])
    assert e.value.code == "LLM_UNAVAILABLE" and "401" not in str(e.value)


@pytest.mark.parametrize("note,code", [("", "EMPTY_NOTE"), ("   ", "EMPTY_NOTE"), (None, "EMPTY_NOTE"),
                                       (42, "EMPTY_NOTE"), ("x" * 5001, "NOTE_TOO_LONG")])
def test_note_invalide_sans_appel_llm(note, code):
    agent = FakeAgent(BRUT["note_04"])
    with pytest.raises(ex.ExtractionError) as e:
        ex.Extracteur(agent, CATALOGUE).extraire(note)
    assert e.value.code == code and agent.vu is None


def test_catalogue_vide():
    with pytest.raises(ex.ExtractionError) as e:
        ex.Extracteur(FakeAgent({}), ex.Catalogue([])).extraire("note")
    assert e.value.code == "CATALOG_EMPTY"


def test_la_note_et_le_catalogue_sont_transmis_au_llm():
    agent = FakeAgent(BRUT["note_04"])
    ex.Extracteur(agent, CATALOGUE, CLIENTS).extraire(NOTES["note_04"])
    note, cat = agent.vu
    assert note == NOTES["note_04"] and "KL-PORTE-ALU-03" in cat


# ---------- catalogue Neo4j ----------
def test_catalogue_depuis_neo4j_alias_nuls_et_doublons():
    class C:
        def run(self, statement, parameters=None):
            return [{"ref_produit": "A-1", "designation": "d", "alias": ["A 1", "A-1 bis"], "categorie": "Fenêtres Alu",
                     "fournisseur": "K-Line"},
                    {"ref_produit": "A-1", "designation": "d", "alias": None, "categorie": "Autre", "fournisseur": None},
                    {"ref_produit": "B-2", "designation": "e", "alias": None, "categorie": None, "fournisseur": None},
                    {"ref_produit": None}]
    cat = ex.Catalogue.depuis_neo4j(C())
    assert cat.refs == {"A-1", "B-2"}
    assert "alias : A 1, A-1 bis" in cat.texte() and "fournisseur : K-Line" in cat.texte()


# ---------- agent et prompt ----------
def test_prompt_extraction_procedural_et_hors_du_code():
    p = load_prompt("extraction_notes")
    for mot in ("PROCÉDURE", "RÈGLE D'OR", "null", "informations_manquantes", "hyper_centre", "ne la décide jamais"):
        assert mot in p
    source = (Path(ex.__file__)).read_text(encoding="utf-8")
    assert "RÈGLE D'OR" not in source


def test_agent_extraction_temperature_zero(monkeypatch):
    vu = {}

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps({"choices": [{"message": {"content": "{}"}}]}).encode()

    def fake(req, timeout=None):
        vu["body"] = json.loads(req.data.decode("utf-8"))
        return Resp()

    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(agent_mod, "urlopen", fake)
    ex.ExtractionAgent().extract("note", "A-1 | d")
    b = vu["body"]
    assert b["temperature"] == 0 and b["max_tokens"] == 2000
    assert b["messages"][0]["content"] == load_prompt("extraction_notes")
    assert b["messages"][1]["content"] == "CATALOGUE :\nA-1 | d\n\nNOTE :\nnote"


# ---------- vers /quotes/preview ----------
def test_to_quote_request_note_01_prete():
    f = extracteur(BRUT["note_01"]).extraire(NOTES["note_01"])
    r = ex.to_quote_request(f)
    assert r["pret"] and r["bloquants"] == []
    ch = r["requete"]["chantier"]
    assert ch == {"client": "M. et Mme Gaudin", "age_logement_ans": 48, "usage": "logement", "etage": 0,
                  "ascenseur": False, "hyper_centre": False}
    assert r["requete"]["lignes"][0] == {"ref_produit": "KL-BAIE-ALU-02", "quantite": 1, "depose_totale": True}
    assert any("ascenseur" in a for a in r["a_confirmer"]) and any("hyper-centre" in a for a in r["a_confirmer"])


def test_to_quote_request_note_02_bloquee_age_et_ligne_hors_catalogue():
    r = ex.to_quote_request(extracteur(BRUT["note_02"]).extraire(NOTES["note_02"]))
    assert not r["pret"] and r["requete"] is None and "âge du logement" in r["bloquants"]
    assert any("cintrée" in x for x in r["lignes_exclues"])


def test_to_quote_request_usage_mixte_bloque():
    r = ex.to_quote_request(extracteur(BRUT["note_03"]).extraire(NOTES["note_03"]))
    assert not r["pret"]
    assert any("mixte" in b for b in r["bloquants"]) and "aucune ligne chiffrable" in r["bloquants"]


def test_to_quote_request_note_04_bloquee_age():
    r = ex.to_quote_request(extracteur(BRUT["note_04"]).extraire(NOTES["note_04"]))
    assert not r["pret"] and r["bloquants"] == ["âge du logement"]


# ---------- garde-fous ajoutés après les essais en live (le LLM varie d'un essai à l'autre)
def _brut(**kw):
    base = {"client": None, "annee_construction": None, "age_logement_ans": None, "usage": "logement",
            "etage": None, "ascenseur": None, "hyper_centre": None, "date_visite": None, "ville_chantier": None,
            "lignes": [], "informations_manquantes": [], "remarques": None}
    base.update(kw)
    return base


def test_maison_vaut_etage_zero_meme_si_le_llm_oublie():
    f = ex.normaliser(_brut(), NOTES["note_01"], CATALOGUE, CLIENTS)
    assert f["etage"] == 0
    f = ex.normaliser(_brut(), "appart 2e étage, maison voisine", CATALOGUE, CLIENTS)
    assert f["etage"] is None  # un étage est écrit : pas de supposition


def test_client_oublie_par_le_llm_retrouve_dans_la_base():
    f = ex.normaliser(_brut(client=None), NOTES["note_04"], CATALOGUE, CLIENTS)
    assert f["client"] == "M. Rouxel"


def test_client_oublie_mais_ambigu_reste_vide():
    f = ex.normaliser(_brut(client=None), "visite Gaudin 14/10", CATALOGUE, ["M. Gaudin", "M. et Mme Gaudin"])
    assert f["client"] is None


def test_volets_a_garder_ne_sont_pas_une_ligne():
    brut = _brut(lignes=[
        {"ref_produit": "KL-PORTE-ALU-03", "quantite": 1, "depose_totale": None, "description": None},
        {"ref_produit": None, "quantite": None, "depose_totale": None, "description": "volet battant en bois"}])
    f = ex.normaliser(brut, NOTES["note_04"], CATALOGUE, CLIENTS)
    assert [l["ref_produit"] for l in f["lignes"]] == ["KL-PORTE-ALU-03"]
    assert any("à conserver" in i and "volet battant" in i for i in f["informations_manquantes"])


def test_ligne_sans_quantite_non_conservee_reste_une_ligne():
    brut = _brut(lignes=[{"ref_produit": None, "quantite": None, "depose_totale": None,
                          "description": "volet battant en bois"}])
    f = ex.normaliser(brut, "mémo : refaire les volets battants en bois", CATALOGUE, CLIENTS)
    assert len(f["lignes"]) == 1


def test_prompt_exige_le_materiau_pour_l_exception():
    assert "matériau doit être écrit dans la note" in load_prompt("extraction_notes")
