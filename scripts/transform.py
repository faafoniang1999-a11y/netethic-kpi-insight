"""
transform.py — Module de transformation et nettoyage des donnees
Responsabilite : Nettoyer, enrichir et calculer les KPIs
"""

import pandas as pd
import numpy as np

from config import PLATEFORMES, PIPELINE, SCORE_WEIGHTS, PRESENCE_WEIGHTS
from logger import get_logger

logger = get_logger('transform')


# ============================================================
# FONCTIONS UTILITAIRES
# ============================================================

def detect_platform(url: str) -> str:
    """
    Detection de la plateforme sociale a partir de l'URL.
    
    Args:
        url: URL du profil ou de la publication
    
    Returns:
        Nom de la plateforme (ex: 'Instagram', 'Twitter/X')
    """
    if not isinstance(url, str) or not url.strip():
        return 'Inconnu'
    u = url.lower().strip()
    if not u.startswith('http'):
        return 'TikTok/Instagram (non resolu)'
    for domain, platform in PLATEFORMES.items():
        if domain in u:
            return platform
    return 'Autre'


def detect_school(profile_doc: dict, school_ids: set) -> list:
    """
    Detecte les ecoles associees a un profil.
    
    Args:
        profile_doc: Document MongoDB du profil
        school_ids: Ensemble des school_id valides
    
    Returns:
        Liste des school_id valides pour ce profil
    """
    raw = profile_doc.get('school_id', [])
    if not isinstance(raw, list):
        raw = [raw]
    result = []
    for sid in raw:
        try:
            sid_int = int(sid)
            if sid_int in school_ids:
                result.append(sid_int)
        except (ValueError, TypeError):
            pass
    return result


def clean_text(text: str) -> str:
    """
    Nettoie une chaine de caracteres.
    
    Args:
        text: Chaine a nettoyer
    
    Returns:
        Chaine nettoyee ou None
    """
    if not isinstance(text, str):
        return None
    cleaned = text.strip()
    return cleaned if cleaned else None


def normalize(s: pd.Series) -> pd.Series:
    """
    Normalise une serie entre 0 et 1.
    
    Args:
        s: pd.Series numerique
    
    Returns:
        pd.Series normalisee
    """
    return (s - s.min()) / (s.max() - s.min() + 1e-9)


# ============================================================
# NETTOYAGE DES DATASETS
# ============================================================

def clean_schools(df_brut: pd.DataFrame) -> pd.DataFrame:
    """
    Nettoie le referentiel des ecoles.
    
    Args:
        df_brut: DataFrame brut des ecoles
    
    Returns:
        DataFrame nettoye
    """
    logger.info(f'Nettoyage ecoles : {len(df_brut):,} lignes en entree')
    df = df_brut.copy()

    # 1. Supprimer doublons
    avant = len(df)
    df = df.drop_duplicates(subset=['school_id'], keep='first')
    logger.debug(f'  Doublons supprimes : {avant - len(df)}')

    # 2. Supprimer lignes sans nom
    df = df.dropna(subset=['nom_ecole'])
    df = df[df['nom_ecole'].str.strip() != '']

    # 3. Normaliser les champs texte
    df['nom_ecole']          = df['nom_ecole'].str.strip()
    df['nom_ecole_fr']       = df['nom_ecole_fr'].str.strip()
    df['ville']              = df['ville'].str.strip().str.title()
    df['type_etablissement'] = df['type_etablissement'].str.strip().str.lower()
    df['email_contact']      = df['email_contact'].str.strip().str.lower()
    df['site_web']           = df['site_web'].str.strip().str.lower()

    # 4. Remplacer chaines vides par NaN
    df = df.replace(r'^\s*$', np.nan, regex=True)

    # 5. Types corrects
    df['school_id']       = df['school_id'].astype(int)
    df['latitude']        = pd.to_numeric(df['latitude'],  errors='coerce')
    df['longitude']       = pd.to_numeric(df['longitude'], errors='coerce')
    df['collecte_active'] = df['collecte_active'].fillna(False).astype(bool)

    logger.info(f'Nettoyage ecoles termine : {len(df):,} lignes en sortie')
    return df


