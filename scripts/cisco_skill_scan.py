"""Run Cisco Skill Scanner against repository skills and agent profiles."""

import argparse
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT_ROOTS = ("plugins", "solutions", "applications", "agents")
LITELLM_BANNER_PREFIXES = ("Give Feedback / Get Help:", "LiteLLM.Info:")
ADJUDICATION_FAILURE_MARKER = "Adjudication is not producing verdicts"


@dataclass(frozen=True)
class ScanTargets:
    skills: tuple[Path, ...]
    agents: tuple[Path, ...]


def _ensure_inside(root: Path, path: Path) -> None:
    try:
        path.resolve().relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Chemin de scan hors du dépôt : {path}") from exc


def _ensure_no_symlink_components(root: Path, path: Path) -> None:
    current = path
    while current != root:
        if current.is_symlink():
            raise ValueError(f"Lien symbolique interdit pour le scan : {current}")
        current = current.parent


def _ensure_no_symlinks(path: Path) -> None:
    for current, directories, files in os.walk(path, followlinks=False):
        for name in directories + files:
            candidate = Path(current) / name
            if candidate.is_symlink():
                raise ValueError(f"Lien symbolique interdit pour le scan : {candidate}")


def changed_packages(root: Path, base: str) -> tuple[str, ...]:
    result = subprocess.run(
        ["git", "diff", "--name-only", "--diff-filter=ACMRT", f"{base}...HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if result.returncode:
        raise ValueError(f"Impossible d’identifier les packages modifiés : {result.stderr.strip()}")

    packages = set()
    for changed_path in result.stdout.splitlines():
        parts = Path(changed_path).parts
        if len(parts) > 1 and parts[0] in CONTENT_ROOTS:
            packages.add(Path(*parts[:2]).as_posix())
    return tuple(sorted(packages))


def discover_targets(root: Path, package_roots: tuple[str, ...] | None = None) -> ScanTargets:
    root = root.resolve()
    skills = []
    agents = []
    selected_roots = set(package_roots) if package_roots is not None else None

    for name in CONTENT_ROOTS:
        content_root = root / name
        if not content_root.is_dir():
            continue
        for package_root in content_root.iterdir():
            relative_root = package_root.relative_to(root).as_posix()
            if not package_root.is_dir() or (
                selected_roots is not None and relative_root not in selected_roots
            ):
                continue
            for path in package_root.rglob("*"):
                if not path.is_file():
                    continue
                if path.name == "SKILL.md":
                    skills.append(path)
                elif path.name.casefold().endswith(".agent.md"):
                    agents.append(path)

    for path in skills + agents:
        _ensure_inside(root, path)
        _ensure_no_symlink_components(root, path)

    return ScanTargets(
        skills=tuple(sorted(skills)),
        agents=tuple(sorted(agents)),
    )


def stage_targets(
    root: Path,
    staging_root: Path,
    package_roots: tuple[str, ...] | None = None,
) -> tuple[Path, Path, dict[str, str]]:
    root = root.resolve()
    skills_root = staging_root / "skills"
    agents_root = staging_root / "agent-profiles"
    skills_root.mkdir(parents=True)
    agents_root.mkdir(parents=True)
    targets = discover_targets(root, package_roots)
    agent_mapping = {}

    for skill_file in targets.skills:
        source_dir = skill_file.parent
        _ensure_no_symlinks(source_dir)
        destination = skills_root / source_dir.relative_to(root)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source_dir, destination)

    for index, agent_file in enumerate(targets.agents, start=1):
        destination = agents_root / f"profile-{index:04d}" / "SKILL.md"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(agent_file, destination)
        staged_path = destination.relative_to(staging_root).as_posix()
        agent_mapping[staged_path] = agent_file.relative_to(root).as_posix()

    return skills_root, agents_root, agent_mapping


def _run_scan(
    scanner: str,
    target_root: Path,
    lenient: bool,
    root: Path,
    use_llm_judge: bool = False,
) -> subprocess.CompletedProcess:
    command = [
        scanner,
        "scan-all",
        str(target_root),
        "--recursive",
        "--format",
        "markdown",
        "--fail-on-severity",
        "high",
    ]
    if lenient:
        command.append("--lenient")
    if use_llm_judge:
        command.append("--adjudicate")
    environment = os.environ.copy()
    environment["NO_COLOR"] = "1"
    environment.pop("CAPGEMINI_API_KEY", None)
    return subprocess.run(
        command,
        cwd=root,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
        check=False,
    )


def _append_scan_result(
    report: list[str], result: subprocess.CompletedProcess, staged_root: Path, label: str
) -> bool:
    # LiteLLM prints a help banner on stdout for every failed call; the cause is on stderr.
    output = "\n".join(
        line
        for line in result.stdout.splitlines()
        if not line.strip().startswith(LITELLM_BANNER_PREFIXES)
    )
    output = output.replace(str(staged_root), label).strip()
    errors = result.stderr.replace(str(staged_root), label).strip()
    if ADJUDICATION_FAILURE_MARKER in errors:
        report.extend(
            (
                "> **Adjudication LLM sans verdict** : l’appel au modèle a échoué. Les constats gardent "
                "leur sévérité statique d’origine. Cause dans la sortie d’erreur ci-dessous.",
                "",
            )
        )
    report.append(output or "Le scanner n’a produit aucun rapport.")
    if errors:
        report.extend(("", "### Sortie d’erreur", "", "```text", errors, "```"))
    if result.returncode:
        report.extend(("", f"Le scanner a terminé avec le code `{result.returncode}`."))
    return bool(result.returncode)


def scan_repository(
    root: Path,
    scanner: str = "skill-scanner",
    base: str | None = None,
    package_roots: tuple[str, ...] | None = None,
    use_llm_judge: bool = False,
) -> tuple[int, str]:
    root = root.resolve()
    report = [
        "# Cisco Skill Scanner",
        "",
        (
            "Analyse statique avec adjudication LLM : le fournisseur peut recevoir le contexte "
            "des constats statiques HIGH ou CRITICAL."
            if use_llm_judge
            else "Analyse locale sans LLM : aucun contenu n’est envoyé à un fournisseur de modèle."
        ),
        "Les constats HIGH ou CRITICAL font échouer le contrôle ; les autres restent dans le rapport.",
        "",
    ]

    try:
        if not root.is_dir():
            raise ValueError(f"Racine de dépôt introuvable : {root}")
        if use_llm_judge and not all(
            os.environ.get(name, "").strip()
            for name in ("SKILL_SCANNER_LLM_API_KEY", "SKILL_SCANNER_LLM_MODEL")
        ):
            raise ValueError(
                "L’adjudication LLM est demandée, mais SKILL_SCANNER_LLM_API_KEY ou "
                "SKILL_SCANNER_LLM_MODEL n’est pas configuré."
            )
        if base and package_roots is not None:
            raise ValueError("Choisir une base Git ou des packages explicites, pas les deux.")
        if base:
            package_roots = changed_packages(root, base)
        with tempfile.TemporaryDirectory(prefix="agent-hub-cisco-scan-") as temporary:
            staging_root = Path(temporary)
            skills_root, agents_root, agent_mapping = stage_targets(root, staging_root, package_roots)
            targets = discover_targets(root, package_roots)
            exit_code = 0

            if targets.skills:
                report.extend(("## Skills", ""))
                result = _run_scan(scanner, skills_root, False, root, use_llm_judge)
                if _append_scan_result(report, result, skills_root, "skills"):
                    exit_code = 1
            else:
                report.extend(("## Skills", "", "Aucun fichier `SKILL.md` trouvé.", ""))

            if targets.agents:
                report.extend(("## Profils d’agents", ""))
                report.append(
                    "Les profils `.agent.md` sont analysés en mode lenient, comme des instructions "
                    "Markdown. Les résultats utilisent un chemin de staging ; correspondances :"
                )
                report.append("")
                report.extend(
                    f"- `{staged}` → `{source}`"
                    for staged, source in sorted(agent_mapping.items())
                )
                report.append("")
                result = _run_scan(scanner, agents_root, True, root, use_llm_judge)
                if _append_scan_result(report, result, agents_root, "agent-profiles"):
                    exit_code = 1
            else:
                report.extend(("## Profils d’agents", "", "Aucun fichier `*.agent.md` trouvé.", ""))

            return exit_code, "\n".join(report) + "\n"
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        report.extend(("## Erreur d’exécution", "", f"`{exc}`"))
        return 2, "\n".join(report) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Scanner les skills et profils d’agents avec Cisco Skill Scanner.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--scanner", default="skill-scanner")
    parser.add_argument("--base", help="SHA de base ; limite le scan aux packages modifiés.")
    parser.add_argument(
        "--use-llm-judge",
        action="store_true",
        help="Active l’adjudication LLM Cisco pour les constats statiques HIGH ou CRITICAL.",
    )
    args = parser.parse_args()

    exit_code, content = scan_repository(
        args.root, args.scanner, args.base, use_llm_judge=args.use_llm_judge
    )
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(content, encoding="utf-8")
    print(content)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
