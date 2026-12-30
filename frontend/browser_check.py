from playwright.sync_api import sync_playwright

import os
base = os.environ.get('SITE_URL','http://localhost:4178/').rstrip('/')+'/'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
 import time
 for width,h in [(1440,1040),(390,844),(820,1024)]:
  p=b.new_page(viewport=dict(width=width,height=h))
  errors=[]
  p.on('pageerror',lambda e: errors.append(str(e)))
  p.set_default_timeout(20000)
  t=time.monotonic()
  p.goto(base)
  p.locator('.stats').wait_for()
  p.wait_for_timeout(800)
  print(errors,p.locator('body').inner_text()[:100],flush=True)

  def check():
   p.wait_for_timeout(430)
   assert p.evaluate('document.body.scrollWidth <= innerWidth') and not errors,errors
  check()
  assert '$26.65T' in p.inner_text('.stats')
  for page in ['Sector','Banks','Landscape','Research','Architecture']:
   if width<1091:p.locator('.mobile').click()
   p.locator('nav').get_by_text(page,exact=True).click()
   check()
   if page=='Sector':
    p.locator('select').first.select_option('1')
    assert '4,284' in p.inner_text('.stats')
    p.locator('input').first.press('Home')
    assert '2015 Q1' in p.inner_text('.read >> nth=0')
    p.locator('select').first.select_option('0')
   if page=='Banks':
    for text in ['Wells Fargo National Bank West','27389']:
     p.locator('.search input').fill(text)
     p.locator('.results a').first.click()
     p.get_by_text('FDIC 27389',exact=False).first.wait_for()
    p.locator('select').last.select_option('1')
   if page=='Landscape':
    r=p.locator('.city g').first
    v=r.get_attribute('transform')
    p.locator('#root input').first.press('ArrowRight')
    assert r.get_attribute('transform')!=v
    p.locator('input').last.press('End')
    assert '#225' in p.inner_text('.citybar')
    p.get_by_text('Table only').click()
    assert p.locator('tbody tr').count()==225 and p.locator('.city').count()==0
   if page=='Research':
    assert '3.25×' in p.inner_text('.stats')
    p.get_by_role('button',name='20%').click()
    assert '5,226' in p.inner_text('.stats')
   check()
   print(width,page,'passed',flush=True)
  p.get_by_role('button',name='Reduce motion').click()
  assert p.locator('.still').count()==1
  p.close()
 for route,selector in [('Banks/27389','text=FDIC 27389'),('Landscape','.city g'),('Research','.stats'),('Sector','.trend'),('Architecture','article')]:
  p=b.new_page()
  assert p.goto(base+'#'+route).ok
  p.locator(selector).first.wait_for()
  print('Direct load passed',route,flush=True)
  p.close()
 p=b.new_page()
 p.add_init_script('Object.defineProperty(window,"SVGSVGElement",{value:undefined})')
 p.goto(base+'#Landscape')
 p.locator('tbody tr').first.wait_for(timeout=20000)
 assert p.locator('tbody tr').count()==225 and p.locator('.city').count()==0
 print("Table fallback passed")
