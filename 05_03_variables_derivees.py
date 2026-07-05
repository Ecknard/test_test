import pandas as pd
import numpy as np

# Chargement et conversion des colonnes numeriques
df = pd.read_csv('output/ex2_ohe.csv', dtype=str)
for col in ['REVENU_num', 'SALETP_impute', 'VOLCOT_num']:
    df[col] = pd.to_numeric(df[col], errors='coerce')
df['IS_CADRE'] = pd.to_numeric(df['IS_CADRE'], errors='coerce')

SMIC_2022 = 18_655  # SMIC annuel brut 2022 (valeur approximative)

# -- 3a : Ratios et interaction --
df['RATIO_SMIC'] = (df['REVENU_num'] / SMIC_2022).round(2)

df['BONUS_APPARENT'] = df['REVENU_num'] - df['SALETP_impute'] * df['VOLCOT_num']

df['INTERACTION_CADRE_REV'] = df['REVENU_num'] * df['IS_CADRE']

df.to_csv('output/ex3a_ratios.csv', index=False)
print("Ex3a ratios OK")
print(df[['PCS', 'REVENU_num', 'RATIO_SMIC',
          'BONUS_APPARENT', 'INTERACTION_CADRE_REV']].head(10))

# -- 3b : Ecart intra-groupe (diff par REG x PCS) --
df_sorted = df.sort_values(by=['REG', 'PCS', 'REVENU_num'])

df_sorted['DELTA_INTRAGROUPE'] = df_sorted.groupby(['REG', 'PCS'])['REVENU_num'].diff()

df_sorted['DELTA_INTRAGROUPE'] = df_sorted['DELTA_INTRAGROUPE'].fillna('NA')

df_sorted.to_csv('output/ex3b_variations.csv', index=False)
print("\nEx3b variations OK")
print(df_sorted[['REG', 'PCS', 'REVENU_num', 'DELTA_INTRAGROUPE']].head(15))
