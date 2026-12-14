"""This command never contacts a data service."""
from core import *
import argparse
def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--report-only',action='store_true');args=cli.parse_args()
    if not args.report_only:
        import inventory,regimes,factors,equity,sectors
        inventory.inventory()
        from pull_data import plan
        request=plan(END)
        save(request,'requests')
        missing=request[request.Status!='Covered']
        if len(missing):print('Missing coverage. No automatic retrieval.',missing.to_string(index=False))
        regimes.make();factors.make()
        equity.main()
        sectors.main()
    import publish
    publish.html();publish.excel()
if __name__=='__main__':main()
