"""Execute Phase 6.3 notebooks 23–34 from local aggregate tables."""
from pathlib import Path

import nbformat as nb
from nbclient import NotebookClient


ROOT = Path(__file__).parent
NOTEBOOK_DIR = ROOT / "notebooks"
TABLES = ROOT / "tables"


CHAPTERS = [
    ("23_predictive_research_design", "Predictive research design", "samples"),
    ("24_feature_leakage_audit", "Feature leakage audit", "register"),
    ("25_temporal_validation", "Temporal validation", "tuning"),
    ("26_classification_baselines", "Classification baselines", "classification"),
    ("27_tree_based_classification", "Tree-based classification", "business"),
    ("28_regression_forecasting", "Regression forecasting", "regression"),
    ("29_hyperparameter_optimization", "Hyperparameter optimization", "tuning"),
    ("30_probability_calibration", "Probability calibration", "calibration"),
    ("31_model_explainability", "Model explainability", "feature_importance"),
    ("32_business_monitoring_simulation", "Business monitoring simulation", "business"),
    ("33_model_robustness", "Model robustness", "classification"),
    ("34_model_selection", "Model selection", "model_selection"),
]


ANALYSIS=[
("df.pivot(index='target',columns='split',values=['observed','mean'])",
 "Use only labels observed in the same partition. The final quarter is censored.",None),
("assert len(df)==104 and df.feature.is_unique\ndf.groupby('family')[['compact','financial','full','lagged']].sum()",
 "Passing a calendar audit cannot establish original publication vintage.",None),
("assert (pd.to_datetime(df.last_label)+pd.Timedelta(days=60)<pd.to_datetime(df.origin)).all()\ndf.query(\"target=='both_down'\")",
 "Each annual block has one fixed training cutoff. No random panel split.",None),
("df.query(\"target=='both_down' and group=='overall' and model in ['prevalence_compact','logit_compact','rule_compact','weighted_compact']\")[['model','auc','ap','prevalence','brier']]",
 "Balanced weighting raises unadjusted probability error substantially.",None),
("df.query(\"target=='both_down' and k==.1\").nlargest(10,'precision')[['model','precision','lift','hits']]",
 "Decile precision measures analyst yield. Unknown outcomes consume capacity.",'monitoring'),
("df.query(\"group=='overall'\").pivot(index='model',columns='target',values='mae')",
 "Persistence has lowest MAE for every outcome. Large errors can dominate squared loss.",'regression'),
("df.groupby(['target','rolling','leaves']).score.mean().unstack()",
 "Compare leaves within target. Classification maximizes AP while regression minimizes MAE.",None),
("df.query(\"target=='both_down' and model=='boost_compact'\").assign(gap=lambda a:a.forecast-a.observed)",
 "Calibration maps learned on earlier years can deteriorate when the population changes.",'calibration'),
("df.sort_values('mean',ascending=False)",
 "Mean AP change measures ranking dependence. Correlated inputs can substitute for each other.",'importance'),
("df.query(\"target=='both_down' and model=='boost_compact'\")[['k','reviews','hits','false_alerts','unknown','missed','precision','lift']]",
 "The four capacities are alternative workloads. Hits count institution-quarter reviews.",'monitoring'),
("df.query(\"target=='both_down' and model=='boost_compact' and group!='overall'\")[['group','key','n','ap','prevalence','brier']]",
 "Seven origins and sparsely observed size groups limit generalization.",None),
("pd.DataFrame(df['models']).T[['selected','threshold','last_label','sha256']]",
 "Freeze these development configurations. Reserved performance remains unknown.",None)]


def run():
    NOTEBOOK_DIR.mkdir(exist_ok=True)
    for (name,title,table),(code,note,image) in zip(CHAPTERS,ANALYSIS,strict=True):
        setup="""from pathlib import Path
import pandas as pd
import json
from IPython.display import display,Image
root=Path.cwd().parent
"""
        source="json.loads((root/'tables/model_selection.json').read_text())" if table=='model_selection' else f"pd.read_csv(root/'tables/{table}.csv')"
        book=nb.v4.new_notebook()
        book.cells=[nb.v4.new_markdown_cell('# '+title+'\n\nDevelopment evidence from the saved 6.3 experiment. Reserved outcomes are excluded.'),
                    nb.v4.new_code_cell(setup+'df='+source+'\n'+code)]
        if image:
            book.cells.append(nb.v4.new_code_cell(f"display(Image(filename=str(root/'figures/{image}.png'),width=820))"))
        book.cells.append(nb.v4.new_markdown_cell('### Interpretation\n'+note))
        NotebookClient(book,kernel_name='python3',timeout=90,resources={'metadata':{'path':str(NOTEBOOK_DIR)}}).execute()
        nb.validate(book)
        assert all(c.outputs for c in book.cells if c.cell_type=='code')
        nb.write(book,NOTEBOOK_DIR/f'{name}.ipynb')


if __name__=='__main__':
    run()
