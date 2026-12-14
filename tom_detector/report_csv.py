import os
from spotflow.utils import write_csv, full_dir, ensure_dir


REPORT_DIR = 'report_csv'
INDEX_FILE = 'tests.csv'


class CSVIndexReport:

    def __init__(self, monitored_program, report_dir=None):
        self.monitored_program = monitored_program
        self.report_dir = report_dir or REPORT_DIR

    def report(self):
        content = [['test_name', 'methods', 'paths', 'calls']]
        for test in self.monitored_program.tests:
            content.append([test.name, test.method_count, test.path_count, test.call_count])

        self.report_dir = full_dir(self.report_dir, __file__)
        ensure_dir(self.report_dir)

        index_file = os.path.join(self.report_dir, INDEX_FILE)
        write_csv(index_file, content)
