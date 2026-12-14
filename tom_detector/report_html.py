import os
from spotflow.libs.templite import Templite
from spotflow.utils import full_filename, full_dir, ensure_dir, copy_files, read_file
from spotflow.utils_html import write_html


REPORT_DIR = 'report_html'
LOCAL_DIR = 'htmlfiles'
INDEX_FILE = 'index.html'
PY_FILE = 'pyfile2.html'
STATIC_FILES = [
    "highlight.css",
    "style.css",
    "coverage_html.js"
]


class HTMLCodeReport:

    def __init__(self, test, report_dir=None):
        self.test = test

        self.report_dir = report_dir
        if not self.report_dir:
            self.report_dir = REPORT_DIR

        pyfile = full_filename(LOCAL_DIR, PY_FILE, __file__)
        self.report_dir = full_dir(self.report_dir, __file__)
        ensure_dir(self.report_dir)
        copy_files(LOCAL_DIR, STATIC_FILES, self.report_dir, __file__)

        pyfile_html_source = read_file(pyfile)
        self.source_tmpl = Templite(pyfile_html_source)

    def report(self):

        html = self.source_tmpl.render({'test': self.test})

        pyfile = os.path.join(self.report_dir, self.test.page + '.html')
        write_html(pyfile, html)


class HTMLIndexReport:

    def __init__(self, monitored_program, report_dir=None):
        self.monitored_program = monitored_program

        self.report_dir = report_dir
        if not self.report_dir:
            self.report_dir = REPORT_DIR

        index_path = full_filename(LOCAL_DIR, INDEX_FILE, __file__)
        self.report_dir = full_dir(self.report_dir, __file__)
        ensure_dir(self.report_dir)
        copy_files(LOCAL_DIR, STATIC_FILES, self.report_dir, __file__)

        index_html_source = read_file(index_path)
        self.source_tmpl = Templite(index_html_source)

    def report(self):

        html = self.source_tmpl.render({
            'monitored_program': self.monitored_program
        })

        index_file = os.path.join(self.report_dir, INDEX_FILE)
        write_html(index_file, html)