def clean_profiles(profils_docs: list, school_ids: set) -> pd.DataFrame:
    """
    Nettoie et structure les profils MongoDB.
    
    Args:
        profils_docs: Liste de documents MongoDB
        school_ids: Ensemble des school_id valides
    
    Returns:
        DataFrame nettoye des profils
    """
    logger.info(f'Nettoyage profils : {len(profils_docs):,} documents en entree')
    df = pd.DataFrame(profils_docs)
    df['profile_id'] = df['_id'].astype(str)
    df = df.drop(columns=['_id'], errors='ignore')

    # Explode school_id (liste -> une ligne par ecole)
    df = df.explode('school_id')
    df['school_id'] = pd.to_numeric(df['school_id'], errors='coerce')

    avant = len(df)

    # 1. Supprimer school_id nuls
    df = df.dropna(subset=['school_id'])
    df['school_id'] = df['school_id'].astype(int)

    # 2. Garder uniquement school_id valides
    df = df[df['school_id'].isin(school_ids)]

    # 3. Detecter la plateforme
    df['plateforme'] = df['url'].apply(detect_platform)

    # 4. Supprimer sans plateforme
    df = df[df['plateforme'] != 'Inconnu']

    # 5. Supprimer doublons
    df = df.drop_duplicates(subset=['profile_id', 'school_id'], keep='first')

    # 6. Normaliser les champs
    df['type']            = df['type'].fillna('inconnu').str.strip().str.lower()
    df['name']            = df['name'].apply(clean_text)
    df['pseudo']          = df['pseudo'].apply(clean_text)
    df['nb_abonnes']      = pd.to_numeric(df['nb_followers'],  errors='coerce').fillna(0).astype(int)
    df['nb_abonnements']  = pd.to_numeric(df['nb_followings'], errors='coerce').fillna(0).astype(int)
    df['score_certitude'] = pd.to_numeric(df['certitude'],     errors='coerce').fillna(0.0)
    df['profil_actif']    = df['enabled'].fillna(False).astype(bool)
    df['profil_prive']    = df['private'].fillna(False).astype(bool)
    df['date_creation']   = pd.to_datetime(df['created_at'], errors='coerce')

    # 7. Remplacer chaines vides par NaN
    df = df.replace(r'^\s*$', np.nan, regex=True)

    # 8. Colonnes finales
    cols = ['profile_id','school_id','plateforme','url','type','name','pseudo',
            'nb_abonnes','nb_abonnements','score_certitude','profil_actif','profil_prive','date_creation']
    df = df[[c for c in cols if c in df.columns]]

    logger.info(f'Nettoyage profils termine : {avant:,} → {len(df):,} lignes')
    return df


def clean_posts(pubs_docs: list) -> pd.DataFrame:
    """
    Nettoie et structure les publications MongoDB.
    
    Args:
        pubs_docs: Liste de documents MongoDB
    
    Returns:
        DataFrame nettoye des publications
    """
    logger.info(f'Nettoyage publications : {len(pubs_docs):,} documents en entree')
    df = pd.DataFrame(pubs_docs)
    df['publication_id'] = df['_id'].astype(str)
    df['profile_id']     = df['profile_id'].astype(str)
    df = df.drop(columns=['_id'], errors='ignore')

    avant = len(df)

    # 1. Supprimer doublons
    df = df.drop_duplicates(subset=['publication_id'], keep='first')

    # 2. Supprimer sans profile_id
    df = df.dropna(subset=['profile_id'])
    df = df[~df['profile_id'].isin(['None', 'nan', ''])]

    # 3. Detecter la plateforme
    df['plateforme'] = df['url'].apply(detect_platform)
    df = df[df['plateforme'] != 'Inconnu']

    # 4. Convertir numeriques
    df['nb_likes']        = pd.to_numeric(df['likes'],              errors='coerce').fillna(0).astype(int)
    df['nb_commentaires'] = pd.to_numeric(df['number_of_comments'], errors='coerce').fillna(0).astype(int)

    # 5. Supprimer valeurs aberrantes
    df = df[(df['nb_likes'] >= 0) & (df['nb_commentaires'] >= 0)]

    # 6. Convertir dates
    df['date_publication'] = pd.to_datetime(df['date'],       errors='coerce')
    df['date_collecte']    = pd.to_datetime(df['created_at'], errors='coerce')
    df = df.dropna(subset=['date_collecte'])

    # 7. Colonnes temporelles
    df['jour_collecte']  = df['date_collecte'].dt.normalize()
    df['mois_collecte']  = df['date_collecte'].dt.to_period('M')
    df['annee_collecte'] = df['date_collecte'].dt.year

    # 8. Remplacer chaines vides par NaN
    df = df.replace(r'^\s*$', np.nan, regex=True)

    # 9. Colonnes finales
    cols = ['publication_id','profile_id','plateforme','url','nb_likes','nb_commentaires',
            'author','text','date_publication','date_collecte','jour_collecte','mois_collecte','annee_collecte']
    df = df[[c for c in cols if c in df.columns]]

    logger.info(f'Nettoyage publications termine : {avant:,} → {len(df):,} lignes')
    return df


