"""Exécute la supervision de façon informative sur les packages modifiés d'une PR."""

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_supervision
import agent_quality_gate

MAX_SUMMARY_BYTES = 1_048_576


def text_block(value: str) -> str:
    safe = value.encode("utf-8", errors="backslashreplace").decode("utf-8")
    return f"<pre>{html.escape(safe)}</pre>\n\n"


def render_report(package: str, report: dict) -> str:
    heading = html.escape(package)
    result = f"<h3>Package <code>{heading}</code></h3>\n\n"
    result += "**Statut**\n\n" + text_block(str(report.get("statut", "inconnu")))
    if "erreur" in report:
        result += "**Erreur**\n\n" + text_block(str(report["erreur"]))
    agents = report.get("agents", {})
    if not isinstance(agents, dict):
        raise ValueError("Format des analyses des agents invalide.")
    for role, label in (
        ("securite", "Sécurité"),
        ("conformite", "Conformité"),
        ("qualite", "Qualité"),
        ("orchestrateur", "Orchestrateur"),
    ):
        review = report.get(role) if role == "orchestrateur" else agents.get(role)
        result += f"#### {label}\n\n"
        if review is None:
            result += "Analyse non disponible.\n\n"
            continue
        review = agent_supervision.validate_review(review, role)
        result += "**Synthèse**\n\n" + text_block(review["resume"])
        if not review["constats"]:
            result += "Aucun constat rapporté par cet agent.\n\n"
        for index, finding in enumerate(review["constats"], start=1):
            result += f"**Constat {index} — {finding['severite']}**\n\n"
            for key, title in (
                ("description", "Description"),
                ("preuve", "Preuve"),
                ("recommandation", "Recommandation"),
            ):
                result += f"**{title}**\n\n" + text_block(finding[key])
    result += (
        "<details>\n<summary>Rapport JSON complet, analyses statiques comprises</summary>\n\n"
        + text_block(json.dumps(report, ensure_ascii=False, indent=2))
        + "</details>\n\n"
    )
    return result


def changed_packages(root: Path, base: str) -> list[str]:
    if not re.fullmatch(r"[0-9a-f]{40,64}", base):
        raise ValueError("SHA de base invalide.")
    safe_root = root.resolve().as_posix()
    result = subprocess.run(
        ["git", "-c", f"safe.directory={safe_root}", "-C", str(root), "diff", "--name-only", "--no-renames",
         "--diff-filter=ACMRT", "-z", base, "HEAD", "--"],
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise ValueError("Impossible de déterminer les packages modifiés.")
    packages = set()
    for raw_path in result.stdout.split(b"\0"):
        if not raw_path:
            continue
        parts = PurePosixPath(raw_path.decode("utf-8")).parts
        if not parts or parts[0] not in agent_quality_gate.ENTRY_KINDS:
            continue
        if len(parts) < 2:
            raise ValueError("Le chemin d'un dossier de contenu est invalide.")
        name = parts[1]
        if any(ord(char) < 32 or ord(char) == 127 for char in name):
            raise ValueError("Un nom de package contient des caractères de contrôle.")
        packages.add(f"{parts[0]}/{name}")
    return sorted(packages)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Superviser les packages modifiés d'une pull request.")
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        packages = changed_packages(args.root, args.base)
        args.report_dir.mkdir(parents=True, exist_ok=False)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Supervision PR interrompue : {error}", file=sys.stderr)
        return 1

    failed = 0
    rendered_reports = []
    for index, package in enumerate(packages, start=1):
        report_path = args.report_dir / f"package-{index:04d}.json"
        try:
            code = agent_supervision.main([
                "--root", str(args.root),
                "--config", str(args.config),
                "--entry", package,
                "--report", str(report_path),
                "--autoriser-envoi",
            ])
        except SystemExit as error:
            code = error.code if isinstance(error.code, int) else 1
        if code:
            if not report_path.exists():
                report_path.write_text(json.dumps({
                    "package": package,
                    "statut": "incomplet",
                    "erreur": "La supervision n'a pas pu démarrer ; consulter les logs du job.",
                }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
            if not isinstance(report, dict):
                raise ValueError("Le rapport JSON n'est pas un objet.")
            rendered_reports.append(render_report(package, report))
        except (OSError, UnicodeError, ValueError, agent_supervision.SupervisionError) as error:
            print(f"Impossible d'afficher le rapport {index} : {error}", file=sys.stderr)
            rendered_reports.append(
                f"<h3>Package <code>{html.escape(package)}</code></h3>\n\n"
                "Rapport illisible ou invalide ; consulter les logs et l'artefact.\n\n"
            )
            code = 1
        failed += int(bool(code))

    artifact_note = (
        "Les rapports JSON sont également dans l'artefact du workflow ; le résumé et "
        "l'artefact peuvent contenir des données sensibles."
        if packages else "Aucun package à superviser ; aucun rapport n'a été produit."
    )
    header = (
        "## Supervision agentique — mode test\n\n"
        f"- Packages détectés : **{len(packages)}**\n"
        f"- Supervisions incomplètes : **{failed}**\n"
        f"- {artifact_note}\n"
        "- Une revue humaine reste nécessaire ; ce contrôle ne bloque pas la PR.\n"
        "\n"
    )
    try:
        existing_size = args.summary.stat().st_size if args.summary.exists() else 0
        limit_note = (
            "\n**Résumé incomplet : la limite de 1 Mio par étape GitHub Actions "
            "ne permet pas d'afficher tous les rapports. Consulter l'artefact JSON.**\n"
        )
        header_bytes = header.encode("utf-8")
        note_bytes = limit_note.encode("utf-8")
        encoded_reports = [report.encode("utf-8") for report in rendered_reports]
        parts = [header_bytes]
        size = existing_size + len(header_bytes)
        omitted = 0
        if size + sum(len(report) for report in encoded_reports) <= MAX_SUMMARY_BYTES:
            parts.extend(encoded_reports)
        else:
            if size + len(note_bytes) > MAX_SUMMARY_BYTES:
                raise OSError("La limite du résumé GitHub est déjà presque atteinte.")
            for encoded in encoded_reports:
                if size + len(encoded) + len(note_bytes) > MAX_SUMMARY_BYTES:
                    omitted += 1
                else:
                    parts.append(encoded)
                    size += len(encoded)
        if omitted:
            parts.append(note_bytes)
            print(f"Résumé incomplet : {omitted} rapport(s) dépassent la limite GitHub.", file=sys.stderr)
        with args.summary.open("ab") as output:
            output.write(b"".join(parts))
    except OSError as error:
        print(f"Impossible d'écrire le résumé : {error}", file=sys.stderr)
        return 1
    return int(failed > 0 or omitted > 0)


if __name__ == "__main__":
    raise SystemExit(main())
