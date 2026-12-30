"""Calendar candidates only. Apply actual release-time filters before fitting."""
import pandas as pd


def folds():
    for origin in pd.period_range('2023Q1','2024Q3',freq='Q'):
        for method in ('expanding','rolling'):
            start = pd.Period('2015Q1') if method=='expanding' else origin-21
            yield dict(method=method,start=str(start),last_train_origin=str(origin-2),
                       last_train_label=str(origin-1),validation_origin=str(origin),
                       validation_label=str(origin+1))