def enrich_posts(df_pubs: pd.DataFrame, df_profils: pd.DataFrame, df_ecoles: pd.DataFrame) -> pd.DataFrame:
    """
    Enrichit les publications avec les informations de profils et d'ecoles.
    
    Args:
        df_pubs: DataFrame des publications nettoyees
        df_profils: DataFrame des profils nettoyes
        df_ecoles: DataFrame des ecoles nettoyees
    
    Returns:
        DataFrame enrichi
    """
    logger.info('Jointure publications → profils → ecoles...')

    df_profils_join = (
        df_profils
        .drop_duplicates(subset=['profile_id'], keep='first')
        [['profile_id','school_id','type','nb_abonnes']]
    )

    df_enrichi = (
        df_pubs
        .merge(df_profils_join, on='profile_id', how='left')
        .merge(
            df_ecoles[['school_id','nom_ecole','ville','type_etablissement']],
            on='school_id', how='left'
        )
        .drop_duplicates(subset=['publication_id'], keep='first')
    )

    matched = df_enrichi['nom_ecole'].notna().sum()
    logger.info(f'Dataset enrichi : {len(df_enrichi):,} lignes ({matched/len(df_enrichi)*100:.1f}% rattachees)')
    return df_enrichi


# ============================================================
# CALCUL DES KPIs
# ============================================================

def compute_kpi1(df_profils: pd.DataFrame, df_ecoles: pd.DataFrame) -> pd.DataFrame:
    """KPI 1 — Nombre de profils par ecole et plateforme"""
    logger.info('Calcul KPI 1 — Profils par ecole et plateforme')
    df = (
        df_profils
        .merge(df_ecoles[['school_id','nom_ecole','ville','type_etablissement']], on='school_id', how='left')
        .groupby(['nom_ecole','ville','type_etablissement','plateforme']).size()
        .reset_index(name='nb_profils')
        .dropna(subset=['nom_ecole'])
        .drop_duplicates()
        .sort_values('nb_profils', ascending=False)
    )
    logger.info(f'KPI 1 : {len(df):,} lignes')
    return df


def compute_kpi1b(df_profils: pd.DataFrame) -> pd.DataFrame:
    """KPI 1b — Repartition des profils par type"""
    logger.info('Calcul KPI 1b — Repartition par type de profil')
    df = df_profils['type'].value_counts().reset_index()
    df.columns = ['type_profil', 'nb_profils']
    df['pct'] = (df['nb_profils'] / df['nb_profils'].sum() * 100).round(1)
    logger.info(f'KPI 1b : {len(df):,} lignes')
    return df


def compute_kpi2(df_enrichi: pd.DataFrame) -> pd.DataFrame:
    """KPI 2 — Volume total de messages par plateforme"""
    logger.info('Calcul KPI 2 — Volume de messages par plateforme')
    df = (
        df_enrichi.groupby('plateforme')
        .agg(nb_messages=('plateforme','count'),
             total_likes=('nb_likes','sum'),
             total_comments=('nb_commentaires','sum'))
        .reset_index()
        .sort_values('nb_messages', ascending=False)
    )
    logger.info(f'KPI 2 : {len(df):,} lignes')
    return df


def compute_kpi3(df_kpi2: pd.DataFrame) -> pd.DataFrame:
    """KPI 3 — Top plateformes par score composite"""
    logger.info('Calcul KPI 3 — Top plateformes')
    df = df_kpi2.copy()
    df['engagement']  = df['total_likes'] + df['total_comments']
    df['eng_par_msg'] = (df['engagement'] / df['nb_messages']).round(1)
    df['score'] = (
        SCORE_WEIGHTS['nb_messages'] * normalize(df['nb_messages']) +
        SCORE_WEIGHTS['engagement']  * normalize(df['engagement']) +
        SCORE_WEIGHTS['eng_par_msg'] * normalize(df['eng_par_msg'])
    ).round(3)
    df = df.sort_values('score', ascending=False).head(PIPELINE['top_plateformes']).reset_index(drop=True)
    df.index += 1
    df = df.reset_index().rename(columns={'index': 'rang'})
    logger.info(f'KPI 3 : {len(df):,} lignes')
    return df


def compute_kpi4(df_enrichi: pd.DataFrame) -> pd.DataFrame:
    """KPI 4 — Evolution quotidienne par ecole et plateforme"""
    logger.info('Calcul KPI 4 — Evolution quotidienne')
    df = (
        df_enrichi
        .groupby(['jour_collecte','plateforme','nom_ecole']).size()
        .reset_index(name='nb_messages')
        .rename(columns={'jour_collecte': 'date_collecte'})
        .dropna(subset=['nom_ecole'])
        .drop_duplicates()
        .sort_values(['date_collecte','plateforme'])
    )
    logger.info(f'KPI 4 : {len(df):,} lignes')
    return df


