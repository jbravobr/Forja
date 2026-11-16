"""A place in a source file where one small change can be made."""

from dataclasses import dataclass

# The operator families Google's mutation service uses (Petrović and Ivanković, "State of Mutation
# Testing at Google", figure 3), by the category of a site. The fifth family, SBR, takes out a
# whole statement, or what is in a block. A category outside the table (the optional chaining of
# TypeScript) belongs to no family.
FAMILIES = {
    "arithmetic": "AOR",
    "comparison": "ROR",
    "equality": "ROR",
    "logical": "LCR",
    "unary": "UOI",
    "boolean": "UOI",
    "constant": "UOI",
    "statement": "SBR",
    "block": "SBR",
}


@dataclass(frozen=True, slots=True)
class Site:
    line: int  # 1-based line of the first byte of the token (of the statement, of the block)
    start: int  # byte offsets (UTF-8) of what is changed in the file, end exclusive
    end: int
    original: str
    mutant: str  # empty when the change deletes the token or the statement
    category: str
    function: str  # qualified name of the innermost function that holds the site
    # The line its statement starts on. A coverage report may mark only that line of a statement
    # that spans several, so a site counts as covered when either line is (as in the mutator).
    anchor_line: int = 0
    # Of a block, the line its first statement starts on. The line the block opens on is the one
    # of the ``if`` or of the loop, which runs whether the block does or not: only a test that
    # runs this line reaches what the change takes out.
    inside: int = 0

    def __post_init__(self) -> None:
        if self.anchor_line == 0:
            object.__setattr__(self, "anchor_line", self.line)

    @property
    def lines(self) -> tuple[int, ...]:
        """The lines whose coverage says a test reaches the site."""
        if self.inside:
            return (self.inside,)
        return (self.line,) if self.anchor_line == self.line else (self.line, self.anchor_line)

    @property
    def family(self) -> str | None:
        """The operator family of the change, or ``None`` when it belongs to none of them."""
        return FAMILIES.get(self.category)

    @property
    def description(self) -> str:
        """The change as the mutation report prints it: ``<= -> <``, ``delete -``, ``delete
        total += x`` (of a statement of several lines the first one, and ``...``) or ``empty the
        block``."""
        if self.category == "block":
            return "empty the block"
        if self.mutant == "":
            first, _, rest = self.original.partition("\n")
            return f"delete {first.rstrip()}{' ...' if rest else ''}"
        return f"{self.original} -> {self.mutant}"
