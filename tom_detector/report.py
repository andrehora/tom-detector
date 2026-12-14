from tom_detector.report_html import HTMLCodeReport, HTMLIndexReport
from tom_detector.report_csv import CSVIndexReport


def html_report(monitored_program, report_dir):
    print(f'Report size: {len(monitored_program.tests)}')
    count = 0
    for test in monitored_program.tests:
        HTMLCodeReport(test, report_dir).report()
        count += 1
        print(f'{count}. {test.name}')
    HTMLIndexReport(monitored_program, report_dir).report()


def csv_report(monitored_program, report_dir):
    CSVIndexReport(monitored_program, report_dir).report()
