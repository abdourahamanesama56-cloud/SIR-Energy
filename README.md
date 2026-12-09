# SIR Energy Intelligence : prototype universitaire

Prototype du projet pilote Équipe 2 « Gestion intelligente de la consommation énergétique » (SIR).
**Toutes les données sont fictives** : elles ne viennent pas des installations de la SIR.

## Lancer le prototype
```bash
pip install -r requirements.txt     # Python 3.10 ou plus
streamlit run app.py                # s'ouvre sur http://localhost:8501
```
La base `data/sir_energy.db` est fournie. Le bouton « Régénérer les données » (barre latérale) la reconstruit
(≈ 30 s : données, Random Forest, Isolation Forest, Prophet). Si Prophet ne s'installe pas (fréquent sous Windows),
l'application bascule seule sur un profil saisonnier et reste utilisable.

## Contenu
| Fichier | Rôle |
|---|---|
| `core.py` | Données synthétiques (17 équipements, 60 jours), SQLite, modèles, calcul de rentabilité |
| `app.py` | Interface Streamlit en 7 pages |
| `tests/test_core.py` | Contrôle : 17 équipements, chiffres du livrable (37 M FCFA, 22,7 mois), 3 anomalies retrouvées |

## Les 7 pages
Tableau de bord (style template clair : bannière, cartes à deux compteurs, graphique en aires, tableau filtrable) · Surveillance des équipements · Détection d'anomalies (sensibilité réglable) · Prévisions (Prophet, 72 h) ·
Recommandations (validation humaine : confirmer ou rejeter) · Analyse économique (3 scénarios, VAN) · Rapports (KPI du pilote, export).

## Chaîne de traitement
Données synthétiques → SQLite → Random Forest (consommation attendue) → Isolation Forest (anomalies) →
Prophet (prévisions) → règles de recommandation → validation humaine → rapport.

## Chiffres repris du livrable corrigé
Assiette 1 500 M FCFA/an · CAPEX 70 M FCFA · OPEX 8 M FCFA/an · scénarios 3 % / 5 % / 8 % →
gain net 37 / 67 / 112 M FCFA/an, retour 22,7 / 12,5 / 7,5 mois.

## Hypothèses propres au prototype (absentes du livrable, à confirmer)
- Taux d'actualisation de la VAN : 10 % ; horizon : 5 ans.
- Tarif moyen (≈ 75 FCFA/kWh éq.) calibré pour retrouver l'assiette de 1 500 M FCFA/an.
- Facteur d'émission CO₂ : 0,40 kg/kWh éq. (valeur de démonstration).
- Anomalies injectées : compresseur C-02 (+18 %), motopompe MP-03 (+12 %), chaudière CH-01 (−4 points de rendement).
