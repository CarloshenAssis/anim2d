import asyncio
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp.server.fastmcp", reason="requer mcp<2: pip install -e \".[mcp]\"")
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from anim2d.services import init, validate_project


def test_stdio(tmp_path):
    project = tmp_path/"project"
    init(project)
    # Um link interno pode apontar para um arquivo situado acima da raiz.
    (project/"escape.json").symlink_to(project.parent/"outside.json")
    (tmp_path/"outside.json").write_text((project/"xsheet.json").read_text())

    async def exercise():
        params = StdioServerParameters(command=str(Path(sys.executable).with_name("anim2d-mcp")),
                                       args=["--root", str(project)])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                names = {tool.name for tool in (await session.list_tools()).tools}
                assert names == {"plan_xsheet", "validate_project", "cutout_character", "generate_inbetweens",
                                 "render_preview", "run_qc", "apply_mask_fix"}
                result = await session.call_tool("validate_project", {"project": "."})
                assert not result.isError and json.loads(result.content[0].text) == validate_project(project)
                for target in ("../outside.json", "escape.json", str(tmp_path/"outside.json")):
                    result = await session.call_tool("validate_project", {"project": target})
                    assert result.isError
                result = await session.call_tool("generate_inbetweens",
                                                 dict(out="work", prompts=["teste"], provider="gemini"))
                assert not result.isError and json.loads(result.content[0].text)["dry_run"]
                assert not (project/"work").exists()
                overflow = await session.call_tool("generate_inbetweens", dict(out="w", prompts=["x"]*11))
                assert overflow.isError
    asyncio.run(exercise())
