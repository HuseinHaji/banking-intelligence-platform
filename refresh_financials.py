import sys
from banking_pipeline.backfill_financials import main

if __name__ == "__main__":
    main(["quarter", "--refresh", *sys.argv[1:]])
