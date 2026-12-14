from shared import *
import argparse
def main():
    p=argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--report-only',action='store_true')
    mode.add_argument('--history-only',action='store_true')
    args=p.parse_args()
    if not args.report_only:
        from pull_data import plan
        import classify,valuation,forecast,extensions,sector_study,independent,release_check,long_history,history_forecast,history_sectors
        plan()
        modules=[] if args.history_only else [classify,valuation,forecast,extensions,sector_study,independent,release_check]
        for module in modules+[long_history,history_forecast,history_sectors]:
            print(module.__name__,flush=True);module.main()
    import report4
    report4.html();report4.workbook()
if __name__=='__main__':main()
