# AI Generated Start
from xagent.m4_codegen.compile import CompileError, compile_and_validate

__all__ = [
    "compile_and_validate",
    "CompileError",
]


def __getattr__(name: str):
    if name in ("compile_and_validate_with_repair", "CompileRepairExhausted"):
        from xagent.m4_codegen import code_repair

        return getattr(code_repair, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
# AI Generated End
