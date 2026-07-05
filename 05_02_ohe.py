import pandas as pd

# Chargement (dtype=str pour ne pas casser les codes categoriels comme PCS, TPPRED, SECT)
df = pd.read_csv('output/ex1_feature_engineering.csv', dtype=str)

# -- OHE de PCS (reference = Ouvriers '6') --
df['PCS_cat'] = pd.Categorical(df['PCS'],
                                categories=["6", "5", "4", "3"])
ohe_pcs = pd.get_dummies(df['PCS_cat'], drop_first=True, dtype=int)
ohe_pcs.columns = ["is_Employes", "is_PI", "is_Cadres"]

# -- OHE de TPPRED (reference = Temps Complet 'C') --
df['TPPRED_cat'] = pd.Categorical(df['TPPRED'],
                                   categories=["C", "P"])
ohe_tppred = pd.get_dummies(df['TPPRED_cat'], drop_first=True, dtype=int)
ohe_tppred.columns = ["is_Partiel"]

# -- OHE de SECT (reference = Prive '1') --
df['SECT_cat'] = pd.Categorical(df['SECT'],
                                 categories=["1", "2"])
ohe_sect = pd.get_dummies(df['SECT_cat'], drop_first=True, dtype=int)
ohe_sect.columns = ["is_FP"]

# Concatenation des 3 blocs OHE au DataFrame
df = pd.concat([df, ohe_pcs, ohe_tppred, ohe_sect], axis=1)
df = df.drop(columns=['PCS_cat', 'TPPRED_cat', 'SECT_cat'], errors='ignore')

# Export
df.to_csv('output/ex2_ohe.csv', index=False)
print(df[['PCS', 'is_Cadres', 'is_PI', 'is_Employes',
          'TPPRED', 'is_Partiel', 'SECT', 'is_FP']].head(10).to_string())
print(f"Ex2 OK -> {len(df)} lignes, {len(df.columns)} colonnes")
