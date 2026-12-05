import json
import subprocess
import sys

from ctxloop.mcp_server import TOOLS


def test_contract_discovery_works_without_a_project(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "ctxloop", "contract"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    contract = json.loads(result.stdout)
    assert contract["name"] == "ctxloop"
    assert contract["contractVersion"] == 1
    assert contract["mcp"]["tools"] == TOOLS
    assert contract["operations"]["index"]["command"] == ["build"]
    assert contract["operations"]["tokenAnalytics"]["command"] == ["stats", "--json"]
    assert not list(tmp_path.iterdir())
