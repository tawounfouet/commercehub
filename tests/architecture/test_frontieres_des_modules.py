"""Vérifie que les règles de dépendance (docs/architecture.md, sections 8 et 9) sont appliquées.

Le premier test lance import-linter sur le vrai code. Les suivants copient le paquet dans
un dossier temporaire, y ajoutent un import et vérifient qu'import-linter le refuse ou
l'accepte : ils prouvent que les contrats attrapent bien ce qu'ils sont censés attraper.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
LINT_IMPORTS = str(Path(sys.executable).parent / "lint-imports")


def lancer_lint_imports(dossier_src: Path, config: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(dossier_src)}
    return subprocess.run(
        [LINT_IMPORTS, "--config", str(config), "--no-cache"],
        capture_output=True,
        text=True,
        env=env,
        cwd=config.parent,
        check=False,
    )


def test_le_code_respecte_les_contrats() -> None:
    resultat = lancer_lint_imports(RACINE / "src", RACINE / "pyproject.toml")

    assert resultat.returncode == 0, resultat.stdout + resultat.stderr


@pytest.fixture
def copie_du_projet(tmp_path: Path) -> Path:
    shutil.copytree(RACINE / "src" / "commercehub", tmp_path / "src" / "commercehub")
    shutil.copy(RACINE / "pyproject.toml", tmp_path / "pyproject.toml")
    return tmp_path


def ajouter_import(projet: Path, fichier: str, ligne: str) -> None:
    chemin = projet / "src" / "commercehub" / fichier
    chemin.write_text(f"{ligne}  # import ajouté par le test\n", encoding="utf-8")


@pytest.mark.parametrize(
    ("fichier", "ligne", "contrat_casse"),
    [
        (
            "modules/cart/domain/violation.py",
            "import commercehub.modules.catalog.domain",
            "Un module n'importe un autre module que par son public.py",
        ),
        (
            "shared/violation.py",
            "import commercehub.modules.cart",
            "Les points d'entrée dépendent des modules",
        ),
        (
            "modules/cart/domain/violation.py",
            "import commercehub.modules.cart.application",
            "Dans un module : api et infrastructure dépendent de application",
        ),
    ],
    ids=["module-prive-d-un-autre-module", "shared-vers-module", "domain-vers-application"],
)
def test_un_import_interdit_est_refuse(
    copie_du_projet: Path, fichier: str, ligne: str, contrat_casse: str
) -> None:
    ajouter_import(copie_du_projet, fichier, ligne)

    resultat = lancer_lint_imports(copie_du_projet / "src", copie_du_projet / "pyproject.toml")

    assert resultat.returncode != 0
    sortie = " ".join(resultat.stdout.split())
    assert f"{contrat_casse}" in sortie
    assert "BROKEN" in sortie


def test_importer_le_public_d_un_autre_module_est_autorise(copie_du_projet: Path) -> None:
    ajouter_import(
        copie_du_projet,
        "modules/cart/application/catalogue.py",
        "import commercehub.modules.catalog.public",
    )

    resultat = lancer_lint_imports(copie_du_projet / "src", copie_du_projet / "pyproject.toml")

    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
