"""A small helper to write FFmpeg filter graphs: unique labels, chains and extra inputs."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class GraphInput:
    """An FFmpeg input added by the graph (an image, a sound...), with its own options."""

    path: str
    options: tuple[str, ...] = ()

    def arguments(self) -> list[str]:
        return [*self.options, "-i", self.path]


@dataclass
class FilterGraphBuilder:
    # Input 0 is the source video; added inputs follow.
    inputs: list[GraphInput] = field(default_factory=list)
    _chains: list[str] = field(default_factory=list)
    _label_counts: dict[str, int] = field(default_factory=dict)

    def new_label(self, prefix: str) -> str:
        count = self._label_counts.get(prefix, 0)
        self._label_counts[prefix] = count + 1
        return f"{prefix}{count}"

    def add_chain(self, chain: str) -> None:
        self._chains.append(chain)

    def add_input(self, graph_input: GraphInput) -> int:
        """Register an input and return its FFmpeg index."""
        self.inputs.append(graph_input)
        return len(self.inputs)

    def build(self) -> str:
        return ";\n".join(self._chains)
