import sqlite3, pandas as pd, shutil
from datetime import date

DB = "data/dim_region.db"
MAJ = pd.read_csv("data/regions_maj.csv", dtype=str)
TODAY = str(date.today())

# ============================================================
# SCD TYPE 1 : Ecrasement (pib_par_hab et taux_chomage)
# ============================================================
def scd_type1(updates: pd.DataFrame):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    for _, row in updates.iterrows():
        cur.execute("""
            UPDATE dim_region
            SET pib_par_hab = ?, taux_chomage = ?
            WHERE code_insee = ?
        """, (row['pib_par_hab'], row['taux_chomage'], row['code_insee']))
    conn.commit()
    res = cur.execute(
        "SELECT code_insee, pib_par_hab, taux_chomage FROM dim_region"
    ).fetchall()
    print("[SCD1] Etat apres ecrasement :")
    for r in res: print(" ", r)
    conn.close()

# ============================================================
# SCD TYPE 2 : Versionnage avec date_debut / date_fin / is_current
# ============================================================
def scd_type2(updates: pd.DataFrame):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    # Ajout des colonnes date_debut et date_fin si absentes
    for col, default in [("date_debut", "2000-01-01"),
                          ("date_fin", "9999-12-31")]:
        try:
            cur.execute(
                f"ALTER TABLE dim_region ADD COLUMN {col} TEXT DEFAULT '{default}'"
            )
        except Exception:
            pass
    conn.commit()

    for _, row in updates.iterrows():
        # Recuperation du pib_par_hab courant (is_current=1)
        existing = cur.execute("""
            SELECT pib_par_hab FROM dim_region
            WHERE code_insee = ? AND is_current = 1
        """, (row['code_insee'],)).fetchone()

        if existing and str(existing[0]) != str(row['pib_par_hab']):
            # Fermeture de l'ancienne version (is_current=0, date_fin=TODAY)
            cur.execute("""
                UPDATE dim_region
                SET is_current = 0, date_fin = ?
                WHERE code_insee = ? AND is_current = 1
            """, (TODAY, row['code_insee']))
            # Insertion de la nouvelle version
            cur.execute("""
                INSERT INTO dim_region
                    (code_insee, libelle, pib_par_hab, taux_chomage,
                     is_current, date_debut, date_fin)
                SELECT ?, libelle, ?, ?, 1, ?, '9999-12-31'
                FROM dim_region WHERE code_insee = ?
                    AND is_current = 0
                ORDER BY date_fin DESC LIMIT 1
            """, (row['code_insee'], row['pib_par_hab'], row['taux_chomage'],
                  TODAY, row['code_insee']))
    conn.commit()
    res = cur.execute("""
        SELECT code_insee, pib_par_hab, is_current, date_debut, date_fin
        FROM dim_region ORDER BY code_insee, date_debut
    """).fetchall()
    print("[SCD2] Versions :")
    for r in res: print(" ", r)
    conn.close()

# ============================================================
# SCD TYPE 3 : Conservation de la valeur precedente (prev_pib)
# ============================================================
def scd_type3(updates: pd.DataFrame):
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    # Ajout de la colonne prev_pib si absente
    try:
        cur.execute(
            "ALTER TABLE dim_region ADD COLUMN prev_pib INTEGER DEFAULT NULL"
        )
        conn.commit()
    except Exception:
        pass

    for _, row in updates.iterrows():
        existing = cur.execute("""
            SELECT pib_par_hab FROM dim_region
            WHERE code_insee = ? AND is_current = 1
        """, (row['code_insee'],)).fetchone()

        if existing:
            # prev_pib <- pib_par_hab courant, puis mise a jour pib_par_hab
            cur.execute("""
                UPDATE dim_region
                SET prev_pib = pib_par_hab, pib_par_hab = ?
                WHERE code_insee = ? AND is_current = 1
            """, (row['pib_par_hab'], row['code_insee']))
    conn.commit()
    res = cur.execute("""
        SELECT code_insee, pib_par_hab, prev_pib
        FROM dim_region WHERE is_current = 1
    """).fetchall()
    print("[SCD3] PIB actuel/precedent :")
    for r in res: print(" ", r)
    conn.close()

# -- Execution sequentielle --
# NOTE IMPORTANTE : si on enchaine scd_type1 puis scd_type2 SANS reinitialiser
# la base, scd_type1 ecrase deja pib_par_hab avec la nouvelle valeur. Quand
# scd_type2 s'execute ensuite, il compare l'etat courant (deja egal a la
# nouvelle valeur) a la valeur cible : aucune difference n'est detectee, donc
# AUCUNE nouvelle version n'est creee. Les 3 strategies SCD sont des
# alternatives concurrentes pour traiter le MEME evenement de changement (on
# choisit l'une des trois dans un vrai DWH, pas les trois a la suite sur la
# meme colonne). Pour pouvoir demontrer les 3 mecanismes de maniere lisible et
# independante (et obtenir reellement 2 versions pour la region '32' apres
# SCD Type 2, comme demande dans la checklist), on sauvegarde l'etat initial
# de dim_region.db et on le restaure avant chaque demonstration.
BACKUP = DB + ".baseline.bak"
shutil.copy(DB, BACKUP)

print("=== SCD Type 1 ===")
scd_type1(MAJ)

shutil.copy(BACKUP, DB)  # on repart de l'etat initial pour une demo isolee
print("\n=== SCD Type 2 ===")
scd_type2(MAJ)

shutil.copy(BACKUP, DB)  # on repart de l'etat initial pour une demo isolee
print("\n=== SCD Type 3 ===")
scd_type3(MAJ)

print("\nEx5 OK")
