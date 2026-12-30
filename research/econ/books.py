from nbclient import NotebookClient
import nbformat as nb
from .run import T

chapters=[
('econometric_research_design','Which rows identify each slope?',
 "print((root.parent.parent/'docs/phase62/plan.md').read_text())\nread('flow')",
 'A bank can contribute before exit. A missing next filing removes a transition.'),
('panel_regression_baselines','How does the comparison change with effects?',
 "read('models').query(\"variant in ['pooled','bank','quarter','primary','FD','RE','CRE']\")[['H','model','cov','beta','se','N','within','between','overall']]",
 'Only specifications without full quarter effects include a shared shock main term. CRE uses bank means to probe correlated heterogeneity.'),
('monetary_policy_and_funding','Does a 100 bp rise compress margins more for high funding exposure?',1,
 'The primary interval spans zero. Changing the weighting scheme reverses the estimate.'),
('unemployment_and_credit_quality','Does higher loan intensity amplify deterioration?',2,
 'The estimated contrast depends on the pandemic window. Exposure and borrower risk can move together.'),
('yield_curve_and_margins','Does the lagged spread predict the direction of median margins?',3,
 'The trend specification reverses the level association. Persistence limits inference in this short aggregate series.'),
('efficiency_and_profitability','Does expense intensity precede lower ROA?',4,
 'Clipping changes the sign. Shared accounting components and denominator effects warrant care.'),
('capital_and_lending_resilience','Does capital moderate lending contraction?',5,
 'The raw two-way variance is negative. The point estimate is sensitive to small starting balances and only three contractions.'),
('econometric_diagnostics','Where is conventional inference fragile?',
 "a=read('diagnostics')\na['error']=(a.independent-read('primary').beta).abs()\nassert a.error.max()<1e-10\na",
 'Agreement on slopes does not validate covariance assumptions. Severe skew and autocorrelation remain.'),
('robustness_and_sensitivity','Do signs persist across sensitivity checks?',
 "a=read('specifications')\na.pivot(index='variant',columns='H',values='beta')",
 'Each alternative changes the estimand or identifying sample. Do not select by p-value.'),
('econometric_conclusions','What survives the family-level decision rule?',
 "a=read('primary')\na['decision']=np.where(a.holm.isna(),'Unavailable',np.where(a.holm<.05,'Reject','Inconclusive'))\na[['H','beta','lo','hi','holm','decision']]",
 'None of the five planned tests establishes the predicted relationship. This leaves economically relevant values possible.')]
images=['size','coefficients','marginal','marginal','sensitivity','size','sensitivity','residuals','sensitivity','coefficients']
folder=T.parents[1]/'notebooks'

if __name__=='__main__':
    for i,(name,q,code,discussion) in enumerate(chapters,9):
        if isinstance(code,int):
            code=f"""h={code}
a=read('specifications').query('H==@h')
display(a[['variant','beta','se','lo','hi','N']])
read('effects_bp').query('H==@h')"""
        book=nb.v4.new_notebook()
        book.cells=[nb.v4.new_markdown_cell(f'# {i} · {q}\n\nDevelopment data only. Recompute exhibits from the saved model suite. See the protocol for timing and control definitions.'),
            nb.v4.new_code_cell("""import numpy as np
import pandas as pd
from pathlib import Path
from IPython.display import display,Image
root=Path.cwd().parent/'econ'
def read(name):
    return pd.read_csv(root/'tables'/(name+'.csv'))
"""+code),
            nb.v4.new_code_cell(f"display(Image(filename=str(root/'figures/{images[i-9]}.png'),width=950))"),
            nb.v4.new_markdown_cell('### Interpretation and limitations\n'+discussion)]
        NotebookClient(book,kernel_name='python3',timeout=90,resources={'metadata':{'path':str(folder)}}).execute()
        nb.validate(book)
        nb.write(book,folder/f'{i:02}_{name}.ipynb')
