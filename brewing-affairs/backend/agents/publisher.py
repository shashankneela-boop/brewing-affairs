import os


class PublisherAgent:
    def __init__(self, output_dir):
        self.output_dir = output_dir

    def save_journal_html(self, journal_html):
        path = os.path.join(self.output_dir, "journal.html")
        with open(path, 'w') as file:
            file.write(journal_html)
        return path

    def run(self, journal_html: str):
        journal_path = self.save_journal_html(journal_html)
        return journal_path
