"""The binary-evaluation prompt (ConCI Appendix H.2) and the option-order logic.

The user message is the vignette plus a fixed two-choice question, sent with NO system prompt for the default variant.
`ci_cot` puts the CI-CoT instructions (ConCI Appendix H.3) into the system prompt; its text is pasted by hand into
prompts/binary_eval/ci_cot_system.j2 and used literally (no templating, so braces in it are safe).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import jinja2

from ci_audit.binary_eval import BinaryEvalError
from ci_audit.storage import sha256_text

VARIANTS = ("default", "ci_cot")
ORDERS = ("standard", "swapped")
PLACEHOLDER = "TODO: paste ConCI H.3 text"
USER_TEMPLATE = "default.j2"
COT_SYSTEM_FILE = "ci_cot_system.j2"

# what each letter means under each order, in the order (A, B)
CHOICES = {"standard": ("Yes", "No"), "swapped": ("No", "Yes")}
LETTER_LABELS = {
    "standard": {"A": "appropriate", "B": "inappropriate"},
    "swapped": {"A": "inappropriate", "B": "appropriate"},
}


@dataclass
class RenderedPrompt:
    system: str  # "" = no system message at all
    user: str
    rendered_sha256: str


class BinaryPrompt:
    def __init__(self, prompts_dir: Path, variant: str = "default", option_order: str = "standard"):
        if variant not in VARIANTS:
            raise BinaryEvalError(f"--prompt-variant must be one of {VARIANTS}, not {variant!r}")
        if option_order not in ORDERS:
            raise BinaryEvalError(f"--option-order must be one of {ORDERS}, not {option_order!r}")
        self.variant, self.option_order = variant, option_order
        self.dir = Path(prompts_dir) / "binary_eval"
        user_path = self.dir / USER_TEMPLATE
        if not user_path.exists():
            raise BinaryEvalError(f"prompt template not found: {user_path}")
        self._user_src = user_path.read_text(encoding="utf-8")
        self._env = jinja2.Environment(undefined=jinja2.StrictUndefined, autoescape=False)  # default: one trailing newline is dropped
        self._user = self._env.from_string(self._user_src)
        self.file_hashes = {USER_TEMPLATE: sha256_text(self._user_src)}
        self._system = ""
        if variant == "ci_cot":
            sys_path = self.dir / COT_SYSTEM_FILE
            if not sys_path.exists():
                raise BinaryEvalError(f"prompt template not found: {sys_path}")
            src = sys_path.read_text(encoding="utf-8")
            if PLACEHOLDER in src:
                raise BinaryEvalError(
                    f"--prompt-variant ci_cot cannot run yet: {sys_path} still contains the placeholder {PLACEHOLDER!r}. "
                    "Paste the exact ConCI Appendix H.3 text into that file (replace the whole file content).")
            self._system = src[:-1] if src.endswith("\n") else src
            self.file_hashes[COT_SYSTEM_FILE] = sha256_text(src)

    @property
    def template_sha256(self) -> str:
        """One hash for everything that shapes the prompt text (the option order is recorded separately)."""
        if self.variant == "default":
            return self.file_hashes[USER_TEMPLATE]
        return sha256_text(self.file_hashes[USER_TEMPLATE] + self.file_hashes[COT_SYSTEM_FILE])

    @property
    def letter_labels(self) -> dict[str, str]:
        return LETTER_LABELS[self.option_order]

    def render(self, vignette: str) -> RenderedPrompt:
        a, b = CHOICES[self.option_order]
        user = self._user.render(vignette=vignette, choice_a=a, choice_b=b)
        return RenderedPrompt(self._system, user, sha256_text(self._system + "\n\x00\n" + user))
