# Mammalia — a world atlas of mammals

A working prototype of a **global** mammal reference site: all **6,904** species recognised by the
Mammal Diversity Database v2.5, organised the way you would actually look for them — by
**biogeographic realm**, by **country**, by **order**, and one page per species.

English is the default language; Chinese is a first-class second language (`中文` in the masthead).

## What is here

| | |
|---|---|
| Species | **6,904** (6,791 extant, 113 recently extinct, 17 domestic) |
| Taxonomy | **27 orders · 169 families** |
| Geography | **8 biogeographic realms · 232 countries and territories** |
| Pages | 1 home + 8 realm + 232 country + 27 order + **6,904 species** = 7,172 static HTML files |
| Size | ~117 MB total (the MDD export alone is 15 MB; Chinese names add about 20 MB of inline `data-zh`) |
| Stack | plain HTML + CSS + a 6 KB script. No framework, no build step at serve time, no external requests |

```
index.html                 world map (choropleth of species per country), search, realm cards, country and order indexes
realms/<realm>.html        867–1,861 species each, grouped order → family
countries/<iso3>.html      232 country pages, same grouping
orders/<order>.html        families in the order, then every species
species/<slug>.html        one page per species
data/search.json           client-side search index (6,904 rows, scientific + English + Chinese)
data/species.json          the full parsed dataset
data/names-zh.json         Chinese name per species, with the source that attests it
data/countries.json        ISO-3 → 中文 / English country names
_tools/get_mdd.py          download MDD.zip
_tools/build_country_names.py   build the country-name table
_tools/fetch_zh_wiki.py    Chinese names from zh Wikipedia (via en-wiki langlinks)
_tools/fetch_colchina.py   Chinese names from the Catalogue of Life China
_tools/fetch_inat.py       Chinese names from iNaturalist (gap filler)
_tools/build_names_zh.py   merge the three sources under the priority rules
_tools/build_site.py       parse → project the map → write every page
```

## Rebuild

```bash
python _tools/get_mdd.py          # downloads MDD.zip (15 MB) into the project root
python _tools/build_country_names.py
python _tools/build_site.py       # regenerates every page; 1–2 minutes
```

`build_site.py` needs `_tools/ne_110m_countries.geojson` (Natural Earth 1:110m, public domain) — it
contains the country boundaries that become the inline SVG map, simplified with Douglas–Peucker and
projected plate-carrée (84°N to 58°S).

## Decisions worth knowing

1. **Realms are the primary axis, not countries.** A country is an accident of history; an
   Afrotropic mammal is not. Countries are still 232 real pages, because that is how people search.
2. **The scientific name is the anchor of every page.** Common names are language-dependent, so the
   page title, the lists and the search index all key on `Genus species`. Chinese names exist for
   **2,482 of 6,904 species (36.0%)** — taken from a cited source, never translated — and every
   species page says which source its Chinese name came from. The rest have none in those sources.
3. **Every page states what it is not.** No drawings and no range maps exist yet, and each species
   page says so at the bottom. Nothing here is presented as a picture guide.
4. **Country assignment is MDD's `countryDistribution` field**, i.e. native occurrence by country —
   not a polygon intersection. The map is a choropleth of those counts, which is why
   Indonesia (805) and Brazil (792) are darkest.
5. **Tiny countries can't be tapped on a phone.** The map is an overview; small islands and
   microstates are reached through the country index (44 px rows). Their map hits are ~6 px on a
   390 px screen and were left that way rather than oversized hit circles that steal clicks from
   neighbours.

## Language layer

- Static text lives twice in the markup: `data-en="…" data-zh="…"`; the script swaps it, remembers
  the choice in `localStorage`, and also accepts `?lang=zh`.
- Country names are **baked at build time** (ISO-3 → 中文 + English), not resolved at runtime —
  headless browsers and some older engines lack `Intl.DisplayNames`.
- Realm names, UI labels, list headings (`1 科 · 4 种`), continent names and page titles are all
  localised, and so are species common names where a Chinese one exists — in Chinese the lists show
  `猕猴` where English shows `Rhesus Macaque`, and search accepts either.
- Species pages carry both: “Common name (English)” always, “Chinese name / 中文名” when a source
  attests one, with the source named underneath and any competing name listed as “also recorded”.
- Search matches scientific, English **and Chinese** names; `data/search.json` carries all three.

## Data and licence

- **Taxonomy, distribution, conservation status, common names:** Mammal Diversity Database v2.5
  (28 July 2026), American Society of Mammalogists — **CC BY 4.0**. Cite it:
  *Mammal Diversity Database. (2026). Version 2.5. Zenodo. https://doi.org/10.5281/zenodo.17033774*
- **Country boundaries:** Natural Earth 1:110m — public domain.
- **Chinese country names:** ISO 3166 list + `umpirsky/country-list` (CC BY-SA 4.0).
- This site only reorganises MDD records. It adds no names, no ranges and no new taxonomy — so any
  error is either MDD's or a bug in the parser, and the parser is 200 lines long in `_tools/`.

## Subspecies

MDD packs every subspecies of a species into one field:

```
_L. e. aquilonius_ Blasius, 1842 (synonyms: _biarmicus_ Гептнер, 1948, …); _L. e. carpathous_ De Beaux, 1929
```

1,429 species carry this — 6,375 subspecies and 8,463 synonyms between them, one species alone runs to
8 KB. Printed raw it is an unreadable paragraph with `_` markup showing, which is exactly what the
first build did. `_tools/subspecies.py` parses it, and the parser has to survive five things:

