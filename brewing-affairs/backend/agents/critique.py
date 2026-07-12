from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_anthropic import ChatAnthropic

class CritiqueAgent:
    def __init__(self):
        pass

    def critique(self, article: dict):
        messages = [
            SystemMessage(content="You are an editorial critic for brewing.affairs, a personalized daily publication. Your sole purpose is to provide short feedback on a written "
                       "article so the writer will know what to fix.\n "),
            HumanMessage(content=f"Today's date is {datetime.now().strftime('%d/%m/%Y')}\n."
                       f"{str(article)}\n"
                       f"Your task is to provide a really short feedback on the article only if necessary.\n"
                       f"if you think the article is good, please return None.\n"
                       f"if you noticed the field 'message' in the article, it means the writer has revised the article"
                        f"based on your previous critique. you can provide feedback on the revised article or just "
                       f"return None if you think the article is good.\n"
                        f"Please return a string of your critique or None.\n"),
        ]

        response = ChatAnthropic(model='claude-sonnet-4-6', max_retries=1).invoke(messages).content
        if response == 'None':
            return {'critique': None}
        else:
            print(f"For article: {article['title']}")
            print(f"Feedback: {response}\n")
            return {'critique': response, 'message': None}

    def run(self, article: dict):
        article.update(self.critique(article))
        return article
