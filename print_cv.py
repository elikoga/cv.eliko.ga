from playwright.sync_api import sync_playwright
import fitz, shutil, pathlib
out=pathlib.Path('pdf')
out.mkdir(exist_ok=True)
css="""@media print {
  html, body { min-width: 0 !important; width: auto !important; margin: 0 !important; padding: 0 !important; }
  #cv .table td, #cv .table th { background-color: transparent !important; }
  #cv .table-striped tbody tr:nth-of-type(odd) td { background-color: #f3f6f7 !important; }
  #cv .table th { color: #15515b; }
  #cv .table td:first-child, #cv .table th:first-child { width: 21%; }
  #cv .table td, #cv .table th { border-bottom: 0; }
  #cv h4 { color: #15515b; }
"""
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which("google-chrome"))
 for lang in ['en','de']:
  p=b.new_page()
  p.route('**/cv/'+lang+'/print.html', lambda route: route.fulfill(path='cv/'+lang+'/print.html',content_type='text/html; charset=utf-8'))
  p.goto('https://cv.eliko.ga/cv/'+lang+'/print.html',wait_until='load')
  p.emulate_media(media='print')
  assert p.locator('tbody tr').count()==27
  p.evaluate("document.fonts.ready")
  style=p.add_style_tag(content='/* print layout */')
  def test(f,pad1,pad2):
   rules=f"""  #cv[lang={lang}] {{ font-size: {f}pt; line-height: 1.21; }}
  #cv[lang={lang}] .table td, #cv[lang={lang}] .table th {{ padding: {pad1}pt 4pt; }}
  #cv[lang={lang}] .break-before-page .table td, #cv[lang={lang}] .break-before-page .table th,
  #cv[lang={lang}] .break-before-page ~ .card-body .table td, #cv[lang={lang}] .break-before-page ~ .card-body .table th {{ padding: {pad2}pt 4pt; }}
"""
   style.evaluate('(el, s)=>el.textContent=s',css+rules+'}',)
   data=p.pdf(print_background=True,prefer_css_page_size=True)
   doc=fitz.open(stream=data,filetype='pdf')
   idx=next((i for i,a in enumerate(doc) if ('Open-source contributions' if lang=='en' else 'Open-Source-Beiträge') in a.get_text()),None)
   if idx is None: raise Exception('missing content')
   bottoms=[max(w[3] for w in a.get_text('words')) for a in doc]
   return [(bottoms[0] if idx==1 else 999),(bottoms[-1] if len(doc)==idx+1 else 999)],data,rules
  best=None
  for f in [10.5,10.25,10,9.75,9.5,9.25,9]:
   lo=[1.6,1.6];hi=[8,8]
   for _ in range(6):
    mid=[round((a+b)/2,2) for a,b in zip(lo,hi)]
    h,_,_=test(f,*mid)
    for k in range(2):
     (lo if h[k]<=790 else hi)[k]=mid[k]
   h,data,rules=test(f,*lo)
   if max(h)>795:continue
   score=sum(h)-10*(10.4-f)**2-2*sum((x-3.8)**2 for x in lo)
   print(lang,f,lo,h,score,flush=True)
   if best is None or score>best[0]:best=(score,rules,data)
  css+=best[1]
  (out/('Eli-Kogan-Wang-'+lang.upper()+'-Chrome.pdf')).write_bytes(best[2])
  p.close()
 (out/'optimized.css').write_text(css+'}\n')
 b.close()