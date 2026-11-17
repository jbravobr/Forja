"""Mutation of Go code by the Forja itself (where a small change can be made, and the file with
it made), and the judgment of the mutants a tool makes in the other languages."""

from forja.mutation.apply import apply_site
from forja.mutation.model import Site
from forja.mutation.sites import discover

__all__ = ["Site", "apply_site", "discover"]
