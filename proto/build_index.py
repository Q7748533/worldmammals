import io,sys,json,textwrap
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding="utf-8")
from collections import Counter
sp=json.load(open("../data/species.json",encoding="utf-8"))
orders=sorted(Counter(s["order"] for s in sp).items())
realm=[("Neotropic",1861,"neotropic","Panthera onca","Jaguar"),
       ("Afrotropic",1523,"afrotropic","Loxodonta africana","African bush elephant"),
       ("Indomalaya",1128,"indomalaya","Panthera tigris","Tiger"),
       ("Palearctic",1192,"palearctic","Ursus arctos","Brown bear"),
       ("Nearctic",730,"nearctic","Bison bison","American bison"),
       ("Marine",150,"marine","Megaptera novaeangliae","Humpback whale")]
realm.sort(key=lambda r:-r[1])
credits={"neotropic":"Jaguar","afrotropic":"Desert-adapted elephants","indomalaya":"Tiger",
         "palearctic":"Brown bear","nearctic":"American bison","marine":"Humpback whale"}
cards=[]
for name,count,key,sci,common in realm:
    cards.append("""      <a class="realm-card" href="#">
        <img src="img/realm/%s.jpg" alt="%s" loading="lazy" decoding="async">
        <span class="realm-body">
          <span class="realm-name">%s</span>
          <span class="realm-count">%s species</span>
          <span class="realm-eg">%s %s</span>
        </span>
      </a>""" % (key, common, name, format(count,","), common, ""))
strip="\n".join(cards)
order_rows="\n".join('        <a href="#"><span>%s</span><span>%s</span></a>' % (o, format(n,",")) for o,n in orders)
tpl = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mammalia — every mammal on Earth</title>
<meta name="description" content="A world atlas of the 6,904 mammal species recognised by the Mammal Diversity Database: browse by biogeographic realm, country or order.">
<link rel="preload" href="font/fraunces.woff2" as="font" type="font/woff2" crossorigin>
<script>document.documentElement.classList.add('js')</script>
<link rel="stylesheet" href="c.css">
</head>
<body>

<header class="world hero" id="world">
  <div class="slides" data-carousel>
    <figure class="slide is-on"><img src="img/hero/tiger.jpg" alt="A tiger on a riverbank" fetchpriority="high"></figure>
    <figure class="slide"><img data-src="img/hero/bison.jpg" alt="An American bison"></figure>
    <figure class="slide"><img data-src="img/hero/whale.jpg" alt="A humpback whale fluke"></figure>
    <figure class="slide"><img data-src="img/hero/bear.jpg" alt="A brown bear"></figure>
  </div>
  <div class="atmos" aria-hidden="true"></div>
  <div class="haze" aria-hidden="true"></div>
  <div class="grain" aria-hidden="true"></div>

  <a class="mark" href="#">Mammalia<em>.</em></a>

  <div class="plate">
    <span class="plate-taxon" data-slide-taxon>Indomalaya · Felidae</span>
    <h1 class="plate-name">Every mammal<em>6,904 species, one world</em></h1>
    <span class="plate-meta"><span class="st">Enter</span> · by realm, country or order</span>
  </div>

  <div class="cue" aria-hidden="true"><i></i>Scroll</div>
</header>

<main class="sheet">
  <div class="wrap sheet-top">
    <a class="brand" href="#">Mammalia<em>.</em></a>
    <nav class="sheet-nav" aria-label="Sections">
      <a href="#realms">Realms</a>
      <a href="#countries">Countries</a>
      <a href="#orders">Orders</a>
    </nav>
    <label class="searchbox">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.6-3.6"></path></svg>
      <input type="search" placeholder="Search 6,904 species — Panthera, tiger, 狮" aria-label="Search species">
    </label>
  </div>

  <section class="wrap lead">
    <p class="rise">Every species the science currently recognises, organised the way the animals
      themselves are: by <em>realm</em>, not by passport.</p>
    <div class="figures rise">
      <div class="figure"><span class="n">6,904</span><span class="k">Species</span></div>
      <div class="figure"><span class="n">27</span><span class="k">Orders</span></div>
      <div class="figure"><span class="n">169</span><span class="k">Families</span></div>
      <div class="figure"><span class="n">232</span><span class="k">Countries</span></div>
    </div>
  </section>

  <section class="wrap strip-wrap" id="realms">
    <div class="sec-head"><h2>By biogeographic realm</h2><span class="count">8 realms</span></div>
    <div class="realm-strip">
%s
    </div>
    <p class="strip-more">Also: <a href="#">Australasia — 867 species</a> · <a href="#">Oceania — 21 species</a></p>
  </section>

  <section class="wrap orders" id="orders">
    <div class="sec-head"><h2>By order</h2><span class="count">27 orders</span></div>
    <div class="order-list">
%s
    </div>
  </section>

  <section class="wrap mapbox" id="countries">
    <div class="sec-head"><h2>By country</h2><span class="count">232 countries and territories</span></div>
    <div class="map-frame">
%s
    </div>
    <p class="map-note">Darker means more species recorded. Country counts come from the MDD
      country list, not from a map intersection — a country is counted once per species that occurs in it.</p>
  </section>
</main>

<footer class="colophon">
  <div class="wrap colophon-in">
    <p><b>Mammalia</b> — a world atlas of the 6,904 mammal species recognised by the Mammal
      Diversity Database v2.5. Taxonomy, distribution and conservation status come from the MDD
      (CC BY 4.0); country boundaries from Natural Earth (public domain).</p>
    <p>Photographs from Wikimedia Commons under the licences credited on each page. Type: Fraunces
      and Inter Tight (SIL Open Font License).</p>
  </div>
</footer>

<script src="motion.js"></script>
</body>
</html>
""" % (strip, order_rows, open("map.svg",encoding="utf-8").read())
open("index.html","w",encoding="utf-8").write(tpl)
print("index.html written KB", len(tpl)//1024, "orders", len(orders))
