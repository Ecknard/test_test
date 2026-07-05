import pandas as pd
import numpy as np
import os

os.makedirs('output', exist_ok=True)

# Chargement de salaan_clean.csv : dtype=str pour preserver les codes,
# puis conversion explicite des colonnes numeriques
df = pd.read_csv('data/salaan_clean.csv', dtype=str)
for col in ['REVENU_num', 'SALETP_impute', 'VOLCOT_num']:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# Extraction depuis le code DIPLOME -> libelle
def niveau_diplome(code):
    MAP = {
        '1': 'CEP ou sans diplome',
        '2': 'BEPC/brevet des colleges',
        '3': 'CAP, BEP',
        '4': 'Bac general ou technologique',
        '5': 'Bac pro / BT',
        '6': 'Bac+2 (BTS, DUT)',
        '7': 'Bac+3 et plus',
    }
    return MAP.get(str(code).strip(), 'INCONNU')

df['LIBELLE_DIPLOME'] = df['DIPLOME'].apply(niveau_diplome)

# Indicateurs binaires
df['IS_CADRE'] = np.where(df['PCS'] == '3', 1, 0)
df['IS_SECTEUR_PRIVE'] = np.where(df['SECT'] == '1', 1, 0)
df['IS_TEMPS_PLEIN'] = np.where(df['VOLCOT_num'] >= 0.9, 1, 0)

# Tranche de revenu
bins = [0, 15_000, 25_000, 35_000, 60_000, 500_000]
labels = ['<15k', '15-25k', '25-35k', '35-60k', '>60k']
df['TRANCHE_REVENU'] = pd.cut(
    df['REVENU_num'],
    bins=bins, labels=labels, right=False
)

# Export
df.to_csv('output/ex1_feature_engineering.csv', index=False)
print(df[['PCS', 'DIPLOME', 'LIBELLE_DIPLOME', 'IS_CADRE',
          'IS_SECTEUR_PRIVE', 'IS_TEMPS_PLEIN', 'TRANCHE_REVENU']].head(10))
print(f"Ex1 OK -> {len(df)} lignes")
