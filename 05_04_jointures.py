import pandas as pd
import sqlite3

# Chargement et conversion de REVENU_num
df = pd.read_csv('output/ex3a_ratios.csv', dtype=str)
df['REVENU_num'] = pd.to_numeric(df['REVENU_num'], errors='coerce')

# -- Lookup 1 : seuils salariaux CSV --
seuils = pd.read_csv('data/ref_seuils.csv', dtype={'code_insee': str})
seuils['seuil_bas'] = pd.to_numeric(seuils['seuil_bas'], errors='coerce')
seuils['seuil_hauts'] = pd.to_numeric(seuils['seuil_hauts'], errors='coerce')

# Merge left df + seuils sur REG = code_insee
df = pd.merge(df, seuils, left_on='REG', right_on='code_insee', how='left')

# IS_BAS_REVENU : 1 si REVENU_num < seuil_bas
df['IS_BAS_REVENU'] = (df['REVENU_num'] < df['seuil_bas']).astype(int)
# IS_HAUTS_REVENUS : 1 si REVENU_num > seuil_hauts
df['IS_HAUTS_REVENUS'] = (df['REVENU_num'] > df['seuil_hauts']).astype(int)

print(f"Apres lookup seuils : {df[['IS_BAS_REVENU','IS_HAUTS_REVENUS']].sum().to_dict()}")

# -- Lookup 2 : dimension region SQLite --
conn = sqlite3.connect('data/dim_region.db')
dim_reg = pd.read_sql(
    "SELECT code_insee, libelle, pib_par_hab, taux_chomage "
    "FROM dim_region WHERE is_current = 1",
    conn
)
conn.close()

# Merge left sur REG = code_insee pour ajouter libelle, pib_par_hab, taux_chomage
df = pd.merge(df, dim_reg, left_on='REG', right_on='code_insee',
              how='left', suffixes=('', '_reg'))

# RATIO_PIB = REVENU_num / pib_par_hab, arrondi a 3 decimales
df['pib_par_hab'] = pd.to_numeric(df['pib_par_hab'], errors='coerce')
df['RATIO_PIB'] = (df['REVENU_num'] / df['pib_par_hab']).round(3)

# Export
df.to_csv('output/ex4_jointures.csv', index=False)
print(df[['REG', 'libelle', 'REVENU_num', 'IS_BAS_REVENU',
          'IS_HAUTS_REVENUS', 'pib_par_hab', 'taux_chomage', 'RATIO_PIB']].head(10))
print(f"Ex4 OK -> {len(df)} lignes")
