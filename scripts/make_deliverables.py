"""Build docs/rapport.pdf and docs/presentation.pptx from the real training outputs.

Run it after training. Without results it still builds, with every result marked as pending.
It reads results/ only, never smoke/: synthetic test numbers can't reach the report.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
RES, REP, GEN = ROOT / "results", ROOT / "docs" / "report", ROOT / "docs" / "report" / "generated"
SHOTS = ROOT / "docs" / "screenshots"
PENDING = "Résultats non disponibles : lancer l'entraînement puis \\texttt{scripts/make\\_deliverables.py}."
NAMES = {"V0_cnn": "CNN", "V1_effnet_frozen": "EffNetB0 gelé", "V2_effnet_finetuned": "EffNetB0 affiné",
         "U1_logreg": "Rég. logistique", "U2_xgboost": "XGBoost", "U3_mlp": "MLP URL",
         "M1_early": "Fusion précoce", "M2_intermediate": "Fusion intermédiaire", "M3_late": "Fusion tardive"}


def read(name):
    p = RES / name
    if not p.exists():
        return None
    return pd.read_csv(p) if p.suffix == ".csv" else json.loads(p.read_text())


def fr(v, pct=True):
    if v is None or pd.isna(v):
        return "--"
    return f"{v * 100 if pct else v:.1f}".replace(".", ",")


def box(text):
    return f"\\begin{{center}}\\fbox{{\\parbox{{0.85\\linewidth}}{{\\centering {text}}}}}\\end{{center}}\n"


def figure(path: Path, caption, width="0.85"):
    if not path.exists():
        return ""
    (REP / "figures").mkdir(exist_ok=True)
    shutil.copy(path, REP / "figures" / path.name)  # LaTeX only reads inside its own folder
    return ("\\begin{figure}[H]\\centering"
            f"\\includegraphics[width={width}\\linewidth,height=8cm,keepaspectratio]{{figures/{path.name}}}"
            f"\\caption{{{caption}}}\\end{{figure}}\n")


def table(df, cols, heads, caption):
    rows = "".join(f"{NAMES.get(r['model'], r['model'])} & " + " & ".join(
        fr(r[c], c != "inference_ms") for c in cols) + r"\\" + "\n" for _, r in df.iterrows())
    return (f"\\begin{{table}}[H]\\centering\\small\\caption{{{caption}}}\\begin{{tabular}}{{l{'r' * len(cols)}}}\\toprule\n"
            f"Modèle & {' & '.join(heads)}\\\\\\midrule\n{rows}\\bottomrule\\end{{tabular}}\\end{{table}}\n")


def analyse(cmp, report, stats):
    """Sentences derived strictly from the numbers."""
    out = []
    for prefix, label in (("V", "visuel"), ("U", "URL"), ("M", "multimodal")):
        sub = cmp[cmp.model.str.startswith(prefix)]
        if len(sub):
            b = sub.loc[sub.f1.idxmax()]
            out.append(f"Meilleur modèle {label} (F1 test) : {NAMES[b.model]}, F1 {fr(b.f1)} %, "
                       f"rappel {fr(b.recall)} %, taux de faux négatifs {fr(b.fnr)} %.")
    if not report.get("paired"):
        out.append("La source utilisée ne fournit pas de paires URL--capture : la question de la fusion (Q2) reste "
                   "sans réponse.")
    elif stats:
        lo, hi = stats["f1_diff_ci95"]
        p = stats["mcnemar_exact_p"]
        if p < 0.05 and lo > 0:
            verdict = "La fusion intermédiaire améliore significativement le F1 par rapport au meilleur modèle unimodal"
        elif p < 0.05 and hi < 0:
            verdict = "La fusion intermédiaire est significativement moins bonne que le meilleur modèle unimodal"
        else:
            verdict = "Aucune supériorité significative de la fusion intermédiaire n'est démontrée"
        out.append(f"{verdict} ({NAMES[stats['compared'][1]]}) : McNemar $p={p:.3g}$, intervalle à 95 % de l'écart "
                   f"de F1 [{fr(lo)} ; {fr(hi)}] points.")
    rules = report.get("url_shortcut_rule_accuracy")
    if rules:
        worst = max(rules.values())
        out.append(f"La meilleure règle triviale sur l'URL brute atteint {fr(worst)} % d'exactitude"
                   + (" : les scores des modèles d'URL doivent être interprétés avec prudence." if worst > 0.8 else "."))
    return out


def build_tex(cmp, report, stats):
    GEN.mkdir(parents=True, exist_ok=True)
    team = json.loads((REP / "team.json").read_text(encoding="utf-8"))
    (GEN / "meta.tex").write_text(
        f"\\newcommand{{\\Students}}{{{' \\\\ '.join(team['students'])}}}\n\\newcommand{{\\Programme}}{{{team['programme']}}}\n"
        f"\\newcommand{{\\Supervisor}}{{{team['supervisor']}}}\n\\newcommand{{\\Year}}{{{team['year']}}}\n", encoding="utf-8")
    parts = {k: box(PENDING) for k in ("data", "eda", "results", "discussion")}
    parts["conclusion"] = "Les conclusions chiffrées seront établies après l'entraînement."
    shots = "".join(figure(p, f"Interface : {p.stem.replace('_', ' ')}", "0.7") for p in sorted(SHOTS.glob("*.png"))[:2])
    parts["screenshots"] = shots
    if report:
        src = {"phish360": "Phish360", "zenodo": "Zenodo 23477065"}[report["source"]]
        parts["data"] = (f"\\textbf{{Source effectivement utilisée : {src}}} : {report['raw_images']} captures et "
                         f"{report['raw_urls']} URL lues avant nettoyage. Données appariées : "
                         f"{'oui' if report['paired'] else 'non'}.\n")
        rows = ""
        for key, label in (("images", "Captures"), ("urls", "URL")):
            for split, fr_split in (("train", "entraînement"), ("val", "validation"), ("test", "test")):
                if key in report and split in report[key]:
                    c = report[key][split]
                    rows += f"{label} & {fr_split} & {c['legitimate']} & {c['phishing']}\\\\\n"
        eda = ("\\begin{table}[H]\\centering\\caption{Effectifs après nettoyage}\\begin{tabular}{llrr}\\toprule\n"
               f"Modalité & Sous-ensemble & Légitime & Phishing\\\\\\midrule\n{rows}\\bottomrule\\end{{tabular}}\\end{{table}}\n")
        if report.get("url_shortcut_rule_accuracy"):
            r = report["url_shortcut_rule_accuracy"]
            eda += ("Exactitude d'une règle unique sur l'URL brute (diagnostic de biais) : commence par https "
                    f"{fr(r['starts_https'])} \\%, contient www {fr(r['has_www'])} \\%, sans chemin {fr(r['no_path'])} \\%.\n")
        parts["eda"] = eda
    if cmp is not None and report:
        perf = table(cmp, ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"],
                     ["Exact.", "Préc.", "Rappel", "F1", "ROC", "PR"], "Performances sur le jeu de test (\\%)")
        err = table(cmp, ["fpr", "fnr", "inference_ms"], ["FPR (\\%)", "FNR (\\%)", "Inférence (ms)"],
                    "Taux d'erreur et temps d'inférence")
        runs = int(cmp.runs.max())
        figs = figure(RES / "confusion_matrix.png", "Matrices de confusion (test)", "0.8")
        for name, cap in (("roc_all", "Courbes ROC"), ("pr_all", "Courbes précision--rappel"),
                          ("roc_visual", "Courbes ROC, modèles visuels"), ("roc_url", "Courbes ROC, modèles d'URL"),
                          ("curves_V2_effnet", "Perte et exactitude, EfficientNetB0 affiné"),
                          ("curves_V0_cnn", "Perte et exactitude, CNN")):
            figs += figure(RES / "figures" / f"{name}.png", cap, "0.75")
        note = (f"Moyennes sur {runs} graines." if runs > 1 else
                "Une seule exécution par modèle : la variabilité due à l'initialisation n'est pas mesurée.")
        parts["results"] = perf + err + note + "\n" + figs
        sentences = analyse(cmp, report, stats)
        parts["discussion"] = "\n".join(s.replace(" %", " \\%") for s in sentences) + "\n\n"
        parts["conclusion"] = sentences[-2 if len(sentences) > 1 else -1].replace(" %", " \\%")
    for name, text in parts.items():
        (GEN / f"{name}.tex").write_text(text, encoding="utf-8")


def compile_pdf():
    if not shutil.which("pdflatex"):
        print("pdflatex not found: LaTeX sources written, PDF not built.")
        return
    for _ in range(2):
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "rapport.tex"],
                           cwd=REP, capture_output=True, text=True, errors="replace")
        if r.returncode:
            raise SystemExit(r.stdout[-2000:])
    shutil.move(REP / "rapport.pdf", ROOT / "docs" / "rapport.pdf")
    for ext in ("aux", "log", "toc", "out"):
        (REP / f"rapport.{ext}").unlink(missing_ok=True)


NAVY, CYAN, WHITE, GREY = RGBColor(11, 18, 32), RGBColor(56, 189, 248), RGBColor(230, 237, 247), RGBColor(147, 164, 191)


def text(slide, x, y, w, h, lines, size=20, color=WHITE, bold=False):
    tf = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text, p.space_after = line, Pt(10)
        p.font.size, p.font.color.rgb, p.font.bold = Pt(size), color, bold


def picture(slide, path, x, y, w, h):
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y))
    k = min(Inches(w) / pic.width, Inches(h) / pic.height)
    pic.width, pic.height = int(pic.width * k), int(pic.height * k)


def build_pptx(cmp, report, stats):
    team = json.loads((REP / "team.json").read_text(encoding="utf-8"))
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    def slide(title, notes):
        s = prs.slides.add_slide(prs.slide_layouts[5])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = NAVY
        s.shapes.title.text = title
        p = s.shapes.title.text_frame.paragraphs[0]
        p.font.size, p.font.color.rgb, p.font.bold = Pt(32), CYAN, True
        s.shapes.title.left, s.shapes.title.top = Inches(0.6), Inches(0.3)
        s.shapes.title.width, s.shapes.title.height = Inches(12.1), Inches(1)
        s.notes_slide.notes_text_frame.text = notes
        return s

    def bullets(s, items, width=12.0):
        text(s, 0.7, 1.6, width, 5.3, items)

    s = slide("PhishGuard AI", "Présenter l'équipe et le sujet.")
    text(s, 0.7, 2.0, 12, 1.5, ["Détection multimodale et explicable du phishing Web par Deep Learning"], 28)
    text(s, 0.7, 4.2, 12, 2.5, [*team["students"], f"Encadrante : {team['supervisor']}"], 18, GREY)
    bullets(slide("Problème et utilisateurs", "Insister sur le coût d'un faux négatif."), [
        "Des sites frauduleux imitent des sites de confiance pour voler des données",
        "Utilisateurs visés : internautes, étudiants, équipes de sensibilisation",
        "Question : combiner capture d'écran et URL améliore-t-il la détection ?",
        "Prototype pédagogique, pas une solution de sécurité"])
    data = ["Phish360 (préféré) : URL et captures appariées",
            "Zenodo 23477065 : source de secours, CC BY 4.0"]
    if report:
        data = [f"Source utilisée : {report['source']}",
                f"{report['raw_images']} captures et {report['raw_urls']} URL avant nettoyage"]
    bullets(slide("Données et prétraitement", "Expliquer les fuites de données et le biais https/www."), [
        *data, "Découpage 70/15/15 groupé par domaine et capture quasi identique",
        "Image 224×224 sans déformation ; 18 caractéristiques lexicales d'URL",
        "Schéma et www retirés pour éviter un raccourci"])
    bullets(slide("Modèles et améliorations", "Référence puis amélioration."), [
        "Image : CNN de référence → EfficientNetB0 gelé → EfficientNetB0 affiné",
        "URL : régression logistique, XGBoost, MLP",
        "TensorFlow/Keras ; arrêt anticipé, taux adaptatif, sauvegarde du meilleur modèle",
        "Calibration par température et seuil choisis sur la validation"])
    bullets(slide("Fusion et explicabilité", "Les explications décrivent le modèle, pas la vérité."), [
        "Fusion précoce, intermédiaire (principale) et tardive",
        "Grad-CAM : zones de la capture qui influencent le modèle visuel",
        "URL : contributions de type SHAP",
        "Fusion : valeurs de Shapley exactes à deux modalités"])
    bullets(slide("Architecture de l'application", "Montrer le flux de bout en bout."), [
        "Utilisateur → React/TypeScript → FastAPI → prétraitement → modèles → résultat JSON",
        "SQLite : historique et retours ; export CSV ; statistiques",
        "Modèles chargés une fois ; erreurs gérées ; URL jamais visitée"])
    s = slide("Interface", "Décrire les pages principales.")
    shots = sorted(SHOTS.glob("*.png"))[:2]
    for i, p in enumerate(shots):
        picture(s, p, 0.5 + i * 6.3, 1.6, 6.0, 5.3)
    if not shots:
        bullets(s, ["Accueil, Image, URL, Multimodal, Historique, Statistiques, À propos"])
    s = slide("Résultats expérimentaux", "Commenter d'abord le rappel et les faux négatifs.")
    if cmp is None:
        bullets(s, ["EN ATTENTE DE L'ENTRAÎNEMENT", "Lancer scripts/make_deliverables.py après l'entraînement"])
    else:
        cols = ["accuracy", "precision", "recall", "f1", "pr_auc", "fnr"]
        grid = s.shapes.add_table(len(cmp) + 1, len(cols) + 1, Inches(0.7), Inches(1.5), Inches(12), Inches(3.6)).table
        heads = ["Modèle", "Exactitude", "Précision", "Rappel", "F1", "PR-AUC", "FNR"]
        values = [heads] + [[NAMES[r.model]] + [fr(r[c]) + " %" for c in cols] for _, r in cmp.iterrows()]
        for i, row in enumerate(values):
            for j, v in enumerate(row):
                grid.cell(i, j).text = v
                grid.cell(i, j).text_frame.paragraphs[0].font.size = Pt(13)
        text(s, 0.7, 5.8, 12, 1.5, [t.replace("$", "") for t in analyse(cmp, report, stats)[-2:]], 15)
    bullets(slide("Démonstration", "Suivre docs/demo_script.md."), [
        "1. Démarrer l'API et l'interface", "2. Analyser une capture et lire Grad-CAM",
        "3. Analyser une URL puis les deux ensemble", "4. Provoquer une erreur : URL invalide",
        "5. Historique, retour utilisateur et statistiques"])
    bullets(slide("Limites et perspectives", "Conclure honnêtement."), [
        "Données vieillissantes et biais de collecte possibles",
        "Robustesse aux attaques adverses non évaluée",
        "Perspectives (non implémentées) : texte HTML, logo–domaine, évaluation temporelle, extension navigateur"])
    assert len(prs.slides) == 10
    prs.save(ROOT / "docs" / "presentation.pptx")


if __name__ == "__main__":
    cmp, report, stats = read("comparison.csv"), read("dataset_report.json"), read("statistics.json")
    if report and report["source"] == "smoke":
        raise SystemExit("results/ holds synthetic test output: refusing to put it in the report.")
    build_tex(cmp, report, stats)
    build_pptx(cmp, report, stats)
    compile_pdf()
    print("Written: docs/presentation.pptx, docs/rapport.pdf" + ("" if cmp is not None else "  (results PENDING)"))
