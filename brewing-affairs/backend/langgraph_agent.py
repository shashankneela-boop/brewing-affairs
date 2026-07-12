import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import TypedDict, Optional, List
from langgraph.graph import StateGraph, START, END

from .agents import SearchAgent, CuratorAgent, WriterAgent, DesignerAgent, EditorAgent, PublisherAgent, CritiqueAgent


class ArticleState(TypedDict, total=False):
    query: str
    sources: Optional[List[dict]]
    image: Optional[str]
    title: Optional[str]
    date: Optional[str]
    paragraphs: Optional[List[str]]
    summary: Optional[str]
    critique: Optional[str]
    message: Optional[str]
    html: Optional[str]
    path: Optional[str]


class MasterAgent:
    def __init__(self):
        self.output_dir = f"outputs/run_{int(time.time())}"
        os.makedirs(self.output_dir, exist_ok=True)

    def run(self, queries: list, layout: str, theme: str = "theme-white",
            profile: str = "", countries: list = None, tone: str = "", keep_out: list = None):
        countries = countries or []
        keep_out  = keep_out  or []

        # Enrich queries with country context so searches are geographically relevant
        enriched = []
        for q in queries:
            enriched.append(f"{q} {' '.join(countries)}" if countries else q)

        search_agent = SearchAgent()
        curator_agent = CuratorAgent()
        writer_agent = WriterAgent(profile=profile, tone=tone, keep_out=keep_out)
        critique_agent = CritiqueAgent()
        designer_agent = DesignerAgent(self.output_dir)
        editor_agent = EditorAgent(layout, theme)
        publisher_agent = PublisherAgent(self.output_dir)

        workflow = StateGraph(ArticleState)

        workflow.add_node("search",   search_agent.run)
        workflow.add_node("curate",   curator_agent.run)
        workflow.add_node("write",    writer_agent.run)
        workflow.add_node("critique", critique_agent.run)
        workflow.add_node("design",   designer_agent.run)

        workflow.add_edge(START,      "search")
        workflow.add_edge("search",   "curate")
        workflow.add_edge("curate",   "write")
        workflow.add_edge("write",    "critique")
        workflow.add_conditional_edges(
            "critique",
            lambda x: "accept" if x.get("critique") is None else "revise",
            {"accept": "design", "revise": "write"},
        )
        workflow.add_edge("design", END)

        chain = workflow.compile()

        with ThreadPoolExecutor() as executor:
            parallel_results = list(executor.map(lambda q: chain.invoke({"query": q}), enriched))

        newspaper_html = editor_agent.run(parallel_results)
        newspaper_path = publisher_agent.run(newspaper_html)

        return newspaper_path
