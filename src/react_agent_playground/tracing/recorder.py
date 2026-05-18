from dataclasses import dataclass, field

from react_agent_playground.schemas import TraceEvent


@dataclass
class TraceControls:
    model: bool = True
    tools: bool = True
    context: bool = True


@dataclass
class TraceRecorder:
    controls: TraceControls
    events: list[TraceEvent] = field(default_factory=list)

    def context(self, label: str, payload: dict) -> None:
        if self.controls.context:
            self._add("context", label, payload)

    def model(self, label: str, payload: dict) -> None:
        if self.controls.model:
            self._add("model", label, payload)

    def tool(self, label: str, payload: dict) -> None:
        if self.controls.tools:
            self._add("tool", label, payload)

    def _add(self, kind: str, label: str, payload: dict) -> None:
        self.events.append(TraceEvent(kind=kind, label=label, payload=payload))
