"""Assemble real browser captures, French narration and a selectable subtitle track."""
import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
CAP = HERE / "capture"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def run(*args):
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def timestamp(seconds):
    h, remainder = divmod(round(seconds * 1000), 3600000)
    m, remainder = divmod(remainder, 60000)
    s, ms = divmod(remainder, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def main():
    data = json.loads((CAP / "results.json").read_text(encoding="utf-8"))
    results, shots = data["results"], dict(data["shots"])
    retry_dir = HERE / "capture_retry"
    retry = json.loads((retry_dir / "results.json").read_text(encoding="utf-8"))
    retry_khul = bool(retry["results"].get("khul", {}).get("sources"))
    if retry_khul:
        results["khul"] = retry["results"]["khul"]
        shots["06_khul"] = dict(retry["shots"])["06_khul"]

    def answer(key, good):
        result = results.get(key, {})
        if result.get("status") == "completed":
            return good
        if key == "chikak" and result.get("status") == "needs_review":
            return "Les quatre articles attendus sont présents. L’interface indique les limites des textes et demande une revue humaine. Le score reste toutefois à soixante et onze pour cent sur cet exemple."
        if key == "consentement" and result.get("sources"):
            return "Je pose ensuite une question en arabe sur le consentement mutuel. Le corpus retourne l’article cent quatorze, et l’interface demande une revue."
        if key == "khul" and result.get("sources"):
            return "Après un premier échec, un nouvel essai sur le khoul retrouve les articles cent quinze à cent vingt. Une revue humaine reste demandée."
        if result.get("status") in ("degraded", "needs_review"):
            return "L’écran indique une analyse incomplète ou une revue nécessaire. On peut ouvrir les références retournées lorsqu’elles sont disponibles."
        if result.get("http") == 503:
            return "Pendant cette passe, le service affiche une indisponibilité temporaire. La capture montre le message d’erreur reçu dans le navigateur."
        return "L’envoi a été tenté pendant la capture. Cette étape n’a pas produit de réponse exploitable."

    def saved(key, success):
        return success if results.get(key, {}).get("http") in (200, 201) else "La démarche est visible dans le navigateur. Cette exécution n’a pas confirmé son enregistrement."

    plans = [
        ("01_accueil", "Voici Al Moustachar, une plateforme bilingue pour consulter le droit marocain et organiser ses démarches. Cette démonstration a été enregistrée dans le navigateur avec des dossiers fictifs."),
        ("02_arabe", "Depuis l’accueil, le bouton de langue bascule l’interface en arabe. Le sens de lecture s’inverse. Le retour au français restaure la navigation de gauche à droite."),
        ("03_navigation", "Une fois connecté, le compte citoyen retrouve le tableau de bord. Les menus du haut regroupent les consultations et les démarches. Le profil détermine les outils visibles."),
        ("04_chikak_question", "Première question, le divorce pour discorde, aussi appelé Chikak. Dans ce cas, la recherche cible les articles quatre-vingt-quatorze à quatre-vingt-dix-sept de la Moudawana."),
        ("04_chikak", answer("chikak", "La réponse s’affiche avec ses références. Je les ouvre pour retrouver les articles utilisés et vérifier sur quels passages du corpus elle s’appuie.")),
        ("05_consentement", answer("consentement", "Je pose ensuite une question en arabe sur le consentement mutuel. La recherche cible l’article cent quatorze de la Moudawana.")),
        ("06_khul", answer("khul", "Je demande aussi quels articles encadrent le khoul. Le navigateur permet de consulter la réponse et les références retournées.")),
        ("07_abstention", answer("abstention", "Je demande quel article encadre une installation sur Mars. Ce cas vérifie que l’assistant sait s’arrêter lorsque les textes manquent et qu’il demande une revue.")),
        ("09_efiling", "Passons au dépôt électronique. Je remplis une requête avec des parties fictives et les informations du litige. Le dépôt est enregistré dans la plateforme."),
        ("10_depot", saved("efiling", "Le dépôt aboutit. L’écran affiche une référence qui servira à retrouver le dossier dans les démarches.")),
        ("11_suivi", "Dans le suivi, la référence permet d’ouvrir le dossier et de consulter les étapes enregistrées."),
        ("12_mediation", saved("mediation", "La médiation offre un autre parcours. Je crée une demande de résolution amiable et la plateforme confirme son enregistrement.")),
        ("13_audit", "Pour l’audit documentaire, je colle un extrait fictif de bail commercial qui prévoit une résiliation sans mise en demeure."),
        ("14_audit_resultat", "L’audit retourne l’article trente-trois de la loi sur les baux commerciaux et indique qu’une revue humaine est requise."),
        ("15_juriste", "Le profil avocat ouvre le portail de revue juridique. Les éléments affichés ici appartiennent à l’environnement de démonstration."),
        ("16_admin", "Le profil administrateur donne accès à la supervision. Depuis une même plateforme, chaque rôle retrouve les outils nécessaires pour consulter, préparer ou suivre une démarche."),
    ]
    montage = CAP / "montage"
    montage.mkdir(exist_ok=True)
    cues, manifest = [], []
    elapsed = 0
    for index, (name, narration) in enumerate(plans):
        if name not in shots:
            continue
        source = retry_dir if name == "06_khul" and retry_khul else CAP
        text_path, wav_path, clip = (montage / f"{index:02}.{ext}" for ext in ("txt", "wav", "mp4"))
        text_path.write_text(narration, encoding="utf-8")
        subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(HERE / "voice.ps1"), str(text_path), str(wav_path)], check=True)
        with wave.open(str(wav_path), "rb") as voice:
            spoken = voice.getnframes() / voice.getframerate()
        duration = round(max(3.5, spoken + .85) * 24) / 24
        # Show a brief continuous browser excerpt, then hold the corresponding
        # captured frame so viewers can read it during narration.
        motion = min(2, max(0, shots[name] - .2))
        masks = {
            "11_suivi": "drawbox=x=470:y=72:w=344:h=186:color=0xf9f7f1:t=fill",
            "12_mediation": "drawbox=x=415:y=779:w=490:h=21:color=0xf8fafc:t=fill",
            "16_admin": "drawbox=x=1010:y=111:w=171:h=36:color=0xf4efff:t=fill",
        }
        if name in masks or name == "15_juriste":
            motion = 0
        if motion >= .7:
            run("-ss", shots[name] - motion, "-i", source / "parcours_brut.webm", "-loop", "1",
                "-i", source / f"{name}.png", "-i", wav_path,
                "-filter_complex", f"[0:v]fps=24,trim=duration={motion},setpts=PTS-STARTPTS,setsar=1[a];[1:v]fps=24,trim=duration={duration},setpts=PTS-STARTPTS,setsar=1[b];[a][b]concat=n=2:v=1:a=0[v]",
                "-map", "[v]", "-map", "2:a", "-af", "adelay=200,apad", "-t", duration,
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", clip)
        else:
            visual_filter = ["-vf", masks[name]] if name in masks else []
            run("-loop", "1", "-i", source / f"{name}.png", "-i", wav_path, "-r", 24,
                *visual_filter, "-af", "adelay=200,apad", "-t", duration, "-c:v", "libx264", "-preset", "ultrafast",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", clip)
        manifest.append(f"file '{clip.name}'")
        words = narration.split()
        for offset in range(0, len(words), 10):
            start = elapsed + .2 + spoken * offset / len(words)
            end = elapsed + .2 + spoken * min(offset + 10, len(words)) / len(words)
            cues.append(f"{len(cues) + 1}\n{timestamp(start)} --> {timestamp(end)}\n{' '.join(words[offset:offset+10])}\n")
        elapsed += duration
    manifest_path = montage / "concat.txt"
    manifest_path.write_text("\n".join(manifest), encoding="ascii")
    captions = HERE / "demo_capture_fr.srt"
    captions.write_text("\n".join(cues), encoding="utf-8")
    speed = max(1.0, elapsed / 163)
    combined = montage / "combined.mp4"
    run("-f", "concat", "-safe", "0", "-i", manifest_path, "-c", "copy", combined)
    if speed > 1:
        lines = captions.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            if " --> " in line:
                def rescale(tc):
                    h, m, rest = tc.split(":")
                    return timestamp((int(h) * 3600 + int(m) * 60 + float(rest.replace(",", "."))) / speed)
                lines[index] = " --> ".join(map(rescale, line.split(" --> ")))
        captions.write_text("\n".join(lines) + "\n", encoding="utf-8")
        adjusted = montage / "timed.mp4"
        run("-i", combined, "-vf", f"setpts=PTS/{speed}", "-af", f"atempo={speed}", "-c:v", "libx264", "-preset", "ultrafast", adjusted)
        combined = adjusted
    run("-i", combined, "-i", captions, "-map", "0:v", "-map", "0:a", "-map", "1:0", "-c:v", "copy", "-c:a", "copy",
        "-c:s", "mov_text", "-metadata:s:s:0", "language=fra", "-disposition:s:0", "default",
        "-movflags", "+faststart", HERE / "demo_al_moustachar.mp4")
    print(f"Montage: {len(manifest)} plans, {elapsed / speed:.1f} secondes")


if __name__ == "__main__":
    main()
