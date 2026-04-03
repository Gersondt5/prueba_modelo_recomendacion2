import streamlit as st
import os
from ml_model import (
    clasificar_nivel,
    recomendar_recursos,
    obtener_prueba,
    leer_feedback,
    actualizar_feedback,
    predecir_utilidad,
    entrenar_modelo
)
if "modelo_entrenado" not in st.session_state:
    entrenar_modelo()
    st.session_state["modelo_entrenado"] = True

st.title("📚 Recomendación de Recursos")

if "df_filtrado" not in st.session_state:
    st.warning("⚠️ Primero sube un PDF")
    st.stop()

df = st.session_state["df_filtrado"]

# -------------------------------
# 🧠 CONTROL DE NAVEGACIÓN
# -------------------------------
if "materia_seleccionada" not in st.session_state:
    st.session_state["materia_seleccionada"] = None

# -------------------------------
# 📌 VISTA 1: LISTA DE MATERIAS
# -------------------------------
if st.session_state["materia_seleccionada"] is None:

    st.subheader("🎯 Materias detectadas")

    for i, row in df.iterrows():
        materia = row["Materia"]
        nota = row["Nota"]
        nivel = clasificar_nivel(nota)

        col1, col2 = st.columns([3, 1])

        with col1:
            st.write(f"📘 {materia} | Nota: {nota} | Nivel: {nivel.upper()}")

        with col2:
            if st.button("➡️ Ir al curso", key=f"curso_{i}"):
                st.session_state["materia_seleccionada"] = {
                    "materia": materia,
                    "nota": nota,
                    "nivel": nivel
                }
                st.rerun()

# -------------------------------
# 📌 VISTA 2: RECURSOS
# -------------------------------
else:
    datos = st.session_state["materia_seleccionada"]
    materia = datos["materia"]
    nota = datos["nota"]
    nivel_actual = datos["nivel"]

    st.subheader(f"📘 {materia}")
    st.write(f"Nota: {nota} | Nivel: {nivel_actual.upper()}")

    # Botón volver
    if st.button("⬅️ Volver a materias"):
        st.session_state["materia_seleccionada"] = None
        st.rerun()

    niveles = ["bajo", "medio", "alto"]
    feedback = leer_feedback()

    if "votado" not in st.session_state:
        st.session_state["votado"] = {}

    def calcular_score(materia, nivel, rec_id, likes, dislikes):
        """
        Usa RandomForest si existe modelo,
        si no usa fallback (likes - dislikes)
        """
        try:
            if os.path.exists("modelo_recursos.pkl"):
                return predecir_utilidad(materia, nivel, rec_id, likes, dislikes)
            else:
                return likes - dislikes
        except:
            return likes - dislikes

    def mostrar_recursos(materia, nivel_actual, recursos):

        if not recursos:
            st.warning("No hay recursos disponibles")
            return

        recursos_scores = []
        for r in recursos:
            rec_id = r["titulo"]

            likes = feedback.get(materia, {}).get(nivel_actual, {}).get(rec_id, {}).get("likes", 0)
            dislikes = feedback.get(materia, {}).get(nivel_actual, {}).get(rec_id, {}).get("dislikes", 0)

            score = calcular_score(materia, nivel_actual, rec_id, likes, dislikes)

            recursos_scores.append((r, score, likes, dislikes))

        # 🔥 ORDENAR POR ML
        recursos_scores.sort(key=lambda x: x[1], reverse=True)

        for idx, (r, score, likes, dislikes) in enumerate(recursos_scores):
            rec_id = r["titulo"]

            st.markdown(f"🔗 [{r['titulo']}]({r['link']})")
            st.write(f"Score ML: {round(score, 3)} | 👍 {likes} | 👎 {dislikes}")

            ya_voto = st.session_state["votado"].get(f"{materia}_{nivel_actual}_{rec_id}", False)

            col1, col2 = st.columns(2)

            with col1:
                if st.button("👍 Me gusta", key=f"like_{materia}_{nivel_actual}_{rec_id}", disabled=ya_voto):
                    actualizar_feedback(materia, nivel_actual, rec_id, "likes")
                    if os.path.exists("feedback.json"):
                        entrenar_modelo()
                    st.session_state["votado"][f"{materia}_{nivel_actual}_{rec_id}"] = True
                    st.rerun()

            with col2:
                if st.button("👎 No me gusta", key=f"dislike_{materia}_{nivel_actual}_{rec_id}", disabled=ya_voto):
                    actualizar_feedback(materia, nivel_actual, rec_id, "dislikes")
                    if os.path.exists("feedback.json"):
                        entrenar_modelo()
                    st.session_state["votado"][f"{materia}_{nivel_actual}_{rec_id}"] = True
                    st.rerun()

            st.markdown("---")

    # 🔹 RECURSOS NIVEL ACTUAL
    st.markdown("### 📚 Recursos recomendados")
    recursos = recomendar_recursos(materia, nivel_actual)
    mostrar_recursos(materia, nivel_actual, recursos)

    # 🔹 PRUEBA
    if st.button("🧪 Hacer prueba"):
        link = obtener_prueba(materia, nivel_actual)
        st.markdown(f"[Ir al examen]({link})")

    # 🔹 SIGUIENTES NIVELES
    idx_actual = niveles.index(nivel_actual)
    siguientes = niveles[idx_actual + 1:]

    for sig in siguientes:
        if st.button(f"➡️ Siguiente nivel: {sig.upper()}"):
            st.markdown(f"## Nivel {sig.upper()}")
            recursos_sig = recomendar_recursos(materia, sig)
            mostrar_recursos(materia, sig, recursos_sig)

            link_sig = obtener_prueba(materia, sig)
            st.markdown(f"[Ir al examen]({link_sig})")