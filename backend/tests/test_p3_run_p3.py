"""Tests hors ligne du banc d'essai scripts/run_p3.py (lecture des questions, tableau Markdown)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_p3  # noqa: E402


def test_lire_questions(tmp_path):
    f = tmp_path / "q.txt"
    f.write_bytes("# commentaire\n\nQuel est l'accord de Millet ? || inactif, fin 30/06/2026\nTaux TVA RGE-FEN-01 ?\n"
                  "Où est l'été ?\n".encode("cp1252"))
    assert run_p3.lire_questions(f) == [
        ("Quel est l'accord de Millet ?", "inactif, fin 30/06/2026"),
        ("Taux TVA RGE-FEN-01 ?", ""), ("Où est l'été ?", "")]


def test_lire_questions_guillemets_chemin(tmp_path):
    f = tmp_path / "q.txt"
    f.write_text("Une question ?", encoding="utf-8")
    assert run_p3.lire_questions(f'"{f}"') == [("Une question ?", "")]


def test_poser_formate_sources():
    class S:
        def __init__(self, c, l, r): self.code, self.libelle, self.reference = c, l, r

    class R:
        trouve, reponse = True, "ok"
        sources = [S("RGE-FEN-01", "Fenêtres", "CGI Art. 278-0 bis A"), S("ACC-1", "Accord", None)]

    class A:
        def repondre(self, q): return R()

    rep, trouve, sources = run_p3.poser("q", A())
    assert (rep, trouve) == ("ok", True)
    assert sources == ["RGE-FEN-01 | Fenêtres | CGI Art. 278-0 bis A", "ACC-1 | Accord"]


def test_ecrire_markdown_echappe_les_barres(tmp_path):
    out = tmp_path / "docs" / "q.md"
    run_p3.ecrire_markdown(out, [("Q | pipe ?", "", "ligne1\nligne2", True, ["A | B"]),
                                 ("Hors périmètre ?", "refus", "refus", False, [])])
    t = out.read_text(encoding="utf-8")
    assert "Q \\| pipe ?" in t and "ligne1<br>ligne2" in t and "A \\| B" in t
    assert "| 2 | Hors périmètre ? | refus | refus | non | aucune |  |" in t
    assert "à compléter" in t and "Verdict" in t


def test_lire_questions_tableau_markdown(tmp_path):
    f = tmp_path / "q.md"
    f.write_text(
        "# titre\n| # | Question | Réponse attendue | Source attendue | Graphe OK ? |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| 1 | Quelle TVA ? | TVA 5,5 % | RGE-BAIE-02 / note_01.txt | | |\n"
        "| 2 | Autre ? | Non | FA5369 | | |\n", encoding="utf-8")
    assert run_p3.lire_questions(f) == [
        ("Quelle TVA ?", "TVA 5,5 % [source attendue : RGE-BAIE-02 / note_01.txt]"),
        ("Autre ?", "Non [source attendue : FA5369]")]
