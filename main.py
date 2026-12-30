import sys
from banking_pipeline.backfill_financials import main

if __name__ == "__main__":
    main(["institutions", *sys.argv[1:]])
