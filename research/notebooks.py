"""Build small reproducible exhibits from aggregate CSVs."""
import nbformat as nb
from nbclient import NotebookClient
from research.analysis import ROOT

chapters = [
('research_dataset','How does eligibility affect inference?',
 'Measure each sample against all filings to quantify potential survivor selection.',
 "s=read('samples')\ns.assign(share_pct=100*s.rows/s.loc['A','rows'])",'concentration',
 'Requiring continuous insured status excludes more than one fifth of filings. The top-ten series measures certificates, which may share parents.'),
('descriptive_statistics','What does a typical institution earn?',
 'Compare location and dispersion for annualized returns and operating costs.',
 "read('summary').loc[['roa_pct','roe_pct','efficiency_pct'],['mean','50%','std','skew']].round(3)",'returns',
 'ROA is right-skewed. Central histograms omit extremes for display only. Pooling gives long-lived institutions more weight.'),
('exploratory_analysis','Do balance sheets expand in real terms?',
 'Compare four-quarter nominal and CPI-deflated changes in summed assets.',
 "z=read('sector')\nz[['nominal','real']].dropna().tail(5)",'growth',
 'At end-2024 nominal expansion coexists with real contraction. Changing population affects both paths.'),
('missing_data','Does regulatory coverage change?',
 'Compare annual missing shares around 2020 and the macro interruption.',
 "m=read('annual_missing')\nm[['cet1_pct','unemployment','total_equity']].round(2)",'missing',
 'The CET1 break is concentrated around 2020. Reporting rules and composition could both matter. Missingness alone cannot identify the cause.'),
('outlier_analysis','How much do extreme returns affect averages?',
 'Compare unaltered means with exploratory percentile clipping.',
 "pd.concat({k:read(k).loc[['roa_pct','roe_pct'],['mean','std']] for k in ['summary','winsor']},axis=1)",'tails',
 'Clipping materially reduces ROA dispersion. Tail events can be genuine. These full development thresholds cannot enter validation.'),
('feature_engineering','How do log size and growth transform exposure?',
 'Check the natural logarithm against observed positive asset quantiles and review measured growth.',
 "s=read('summary')\nprint(np.log(s.loc['total_assets','50%']),s.loc['log_assets','50%'])\ns.filter(regex='qoq|yoy',axis=0)[['count','50%','missing']]",'assets',
 'The log compresses the upper tail. Growth requires history, so entrants have fewer usable rows. A jump does not identify a merger.'),
('panel_diagnostics','Do common shocks and persistence matter?',
 'Compare consecutive correlations with mean pair correlations for complete histories.',
 "read('variation').join(read('dependence')).round(3)",'correlation',
 'NIM co-moves across banks. Level persistence includes stable differences. Neither quantity tests regression residuals.'),
('research_design','How many independent calendar opportunities exist?',
 'Check the embargo and count forecast origins before the holdout.',
 "f=read('folds')\nassert (f.last_train_label<f.validation_origin).all() and (f.validation_label<'2025Q1').all()\nf.groupby('method').validation_origin.nunique()",'macro',
 'Seven validation origins provide limited evidence. Shared quarterly indicators cannot identify a national main effect with saturated time effects. Publication dates remain necessary.')
]

if __name__=='__main__':
    for i,(name,q,method,code,figure,discussion) in enumerate(chapters,1):
        book = nb.v4.new_notebook()
        book.cells = [nb.v4.new_markdown_cell(f'# {i:02} · {q}\n\n{method}\n\nFDIC and FRED. Economic exploration ends in 2024. Structural checks include all periods.'),
        nb.v4.new_code_cell("""from pathlib import Path
import numpy as np
import pandas as pd
from IPython.display import Image, display
root = Path.cwd().parent
def read(name):
    return pd.read_csv(root / 'tables' / (name+'.csv'), index_col=0)
"""+code),
        nb.v4.new_code_cell(f"display(Image(filename=str(root/'figures'/'{figure}.png'),width=850))"),
        nb.v4.new_markdown_cell('### Interpretation and limitations\n'+discussion)]
        folder = ROOT/'notebooks'
        NotebookClient(book,kernel_name='python3',timeout=90,resources={'metadata':{'path':str(folder)}}).execute()
        assert all(cell.outputs for cell in book.cells if cell.cell_type=='code')
        nb.write(book,folder/f'{i:02}_{name}.ipynb')
