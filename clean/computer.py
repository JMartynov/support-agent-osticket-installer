"""An empty Linux computer in Docker, next to a clean osTicket. Tests only."""

from __future__ import annotations

import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from clean import HERE, CleanOsTicket, docker

IMAGE = "saf-ost-clean-computer"
PROGRAM = "support-agent/support-agent"


@dataclass
class Done:
    code: int
    text: str


class Computer:
    """Shares the network of the gateway, so that osTicket has the same address as in a browser."""

    def __init__(self, system: CleanOsTicket, package: Path) -> None:
        self.name = f"{system.project}-computer"
        self._system = system
        self._package = package

    def up(self) -> None:
        docker(
            "build",
            "--quiet",
            "--tag",
            IMAGE,
            "--file",
            str(HERE / "computer.Dockerfile"),
            str(HERE),
        )
        self.down()
        gateway = self._system.compose("ps", "--quiet", "gateway").strip()
        docker(
            *(
                "run",
                "--detach",
                "--init",
                "--name",
                self.name,
                "--network",
                f"container:{gateway}",
            ),
            *("--security-opt", "no-new-privileges:true", "--memory", "1g", "--pids-limit", "256"),
            *("--volume", f"{self._package}:/package:ro", IMAGE, "sleep", "3600"),
        )

    def down(self) -> None:
        if docker("ps", "--all", "--quiet", "--filter", f"name=^{self.name}$").strip():
            docker("rm", "--force", self.name)

    def run(self, script: str, typed: str = "", env: Mapping[str, str] | None = None) -> Done:
        """``typed`` is what the person types, a line for each question."""
        words = [
            word for name, value in (env or {}).items() for word in ("--env", f"{name}={value}")
        ]
        done = subprocess.run(
            ["docker", "exec", "--interactive", *words, self.name, "sh", "-c", script],
            input=typed.encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=280,
            check=False,
        )
        return Done(done.returncode, done.stdout.decode("utf-8", "replace"))

    def program(self, words: str, *typed: str) -> Done:
        return self.run(f"{PROGRAM} {words}", "".join(f"{line}\n" for line in typed))
