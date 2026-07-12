from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_anthropic import ChatAnthropic


class CuratorAgent:
    def __init__(self):
        pass

    def curate_sources(self, query: str, sources: list):
        """
        Curate relevant sources for a query
        :param input:
        :return:
        """
        messages = [
            SystemMessage(content="You are an editor for brewing.affairs, a personalized daily publication. Your sole purpose is to choose the 5 most relevant articles "
                       "for the reader from a list of articles.\n "),
            HumanMessage(content=f"Today's date is {datetime.now().strftime('%d/%m/%Y')}\n."
                       f"Topic or Query: {query}\n"
                       f"Your task is to return the 5 most relevant articles for me to read for the provided topic or "
                       f"query\n "
                       f"Here is a list of articles:\n"
                       f"{sources}\n"
                       f"Please return nothing but a list of the strings of the URLs in this structure: ['url1',"
                       f"'url2','url3','url4','url5'].\n "),
        ]

        response = ChatAnthropic(model='claude-sonnet-4-6', max_retries=1).invoke(messages).content
        chosen_sources = response
        for i in sources:
            if i["url"] not in chosen_sources:
                sources.remove(i)
        return sources

    def run(self, article: dict):
        article["sources"] = self.curate_sources(article["query"], article["sources"])
        return article
