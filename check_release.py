import hashlib
import json
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).parent


def check():
    manifest=json.loads((ROOT/'PUBLICATION_MANIFEST.json').read_text())
    actual={str(p.relative_to(ROOT/'website')) for p in (ROOT/'website').rglob('*') if p.is_file()}
    assert actual==set(manifest), 'Publication file inventory changed'
    for name,expected in manifest.items():
        data=(ROOT/'website'/name).read_bytes()
        assert hashlib.sha256(data).hexdigest()==expected['sha256'] and len(data)==expected['bytes'],name
    class InspectHTML(HTMLParser):
        def __init__(self):super().__init__();self.active=False;self.script='';self.scripts=[];self.ids=[]
        def handle_starttag(self,tag,attributes):
            attrs=dict(attributes)
            if 'id' in attrs:self.ids.append(attrs['id'])
            if tag=='script' and 'src' not in attrs:self.active=True;self.script=''
        def handle_data(self,text):
            if self.active:self.script+=text
        def handle_endtag(self,tag):
            if tag=='script' and self.active:self.scripts.append(self.script);self.active=False
    parsed=InspectHTML();parsed.feed((ROOT/'website/index.html').read_text())
    assert len(parsed.ids)==len(set(parsed.ids))
    assert len(parsed.scripts)==2
    for name in ['ui-content','ui-toolbar','ui-edit-bar','ui-editor-modal','desk','note','export','retry']:
        assert name in parsed.ids
    with tempfile.TemporaryDirectory() as folder:
        for i,script in enumerate(parsed.scripts):
            path=Path(folder)/f'script-{i}.js';path.write_text(script)
            subprocess.run(['node','--check',str(path)],check=True)
    def luminance(hexcode):
        channels=[int(hexcode[i:i+2],16)/255 for i in (1,3,5)]
        return sum(weight*(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4) for weight,c in zip([.2126,.7152,.0722],channels))
    for foreground,background in [('#263348','#f2f4f8'),('#576477','#fcfcfa'),('#3d587e','#fcfcfa'),('#8b681e','#f2f4f8')]:
        ratio=(luminance(background)+.05)/(luminance(foreground)+.05)
        assert ratio>=4.5,(foreground,background,ratio)
    print(f'Publication pass: {len(actual)} runtime files, inline script syntax, unique IDs and four text contrast pairs. Not an exhaustive accessibility audit.')


if __name__=='__main__':check()
