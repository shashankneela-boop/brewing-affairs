import re
from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_anthropic import ChatAnthropic
import json5 as json


def _strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    return text.strip()

sample_json = """
{
  "title": title of the article,
  "date": today's date,
  "paragraphs": [
    "paragraph 1",
    "paragraph 2",
    "paragraph 3",
    "paragraph 4",
    "paragraph 5",
    ],
    "summary": "2 sentences summary of the article"
}
"""

sample_revise_json = """
{
    "paragraphs": [
        "paragraph 1",
        "paragraph 2",
        "paragraph 3",
        "paragraph 4",
        "paragraph 5",
    ],
    "message": "message to the critique"
}
"""


class WriterAgent:
    def __init__(self, profile: str = "", tone: str = "", keep_out: list = None):
        self.profile  = profile
        self.tone     = tone
        self.keep_out = keep_out or []

    def _system_prompt(self):
        parts = ["You are a writer for brewing.affairs, a personalized daily publication. Your sole purpose is to write a well-written article about a topic using a list of articles."]
        if self.tone:
            parts.append(f"Write in a {self.tone} tone.")
        if self.keep_out:
            parts.append(f"Never include content related to: {', '.join(self.keep_out)}.")
        if self.profile:
            parts.append(f"\nReader profile (use this to make the article feel personally relevant):\n{self.profile}")
        return " ".join(parts)

    def writer(self, query: str, sources: list):
        messages = [
            SystemMessage(content=self._system_prompt()),
            HumanMessage(content=f"Today's date is {datetime.now().strftime('%d/%m/%Y')}\n."
                       f"Query or Topic: {query}"
                       f"{sources}\n"
                       f"Your task is to write a critically acclaimed article for me about the provided query or "
                       f"topic based on the sources.\n "
                       f"Please return nothing but a JSON in the following format:\n"
                       f"{sample_json}\n "),
        ]

        response = ChatAnthropic(model='claude-sonnet-4-6', max_retries=1).invoke(messages).content
        return json.loads(_strip_fences(response))

    def revise(self, article: dict):
        messages = [
            SystemMessage(content="You are an editor for brewing.affairs, a personalized daily publication. Your sole purpose is to edit a well-written article about a "
                       "topic based on given critique.\n "),
            HumanMessage(content=f"{str(article)}\n"
                        f"Your task is to edit the article based on the critique given.\n "
                        f"Please return json format of the 'paragraphs' and a new 'message' field"
                        f"to the critique that explain your changes or why you didn't change anything.\n"
                        f"please return nothing but a JSON in the following format:\n"
                        f"{sample_revise_json}\n "),
        ]

        response = ChatAnthropic(model='claude-sonnet-4-6', max_retries=1).invoke(messages).content
        response = json.loads(_strip_fences(response))
        print(f"For article: {article['title']}")
        print(f"Writer Revision Message: {response['message']}\n")
        return response

    def run(self, article: dict):
        critique = article.get("critique")
        if critique is not None:
            article.update(self.revise(article))
        else:
            article.update(self.writer(article["query"], article["sources"]))
        return article
