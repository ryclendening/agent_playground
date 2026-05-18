from react_agent_playground.tracing.recorder import TraceControls, TraceRecorder


def test_trace_controls_filter_events():
    recorder = TraceRecorder(TraceControls(model=False, tools=True, context=False))

    recorder.model("m", {})
    recorder.tool("t", {"ok": True})
    recorder.context("c", {})

    assert len(recorder.events) == 1
    assert recorder.events[0].kind == "tool"
