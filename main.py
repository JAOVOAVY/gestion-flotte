import streamlit as st
import pandas as pd
import io
import os
from datetime import datetime

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="Gestion d'Entretien Flotte 2025/2026",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Nom du fichier Excel cible
EXCEL_FILE = "ENTRETIEN_25-26_EXPERT.xlsx"

# --- FONCTION DE CHARGEMENT DES DONNÉES ---
@st.cache_data
def charger_toutes_donnees(fichier):
    """Charge les feuilles JOURNAL, LISTE et TABLEAU DE BORD du fichier Excel."""
    if os.path.exists(fichier):
        try:
            journal = pd.read_excel(fichier, sheet_name="JOURNAL")
            liste_v = pd.read_excel(fichier, sheet_name="LISTE")
            tb = pd.read_excel(fichier, sheet_name="TABLEAU DE BORD")
            return journal, liste_v, tb
        except Exception as e:
            st.sidebar.error(f"Erreur lors de la lecture du fichier Excel : {e}")
            return None, None, None
    return None, None, None

# --- NETTOYAGE DES EN-TÊTES ---
def clean_dataframe_columns(df, type_feuille="journal"):
    if df is None or df.empty:
        return df
        
    header_idx = None
    for i, row in df.iterrows():
        row_str = [str(cell).strip().upper() for cell in row.dropna()]
        if type_feuille == "journal" and ('DATE' in row_str or 'CATÉGORIE' in row_str):
            header_idx = i
            break
        elif type_feuille == "liste" and any('VEHICULE' in cell or 'ENGIN' in cell or 'NUMERO' in cell or 'IMMATRICULATION' in cell or 'CAT' in cell for cell in row_str):
            header_idx = i
            break
            
    if header_idx is not None:
        new_cols = df.iloc[header_idx].tolist()
        df = df.iloc[header_idx + 1:].copy()
        df.columns = new_cols
        
    cleaned_columns = []
    for idx, c in enumerate(df.columns):
        if pd.notna(c):
            c_str = " ".join(str(c).split())
            cleaned_columns.append(c_str)
        else:
            cleaned_columns.append(f"Col_{idx}")
            
    df.columns = cleaned_columns
    return df.dropna(how='all')

# --- INITIALISATION ---
journal_brut, liste_v_brut, tb_brut = charger_toutes_donnees(EXCEL_FILE)

if journal_brut is not None:
    journal_brut = clean_dataframe_columns(journal_brut, "journal")
if liste_v_brut is not None:
    liste_v_brut = clean_dataframe_columns(liste_v_brut, "liste")

# Harmonisation des variations d'écriture
if liste_v_brut is not None:
    if 'CATHEGORIE' in liste_v_brut.columns:
        liste_v_brut = liste_v_brut.rename(columns={'CATHEGORIE': 'CATÉGORIE'})
    if 'TYPE  INTERVENTION' in liste_v_brut.columns:
        liste_v_brut = liste_v_brut.rename(columns={'TYPE  INTERVENTION': 'TYPE INTERVENTION'})

# Stockage Session State
if 'journal_data' not in st.session_state:
    if journal_brut is not None and not journal_brut.empty:
        st.session_state.journal_data = journal_brut
    else:
        st.session_state.journal_data = pd.DataFrame(columns=['N°', 'DATE', 'CATÉGORIE', 'VÉHICULE', 'IMMATRICULATION', 'LIBELLÉ INTERVENTION', 'TYPE INTERV.', 'QUANTITÉ'])

if 'liste_vehicules' not in st.session_state:
    if liste_v_brut is not None and not liste_v_brut.empty:
        st.session_state.liste_vehicules = liste_v_brut
    else:
        st.session_state.liste_vehicules = pd.DataFrame(columns=['CATÉGORIE', 'VÉHICULE / ENGIN', 'NUMÉRO / IMMATRICULATION', 'TYPE INTERVENTION'])

# --- RÉCUPÉRATION DES SÉLECTIONS ---
df_liste = st.session_state.liste_vehicules
df_journal = st.session_state.journal_data

categories_disponibles = sorted(df_liste['CATÉGORIE'].dropna().unique().tolist()) if not df_liste.empty and 'CATÉGORIE' in df_liste.columns else []
vehicules_disponibles = sorted(df_liste['VÉHICULE / ENGIN'].dropna().unique().tolist()) if not df_liste.empty and 'VÉHICULE / ENGIN' in df_liste.columns else []
immatriculations_disponibles = sorted(df_liste['NUMÉRO / IMMATRICULATION'].dropna().unique().tolist()) if not df_liste.empty and 'NUMÉRO / IMMATRICULATION' in df_liste.columns else []
types_interv_disponibles = sorted(df_liste['TYPE INTERVENTION'].dropna().unique().tolist()) if not df_liste.empty and 'TYPE INTERVENTION' in df_liste.columns else []

