import json, re, sys, os
sys.stdout.reconfigure(encoding="utf-8")

jp = r"D:\雷达\mammal\proto\motion.js"
j = open(jp, encoding="utf-8").read()

def sub(old, new, label):
    global j
    assert old in j, "MISS " + label
    j = j.replace(old, new, 1)
    print("ok", label)

if 'crossOrigin' not in j:
    sub('    var photoReady = false;\n    photo.src = "img/tiger-1920.jpg";',
        '    var photoReady = false;\n'
        '    /* cut-outs will come from img.worldmammals.com: without CORS the canvas taints */\n'
        '    photo.crossOrigin = "anonymous";\n    photo.src = "img/tiger-1920.jpg";', "crossOrigin")

if 'page: "https://worldmammals.com' not in j:
    sub('      credit: "Photograph Gurung pratap \\u00b7 CC BY-SA 4.0",',
        '      credit: "Photograph Gurung pratap \\u00b7 CC BY-SA 4.0",\n'
        '      page: "https://worldmammals.com/species/panthera-tigris.html",', "page url")

if 'function creditLine' not in j:
    sub('    function spaced(px) {',
        '    /* the credit has to travel with the image, not stay on the page */\n'
        '    function creditLine() {\n'
        '      return CARD.name + " (" + CARD.binomial + ") \\u2014 World Mammals \\u00b7 "\n'
        '        + CARD.credit + " \\u00b7 " + CARD.page;\n'
        '    }\n\n'
        '    function spaced(px) {', "creditLine")

sub('a.download = "mammalia-panthera-tigris-" + canvas.width + "x" + canvas.height + ".png";',
    'a.download = "worldmammals-panthera-tigris-" + canvas.width + "x" + canvas.height + ".png";',
    "download name")

if '"text/plain": new Blob' not in j:
    sub('        navigator.clipboard.write([new ClipboardItem({ "image/png": b })])',
        '        navigator.clipboard.write([new ClipboardItem({\n'
        '          "image/png": b,\n'
        '          "text/plain": new Blob([creditLine()], { type: "text/plain" })\n'
        '        })])', "clipboard carries credit")

sub('        var file = new File([b], "mammalia-panthera-tigris.png", { type: "image/png" });',
    '        var file = new File([b], "worldmammals-panthera-tigris.png", { type: "image/png" });',
    "share file name")

new_share = ('navigator.share({\n'
             '            files: [file],\n'
             '            title: "Tiger (Panthera tigris) \\u2014 World Mammals",\n'
             '            text: creditLine()\n'
             '          });')
j, n = re.subn(r'navigator\.share\(\{ files: \[file\][^\n]*\}\);',
               lambda m: new_share, j, count=1)
print("ok native share carries credit" if n else "MISS native share")

open(jp, "w", encoding="utf-8").write(j)

# ---------------- species.html ----------------
p = r"D:\雷达\mammal\proto\species.html"
s = open(p, encoding="utf-8").read()

old_img = '''        "caption": "Share card: the name Panthera tigris over a photograph of a tiger on a riverbank"
      },'''
if old_img in s:
    s = s.replace(old_img, '''        "caption": "Share card: the name Panthera tigris over a photograph of a tiger on a riverbank",
        "license": "https://creativecommons.org/licenses/by-sa/4.0/",
        "creditText": "Photograph: Gurung pratap, CC BY-SA 4.0",
        "creator": { "@type": "Person", "name": "Gurung pratap" }
      },''', 1)
    print("ok image license")

if '"conservationStatus": "Endangered",\n      "license"' not in s:
    s = s.replace('      "conservationStatus": "Endangered",',
                  '      "conservationStatus": "Endangered",\n'
                  '      "license": "https://creativecommons.org/licenses/by-sa/4.0/",', 1)
    print("ok taxon license")

s = re.sub(r'description=Tiger%20\(Panthera%20tigris\)[^"]*',
           'description=Tiger%20(Panthera%20tigris)%20%E2%80%94%20World%20Mammals%20%C2%B7%20'
           'Photograph%20Gurung%20pratap%2C%20CC%20BY-SA%204.0', s, count=1)
open(p, "w", encoding="utf-8").write(s)

m = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
json.loads(m.group(1))
print("JSON-LD parses | license keys:", s.count('"license"'))
