"""Exercise expression display without starting a kernel server."""

import asyncio
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from IPython.core.display_trap import DisplayTrap

from xonsh_jupyter import kernel


@pytest.mark.parametrize("previous", [None, sys.__displayhook__])
def test_cell_displayhook(monkeypatch, previous):
    outputs = []
    shell = SimpleNamespace(events=Mock(), display_trap=DisplayTrap(outputs.append))
    instance = Mock(shell=shell, execution_count=1)
    instance._publish_exception.return_value = {"status": "error"}

    def execute(code):
        exec(compile(code, "<cell>", "single"), {})

    xsh = SimpleNamespace(
        shell=SimpleNamespace(default=Mock(side_effect=execute)), history=None
    )
    monkeypatch.setattr(kernel, "XSH", xsh)
    monkeypatch.setattr(sys, "displayhook", previous)

    async def run_cells():
        for code in ("3 + 4", "8 * 5", "", "v = 3 + 4"):
            reply = await kernel.XonshKernel.do_execute(instance, code, silent=False)
            assert reply["status"] == "ok"
            assert sys.displayhook is previous

        with shell.display_trap:
            reply = await kernel.XonshKernel.do_execute(instance, "6 * 9", silent=False)
            assert reply["status"] == "ok"
            assert sys.displayhook is shell.display_trap.hook
        assert sys.displayhook is previous

        xsh.shell.default.side_effect = RuntimeError("synthetic failure")
        reply = await kernel.XonshKernel.do_execute(instance, "pass", silent=False)
        assert reply["status"] == "error"
        assert sys.displayhook is previous

    asyncio.run(run_cells())
    assert outputs == [7, 40, 54]
