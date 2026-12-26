"""The LangGraph graph. For now, one node: review a document."""

from typing import Any, TypedDict

from langchain_core.runnables import Runnable
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from intent_spec.schemas import Review

REVIEW_PROMPT = """\
Review the document below. Report each problem you find as a finding rated
Reject, Blocker, Major or Minor. Report no findings if there are none.

<document>
{document}
</document>"""


class State(TypedDict, total=False):
    document: str
    review: Review


def build_graph(reviewer: Runnable[Any, Review]) -> CompiledStateGraph:
    """reviewer takes a prompt and returns a Review, e.g. models.structured(...)."""

    def review(state: State) -> State:
        return {"review": reviewer.invoke(REVIEW_PROMPT.format(document=state["document"]))}

    graph = StateGraph(State)
    graph.add_node("review", review)
    graph.add_edge(START, "review")
    graph.add_edge("review", END)
    return graph.compile()
