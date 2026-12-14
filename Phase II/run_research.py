"""Cached research only."""
import sys
import inputs,outcomes,models,mechanisms,economy,analogs,diagnostics,report
if __name__=='__main__':
    if '--report-only' not in sys.argv:
        inputs.prepare()
        outcomes.build()
        for module in (models,mechanisms,economy,analogs,diagnostics):module.main()
    report.package()
    report.excel()