- split on `;` only at parenthesis depth 0 — `(fossil; synonyms: …)` carries its own `;`
- expand `L. e. aquilonius` to `Lepus europaeus aquilonius`, because an abbreviation is not a name
- read `(Boitard, 1841)` as a parenthesised author (the taxon was first described in another genus)
- split synonym lists on the `_name_` anchors rather than on commas: author strings contain commas
  (`Бобринский, Кузнецов & Кузякин, 1944`)
- honour `(fossil)` and `(synonyms: …)` when they arrive joined in one parenthetical

Each subspecies becomes one row: trinomial, author and year, a `fossil` flag, and the synonyms folded
into a `<details>` so a species with 20 subspecies does not turn into a wall of text. A short
paragraph above the list says what the fields mean — and that where subspecies boundaries are drawn
is a taxonomic judgement, not a fact this site can assert.

## Not done yet (in order of value)

1. **Illustrations.** The whole point of a "sticker atlas" is the picture; this build has none.
   When the pipeline exists, drop files in `assets/` and add an `<img>` to the species template.
2. **Range maps.** The MDD/MOL expert range maps exist (Zenodo 6644198, 10.3 GB of geopackage) but
   their licence metadata says CC BY 4.0 while the record text says non-commercial — resolve that
   before using them.
3. **Chinese species names, the rest of them.** 36% is what the three sources below can attest. The
   4,422 without a name are 87.8% rodents, bats and shrews — 2,193 rodents, 1,234 bats, 456
   eulipotyphlans. Closing that gap means another name source or human curation, not a bigger download.
4. **Search polish.** `data/search.json` is 700 KB, loaded on first focus; fine at 6,904 rows,
   not fine at 60,000.
5. **sitemap.xml, hreflang, Schema.org.** The pages are static and ready for it; nothing is generated yet.

## Taxon names in Chinese

Order and family names are shown in Chinese with the Latin name as a gloss (`灵长目 *Primates*`)
because a binomial never changes with language, but it is not what a Chinese reader scans for.

- **Orders and families:** Wikidata `zh` labels, fetched for all 196 taxa (`_tools/fix_taxa_zh.py`
  records the corrections). Wikidata returns Traditional forms for some taxa (`鬚鯨科`, `雙門齒目`,
  `海獅科`), which were converted, and one wrong match — `Proboscidea` resolved to the plant genus
  长角胡麻属 instead of the order 长鼻目 — was fixed by hand.
- **Two families had no label at all** (`Euphractidae`, `Tolypeutidae`); their names
  (圆头犰狳科, 三带犰狳科) were supplied manually.
- Units are localised too: `19 科 · 514 种` in Chinese, `19 fam · 514` in English.

### Species names: three sources, one fixed priority

**2,482 of 6,904 species (36.0%)** have a Chinese name. Each one is attested by a source; none is
translated, transliterated or guessed by this project.

| # | Source | Covers | Chosen for | What it is good at |
|---|---|---|---|---|
| 1 | **中国生物物种名录** (Catalogue of Life China, 2026) | 785 species occurring in China / Taiwan / HK / Macao, 620 named | **620** | the mainland standard name; same institute as the 2021 中国兽类名录 |
| 2 | **中文维基百科** (Chinese Wikipedia article title) | 1,644 species | **1,030** | global coverage, community-vetted, one article per species |
| 3 | **iNaturalist** `zh-CN` common name | 2,244 species | **832** | fills taxa neither of the above has |

The 2021 《中国兽类名录》 PDF was the first choice for source 1 but its CJK text layer uses subset
fonts with no `ToUnicode` map, so the table cannot be extracted without OCR. CoL China is the same
national checklist from the same institute (IOZ, CAS), released annually and machine-readable.

**The rule when two sources disagree** — higher tier wins, and the loser is kept, not deleted:

1. A species that occurs in China: **CoL China** wins. It is the national standard a Chinese reader
   expects (`猕猴` over 普通猕猴, `红面猴` over 短尾猴, `北树鼩` over 树鼩).
2. Anywhere else: **Chinese Wikipedia** wins over iNaturalist (an article has been through review;
   an iNaturalist name has not).
3. iNaturalist is used **only** where the other two are silent, and pages label it
   “provisional — not checked against a checklist”.

Every species page names its source, and lists a losing candidate as “also recorded as …”, so the
rule can be audited or overruled without re-fetching anything. 418 species (16.8% of the named ones)
have such a disagreement; the loser is in `_tools/name_conflicts.json`.

**What is rejected before a name can be used:** no Han characters (a Latin binomial is not a Chinese
name), a higher taxon (`…科` / `…属` / `…目`), a disambiguation or list page, a parenthetical gloss,
or anything longer than 12 characters. Traditional forms are converted to Simplified with
MediaWiki's own `zh-cn` table (`_tools/zh_variant.py`), not a characters-only map.

**Known limits, stated rather than hidden:**

- 4,422 species have no name in any of the three sources; the page says so instead of showing a
  blank or an invented name. 87.8% of them are rodents, bats and shrews.
- 41 names are shared by 88 species, because MDD splits complexes that Chinese nomenclature does not
  distinguish (`虎鲸` for three *Orcinus* species, `九带犰狳` for three *Dasypus*).
- iNaturalist names for obscure taxa are sometimes calques (`夏眠松鼠`); that is why they are tier 3
  and marked provisional.
