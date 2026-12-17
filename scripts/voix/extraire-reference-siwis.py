# /// script
# requires-python = ">=3.11"
# dependencies = ["pyarrow", "soundfile", "numpy"]
# ///
"""Extrait des voix de référence de la base SIWIS pour le clonage de voix de Qwen3-TTS.

Les phrases de SIWIS durent 4 secondes en moyenne. Le script assemble des phrases
consécutives d'une même session d'enregistrement, séparées d'un court silence, jusqu'à
la durée visée. Chaque candidat donne un WAV (24 kHz, mono, 16 bits) et sa transcription
exacte, à écouter avant de choisir.

Usage, sur lab-forge :
    pipx run extraire-reference-siwis.py <fichier.parquet> --sortie <dossier>
Voir doc/decisions/008-voix-de-synthese.md.
"""

import argparse
import io
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf

TAUX = 24000  # Fréquence de SIWIS 24 kHz, et de sortie de Qwen3-TTS.
LIMITE_QWEN = 30.0  # Qwen3-TTS accepte une référence de 30 secondes au plus.

ATTRIBUTION = """Voix : SIWIS French Speech Synthesis Database, licence CC BY 4.0.
Honnet, P.-E., Lazaridis, A., Garner, P. N., Yamagishi, J. (2017).
The SIWIS French Speech Synthesis Database - Design and recording of a high quality
French database for speech synthesis. Idiap Research Institute.
Source : https://datashare.ed.ac.uk/handle/10283/2353
Version 24 kHz : https://huggingface.co/datasets/Rcarvalo/siwis-fr-24k
"""


def phrase_utilisable(ligne, duree_min, duree_max):
    """Phrase déclarative complète, de durée moyenne : les plus faciles à cloner."""
    texte = ligne["transcript"].strip()
    return (
        duree_min <= ligne["duration_s"] <= duree_max
        and texte.endswith(".")
        and not texte.endswith("..")
        and '"' not in texte
    )


def candidats(lignes, cible, maximum, silence):
    """Groupes de phrases consécutives d'une même session, d'environ `cible` secondes."""
    groupe, duree = [], 0.0
    for ligne in lignes:
        if groupe and (ligne["session"] != groupe[-1]["session"] or not ligne["_ok"]):
            groupe, duree = [], 0.0
        if not ligne["_ok"]:
            continue
        ajout = ligne["duration_s"] + (silence if groupe else 0.0)
        if duree + ajout > maximum:
            groupe, duree = [], 0.0
            ajout = ligne["duration_s"]
        groupe.append(ligne)
        duree += ajout
        if duree >= cible:
            yield groupe, duree
            groupe, duree = [], 0.0


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("parquet", type=Path, help="fichier parquet de Rcarvalo/siwis-fr-24k")
    p.add_argument("--sortie", type=Path, required=True, help="dossier des candidats")
    p.add_argument("--nombre", type=int, default=5, help="nombre de candidats (5)")
    p.add_argument("--cible", type=float, default=15.0, help="durée visée en secondes (15)")
    p.add_argument("--maximum", type=float, default=20.0, help="durée maximale en secondes (20)")
    p.add_argument("--silence", type=float, default=0.35, help="silence entre phrases en secondes (0,35)")
    p.add_argument("--phrase-min", type=float, default=3.0, help="durée minimale d'une phrase (3)")
    p.add_argument("--phrase-max", type=float, default=7.0, help="durée maximale d'une phrase (7)")
    a = p.parse_args()

    if a.maximum > LIMITE_QWEN:
        sys.exit(f"--maximum dépasse {LIMITE_QWEN:.0f} s, la limite de Qwen3-TTS.")

    table = pq.read_table(a.parquet)
    meta = table.drop_columns(["audio"]).to_pylist()
    audio = table.column("audio")
    for i, ligne in enumerate(meta):
        ligne["_i"] = i
        ligne["_ok"] = phrase_utilisable(ligne, a.phrase_min, a.phrase_max)
    meta.sort(key=lambda l: l["clip_id"])

    tous = list(candidats(meta, a.cible, a.maximum, a.silence))
    if not tous:
        sys.exit("Aucun candidat : élargir --phrase-min/--phrase-max ou baisser --cible.")
    # Candidats répartis sur tout le fichier, pour entendre plusieurs sessions.
    pas = max(1, len(tous) // a.nombre)
    choisis = tous[::pas][: a.nombre]

    a.sortie.mkdir(parents=True, exist_ok=True)
    blanc = np.zeros(int(a.silence * TAUX), dtype=np.int16)
    index = ["candidat\tduree_s\tsession\tclips\ttranscription"]
    for n, (groupe, _) in enumerate(choisis, 1):
        morceaux = []
        for k, ligne in enumerate(groupe):
            son, taux = sf.read(io.BytesIO(audio[ligne["_i"]].as_py()["bytes"]), dtype="int16")
            if taux != TAUX or son.ndim != 1:
                sys.exit(f"{ligne['clip_id']} : {taux} Hz, {son.ndim} canal(aux) ; attendu {TAUX} Hz mono.")
            if k:
                morceaux.append(blanc)
            morceaux.append(son)
        son = np.concatenate(morceaux)
        texte = " ".join(l["transcript"].strip() for l in groupe)
        nom = f"siwis-reference-{n:02d}"
        sf.write(a.sortie / f"{nom}.wav", son, TAUX, subtype="PCM_16")
        (a.sortie / f"{nom}.txt").write_text(texte + "\n", encoding="utf-8")
        duree = len(son) / TAUX
        index.append(f"{nom}\t{duree:.2f}\t{groupe[0]['session']}\t{','.join(l['clip_id'] for l in groupe)}\t{texte}")
        print(f"{nom}  {duree:5.2f} s  {texte}")

    (a.sortie / "candidats.tsv").write_text("\n".join(index) + "\n", encoding="utf-8")
    (a.sortie / "ATTRIBUTION.txt").write_text(ATTRIBUTION, encoding="utf-8")
    print(f"{len(choisis)} candidats dans {a.sortie}")


if __name__ == "__main__":
    main()
