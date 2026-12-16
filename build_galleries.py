from pathlib import Path
import html, re, shutil, json
from urllib.parse import quote, unquote

root = Path("images")
out = Path("_site")
source = Path("index.html").read_text(encoding="utf-8")
overrides = json.loads(Path("text_overrides.json").read_text(encoding="utf-8"))
if not isinstance(overrides, dict) or any(not isinstance(value, str) for value in overrides.values()):
    raise ValueError("Textkorrekturen müssen eine JSON-Tabelle mit Textwerten sein.")

panels = {1:"sternenstaub",2:"raeume",3:"wald-und-baeume",4:"formen",5:"schnee",6:"zick-zack-linie",7:"meer-und-die-moewen",8:"ucka-der-berg-und-das-meer",9:"maja",10:"sternen-turnerin",11:"situative-raum-malerei"}
extensions = {".jpg",".jpeg",".png",".webp",".gif",".avif",".svg"}
def natural(p):
    return [int(x) if x.isdigit() else x.casefold() for x in re.split(r"(\d+)",p.name)]
def caption(p, panel):
    s = re.sub(r"^\d+[a-z]?-?", "", p.stem, flags=re.I)
    s = re.sub(r" ?\(\d+\)$", "", s)
    s = re.sub(r"(\d{4})-(\d{2})$", r"\1/\2", s)
    if panel == "sternenstaub":
        match = re.fullmatch(r"(?:(\d+)x-)?din-a4-fotokopietechnik-(\d{4})", s, re.I)
        if match:
            size = (match[1] + " × " if match[1] else "") + "DIN A4"
            return "fotokopietechnik · " + size.lower() + " · " + match[2]
    if panel == "situative-raum-malerei" and s.startswith("situative-wandmalerei"):
        year = re.search(r"-(20\d{2})$", s)
        return "situative wandmalerei" + (" · " + year[1] if year else "")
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
            title = old.get(p.name, caption(p,panel))
            if panel == "raeume":
                # Separate the opening title with a middle dot.
                # Preserve multi-word names and titles as a unit.
                title = re.sub(r"^([^\W\d_]+(?: laurus| 1)?)(?![\w.·]|\s*(?:·|1\b|laurus\b))", r"\1 ·", title, count=1, flags=re.I)
            if panel == "raeume" and re.match(r"^\d+-welcome(?:-|$)", p.stem, flags=re.I):
                title = "galerie gedok · welcome · 2024"
            if panel == "raeume" and p.stem.casefold() == "02-raeume":
                title = "räume · beschreibung fehlt"
            if panel == "raeume" and p.stem.casefold() == "07-raeume-lackspray-auf-glas-metallrahmen-13x10-2018":
                title = title.replace("glas metallrahmen", "glas, metallrahmen")
            if panel == "raeume" and p.stem.casefold() == "01-raeume-tusche-baumwollstoff-30x20-2021":
                title = "räume · tusche auf baumwollstoff · 30 × 20 cm · 2021"
            if panel == "raeume" and p.stem.casefold() == "05-raeume-tusche-und-papier-ausgeschnittene-leinwand":
                title = "räume · tusche und papier, ausgeschnittene leinwand"
            if panel == "raeume" and p.stem.casefold() == "08-raeume-acrylstift-auf-glas-d-13cm-2025":
                title = "räume · acrylstift auf glas · d = 13 cm · 2025"
            if panel == "raeume" and p.stem.casefold() == "10-galerie-laurus":
                title = "galerie laurus"
            if panel == "raeume" and p.stem.casefold() == "14-oeffnung-acrylstift-auf-papier-ca-60x60-2017":
                title = "öffnung · acrylstift auf papier · ca. 60 × 60 cm · 2017"
            if panel == "raeume" and p.stem.casefold() == "20-20220618_134154":
                title = "beschreibung fehlt · 2022"
            if panel == "raeume" and p.stem.casefold() == "19-er":
                title = "abrisshaus münchen · 2017"
            if panel == "raeume" and p.stem.casefold() in ("10-galerie-laurus", "18-galerie-laurus",):
                title = "galerie laurus · 2022"
            if panel == "wald-und-baeume":
                # Keep complete artwork titles together, without duplicate separators.
                title = re.sub(r"^(wald(?: und (?:see|berge?))?|bäume|baum)\s+(?:·\s*)?(?=\S)", r"\1 · ", title, count=1, flags=re.I)
            # Apply the detail separator consistently across all galleries.
            title = re.sub(r"\s+(?:·\s*)?detail\b", " · detail", title, flags=re.I)
            if panel == "wald-und-baeume" and p.stem.casefold() == "13-baeume-oel-auf-mit-leinenstoff-ueberzoegene-malplatte-50x30-2005":
                title = "bäume · öl auf mit leinenstoff überzogener malplatte · 50 × 30 cm · 2005"
            if panel == "wald-und-baeume" and p.stem.casefold() == "06-wald-und-see-graphit-und-acryl-auf-leinwand-30x35-2006":
                title = "wald und see · graphit und acryl auf leinwand · 30 × 35 cm · 2006"
            if panel == "formen":
                title = re.sub(r"^formen\b\s*(?:·\s*)?", "", title, count=1, flags=re.I).strip()
            if panel == "formen" and p.stem.casefold() == "12-formen-in-raeumen-silber-farbe-auf-pappe-geklebt-auf-spanplatte-20x30-2004":
                title = re.sub(r"^in räumen\b\s*(?:·\s*)?", "", title, count=1, flags=re.I).strip()
            if panel == "formen" and p.stem.casefold() == "12-formen-in-raeumen-silber-farbe-auf-pappe-geklebt-auf-spanplatte-20x30-2004":
                title = "silberfarbe auf pappe, geklebt auf spanplatte · 20 × 30 cm · 2004"
            if panel == "zick-zack-linie":
                title = re.sub(r"\bmuster\b\s*(?:[·.]\s*)?(?=\S)", "muster · ", title, flags=re.I)
            if panel == "zick-zack-linie" and p.stem.casefold() == "09-muster-acryl-und-oel-auf-spanplatte-20x30-2002-2":
                title = "muster · acryl und öl auf spanplatte · 20 × 30 cm · 2002"
            if panel == "ucka-der-berg-und-das-meer":
                title = re.sub(r"^u[cč]ka der berg\b\s*(?:·\s*)?", "", title, count=1, flags=re.I).strip()
            if panel == "ucka-der-berg-und-das-meer" and p.stem.casefold() == "01-ucka-der-berg-12x12-acryllack-auf-pappe-1999":
                title = "acryllack auf pappe · 12 × 12 cm · 1999"
            if panel == "ucka-der-berg-und-das-meer" and p.stem.casefold() == "07-ucka-der-berg-12x12-acryllack-auf-pappe-1999-wagu":
                title = "acryllack auf pappe · 12 × 12 cm · 1999"
            if panel == "maja":
                title = re.sub(r"\bma[jy]a\b\s*(?:·\s*)?", "", title, flags=re.I).strip()
            if panel == "sternen-turnerin":
                title = re.sub(r"^sternen[ -]+turnerin\b\s*(?:·\s*)?", "", title, count=1, flags=re.I).strip()
            if panel == "situative-raum-malerei" and p.stem.casefold() == "21-wastelands-gates-1-2-3-we-are-on-the-road-to-nowhere-graphite-tusche-auf-papier-alu-oel-und-tusche-auf-reispapier-220x100-platform-bhaubner-2023-0712-11":
                title = re.sub(r"\bwastelands\b\s*(?:·\s*)?", "platform münchen „wastelands“ · ", title, flags=re.I)
            if panel == "situative-raum-malerei" and re.search(r"\bnawc\b", p.stem, flags=re.I):
                title = re.sub(r"\s*·\s*\bnawc\b|\bnawc\b\s*·\s*|\bnawc\b", "", title, flags=re.I).strip()
                title = "nawc hohenbrunn · " + title.strip(" ·")
            title = overrides.get("caption:" + p.as_posix(), title)
            title = html.escape(title,quote=True)
            url = quote(p.as_posix(),safe="/")
            rows.append(f'                  <div class="empty-frame" data-title="{title}">\n                    <img src="{url}" alt="{title}" loading="lazy" decoding="async">\n                  </div>')
        return g[1]+"\n"+"\n".join(rows)+"\n                "+g[2]
    section_html = m[0]
    result,n = grid.subn(replace,section_html)
    if n != 1: raise ValueError(f"Galeriestruktur unerwartet: {panel}")
    seen[panel] = seen.get(panel,0)+1
    return result
built = section.sub(rebuild,source)
if any(seen.get(p)!=2 for p in panels.values()): raise ValueError(str(seen))
out.mkdir(exist_ok=True)
editor_data = json.dumps(overrides, ensure_ascii=True).replace("<", "\\u003c")
editor_markup = '<script type="application/json" id="site-text-overrides">' + editor_data + '</script>\n<script src="site-editor.js"></script>\n'
if "</body>" not in built:
    raise ValueError("HTML-Ende fehlt")
built = built.replace("</body>", editor_markup + "</body>", 1)
(out/"index.html").write_text(built,encoding="utf-8")
shutil.copytree(root,out/root,dirs_exist_ok=True,ignore=shutil.ignore_patterns("alt","Extra kmmt nicht drann",".gitkeep"))
for p in Path(".").iterdir():
    if p.is_file() and p.name != "index.html" and p.suffix.lower() in extensions|{".pdf",".css",".js",".ico",".woff",".woff2"}: shutil.copy2(p,out/p.name)
for panel,files in dirs.items(): print(panel,len(files))
