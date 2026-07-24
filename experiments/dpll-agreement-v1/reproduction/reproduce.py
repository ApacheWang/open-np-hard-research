#!/usr/bin/env python3
"""One-command reproduction of DPLL Agreement v1 (GitHub issue #1)."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import locale
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

REPOSITORY = "https://github.com/ApacheWang/open-np-hard-research.git"
CODE = "aeaac15a822ce96a42b3c401100d1caf0cb3f885"
EVIDENCE = "fccd852ec984fc853fa87e92c49aba85e6947a8b"
RESULTS = "experiments/dpll-agreement-v1/results.json"
RESULTS_BLOB = "975eb0e54b8d06de1d7b4521c9d1e927f5aeee6f"
RESULTS_SHA256 = "6303992c6576db55bc4d69f38d5de187b0b32948c9ded1a9f947f06c8737c8c2"
INPUT_SHA256 = "1b8aca8519ae85b3c35be83ea78b86c4715a2f1aaf28cf1d0e336da6de9df147"
OUTCOME_SHA256 = "9b8b9d5580b8d1a2a79f2c50198aabab4cb14bf0ba53a3538a7c7a90eb4d8284"
BLOBS = {
    (CODE, "pyproject.toml"): "3995cf85d2425e88a3d24a364325a7e83c7b907d",
    (CODE, "src/open_np_research/agreement.py"): "c96545d5cba9214cc7b435c94f5c81d0e7ca6bf8",
    (CODE, "src/open_np_research/finite.py"): "a497124b110f1ce6fb7388d4d1478b113f732334",
    (CODE, "src/open_np_research/sat3.py"): "c06918028fef71314708a4d5af428cff949011c0",
    (CODE, "tests/test_agreement.py"): "bcfa7ed10da3fe42bbf2edf43cabfd4d2432f519",
    (EVIDENCE, "experiments/dpll-agreement-v1/README.md"): "a1c0a049e584ece4ad478b996739fe809b346535",
    (EVIDENCE, RESULTS): RESULTS_BLOB,
}
Json = dict[str, Any]


class Failure(RuntimeError):
    pass


def run(command: Sequence[str | os.PathLike[str]], *, cwd: Path | None = None, env: Mapping[str, str] | None = None, check: bool = True, binary: bool = False) -> subprocess.CompletedProcess[Any]:
    argv = [os.fspath(part) for part in command]
    result = subprocess.run(argv, cwd=cwd, env=None if env is None else dict(env), shell=False, check=False, capture_output=True, text=not binary)
    if check and result.returncode:
        stderr = result.stderr.decode(errors="replace") if binary else result.stderr
        stdout = result.stdout.decode(errors="replace") if binary else result.stdout
        raise Failure(f"command failed ({result.returncode}): {argv!r}\nstdout:\n{stdout}\nstderr:\n{stderr}")
    return result


def git(repo: Path, *args: str) -> str:
    return run(["git", *args], cwd=repo).stdout.strip()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=True, indent=2) + "\n", encoding="utf-8", newline="\n")


def ensure_repo(repo: Path) -> None:
    if repo.exists() and not (repo / ".git").is_dir():
        raise Failure(f"{repo} exists but is not a Git repository")
    if not repo.exists():
        repo.parent.mkdir(parents=True, exist_ok=True)
        run(["git", "clone", "--no-tags", REPOSITORY, repo])
    if git(repo, "status", "--porcelain=v1"):
        raise Failure(f"dedicated checkout is dirty: {repo}")
    git(repo, "fetch", "--force", "--prune", "origin", "+refs/heads/main:refs/remotes/origin/main")


def verify_git(repo: Path) -> Json:
    resolved = {
        "code_commit": git(repo, "rev-parse", f"{CODE}^{{commit}}"),
        "evidence_commit": git(repo, "rev-parse", f"{EVIDENCE}^{{commit}}"),
        "origin_main": git(repo, "rev-parse", "origin/main"),
    }
    if resolved["code_commit"] != CODE or resolved["evidence_commit"] != EVIDENCE:
        raise Failure("a bound commit did not resolve to its exact SHA")
    for ancestor, descendant in ((CODE, EVIDENCE), (CODE, "origin/main"), (EVIDENCE, "origin/main")):
        run(["git", "merge-base", "--is-ancestor", ancestor, descendant], cwd=repo)
    actual_blobs: Json = {}
    for (commit, path), expected in BLOBS.items():
        actual = git(repo, "rev-parse", f"{commit}:{path}")
        actual_blobs[f"{commit}:{path}"] = actual
        if actual != expected:
            raise Failure(f"Git blob mismatch for {commit}:{path}: {actual} != {expected}")
    return {**resolved, "critical_blobs": actual_blobs}


def extract_published(repo: Path, destination: Path) -> Mapping[str, Any]:
    result = run(["git", "cat-file", "blob", RESULTS_BLOB], cwd=repo, binary=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(result.stdout)
    if sha256_file(destination) != RESULTS_SHA256:
        raise Failure("published results.json byte hash differs")
    report = json.loads(destination.read_bytes())
    expected = {"formula_count": 3050, "sat_count": 2928, "unsat_count": 122, "mismatch_count": 0, "input_sha256": INPUT_SHA256, "outcome_sha256": OUTCOME_SHA256}
    for key, value in expected.items():
        if report.get(key) != value:
            raise Failure(f"published {key} differs: {report.get(key)!r} != {value!r}")
    return report


def venv_python(venv: Path) -> Path:
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def venv_bin(venv: Path) -> Path:
    return venv / ("Scripts" if os.name == "nt" else "bin")


def output_from_argv(repo: Path, argv: Sequence[str]) -> Path:
    for index, arg in enumerate(argv):
        if arg.startswith("--output="):
            return repo / Path(arg.split("=", 1)[1])
        if arg == "--output" and index + 1 < len(argv):
            return repo / Path(argv[index + 1])
    raise Failure("published command_argv has no --output")


def save_process(audit: Path, name: str, result: subprocess.CompletedProcess[Any]) -> None:
    (audit / f"{name}.stdout.txt").write_text(result.stdout or "", encoding="utf-8", newline="\n")
    (audit / f"{name}.stderr.txt").write_text(result.stderr or "", encoding="utf-8", newline="\n")


def python_environment(python: Path) -> Json:
    source = """