def compute_kpi5(df_profils: pd.DataFrame, total_ecoles: int) -> pd.DataFrame:
    """KPI 5 — Taux de couverture des ecoles par plateforme"""
    logger.info('Calcul KPI 5 — Taux de couverture')
    df = (
        df_profils.groupby('plateforme')['school_id'].nunique()
        .reset_index(name='nb_ecoles_presentes')
        .sort_values('nb_ecoles_presentes', ascending=False)
    )
    df['taux_couverture_pct'] = (df['nb_ecoles_presentes'] / total_ecoles * 100).round(1)
    logger.info(f'KPI 5 : {len(df):,} lignes')
    return df


def compute_kpi6(df_enrichi: pd.DataFrame) -> pd.DataFrame:
    """KPI 6 — Croissance mensuelle de la collecte"""
    logger.info('Calcul KPI 6 — Croissance mensuelle')
    df = (
        df_enrichi.groupby('mois_collecte').size()
        .reset_index(name='nb_messages')
        .sort_values('mois_collecte')
    )
    df['mois']               = df['mois_collecte'].astype(str)
    df['taux_croissance_pct']= df['nb_messages'].pct_change().mul(100).round(1)
    df = df.drop(columns=['mois_collecte'])
    logger.info(f'KPI 6 : {len(df):,} lignes')
    return df


def compute_kpi7(df_ecoles: pd.DataFrame, df_profils: pd.DataFrame, df_enrichi: pd.DataFrame) -> pd.DataFrame:
    """KPI 7 — Classement des ecoles par presence digitale"""
    logger.info('Calcul KPI 7 — Classement des ecoles')

    df_prof_agg = df_profils.groupby('school_id').agg(
        nb_profils=('plateforme','count'),
        nb_plateformes=('plateforme','nunique'),
        nb_abonnes=('nb_abonnes','sum')
    ).reset_index()

    df_pub_agg = df_enrichi.dropna(subset=['school_id']).groupby('school_id').agg(
        nb_publications=('plateforme','count'),
        total_likes=('nb_likes','sum'),
        total_comments=('nb_commentaires','sum')
    ).reset_index()

    df = (
        df_ecoles[['school_id','nom_ecole','ville','type_etablissement']]
        .merge(df_prof_agg, on='school_id', how='left')
        .merge(df_pub_agg,  on='school_id', how='left')
        .fillna(0)
        .drop_duplicates(subset=['nom_ecole'])
    )

    df['score_presence'] = (
        PRESENCE_WEIGHTS['nb_profils']      * normalize(df['nb_profils']) +
        PRESENCE_WEIGHTS['nb_plateformes']  * normalize(df['nb_plateformes']) +
        PRESENCE_WEIGHTS['nb_abonnes']      * normalize(df['nb_abonnes']) +
        PRESENCE_WEIGHTS['nb_publications'] * normalize(df['nb_publications']) +
        PRESENCE_WEIGHTS['total_likes']     * normalize(df['total_likes'])
    ).round(3)

    df = df.sort_values('score_presence', ascending=False).reset_index(drop=True)
    df.index += 1
    logger.info(f'KPI 7 : {len(df):,} lignes')
    return df


def compute_all_kpis(df_ecoles, df_profils, df_pubs, df_enrichi) -> dict:
    """
    Calcule tous les KPIs.
    
    Returns:
        dict {nom_table: DataFrame}
    """
    logger.info('--- Calcul de tous les KPIs ---')
    kpis = {
        'analytics_kpi1_profils':           compute_kpi1(df_profils, df_ecoles),
        'analytics_kpi1b_types_profils':    compute_kpi1b(df_profils),
        'analytics_kpi2_messages':          compute_kpi2(df_enrichi),
        'analytics_kpi3_top_plateformes':   compute_kpi3(compute_kpi2(df_enrichi)),
        'analytics_kpi4_evolution':         compute_kpi4(df_enrichi),
        'analytics_kpi5_couverture':        compute_kpi5(df_profils, len(df_ecoles)),
        'analytics_kpi6_croissance':        compute_kpi6(df_enrichi),
        'analytics_kpi7_classement_ecoles': compute_kpi7(df_ecoles, df_profils, df_enrichi),
    }
    logger.info(f'--- {len(kpis)} KPIs calcules ---')
    return kpis
