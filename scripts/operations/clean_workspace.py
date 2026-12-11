from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
MAX_LINES_PER_FILE = 300


def run_step(name: str, cmd: list[str], *, cwd: Path = ROOT) -> None:
    """Executa um comando do gate na raiz e propaga seu código de falha."""
    print(f"[{name}] executando: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def validate_structure() -> None:
    """Confere os arquivos obrigatórios e o limite de linhas da aplicação."""
    required_paths = [
        ROOT / ".env.example",
        ROOT / ".python-version",
        ROOT / "pyproject.toml",
        ROOT / ".gitattributes",
        ROOT / ".gitignore",
        ROOT / ".gitleaks.toml",
        ROOT / ".pre-commit-config.yaml",
        ROOT / ".github" / "workflows.md",
        ROOT / ".github" / "workflows" / "ci.yml",
        ROOT / ".github" / "actions" / "ci" / "setup-python" / "action.yml",
        ROOT / ".github" / "actions" / "ci" / "validate-commitlint" / "action.yml",
        ROOT / ".github" / "actions" / "ci" / "release" / "action.yml",
        ROOT / ".github" / "actions" / "shared" / "pipeline-summary" / "action.yml",
        ROOT / "config" / "python.json",
        ROOT / "linters" / "commitlint.config.mjs",
        ROOT / "linters" / "releaserc.json",
        ROOT / "linters" / "README.md",
        ROOT / "linters" / "git-hooks" / "install.sh",
        ROOT / "AGENTS.md",
        ROOT / "prompt-model.md",
        ROOT / ".agents" / "README.md",
        ROOT / ".agents" / "rules" / "architecture-hexagonal-ddd.md",
        ROOT / ".agents" / "rules" / "flagship-dtw-policy.md",
        ROOT / ".agents" / "rules" / "revolut-mip-policy.md",
        ROOT / ".agents" / "rules" / "observability-semantic-logging.md",
        ROOT / ".agents" / "rules" / "code-quality-testing.md",
        ROOT / ".agents" / "skills" / "generate-flagship-report" / "SKILL.md",
        ROOT / ".agents" / "skills" / "generate-revolut-report" / "SKILL.md",
        ROOT / ".agents" / "skills" / "quality-gate" / "SKILL.md",
        ROOT / ".agents" / "skills" / "observability-ops" / "SKILL.md",
        ROOT / "docs" / "arquitetura.md",
        ROOT / "docs" / "structure.md",
        ROOT / "docs" / "engineering-python.md",
        ROOT / "docs" / "engineering-logging.md",
        ROOT / "docs" / "devops.md",
        ROOT / "docs" / "CHANGELOG.md",
        ROOT / "docs" / "README.md",
        ROOT / "app" / "README.md",
        ROOT / "scripts" / "README.md",
        ROOT / "app" / "infrastructure" / "logging" / "__init__.py",
        ROOT / "app" / "infrastructure" / "logging" / "events.py",
        ROOT / "app" / "infrastructure" / "logging" / "redact.py",
        ROOT / "app" / "infrastructure" / "logging" / "emit.py",
        ROOT / "app" / "infrastructure" / "logging" / "formatters.py",
        ROOT / "tests" / "conftest.py",
        ROOT / "tests" / "README.md",
        ROOT / "tests" / "unit" / "README.md",
        ROOT / "tests" / "integration" / "README.md",
    ]
    for path in required_paths:
        if not path.exists():
            raise SystemExit(f"[Validate] arquivo obrigatorio ausente: {path}")

    for py_file in sorted((ROOT / "app").rglob("*.py")):
        line_count = len(py_file.read_text(encoding="utf-8").splitlines())
        if line_count > MAX_LINES_PER_FILE:
            raise SystemExit(f"[Validate] arquivo excede {MAX_LINES_PER_FILE} linhas: {py_file} ({line_count})")
    print("[Validate] estrutura e limites de dimensao aprovados.")


def run_python(stage: str) -> None:
    """Executa a etapa Python com as ferramentas e o escopo do repositório."""
    py = sys.executable
    if stage == "lint":
        run_step("Ruff", [py, "-m", "ruff", "check", "app", "tests", "scripts", "linters/quality"])
        run_step("Ruff Format", [py, "-m", "ruff", "format", "--check", "app", "tests", "scripts", "linters/quality"])
        run_step("Mypy", [py, "-m", "mypy", "app", "tests"])
        run_step(
            "Mypy automações",
            ["env", "MYPYPATH=scripts", py, "-m", "mypy", "--strict", "--explicit-package-bases", "scripts"],
        )
        run_step("Radon", [py, "linters/quality/complexity_gate.py", "app", "scripts", "linters/quality"])
        run_step("Vulture", [py, "-m", "vulture", "--min-confidence", "80", "app", "scripts", "linters/quality"])
        run_step("Interrogate", [py, "-m", "interrogate", "--fail-under", "100", "app", "scripts", "linters/quality"])
    elif stage == "validate":
        validate_structure()
    elif stage == "security":
        run_step("Bandit aplicação", [py, "-m", "bandit", "-q", "-c", "pyproject.toml", "-r", "app"])
        run_step(
            "Bandit automações",
            [py, "-m", "bandit", "-q", "-c", "pyproject.toml", "-r", "scripts", "--severity-level", "medium"],
        )
        run_step("Pip-Audit", [py, "-m", "pip_audit", "--local"])
        run_step("Licenças Python", ["bash", "linters/quality/runtime-licenses.sh", py, "requirements.txt"])
    elif stage == "test":
        with TemporaryDirectory() as temp:
            report = Path(temp) / "coverage.json"
            run_step(
                "Pytest",
                [
                    py,
                    "-m",
                    "pytest",
                    "--cov=app",
                    "--cov-branch",
                    "--cov-fail-under=100",
                    f"--cov-report=json:{report}",
                    f"--cov-report=xml:{Path(temp) / 'coverage.xml'}",
                ],
            )
            coverage = json.loads(report.read_text(encoding="utf-8"))
            totals = coverage["totals"]
            if (
                not coverage["meta"]["branch_coverage"]
                or not totals["num_statements"]
                or totals["missing_lines"]
                or totals["missing_branches"]
            ):
                raise RuntimeError("Cobertura de linhas e desvios deve ser 100%.")
            run_step(
                "Cobertura do diff", ["bash", "linters/quality/coverage-diff.sh", py, str(Path(temp) / "coverage.xml")]
            )
        run_step("Mutmut", ["bash", "linters/quality/mutation.sh", py, str(ROOT), "app"])
    elif stage == "build":
        with TemporaryDirectory() as temp:
            output = Path(temp)
            run_step("Build", [py, "-m", "build", "--no-isolation", "--wheel", "--outdir", temp])
            (wheel,) = output.glob("*.whl")
            target = output / "runtime"
            run_step(
                "Instalar wheel para smoke",
                [py, "-m", "pip", "install", "--no-index", "--no-deps", "--target", str(target), str(wheel)],
                cwd=output,
            )
            run_step(
                "Smoke do wheel instalado",
                [
                    py,
                    "-c",
                    "import sys; sys.path.insert(0, sys.argv[1]); "
                    "from app.presentation.cli import parse_args; parse_args(['--help'])",
                    str(target),
                ],
                cwd=output,
            )
            dist = ROOT / "dist"
            dist.mkdir(exist_ok=True)
            shutil.move(wheel, dist / wheel.name)


def require_binary(name: str) -> str:
    """Resolve o executável obrigatório no PATH ou encerra a etapa."""
    binary = shutil.which(name)
    if binary is None:
        raise RuntimeError(f"{name} ausente. Instale a ferramenta e adicione-a ao PATH.")
    return binary


def run_github(stage: str) -> None:
    """Executa a etapa de verificação das configurações do GitHub."""
    if stage == "lint":
        workflows = sorted((ROOT / ".github/workflows").glob("*.yml"))
        workflows += sorted((ROOT / ".github/workflows").glob("*.yaml"))
        if not workflows:
            raise RuntimeError("Nenhum workflow executável em .github/workflows.")
        run_step("Actionlint", [require_binary("actionlint"), *map(str, workflows)])
    elif stage == "validate":
        template = (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8").splitlines()
        for section in ("Resumo", "Motivação", "Evidências de validação", "Impacto operacional"):
            if f"## {section}" not in template:
                raise RuntimeError(f"Seção ausente no template de PR: {section}")
        run_step("Pre-commit", [sys.executable, "-m", "pre_commit", "validate-config", ".pre-commit-config.yaml"])
    elif stage == "security":
        run_step(
            "Gitleaks",
            [
                require_binary("gitleaks"),
                "detect",
                "--source",
                ".",
                "--config",
                ".gitleaks.toml",
                "--redact",
                "--no-banner",
            ],
        )


def run_scripts(stage: str) -> None:
    """Executa a etapa de qualidade dos scripts shell e alvos do Makefile."""
    if stage == "lint":
        hooks = ROOT / "linters/git-hooks"
        scripts = {*hooks.rglob("*.sh"), *(ROOT / "scripts").rglob("*.sh"), *(ROOT / "linters/quality").glob("*.sh")}
        scripts.update(hooks / name for name in ("pre-commit", "commit-msg", "bin/python", "bin/pre-commit"))
        for script in sorted(scripts):
            run_step("Sintaxe Bash", [require_binary("bash"), "-n", str(script)])
    elif stage == "validate":
        for path in ("Makefile", "linters/git-hooks/install.sh", "linters/git-hooks/commitlint.sh"):
            if not (ROOT / path).is_file():
                raise RuntimeError(f"Arquivo obrigatório ausente: {path}")
    elif stage == "test":
        targets = ["app-quality", "app-lint", "app-test", "app-security", "app-validate", "app-build", "quality"]
        targets.extend(
            f"report-{report}-{window}" for report in ("flagship", "revolut") for window in ("10:30", "13:30", "0830")
        )
        run_step("Alvos do Makefile", [require_binary("make"), "-n", *targets])


STAGES = ("lint", "validate", "security", "test", "build")
GATES = {
    "python": (run_python, STAGES),
    "scripts": (run_scripts, ("lint", "validate", "test")),
    "github": (run_github, ("lint", "validate", "security")),
}


def main() -> int:
    """Processa a entrada da CLI e sinaliza o resultado pelo código de saída."""
    parser = argparse.ArgumentParser(description="Gates de qualidade")
    parser.add_argument("--area", choices=[*GATES, "all"], default="all")
    parser.add_argument("--stage", choices=[*STAGES, "all", "pipeline"], default="all")
    parser.add_argument("--coverage-fail-under", type=int, choices=[100], default=100)
    args = parser.parse_args()
    areas = GATES if args.area == "all" else (args.area,)
    stages = STAGES if args.stage in {"all", "pipeline"} else (args.stage,)
    if args.area != "all" and len(stages) == 1 and args.stage not in GATES[args.area][1]:
        parser.error(f"{args.stage} não é aplicável à área {args.area}")
    for stage in stages:
        for area in areas:
            run, supported = GATES[area]
            if stage not in supported:
                continue
            print(f"[{stage} | {area}]", flush=True)
            try:
                run(stage)
            except (OSError, RuntimeError, ValueError, KeyError) as error:
                print(f"[ERRO] {stage} | {area}: {error}", file=sys.stderr)
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
