"""Contrôles rapides : python -m pytest -q  (ou python tests/test_core.py)."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import core


def test_equipements():
    assert len(core.EQUIP) == 17
    assert core.EQUIP.type.value_counts().to_dict() == {
        "TGBT": 4, "Motopompe": 4, "Chaudière": 2, "Transformateur": 2, "Compresseur": 3, "Tour aéroréfrigérante": 2}


def test_economie_conforme_au_livrable():
    p, m, h = (core.economie(g) for g in (0.03, 0.05, 0.08))
    assert (p["brut"], p["net"], round(p["payback_mois"], 1)) == (45.0, 37.0, 22.7)
    assert (m["net"], round(m["payback_mois"], 1)) == (67.0, 12.5)
    assert (h["net"], round(h["payback_mois"], 1)) == (112.0, 7.5)


def test_detection_des_trois_anomalies(tmp_path):
    meta = core.build(db_path=tmp_path / "t.db", log=lambda *_: None)
    D = core.load(tmp_path / "t.db")
    assert set(D["alertes"].equip) == {"C-02", "MP-03", "CH-01"}
    assert meta["rappel"] == 1.0 and meta["precision"] == 1.0
    assert abs(meta["tarif"] * meta["base_kwh_h"] * 8760 / 1e6 - core.ASSIETTE_MFCFA) < 1.0


if __name__ == "__main__":
    import tempfile
    test_equipements(); test_economie_conforme_au_livrable()
    test_detection_des_trois_anomalies(pathlib.Path(tempfile.mkdtemp()))
    print("OK")
