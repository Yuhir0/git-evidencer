import nox
from nox import Session

nox.options.default_venv_backend = "uv"
nox.options.reuse_existing_virtualenvs = True

PY_VERSIONS = ["3.14"]


@nox.session(python=PY_VERSIONS)
def testing(session: Session):
    """
    Install 'PROD' and testing dependencies and run `pytest`.

    It runs for all python versions.
    """
    uv_sync(session, "testing")
    session.run("translations", "compile")
    session.run("pytest", "-q", *session.posargs)


@nox.session(python=PY_VERSIONS)
def linting(session: Session):
    """
    Install 'PROD' and linting dependencies and run `ruff check`

    It runs for all python versions.
    """
    uv_sync(session, "dev")
    session.run(
        "ruff",
        "check",
        "--fix",
        "--show-fixes",
        "--force-exclude",
        *session.posargs,
    )


@nox.session(python=PY_VERSIONS[0:1])
def formating(session: Session):
    """
    Install only linting dependencies and run `ruff format`

    It runs for the main version
    """
    uv_sync(session, "dev", only=True)
    session.run(
        "ruff",
        "format",
        "--force-exclude",
        "--diff",
        *session.posargs,
        success_codes=[0, 1],
    )
    session.run(
        "ruff",
        "format",
        "--force-exclude",
        *session.posargs,
    )


#
# @nox.session(python=PY_VERSIONS)
# def typing(session: Session):
#     """
#     Install 'PROD' and typing dependencies and run `mypy`.
#
#     It runs for all python versions.
#     """
#     uv_sync(session, "typing")
#     session.run("mypy", "--python-version", session.python)


def uv_sync(
    session: Session, *groups: str, locked: bool = True, only: bool = False
) -> None:
    """
    Runs `uv sync` for designed groups and config

    :param session: The current nox session
    :param groups: The list of groups to install
    :param locked: Use locked dependencies. Defaults to True
    :param only: Install only the specified groups. Defaults to False
    """

    def install_groups_args(groups_):
        arg_name = "--only-group" if only else "--group"
        for group in groups_:
            yield arg_name
            yield group

    session.run_install(
        "uv",
        "sync",
        "--locked" if locked else "--no-locked",
        "--quiet",
        *install_groups_args(groups),
        f"--python={session.virtualenv.location}",
        env={"UV_PROJECT_ENVIRONMENT": session.virtualenv.location},
    )
