import pandas as pd
import sqlite3, os

os.makedirs('data', exist_ok=True)
os.makedirs('output', exist_ok=True)

# --- Verification de l'entree Lab 3 ---
COLS_ATTENDUES = ['SEXE','AGE','PCS','REVENU_num','SALETP_impute',
                  'VOLCOT_num','DIPLOME','TPPRED','SECT','REG']
df = pd.read_csv('data/salaan_clean.csv', dtype=str, nrows=5)
manquantes = [c for c in COLS_ATTENDUES if c not in df.columns]
if manquantes:
    raise ValueError(f"Colonnes manquantes dans salaan_clean.csv : {manquantes}")
print(f"salaan_clean.csv : colonnes OK -> {list(df.columns)}")

# --- Referentiel seuils salariaux regionaux ---
ref_seuils = pd.DataFrame([
    {'code_insee':'11','seuil_bas':18000,'seuil_hauts':55000},
    {'code_insee':'24','seuil_bas':16000,'seuil_hauts':42000},
    {'code_insee':'27','seuil_bas':15500,'seuil_hauts':40000},
    {'code_insee':'28','seuil_bas':16000,'seuil_hauts':41000},
    {'code_insee':'32','seuil_bas':15500,'seuil_hauts':40000},
    {'code_insee':'44','seuil_bas':16500,'seuil_hauts':43000},
    {'code_insee':'52','seuil_bas':16000,'seuil_hauts':41000},
    {'code_insee':'53','seuil_bas':16000,'seuil_hauts':41000},
    {'code_insee':'75','seuil_bas':17000,'seuil_hauts':50000},
    {'code_insee':'76','seuil_bas':16500,'seuil_hauts':42000},
    {'code_insee':'84','seuil_bas':17000,'seuil_hauts':45000},
    {'code_insee':'93','seuil_bas':16500,'seuil_hauts':44000},
])
ref_seuils.to_csv('data/ref_seuils.csv', index=False)

# --- dim_region SQLite ---
# NOTE IMPORTANTE : le sujet propose "code_insee TEXT PRIMARY KEY". Or l'Ex5
# (SCD Type 2) doit pouvoir inserer une 2e ligne pour la MEME region (nouvelle
# version). Avec code_insee en cle primaire, l'INSERT de la nouvelle version
# provoque une erreur "UNIQUE constraint failed". On utilise donc une cle de
# substitution auto-incrementee (sk_id), conformement a l'ouverture proposee
# en fin de sujet ("Implementer un SCD Type 2 complet avec une colonne sk_key").
# code_insee n'est alors plus unique : plusieurs versions peuvent coexister.
conn = sqlite3.connect('data/dim_region.db')
cur = conn.cursor()
cur.execute("""
    CREATE TABLE IF NOT EXISTS dim_region (
        sk_id INTEGER PRIMARY KEY AUTOINCREMENT,
        code_insee TEXT NOT NULL,
        libelle TEXT,
        pib_par_hab INTEGER,
        taux_chomage REAL,
        is_current INTEGER DEFAULT 1
    )""")
regions = [
    ('11','Ile-de-France', 53000, 7.2),
    ('24','Centre-Val de Loire', 31000, 7.8),
    ('27','Bourgogne-Fr.-Comte', 29000, 8.1),
    ('28','Normandie', 31000, 8.5),
    ('32','Hauts-de-France', 27000, 11.2),
    ('44','Grand Est', 30000, 8.8),
    ('52','Pays de la Loire', 32000, 7.0),
    ('53','Bretagne', 31000, 7.3),
    ('75','Nouvelle-Aquitaine', 32000, 7.9),
    ('76','Occitanie', 30000, 9.5),
    ('84','Auvergne-Rh.-Alpes', 35000, 7.6),
    ('93','PACA', 33000, 9.8),
]
cur.execute("SELECT COUNT(*) FROM dim_region")
if cur.fetchone()[0] == 0:
    cur.executemany(
        "INSERT INTO dim_region (code_insee, libelle, pib_par_hab, taux_chomage, is_current) "
        "VALUES (?,?,?,?,1)", regions)
conn.commit(); conn.close()
print("dim_region.db initialisee (12 regions).")

# --- Fichier de mise a jour SCD ---
maj = pd.DataFrame([
    {'code_insee':'32','pib_par_hab':28500,'taux_chomage':10.8},
    {'code_insee':'76','pib_par_hab':31000,'taux_chomage':9.1},
])
maj.to_csv('data/regions_maj.csv', index=False)
print("regions_maj.csv : 2 mises a jour.")