import hashlib,json,locale,os,platform,struct,sys,sysconfig
p=sys.executable
h=hashlib.sha256(open(p,'rb').read()).hexdigest()
print(json.dumps({'sys_version':sys.version,'executable':p,'executable_sha256':h,'implementation':sys.implementation.name,'cache_tag':sys.implementation.cache_tag,'platform':platform.platform(),'uname':list(platform.uname()),'machine':platform.machine(),'processor':platform.processor(),'pointer_bits':struct.calcsize('P')*8,'sysconfig_platform':sysconfig.get_platform(),'filesystem_encoding':sys.getfilesystemencoding(),'preferred_encoding':locale.getpreferredencoding(False),'environment':{k:os.environ.get(k) for k in ('PYTHONHASHSEED','PYTHONUTF8','LC_ALL','LANG','TZ')}}))
"""
    return json.loads(run([python, "-c", source]).stdout)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workdir", type=Path, default=Path("dpll-agreement-audit"))
    parser.add_argument("--python", type=Path, default=Path(sys.executable))
    parser.add_argument("--full-dpll", action="store_true")
    parser.add_argument("--require-byte-identical", action="store_true")
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args(argv)
    workdir, bootstrap = args.workdir.resolve(), args.python.resolve()
    repo, audit, venv = workdir / "repo", workdir / "audit", workdir / "venv"
    audit.mkdir(parents=True, exist_ok=True)
    try:
        ensure_repo(repo)
        git_record = verify_git(repo)
        published_path = audit / "published-results.json"
        published = extract_published(repo, published_path)
        git(repo, "checkout", "--detach", CODE)
        if venv.exists():
            shutil.rmtree(venv)
        install = run([bootstrap, "-m", "venv", venv], check=False)
        if install.returncode:
            raise Failure(f"could not create venv: {install.stderr}")
        python = venv_python(venv)
        install = run([python, "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "-e", ".[dev]"], cwd=repo, check=False)
        save_process(audit, "pip-install", install)
        if install.returncode:
            raise Failure("dependency installation failed; see audit/pip-install.stderr.txt")
        test_result = None
        if not args.skip_tests:
            test_result = run([python, "-m", "pytest", "-q"], cwd=repo, check=False)
            save_process(audit, "pytest", test_result)
            if test_result.returncode:
                raise Failure("project tests failed; see audit/pytest.stderr.txt")

        command_argv = published.get("command_argv")
        if type(command_argv) is not list or not all(type(item) is str for item in command_argv):
            raise Failure("published command_argv is malformed")
        replay_output = output_from_argv(repo, command_argv)
        replay_output.unlink(missing_ok=True)
        env = dict(os.environ)
        env["PATH"] = os.pathsep.join((str(venv_bin(venv)), env.get("PATH", "")))
        replay = run(command_argv, cwd=repo, env=env, check=False)
        save_process(audit, "replay", replay)
        if not replay_output.exists():
            raise Failure(f"replay produced no output at {replay_output}; exit={replay.returncode}")
        replayed_path = audit / "replayed-results.json"
        shutil.copyfile(replay_output, replayed_path)

        verifier = Path(__file__).with_name("independent_verify.py")
        verify_argv: list[str | os.PathLike[str]] = [python, verifier, published_path, "--compare", replayed_path, "--expect-published-bytes", "--summary", audit / "independent-summary.json", "--mismatches", audit / "independent-mismatches.json"]
        if args.full_dpll:
            verify_argv.append("--full-dpll")
        independent = run(verify_argv, cwd=workdir, check=False)
        save_process(audit, "independent-verify", independent)
        replay_sha = sha256_file(replayed_path)
        byte_identical = replay_sha == RESULTS_SHA256
        freeze = run([python, "-m", "pip", "freeze", "--all"], cwd=repo)
        record = {
            "recorded_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "repository": REPOSITORY,
            "git": {**git_record, "head": git(repo, "rev-parse", "HEAD"), "remote": git(repo, "remote", "get-url", "origin"), "status": git(repo, "status", "--porcelain=v1"), "version": run(["git", "--version"]).stdout.strip()},
            "host": {"platform": platform.platform(), "machine": platform.machine(), "python_bootstrap": str(bootstrap), "locale": locale.getpreferredencoding(False)},
            "python": python_environment(python),
            "pip_freeze_all": freeze.stdout.splitlines(),
            "published": {"path": str(published_path), "sha256": RESULTS_SHA256, "command_argv": command_argv, "environment": published.get("environment")},
            "replay": {"path": str(replayed_path), "sha256": replay_sha, "exit_code": replay.returncode, "byte_identical": byte_identical},
            "checks": {"pytest_exit_code": None if test_result is None else test_result.returncode, "independent_exit_code": independent.returncode},
        }
        write_json(audit / "environment-record.json", record)
        summary = {"workdir": str(workdir), "published_sha256": RESULTS_SHA256, "replay_sha256": replay_sha, "byte_identical": byte_identical, "replay_exit_code": replay.returncode, "semantic_verification_ok": independent.returncode == 0}
        print(json.dumps(summary, sort_keys=True))
        if replay.returncode or independent.returncode or (args.require_byte_identical and not byte_identical):
            return 1
        return 0
    except (OSError, ValueError, json.JSONDecodeError, Failure) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
