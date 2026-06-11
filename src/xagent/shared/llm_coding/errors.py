# AI Generated Start
"""LLM coding exceptions."""

from xagent.m4_codegen.compile import CompileError


class CompileRepairExhausted(CompileError):
    """Raised after max LLM repair attempts still fail."""

    code = "COMPILE_REPAIR_EXHAUSTED"
# AI Generated End