# --- BARRE LATÉRALE ---
st.sidebar.title("Configuration & Statut")
if os.path.exists(EXCEL_FILE):
    st.sidebar.success(f"📂 Excel connecté")
else:
    st.sidebar.warning("⚠️ Mode autonome (Fichier absent)")

if st.sidebar.button("🔄 Actualiser les données"):
    st.cache_data.clear()
    st.rerun()

# --- INTERFACE PRINCIPALE (ONGLETS) ---
menu = ["📊 Tableau de Bord", "📋 Journal des Interventions", "🚚 Base des Véhicules"]
choice = st.radio("Sélectionnez l'affichage :", menu, horizontal=True)

# 1. ONGLET TABLEAU DE BORD (AMÉLIORÉ AVEC GRAPHISMES)
if choice == "📊 Tableau de Bord":
    st.title("📊 Tableau de Bord Pilote — Suivi de Flotte")
    st.markdown("### Indicateurs Clés de Performance (KPI)")
    
    # Calcul des indicateurs en temps réel sur la feuille JOURNAL active
    if not df_journal.empty:
        total_interv = len(df_journal)
        # Gestion propre de la colonne quantité
        qte_col = 'QUANTITÉ' if 'QUANTITÉ' in df_journal.columns else df_journal.columns[-1]
        total_pieces = pd.to_numeric(df_journal[qte_col], errors='coerce').sum()
        
        # Nombre de véhicules uniques suivis dans la base
        total_vehicules = df_liste['NUMÉRO / IMMATRICULATION'].nunique() if not df_liste.empty else 0
        
        # Affichage des cartes KPI stylisées
        kpi1, kpi2, kpi3 = st.columns(3)
        kpi1.metric(label="🔧 Total des Interventions", value=f"{int(total_interv)} recs")
        kpi2.metric(label="📦 Pièces Commandées / Utilisées", value=f"{int(total_pieces)} unités")
        kpi3.metric(label="🚚 Véhicules Actifs Référencés", value=f"{int(total_vehicules)} unités")
        
        st.markdown("---")
        st.markdown("### Analyses Graphiques")
        
        col_graph1, col_graph2 = st.columns(2)
        
        with col_graph1:
            st.subheader("💡 Interventions par Catégorie de Véhicule")
            if 'CATÉGORIE' in df_journal.columns:
                cat_counts = df_journal['CATÉGORIE'].value_counts().reset_index()
                cat_counts.columns = ['Catégorie', 'Nombre d\'interventions']
                st.bar_chart(data=cat_counts, x='Catégorie', y='Nombre d\'interventions', use_container_width=True)
            else:
                st.info("Données de catégories indisponibles pour le graphique.")
                
        with col_graph2:
            st.subheader("📈 Évolution Temporelle des Pannes")
            if 'DATE' in df_journal.columns:
                # Copie pour manipulation de date
                df_temp = df_journal.copy()
                df_temp['DATE_PARSE'] = pd.to_datetime(df_temp['DATE'], errors='coerce')
                df_temp = df_temp.dropna(subset=['DATE_PARSE'])
                
                if not df_temp.empty:
                    df_temp['Mois'] = df_temp['DATE_PARSE'].dt.to_period('M').astype(str)
                    mois_counts = df_temp['Mois'].value_counts().sort_index().reset_index()
                    mois_counts.columns = ['Mois', 'Interventions']
                    st.line_chart(data=mois_counts, x='Mois', y='Interventions', use_container_width=True)
                else:
                    st.info("Formats de dates non lisibles pour l'analyse temporelle.")
            else:
                st.info("Données temporelles absentes.")
                
        st.markdown("---")
        st.markdown("### 📋 Vue d'ensemble des données de synthèse")
        if tb_brut is not None:
            st.dataframe(tb_brut, use_container_width=True, hide_index=True)
            
    else:
        st.info("Le journal des interventions est vide. Ajoutez des données pour générer les graphismes.")

