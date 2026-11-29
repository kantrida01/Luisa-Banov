from pathlib import Path
import html, re, shutil
from urllib.parse import quote, unquote

root = Path("images")
out = Path("_site")
source = Path("index.html").read_text(encoding="utf-8")
panels = {1:"sternenstaub",2:"raeume",3:"wald-und-baeume",4:"formen",5:"schnee",6:"zick-zack-linie",7:"meer-und-die-moewen",8:"ucka-der-berg-und-das-meer",9:"maja",10:"sternen-turnerin",11:"situative-raum-malerei"}
extensions = {".jpg",".jpeg",".png",".webp",".gif",".avif",".svg"}
def natural(p):
    return [int(x) if x.isdigit() else x.casefold() for x in re.split(r"(\d+)",p.name)]
def caption(p, panel):
    s = re.sub(r"^\d+[a-z]?-?", "", p.stem, flags=re.I)
    s = re.sub(r" ?\(\d+\)$", "", s)
    s = re.sub(r"(\d{4})-(\d{2})$", r"\1/\2", s)
    if panel == "sternenstaub":
        return "sternenstaub"
    if panel == "situative-raum-malerei":
        year = re.search(r"-(20\d{2})$",s)
        return "installative und situative malerei" + (" · "+year[1] if year else "")
    year = re.search(r"-(?:19|20)\d{2}(?:/\d{2})?$",s)
    y = year[0][1:] if year else ""
    if year: s = s[:year.start()]
    d = re.search(r"(?:-|(?<=nessel))(\d+(?:[.,]\d+)?x\d+(?:[.,]\d+)?(?:x\d+)?(?:-und-\d+x\d+)?)$",s)
    dim = d[1].replace("x"," × ").replace("-"," ")+" cm" if d else ""
    if d: s = s[:d.start()]
    s = re.sub(r"[-_]+"," ",s).strip()
    for a,b in {"raeume":"räume","reaume":"räume","baeume":"bäume","moewen":"möwen","oeffnung":"öffnung","oel":"öl","glass":"glas","sternen turneri ":"sternen turnerin ","buntstifft":"buntstift","bleistifft":"bleistift","ackryl":"acryl"}.items():
        s = s.replace(a,b)
    return " · ".join(x for x in (s or panel.replace("-"," "),dim,y) if x)
dirs = {}
for num,panel in panels.items():
    matches = [p for p in root.iterdir() if p.is_dir() and p.name.startswith(str(num)+"_")]
    if len(matches)>1: raise ValueError(f"Mehrere Ordner für Galerie {num}: {matches}")
    dirs[panel] = sorted((p for p in matches[0].iterdir() if p.is_file() and p.suffix.lower() in extensions and not p.name.startswith(".")),key=natural) if matches else []
section = re.compile(r'<section\b[^>]*data-panel="([^"]+)"[\s\S]*?</section>')
frame = re.compile(r'<div class="empty-frame" data-title="([^"]*)">\s*<img src="([^"]*)" alt="[^"]*">\s*</div>')
grid = re.compile(r'(<div class="series-frames">)\s*(?:<div class="empty-frame" data-title="[^"]*">\s*<img src="[^"]*" alt="[^"]*">\s*</div>\s*)*(</div>)')
seen = {}
def rebuild(m):
    panel = m[1]
    if panel not in dirs: return m[0]
    old = {Path(unquote(html.unescape(x[2]))).name:html.unescape(x[1]) for x in frame.finditer(m[0])}
    def replace(g):
        rows = []
        for p in dirs[panel]:
            title = html.escape(old.get(p.name, caption(p,panel)),quote=True)
            url = quote(p.as_posix(),safe="/")
            rows.append(f'                  <div class="empty-frame" data-title="{title}">\n                    <img src="{url}" alt="{title}">\n                  </div>')
        return g[1]+"\n"+"\n".join(rows)+"\n                "+g[2]
    section_html = m[0]
    if panel == "sternenstaub" and not grid.search(section_html):
        heading = '<h2 class="serie-heading-small">sternenstaub</h2>'
        if section_html.count(heading) != 1: raise ValueError("Sternenstaub heading missing")
        section_html = section_html.replace(heading, heading + '\n              <div class="series-container">\n                <div class="series-frames"></div>\n              </div>', 1)
    result,n = grid.subn(replace,section_html)
    if n != 1: raise ValueError(f"Galeriestruktur unerwartet: {panel}")
    seen[panel] = seen.get(panel,0)+1
    return result
built = section.sub(rebuild,source)
if any(seen.get(p)!=2 for p in panels.values()): raise ValueError(str(seen))
out.mkdir(exist_ok=True)
(out/"index.html").write_text(built,encoding="utf-8")
shutil.copytree(root,out/root,dirs_exist_ok=True,ignore=shutil.ignore_patterns("alt","Extra kmmt nicht drann",".gitkeep"))
for p in Path(".").iterdir():
    if p.is_file() and p.name != "index.html" and p.suffix.lower() in extensions|{".pdf",".css",".js",".ico",".woff",".woff2"}: shutil.copy2(p,out/p.name)
for panel,files in dirs.items(): print(panel,len(files))