# 2. ONGLET JOURNAL DES INTERVENTIONS
elif choice == "📋 Journal des Interventions":
    st.title("📋 Journal des Interventions d'Entretien")
    st.dataframe(df_journal, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    st.subheader("➕ Ajouter une nouvelle intervention")
    
    with st.form("form_add_journal"):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            num_interv = st.number_input("N°", value=len(df_journal) + 1, step=1)
            date_interv = st.date_input("Date", datetime.today())
        with col2:
            cat_interv = st.selectbox("Catégorie", options=[""] + categories_disponibles)
            veh_interv = st.selectbox("Véhicule / Engin", options=[""] + vehicules_disponibles)
        with col3:
            immat_interv = st.selectbox("Immatriculation", options=[""] + immatriculations_disponibles)
            libelle_interv = st.text_input("Libellé précis de l'intervention")
        with col4:
            type_interv = st.selectbox("Type d'intervention", options=[""] + types_interv_disponibles)
            qte_interv = st.number_input("Quantité de pièces", min_value=1, value=1, step=1)
            
        if st.form_submit_button("Enregistrer l'intervention"):
            if not cat_interv or not veh_interv or not immat_interv:
                st.error("Veuillez sélectionner au moins la catégorie, le véhicule et l'immatriculation.")
            else:
                new_row = {
                    'N°': num_interv,
                    'DATE': date_interv.strftime('%Y-%m-%d'),
                    'CATÉGORIE': cat_interv,
                    'VÉHICULE': veh_interv,
                    'IMMATRICULATION': immat_interv,
                    'LIBELLÉ INTERVENTION': libelle_interv,
                    'TYPE INTERV.': type_interv,
                    'QUANTITÉ': qte_interv
                }
                st.session_state.journal_data = pd.concat([df_journal, pd.DataFrame([new_row])], ignore_index=True)
                st.success("Intervention ajoutée ! Le Tableau de Bord a été mis à jour.")
                st.rerun()

# 3. ONGLET BASE DES VÉHICULES
elif choice == "🚚 Base des Véhicules":
    st.title("🚚 Liste Référentielle des Véhicules & Engins")
    st.dataframe(df_liste, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    col_l1, col_l2, col_l3 = st.columns(3)
    
    with col_l1:
        with st.expander("➕ Ajouter un nouveau véhicule"):
            with st.form("add_v"):
                v_cat = st.text_input("Catégorie (ex: UCB-125)")
                v_engin = st.text_input("Nom du véhicule")
                v_immat = st.text_input("N° Immatriculation")
                v_type = st.text_input("Type d'intervention par défaut")
                if st.form_submit_button("Ajouter"):
                    new_v = {'CATÉGORIE': v_cat, 'VÉHICULE / ENGIN': v_engin, 'NUMÉRO / IMMATRICULATION': v_immat, 'TYPE INTERVENTION': v_type}
                    st.session_state.liste_vehicules = pd.concat([df_liste, pd.DataFrame([new_v])], ignore_index=True)
                    st.success("Véhicule ajouté !")
                    st.rerun()

    with col_l2:
        with st.expander("📝 Modifier un véhicule"):
            selected_immat_mod = st.selectbox("Choisir l'immatriculation", [""] + immatriculations_disponibles, key="sb_mod_v")
            if selected_immat_mod:
                idx_v = df_liste[df_liste['NUMÉRO / IMMATRICULATION'] == selected_immat_mod].index[0]
                current_v = df_liste.loc[idx_v]
                with st.form("mod_v"):
                    mod_v_cat = st.text_input("Catégorie", value=str(current_v.get('CATÉGORIE', '')))
                    mod_v_engin = st.text_input("Véhicule / Engin", value=str(current_v.get('VÉHICULE / ENGIN', '')))
                    mod_v_immat = st.text_input("Numéro / Immatriculation", value=str(current_v.get('NUMÉRO / IMMATRICULATION', '')))
                    mod_v_type = st.text_input("Type Intervention", value=str(current_v.get('TYPE INTERVENTION', '')))
                    if st.form_submit_button("Sauvegarder"):
                        st.session_state.liste_vehicules.at[idx_v, 'CATÉGORIE'] = mod_v_cat
                        st.session_state.liste_vehicules.at[idx_v, 'VÉHICULE / ENGIN'] = mod_v_engin
                        st.session_state.liste_vehicules.at[idx_v, 'NUMÉRO / IMMATRICULATION'] = mod_v_immat
                        st.session_state.liste_vehicules.at[idx_v, 'TYPE INTERVENTION'] = mod_v_type
                        st.success("Modifications enregistrées.")
                        st.rerun()

    with col_l3:
        with st.expander("❌ Supprimer un véhicule"):
            selected_immat_del = st.selectbox("Choisir l'immatriculation à effacer", [""] + immatriculations_disponibles, key="sb_del_v")
            if st.button("Confirmer la suppression"):
                if selected_immat_del:
                    st.session_state.liste_vehicules = df_liste[df_liste['NUMÉRO / IMMATRICULATION'] != selected_immat_del]
                    st.success("Véhicule supprimé.")
                    st.rerun()

# --- EXPORT EXCEL ---
st.sidebar.markdown("---")
st.sidebar.subheader("💾 Sauvegarde")
if st.sidebar.button("📥 Exporter vers Excel"):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        st.session_state.journal_data.to_excel(writer, sheet_name='JOURNAL', index=False)
        st.session_state.liste_vehicules.to_excel(writer, sheet_name='LISTE', index=False)
        if tb_brut is not None:
            tb_brut.to_excel(writer, sheet_name='TABLEAU DE BORD', index=False)
    
    st.sidebar.download_button(
        label="Télécharger le fichier .xlsx 📥",
        data=buffer.getvalue(),
        file_name="ENTRETIEN_25-26_COMPLET.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )