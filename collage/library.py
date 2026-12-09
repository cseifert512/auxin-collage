"""The picture library: nature pictures from Wikimedia Commons for the collages, with their credits.

Everything comes through the Commons API, one request at a time and at most about one a second, with a plain
User-Agent. Only public domain, CC0, CC BY and CC BY-SA files are taken, and only when the API states the licence.

Usage (from collage/):
  python -P library.py search <family> "<query>" [--n 20] [--cat Featured_pictures_on_Wikimedia_Commons]
        candidates for a family, with licence and size checked, onto a numbered sheet in the scratch folder
        given by --scratch (default out/pictures/_candidates/)
  python -P library.py fetch            download every picture in PICKS not yet here (about 2800 px wide),
                                        with its sidecar .json in the shape garden.py reads for credits
  python -P library.py index            photos/commons/library.json and the contact sheets in out/pictures/
  python -P library.py cutouts          cut the "small" family out with cutout.py into library/ (heavy: takes
                                        .heavy.lock at the worktree's top while it runs)
  python -P library.py check            every ground name used by a reel or still still matches one file

Files are flat in photos/commons/ (garden.py finds a ground by a part of its file name, without sub-folders),
named <family>-<plain-name>.jpg, so none of the old grounds' name parts becomes ambiguous (see check).
"""
import argparse, html, io, json, os, re, subprocess, sys, time
from urllib.parse import quote, unquote

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
COMMONS = os.path.join(HERE, "photos", "commons")
SHEETS = os.path.join(HERE, "out", "pictures")
CUTS = os.path.join(HERE, "library")
LOCK = os.path.join(os.path.dirname(HERE), ".heavy.lock")
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "collage-library/1.0"}
WIDTH = 2800                    # the width asked of Commons; smaller originals come as they are
MIN_LONG = 1600

FAMILIES = {
    "cyano": "Cyanotypes",
    "plate": "Botanical and natural-history plates",
    "print": "Japanese woodblock prints",
    "paint": "Paintings",
    "draw": "Drawings and studies",
    "land": "Landscape photographs",
    "small": "Small things to cut out",
}
KIND = {"cyano": "Cyanotype", "plate": "Plate", "print": "Print", "paint": "Painting", "draw": "Drawing",
        "land": "Photo", "small": "Photo"}

# ------------------------------------------------------------------------------------------- the network

_last = [0.0]

def get(url, params=None, stream=False):
    """One request, at least 1.1 s after the last one, retried gently on 429 and 5xx."""
    for attempt in range(5):
        wait = _last[0] + 1.1 - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        r = requests.get(url, params=params, headers=UA, timeout=120)
        if r.status_code in (429, 500, 502, 503, 504):
            time.sleep(10 * (attempt + 1))
            continue
        r.raise_for_status()
        return r
    raise SystemExit("gave up on %s" % url)

def api(**params):
    params.update(format="json", formatversion=2)
    return get(API, params).json()

def strip(s):
    """Plain text from an extmetadata value (HTML)."""
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()

def info(titles=None, search=None, n=20, width=WIDTH):
    """imageinfo with extmetadata for titles, or for a search of the File namespace."""
    p = dict(action="query", prop="imageinfo|categories", iiprop="url|size|mime|extmetadata", iiurlwidth=width,
             cllimit="max", clshow="!hidden")
    if titles:
        p["titles"] = "|".join(titles)
    else:
        p.update(generator="search", gsrsearch=search, gsrnamespace=6, gsrlimit=n)
    pages = api(**p).get("query", {}).get("pages", [])
    if search:
        pages.sort(key=lambda pg: pg.get("index", 0))
    return pages

# ------------------------------------------------------------------------------------------- the licence

def licence_of(md):
    """(short name, url) when the licence is one we may use, else (None, reason)."""
    code = (md.get("License", {}).get("value") or "").lower().strip()
    short = strip(md.get("LicenseShortName", {}).get("value"))
    url = strip(md.get("LicenseUrl", {}).get("value"))
    if code in ("cc0", "cc-zero") or short.lower() in ("cc0", "cc-zero"):
        return "CC0 1.0", url or "https://creativecommons.org/publicdomain/zero/1.0/"
    if code.startswith("pd") or short.lower() == "public domain":
        return "Public domain", url or "https://creativecommons.org/publicdomain/mark/1.0/"
    m = re.match(r"cc-by(-sa)?-(\d\.\d)", code)
    if m:
        name = "CC BY%s %s" % (("-SA" if m.group(1) else ""), m.group(2))
        if not url:
            url = "https://creativecommons.org/licenses/%s/%s" % ("by-sa" if m.group(1) else "by", m.group(2))
        return name, url
    return None, "licence %r / %r not allowed or not read" % (code, short)

def refuse(pg):
    """Why a page cannot go in the library, or None."""
    if "imageinfo" not in pg:
        return "no image info"
    ii = pg["imageinfo"][0]
    if ii.get("mime") not in ("image/jpeg", "image/png", "image/tiff", "image/webp"):
        return "mime %s" % ii.get("mime")
    if max(ii["width"], ii["height"]) < MIN_LONG:
        return "small (%dx%d)" % (ii["width"], ii["height"])
    md = ii.get("extmetadata", {})
    lic, why = licence_of(md)
    if lic is None:
        return why
    cats = " ".join(c["title"] for c in pg.get("categories", [])) + " " + strip(md.get("Categories", {}).get("value"))
    if re.search(r"AI[- ]generated|artificial intelligence|Midjourney|Stable Diffusion|DALL", cats, re.I):
        return "marked AI-generated"
    if re.search(r"watermark", cats, re.I):
        return "watermark category"
    return None

# ------------------------------------------------------------------------------------------- search

def font(size):
    for f in ("C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()

def cmd_search(a):
    q = a.query + ((' incategory:"%s"' % a.cat) if a.cat else "")
    pages = info(search=q, n=a.n, width=360)
    os.makedirs(a.scratch, exist_ok=True)
    keep = []
    for pg in pages:
        why = refuse(pg)
        ii = pg.get("imageinfo", [{}])[0]
        md = ii.get("extmetadata", {})
        row = {"title": pg["title"], "why_not": why, "size": [ii.get("width"), ii.get("height")],
               "artist": strip(md.get("Artist", {}).get("value"))[:80],
               "date": strip(md.get("DateTimeOriginal", {}).get("value"))[:40],
               "licence": strip(md.get("LicenseShortName", {}).get("value")), "thumb": ii.get("thumburl")}
        print(("  -- " if why else "%3d " % len(keep)) + row["title"][5:95], "|", row["size"], row["licence"], "|",
              row["artist"][:40], row["date"][:20], ("| " + why) if why else "")
        if not why:
            keep.append(row)
    if not keep:
        return
    tiles = []
    for i, row in enumerate(keep):
        im = Image.open(io.BytesIO(get(row["thumb"]).content)).convert("RGB")
        im.thumbnail((300, 300))
        t = Image.new("RGB", (310, 340), (245, 243, 238))
        t.paste(im, ((310 - im.width) // 2, (300 - im.height) // 2))
        ImageDraw.Draw(t).text((6, 306), "%d %s" % (i, row["title"][5:40]), fill=(20, 20, 20), font=font(13))
        tiles.append(t)
    cols = 6
    sheet = Image.new("RGB", (310 * cols, 340 * ((len(tiles) + cols - 1) // cols)), (255, 255, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, (310 * (i % cols), 340 * (i // cols)))
    name = re.sub(r"[^a-z0-9]+", "-", (a.family + " " + a.query).lower()).strip("-")[:60]
    sheet.save(os.path.join(a.scratch, name + ".jpg"), quality=85)
    json.dump(keep, open(os.path.join(a.scratch, name + ".json"), "w"), indent=1)
    print("sheet:", os.path.join(a.scratch, name + ".jpg"))

# ------------------------------------------------------------------------------------------- the picks
# P(family, name, Commons title, good as, author, year, title, crop=, cut=, note=)
#   name: the plain part of the local file name, <family>-<name>.jpg; never a part an old ground is named by
#   (Wisteria, Hedera, Lonicera, Taraxacum, Papilio, ...: run check), so wisteria pictures are called glycine
#   good as: ground (full frame behind the Bower), cutout (a thing to cut out), fill (inside the Bower's members)
#   author, year, title: what the credit names; None takes the API's own Artist, date and ObjectName
#   crop: x0,y0,x1,y1 as shares of the picture, to drop a scan's book edge or black surround
#   cut: for the small family, the cut-out's id in library/ and its points (shares of the picture)

PICKS = []

def P(family, name, title, good, author=None, year=None, what=None, crop=None, cut=None, note=None):
    PICKS.append({"family": family, "name": name, "commons": "File:" + title, "good": good, "author": author,
                  "year": year, "title": what, "crop": crop, "cut": cut, "note": note})

G, C, F = "ground", "cutout", "fill"
ATK = "Anna Atkins"

# 1. cyanotypes
P("cyano", "atkins-ferns-specimen", "Anna Atkins, Ferns. Specimen of Cyanotype, 1840s, NGA 136477.jpg", [G, F], ATK, "1840s", "Ferns. Specimen of Cyanotype")
P("cyano", "atkins-cystoseira-granulata", "Anna Atkins Cystoseira granulata.jpg", [G, F], ATK, "1843-53", "Cystoseira granulata, Photographs of British Algae")
P("cyano", "atkins-carex-america", "Anna Atkins - Carix (America) - Google Art Project.jpg", [G, F], ATK, "1848-53", "Carex (America)")
P("cyano", "atkins-new-zealand-fern", "Anna Atkins - New Zealand - Google Art Project.jpg", [G, F], ATK, "1848-59", "New Zealand (fern)")
P("cyano", "atkins-pteris-aquilina", "Anna Atkins - Pteris aquilina - Google Art Project.jpg", [G, F], ATK, "1851", "Pteris aquilina (bracken)")
P("cyano", "atkins-foreign-ferns", "Anna Atkins - Foreign Ferns - Google Art Project.jpg", [G], ATK, "1845-55", "Foreign Ferns (title page)")
P("cyano", "atkins-scolopendrium", "Anna Atkins - Scolopendrium Vulgare - 1995.26 - Cleveland Museum of Art.tif", [G, F], ATK, "1852-54", "Scolopendrium vulgare (hart's-tongue fern)")
P("cyano", "atkins-spiraea-aruncus", "Spiraea aruncus (Tyrol) MET DT5664.jpg", [G, F], "Anna Atkins and Anne Dixon", "1851-54", "Spiraea aruncus (Tyrol)")
P("cyano", "atkins-dasya-coccinea", "Dasya coccinea, RP-F-2016-133-137.jpg", [G, F], ATK, "1843-53", "Dasya coccinea, Photographs of British Algae", crop=(0.06, 0.035, 0.82, 0.965))
P("cyano", "atkins-gigartina-plicata", "Gigartina plicata, RP-F-2016-133-169.jpg", [G, F], ATK, "1843-53", "Gigartina plicata, Photographs of British Algae", crop=(0.06, 0.035, 0.81, 0.965))
P("cyano", "atkins-chondrus-mamillosus", "Chondrus mamillosus, RP-F-2016-133-73.jpg", [G, F], ATK, "1843-53", "Chondrus mamillosus, Photographs of British Algae", crop=(0.07, 0.035, 0.77, 0.965))
P("cyano", "atkins-porphyra-vulgaris", "Porphyra vulgaris, RP-F-2016-133-259.jpg", [G, F], ATK, "1843-53", "Porphyra vulgaris, Photographs of British Algae", crop=(0.06, 0.035, 0.82, 0.965))

# 2. botanical and natural-history plates
P("plate", "haeckel-actiniae", "Haeckel Actiniae.jpg", [G, F], "Ernst Haeckel", "1904", "Actiniae (sea anemones), Kunstformen der Natur pl. 49")
P("plate", "haeckel-trochilidae", "Kunstformen der Natur (Tafel 99) BHL47388491.jpg", [G, C], "Ernst Haeckel", "1904", "Trochilidae (hummingbirds), Kunstformen der Natur pl. 99")
P("plate", "haeckel-nepenthaceae", "Kunstformen der Natur (Tafel 62) BHL47388295.jpg", [G, C], "Ernst Haeckel", "1904", "Nepenthaceae (pitcher plants), Kunstformen der Natur pl. 62")
P("plate", "haeckel-hepaticae", "Kunstformen der Natur (Tafel 82) BHL47388399.jpg", [G, C], "Ernst Haeckel", "1904", "Hepaticae (liverworts), Kunstformen der Natur pl. 82")
P("plate", "haeckel-filicinae", "Haeckel Filicinae 92.jpg", [G, C], "Ernst Haeckel", "1904", "Filicinae (ferns), Kunstformen der Natur pl. 92")
P("plate", "merian-banana", "Maria Sibylla Merian Banana Flower and Fruit, from Metamorphosis insectorum Surinamensium 1705.jpg", [G, C], "Maria Sibylla Merian", "1705", "Banana flower and fruit, Metamorphosis insectorum Surinamensium")
P("plate", "merian-pineapple", "Metamorphosis insectorum Surinamensium - KW 1792 A 19 - plaat01.jpg", [G, C], "Maria Sibylla Merian", "1705", "Pineapple with cockroaches, Metamorphosis insectorum Surinamensium pl. 1")
P("plate", "merian-pomegranate-morpho", "Metamorphosis insectorum Surinamensium - KW 1792 A 19 - plaat09.jpg", [G, C], "Maria Sibylla Merian", "1705", "Pomegranate with morpho butterflies, Metamorphosis insectorum Surinamensium pl. 9")
P("plate", "merian-melon-vine", "Metamorphosis insectorum surinamensium (Pl. 15) BHL41398706.jpg", [G, C], "Maria Sibylla Merian", "1705", "Climbing melon vine with moth, Metamorphosis insectorum Surinamensium pl. 15")
P("plate", "besler-sunflower", 'Unidentified artist - Large Sunflower (Flos Solis Maior), plate 1 from part 5, B. Besler, "Hortus Eystettensis", 1713 edit... - Google Art Project.jpg', [G, C], "Basilius Besler (Hortus Eystettensis)", "1613 (1713 edition)", "Large Sunflower (Flos Solis Maior)")
P("plate", "besler-tulips", "Besler H.E. tulipa 2.jpg", [G, C], "Basilius Besler", "1613", "Tulips, Hortus Eystettensis")
P("plate", "besler-irises", "Hortus Eystettensis vol1 page 260.jpg", [G, C], "Basilius Besler", "1613", "Irises, Hortus Eystettensis")
P("plate", "kohler-hops", "Köhler's Medizinal-Pflanzen in naturgetreuen Abbildungen mit kurz erläuterndem Texte (Plate 58 a) BHL303680.jpg", [G, C], "Franz Eugen Köhler (Medizinal-Pflanzen)", "1887", "Humulus lupulus (hop)")
P("plate", "audubon-blue-jay", "The birds of America. (Livraison) 21, Plate CII, Blue Jay, Male, 1. Female 2. 3. - estampe - Drawn from Nature by John J. Audubon ; Engraved, printed & Coloured by R. Havell Jun.r - btv1b53144042n.jpg", [C], "John James Audubon, engraved by Robert Havell", "1830", "Blue Jay, The Birds of America pl. 102")
P("plate", "audubon-snowy-owl", "The birds of America. (Livraison) 25, Plate CXXI, Snowy Owl, Male 1. Female 2. - estampe - Drawn from Nature by John J. Audubon ; Engraved, printed & Coloured by R. Havell - btv1b531439687.jpg", [G, C], "John James Audubon, engraved by Robert Havell", "1831", "Snowy Owl, The Birds of America pl. 121")
# dropped: Commons refused the original (429) on every try
# P("plate", "curtis-sweet-pea", "The Botanical Magazine, Plate 60 (Volume 2, 1788).png", [C], "William Curtis (Botanical Magazine)", "1788", "Sweet pea (Lathyrus odoratus)")
P("plate", "curtis-passion-flower", "Curtis's botanical magazine (Plate 3503) (8043258988).jpg", [C], "Curtis's Botanical Magazine", "1836", "Passion flower (Passiflora), pl. 3503")
P("plate", "fitch-silky-glycine", "Wistaria venusta 145-8811.jpg", [C], "Matilda Smith, lithographed by J. N. Fitch", "1919", "Wistaria venusta, Curtis's Botanical Magazine pl. 8811")
P("plate", "thome-ivy", "Prof. Dr. Thomé's Flora von Deutschland, Österreich und der Schweiz, in Wort und Bild, für Schule und Haus; mit ... Tafeln ... von Walter Müller (Pl. 390) (7982404679).jpg", [C], "Walter Müller (Thomé's Flora von Deutschland)", "1888", "Hedera helix (ivy)")

# 3. Japanese woodblock prints, all published before 1931
P("print", "hiroshige-kameido-fuji", "Utagawa Hiroshige - No. 57, Grounds of Kameido Tenjin Shrine (from One Hundred Famous Views of Edo) - Google Art Project.jpg", [G, F], "Utagawa Hiroshige", "1856", "Wisteria at Kameido Tenjin Shrine, One Hundred Famous Views of Edo no. 57")
P("print", "hiroshige-plum-garden-kameido", "Plum garden at Kameido (Kameido umeyashiki) (CBL J 2693).jpg", [G, F], "Utagawa Hiroshige", "1857", "Plum Garden at Kameido, One Hundred Famous Views of Edo")
P("print", "hiroshige-blue-magpie-maple", "Utagawa Hiroshige - Blue magpie on maple branch - Google Art Project.jpg", [G, C], "Utagawa Hiroshige", "c. 1830s", "Blue magpie on a maple branch")
# dropped: Commons refused the original (429) on every try
# P("print", "hiroshige-long-tailed-bird-plum", "梅に三光鳥-Long Tailed Bird MET DP121506.jpg", [G, C], "Utagawa Hiroshige", "c. 1830s", "Long-tailed bird on plum")
P("print", "hiroshige-swallow-peach-moon", "Swallow and peach flowers with a full moon.jpg", [G, C], "Utagawa Hiroshige", "c. 1830s", "Swallow and peach blossom under a full moon")
P("print", "hokusai-kirifuri-falls", "Famous Waterfalls in Various Provinces, Kirifuri Fall at Kurokamiyama, Shimotsuke.jpg", [G, F], "Katsushika Hokusai", "1833", "Kirifuri Waterfall at Kurokami Mountain, A Tour of Waterfalls")
P("print", "hokusai-yoshitsune-falls", "Katsushika Hokusai - Yoshitsune Falls, from the series Famous Waterfalls in Various Provinces - Google Art Project.jpg", [G, F], "Katsushika Hokusai", "1833", "The Falls where Yoshitsune Washed his Horse, A Tour of Waterfalls")
P("print", "hokusai-amida-falls", "The Amida Falls in the Far Reaches of the Kisokaido Road (Kosoji no Oku Amida-ga-taki), from the series A Tour of Waterfalls in Various Provinces (Shokoku Taki Meguri), by Katsushika Hokusai, 1832, Hood - EL.2017.1.10.tif", [G, F], "Katsushika Hokusai", "1832", "Amida Falls on the Kisokaido, A Tour of Waterfalls")
P("print", "hokusai-peonies-butterfly", "Poenies and butterfly.jpg", [G, C], "Katsushika Hokusai", "c. 1833", "Peonies and Butterfly, Large Flowers series")
P("print", "hokusai-hydrangea-swallow", "Hydrangea and Swallow.jpg", [G, C], "Katsushika Hokusai", "c. 1833", "Hydrangea and Swallow, Large Flowers series")
P("print", "hokusai-irises-grasshopper", "Irises and Grasshopper.jpg", [G, C], "Katsushika Hokusai", "c. 1833", "Irises and Grasshopper, Large Flowers series")
P("print", "hokusai-morning-glory", "Blue blossom of morning glory on vine LCCN2009631931.jpg", [C], "Katsushika Hokusai", "c. 1830", "Morning glory on a vine")
P("print", "koson-crow-blossom", "Crow and blossom by Ohara Koson.jpg", [G, C], "Ohara Koson", "c. 1910", "Crow and blossom")
P("print", "koson-cawing-crow-snow", "Cawing crow by Ohara Koson.jpg", [G, C], "Ohara Koson", "c. 1900s", "Cawing crow in snow")

# 4. paintings
P("paint", "monet-glycines", "Claude Monet - Wisteria - Google Art Project.jpg", [G, F], "Claude Monet", "c. 1925", "Wisteria")
P("paint", "monet-water-lilies-1922", "Claude Monet - Water Lilies - Google Art Project.jpg", [G, F], "Claude Monet", "1922", "Water Lilies")
P("paint", "monet-pond-water-lilies-1907", "Claude Monet - Pond with Water Lilies - Google Art Project.jpg", [G, F], "Claude Monet", "1907", "Pond with Water Lilies")
P("paint", "monet-path-through-irises", "The Path through the Irises, 1917 - Claude Monet, MET DT1890.jpg", [G, F], "Claude Monet", "1914-17", "The Path through the Irises")
P("paint", "vangogh-irises", "Vincent van Gogh - Irises (1889).jpg", [G, F], "Vincent van Gogh", "1889", "Irises")
P("paint", "vangogh-almond-blossom", "Amandelbloesem - s0176V1962 - Van Gogh Museum.jpg", [G, F], "Vincent van Gogh", "1890", "Almond Blossom")
P("paint", "vangogh-undergrowth-ivy", "Kreupelhout - s0051V1962 - Van Gogh Museum.jpg", [G, F], "Vincent van Gogh", "1889", "Undergrowth (tree trunks in ivy)")
P("paint", "vangogh-undergrowth-1887", "Kreupelhout - s0079V1962 - Van Gogh Museum.jpg", [G, F], "Vincent van Gogh", "1887", "Undergrowth")
P("paint", "rousseau-the-dream", "Henri Rousseau - Le Rêve - Google Art Project.jpg", [G, F], "Henri Rousseau", "1910", "The Dream (Le Rêve)")
P("paint", "rousseau-equatorial-jungle", "Henri Rousseau, The Equatorial Jungle, 1909, NGA 46688.jpg", [G, F], "Henri Rousseau", "1909", "The Equatorial Jungle")
P("paint", "klimt-farm-garden-sunflowers", "Gustav Klimt - Bauerngarten mit Sonnenblumen - 3685 - Österreichische Galerie Belvedere.jpg", [G, F], "Gustav Klimt", "1906", "Farm Garden with Sunflowers")
P("paint", "klimt-farm-garden", "Klimt bauerngarten.jpg", [G, F], "Gustav Klimt", "1905-07", "Farm Garden (Flower Garden)")
P("paint", "klimt-garden-path-chickens", "Gustav Klimt 034.jpg", [G, F], "Gustav Klimt", "1917", "Garden Path with Chickens")
P("paint", "sargent-carnation-lily-rose", "John Singer Sargent - Carnation, Lily, Lily, Rose - Google Art Project.jpg", [G, F], "John Singer Sargent", "1885-86", "Carnation, Lily, Lily, Rose")
P("paint", "redon-vase-of-flowers", "Odilon Redon - Vase of Flowers - 1958.46 - Cleveland Museum of Art.tif", [G, C], "Odilon Redon", "1916", "Vase of Flowers")
P("paint", "ruysch-flowers", "Rachel Ruysch - Flowers - M.Ob.2549 MNW - National Museum in Warsaw.jpg", [G, C], "Rachel Ruysch", "c. 1700", "Flowers")
P("paint", "vanhuysum-vase-of-flowers", "Jan van Huysum (Dutch - Vase of Flowers - Google Art Project.jpg", [G, C], "Jan van Huysum", "1722", "Vase of Flowers")
P("paint", "friedrich-lone-tree", "Caspar David Friedrich - Der einsame Baum - Google Art Project.jpg", [G], "Caspar David Friedrich", "1822", "The Lone Tree")
P("paint", "constable-vale-of-dedham", "John Constable - The Vale of Dedham - Google Art Project.jpg", [G], "John Constable", "1828", "The Vale of Dedham")
P("paint", "church-heart-of-the-andes", "Church Heart of the Andes.jpg", [G], "Frederic Edwin Church", "1859", "Heart of the Andes")
# dropped: Commons refused the original (429) on every try
# P("paint", "afklint-ten-largest-3", "Hilma af Klint - The Ten Largest No. 3 - Youth - 1907.jpg", [G, F], "Hilma af Klint", "1907", "The Ten Largest, No. 3, Youth")
P("paint", "morris-trellis", "Trellis MET DT255077.jpg", [G, F], "William Morris and Philip Webb", "designed 1862", "Trellis (wallpaper)")
P("paint", "morris-strawberry-thief", "Clevelandart 1937.696.jpg", [G, F], "William Morris", "designed 1883", "Strawberry Thief (textile)",
  note="Cleveland dates this printed piece 1936; the design is Morris's of 1883")
P("paint", "morris-honeysuckle", "Clevelandart 1937.697.jpg", [G, F], "William Morris", "c. 1900", None,
  note="title taken from the museum record (ObjectName)")
P("paint", "morris-willow-bough", "Willow Bough MET DP306734.jpg", [G, F], "William Morris", "designed 1887", "Willow Bough (wallpaper)")

# 5. drawings and studies
P("draw", "durer-great-piece-of-turf", "Albrecht Dürer - The Large Piece of Turf, 1503 - Google Art Project.jpg", [G, C], "Albrecht Dürer", "1503", "The Large Piece of Turf")
P("draw", "durer-young-hare", "Albrecht Dürer - Hare, 1502 - Google Art Project.jpg", [C], "Albrecht Dürer", "1502", "Young Hare")
P("draw", "leonardo-wild-berries", "Leonardo da Vinci - Wild berries.jpg", [G, C], "Leonardo da Vinci", "c. 1505-10", "A sprig of blackberry (wild berries)")
# dropped: Commons refused the original (429) on every try
# P("draw", "leonardo-star-of-bethlehem", "Vinci, Leonardo Da - Ornithogalum (Star of Bethlehem).jpg", [G, C], "Leonardo da Vinci", "c. 1506-12", "Star of Bethlehem and other plants")
P("draw", "ruskin-budding-sycamore", "John Ruskin - Budding Sycamore - 1989.14 - Cleveland Museum of Art.tif", [G, C], "John Ruskin", "c. 1876", "Budding Sycamore")
P("draw", "ruskin-studies-of-leaves", "John Ruskin - Studies of Leaves - B1990.19.2 - Yale Center for British Art.jpg", [C], "John Ruskin", None, "Studies of Leaves")
P("draw", "constable-cloud-study-a", "John Constable - Cloud Study - Google Art Project (2427780).jpg", [G, F], "John Constable", "1821", "Cloud Study")
P("draw", "constable-cloud-study-b", "John Constable - Cloud Study - Google Art Project (2442698).jpg", [G, F], "John Constable", "1821", "Cloud Study")
P("draw", "constable-ash-tree", "John Constable - Study of an Ash Tree - Google Art Project.jpg", [G], "John Constable", "1801-03", "Study of an Ash Tree")
HERB = "Billings-Kittredge Herbaria, Marsh-Billings-Rockefeller National Historical Park (photo NPS)"
P("draw", "herbarium-interrupted-fern", "Osmunda Claytoniana (Interrupted Fern -- Royal Fern) in Billings-Kittredge Herbaria (d5832758-8360-43da-a16f-f7f9922ed492).tif", [G, C], HERB, "1891", "Osmunda claytoniana, pressed specimen", crop=(0.05, 0.03, 0.95, 0.97))
P("draw", "herbarium-cinnamon-fern", "Osmunda Cinnamomea (Cinnamon Fern) in Billings-Kittredge Herbaria (d8b95c4b-5961-4836-aee0-a0753f52dd38).tif", [G, C], HERB, "1928", "Osmunda cinnamomea, pressed specimen", crop=(0.05, 0.03, 0.95, 0.97))
P("draw", "herbarium-frost-grape", "Vitis Vulpina (Frost Grape) in Billings-Kittredge Herbaria (bee46f94-bc88-4d54-bb04-86ab0482b118).tif", [G, C], HERB, "1910", "Vitis vulpina (frost grape), pressed specimen", crop=(0.05, 0.03, 0.95, 0.97))
P("draw", "herbarium-virgins-bower", "Clematis Virginiana (Wild Clematis. Virgin's Bower) in Billings-Kittredge Herbaria (2526967f-c679-4cc6-a76b-cb0e0cd2fc8c).tif", [G, C], HERB, "1917", "Clematis virginiana (virgin's bower), pressed specimen", crop=(0.05, 0.03, 0.95, 0.97))

# 6. landscape photographs (Commons featured or quality pictures)
P("land", "bluebell-wood-pryors", "Pryor's Wood Bluebells 2017-04-26-4.jpg", [G, F], None, None, "Bluebells in Pryor's Wood")
P("land", "laurel-forest-fog-madeira", "Fanal (Madeira, Portugal), Lorbeerwald -- 2025 -- 1546.jpg", [G, F], None, None, "Laurel forest in fog, Fanal, Madeira")
P("land", "laurel-trees-fog-madeira", "Fanal (Madeira, Portugal), Lorbeerwald -- 2025 -- 1532.jpg", [G], None, None, "Laurel trees in fog, Fanal, Madeira")
P("land", "ravine-waterfall-guetenbach", "Gütenbach, Teichschlucht -- 2025 -- 7668.jpg", [G, F], None, None, "Waterfall in the Teichschlucht, Gütenbach")
P("land", "mossy-stream-hoellental", "Sonnenaufgang im Höllental (Frankenwald) 191220-0135-HDR.jpg", [G, F], None, None, "Sunrise in the Höllental, Frankenwald")
P("land", "mossy-oaks-bothe-napa", "Bothe-Napa Valley State Park (01811).jpg", [G, F], None, None, "Mossy woodland, Bothe-Napa Valley State Park")
P("land", "lone-tree-fog-duelmen", "Dülmen, Leuste, Bäume im Nebel -- 2020 -- 5041.jpg", [G], None, None, "Trees in fog, Leuste, Dülmen")
P("land", "forest-path-paudorf", "Paudorf Waldweg am Eichberg-4927.jpg", [G], None, None, "Forest path on the Eichberg, Paudorf")
P("land", "beech-path-wildacker", "Im Naturwaldreservat Wildacker 15.jpg", [G, F], None, None, "Beech wood, Wildacker nature reserve")
P("land", "beech-ferns-gullmarsskogen", "Beech and ferns in Gullmarsskogen.jpg", [G, F], None, None, "Beech and ferns in Gullmarsskogen")
P("land", "bilberry-moss-gullmarsskogen", "Bilberry bush and moss in Gullmarsskogen ravine.jpg", [G, F], None, None, "Bilberry and moss in the Gullmarsskogen ravine")
P("land", "cosmos-meadow", "Wiesen 004 2019 09 28.jpg", [G, F], None, None, "Flower meadow")
P("land", "bee-meadow-daisies", "Bienenwiese Obermenzing - bee meadow 05.jpg", [G, F], None, None, "Bee meadow, Obermenzing")
P("land", "olive-trunk-crete", "Kreta (GR), Asomatos, Olivenhain -- 2023 -- 8522.jpg", [G, F], None, None, "Olive trunk, Asomatos, Crete")
P("land", "yew-trunk-paterzell", "Eibenwald Paterzell 01.jpg", [G, F], None, None, "Yew wood, Paterzell")
P("land", "mossy-trunk-deidesheim", "Deidesheim Schifferloch 001 2020 06 28.jpg", [G, F], None, None, "Mossy trunk, Schifferloch, Deidesheim")
P("land", "oak-bark", "White Oak Quercus alba Tree Bark 3264px.jpg", [F, G], "Derek Ramsey (Ram-Man)", None, "White oak bark")
P("land", "lichen-flavoparmelia", "Flavoparmelia caperata - lichen - Caperatflechte.jpg", [F, G], "Norbert Nagel", None, "Flavoparmelia caperata (lichen)")
P("land", "mountain-valley-ergaki", "Ergaki, Buiba Valley, Western Sayan Mountains, Krasnoyarsk Krai, Russia.jpg", [G], None, None, "Buiba Valley, Ergaki, Western Sayan Mountains")
P("land", "forest-stream-vialais", "Ruisseau du Vialais - March 2021 - B.jpg", [G, F], None, None, "Ruisseau du Vialais")

# 7. small things to cut out (museum specimens on plain grounds where possible)
def CUT(i, *pts, **kw):
    return dict(id=i, points=[list(p) for p in pts], **kw)
P("small", "morpho-butterfly", "Morpho didius Male Dos MHNT.jpg", [C], None, None, "Morpho didius, male, upper side", cut=CUT("morpho-butterfly", (0.25, 0.35), (0.75, 0.35), (0.35, 0.72), (0.65, 0.72), (0.5, 0.5), neg=[[0.03, 0.04], [0.97, 0.04], [0.03, 0.96], [0.97, 0.96]], args=['--no-depth']))
P("small", "monarch-butterfly", "Danaus plexippus MHNT femelle dos.jpg", [C], None, None, "Danaus plexippus (monarch), female", cut=CUT("monarch-butterfly", (0.25, 0.3), (0.75, 0.3), (0.35, 0.7), (0.65, 0.7), (0.5, 0.5), neg=[[0.03, 0.04], [0.97, 0.04], [0.03, 0.96], [0.97, 0.96]], args=['--no-depth']))
P("small", "comma-butterfly", "Polygonia faunus MHNT dos.jpg", [C], None, None, "Polygonia faunus (green comma), upper side", cut=CUT("comma-butterfly", (0.2, 0.3), (0.8, 0.3), (0.35, 0.7), (0.65, 0.7), (0.5, 0.45), neg=[[0.03, 0.04], [0.97, 0.04], [0.03, 0.96], [0.97, 0.96]], args=['--no-depth']))
P("small", "stag-beetle", "Cerf-volant MHNT Dos.jpg", [C], None, None, "Lucanus cervus (stag beetle)", cut=CUT("stag-beetle", (0.5, 0.72), (0.5, 0.45), (0.5, 0.32), (0.4, 0.14), (0.6, 0.14), neg=[[0.03, 0.04], [0.97, 0.04], [0.03, 0.96], [0.97, 0.96], [0.25, 0.6], [0.75, 0.6]], args=['--no-depth']))
P("small", "longhorn-beetle-batus", "Batus barbicornis MHNT femelle.jpg", [C], None, None, "Batus barbicornis (longhorn beetle), female", cut=CUT("longhorn-beetle", (0.5, 0.5)))
P("small", "harlequin-beetle", "Acrocinus longimanus MHNT femelle.jpg", [C], None, None, "Acrocinus longimanus (harlequin beetle), female", cut=CUT("harlequin-beetle", (0.5, 0.5)))
P("small", "red-maple-leaf", "Red maple leaf on a white background.jpg", [C], "Wilfredo Rodríguez (Wilfredor)", None, "Red maple leaf", cut=CUT("red-maple-leaf", (0.5, 0.45)))
P("small", "norway-maple-leaf", "Autumn Norway Maple Leaf.jpg", [C], None, None, "Norway maple leaf in autumn", cut=CUT("norway-maple-leaf", (0.5, 0.4)))
P("small", "ginkgo-leaf", "Autumn Ginkgo Leaf.jpg", [C], None, None, "Ginkgo leaf in autumn", cut=None, note="SAM keeps the white ground on this white-on-white specimen; cut by hand")
P("small", "iceland-poppy", "(MHNT) Oreomecon nudicaulis.jpg", [C], None, None, "Iceland poppy (Oreomecon nudicaulis)", cut=CUT("iceland-poppy", (0.5, 0.2), (0.2, 0.5), (0.8, 0.5), (0.5, 0.82), (0.5, 0.5), neg=[[0.03, 0.04], [0.97, 0.04], [0.03, 0.96], [0.97, 0.96]], args=[]))
P("small", "datura-seed-pods", "Datura stramonium MHNT.BOT.2004.0.263a.jpg", [C], None, None, "Datura stramonium seed pods and seeds", cut=None, note="SAM keeps the white ground on this white-on-white specimen; cut by hand")
P("small", "sweetgum-seed-balls", "Liquidambar styraciflua MHNT.BOT.2006.0.1265.jpg", [C], None, None, "Liquidambar styraciflua (sweetgum) fruit", cut=None, note="SAM keeps the white ground on this white-on-white specimen; cut by hand")
P("small", "shoo-fly-lanterns", "Nicandra physaloides MHNT.BOT.2012.10.6.jpg", [C], None, None, "Nicandra physaloides (shoo-fly plant) lanterns", cut=None, note="SAM keeps the white ground on this white-on-white specimen; cut by hand")
P("small", "cone-shells-fossil", "Conus benoisti MHNT PAL 2013 0 495 5 Noulet Cabanes (Dax).jpg", [C], None, None, "Conus benoisti (fossil cone shells)", cut=CUT("cone-shells", (0.22, 0.45), (0.58, 0.37), (0.85, 0.37), (0.65, 0.8), neg=[[0.03, 0.04], [0.97, 0.04], [0.03, 0.96], [0.97, 0.96], [0.4, 0.75], [0.4, 0.15], [0.72, 0.6]], args=['--no-depth']))
P("small", "fly-agaric", "Rdeča mušnica (Amanita muscaria).jpg", [C], None, None, "Fly agaric (Amanita muscaria)", cut=CUT("fly-agaric", (0.5, 0.35), (0.5, 0.7)))
P("small", "white-feather", "Water Bird Feather Harangi Coorg Apr24 A7C 10812.jpg", [C], "Timothy A. Gonsalves", None, "White feather of a water bird", cut=CUT("white-feather", (0.5, 0.5)))
P("small", "peacock-feather-eye", "Peacock feather close-up.jpg", [F, C], None, None, "Peacock feather, close up")
P("small", "bird-nest-eggs", "Bird-nest-with-eggs-Sitia-Crete.jpg", [C], None, None, "Bird's nest with eggs", cut=CUT("nest-with-eggs", (0.2, 0.5), (0.8, 0.45), (0.5, 0.18), (0.5, 0.85), (0.45, 0.6), (0.6, 0.45), neg=[[0.03, 0.97], [0.97, 0.97], [0.97, 0.03]], args=[]))
P("small", "weaver-bird-nest", "Chestnut-and-black Weaver (Ploceus castaneofuscus) male on nest, Kakum NP, Ghana.jpg", [C], None, None, "Chestnut-and-black weaver on its nest", cut=CUT("weaver-on-nest", (0.5, 0.35), (0.5, 0.75)))

# ------------------------------------------------------------------------------------------- fetch

def local(p):
    return os.path.join(COMMONS, "%s-%s.jpg" % (p["family"], p["name"]))

def year_of(text):
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", text or "")
    return m.group(1) if m else ""

def target_width(w, h):
    """About 2800 wide; wide pictures a little wider so their short side keeps about 2400 for a tall crop."""
    tw = max(WIDTH, round(2400 * w / h)) if w > h else WIDTH
    return min(tw, 4800, w)

META = os.path.join(COMMONS, "library-meta.json")
BUCKETS = (3840, 1920)
TRY_ORIGINAL = False     # fetch --original: ask for originals narrower than 3840 too (Commons often refuses them)   # Commons serves thumbnails in these widths; other widths snap up to the next one

def download(url, tries=3, wait=20):
    """The bytes at url, or None after repeated 429s (Commons limits downloads of originals)."""
    for t in range(tries):
        w = _last[0] + 1.1 - time.time()
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        r = requests.get(url, headers=UA, timeout=180)
        if r.status_code == 200:
            return r.content
        if r.status_code in (429, 503):
            time.sleep(wait * (t + 1)); continue
        r.raise_for_status()
    return None

def image_of(title, ii):
    """A 3840 px thumbnail where the original is wider than that, else the original itself; when Commons
    refuses the original, the 1920 px thumbnail. Returns (image, how)."""
    w = ii["width"]
    if w > BUCKETS[0]:
        pg = info(titles=[title], width=BUCKETS[0])[0]
        b = download(pg["imageinfo"][0]["thumburl"])
        if b:
            return Image.open(io.BytesIO(b)), "thumbnail 3840"
    b = download(ii["url"], tries=1 if w > BUCKETS[1] else 3, wait=30) if (TRY_ORIGINAL or w <= BUCKETS[1]) else None
    if b:
        return Image.open(io.BytesIO(b)), "original"
    if w > BUCKETS[1]:
        pg = info(titles=[title], width=BUCKETS[1])[0]
        b = download(pg["imageinfo"][0]["thumburl"])
        if b:
            return Image.open(io.BytesIO(b)), "thumbnail 1920" + (" (original refused)" if (TRY_ORIGINAL or w <= BUCKETS[1]) else "")
    return None, None

def cmd_fetch(a):
    global TRY_ORIGINAL
    TRY_ORIGINAL = a.original
    os.makedirs(COMMONS, exist_ok=True)
    only = set(a.only or [])
    meta = json.load(open(META, encoding="utf8")) if os.path.exists(META) else {}
    for p in PICKS:
        key = "%s-%s" % (p["family"], p["name"])
        out = local(p)
        if (os.path.exists(out) and key not in only) or (only and key not in only):
            continue
        pg = info(titles=[p["commons"]], width=WIDTH)[0]
        why = refuse(pg)
        if why:
            print("SKIP", key, why); continue
        ii = pg["imageinfo"][0]
        tw = target_width(ii["width"], ii["height"])
        im, how = image_of(p["commons"], ii)
        if im is None:
            print("SKIP", key, "could not download (429 on the original)"); continue
        im = ImageOps.exif_transpose(im)
        icc = im.info.get("icc_profile")
        im = im.convert("RGB")
        if p["crop"]:
            x0, y0, x1, y1 = p["crop"]
            im = im.crop((round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height)))
        if im.width > tw:
            im = im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS)
        im.save(out, quality=90, optimize=True, **({"icc_profile": icc} if icc else {}))
        md = ii.get("extmetadata", {})
        lic, lic_url = licence_of(md)
        author = p["author"] or strip(md.get("Artist", {}).get("value")) or "unknown"
        author = re.sub(r"\s*Taken on.*|\s*\(talk\)", "", author).strip()
        year = p["year"] or year_of(strip(md.get("DateTimeOriginal", {}).get("value")))
        title = p["title"] or strip(md.get("ObjectName", {}).get("value")) or p["commons"][5:].rsplit(".", 1)[0]
        if p["family"] in ("land", "small"):
            credit = "Photo: %s, Wikimedia Commons" % author
        else:
            credit = "%s: %s, %s%s, Wikimedia Commons" % (KIND[p["family"]], author, title, (" (%s)" % year) if year else "")
        side = {"credit": credit, "licence": "%s %s | %s" % (lic, lic_url, ii["descriptionurl"])}
        json.dump(side, open(out[:-4] + ".json", "w", encoding="utf8"), indent=1, ensure_ascii=False)
        meta[key] = {"commons": p["commons"], "source": ii["descriptionurl"], "author": author, "year": year, "title": title,
                     "licence": lic, "licence_url": lic_url, "original_size": [ii["width"], ii["height"]],
                     "api_artist": strip(md.get("Artist", {}).get("value"))[:200],
                     "api_date": strip(md.get("DateTimeOriginal", {}).get("value"))[:100],
                     "api_credit": strip(md.get("Credit", {}).get("value"))[:200],
                     "api_object": strip(md.get("ObjectName", {}).get("value"))[:200],
                     "restrictions": strip(md.get("Restrictions", {}).get("value")), "downloaded_as": how}
        json.dump(meta, open(META, "w", encoding="utf8"), indent=1, ensure_ascii=False)
        print("ok", key, im.size, how, lic, "|", author[:50], year, "| %.1f MB" % (os.path.getsize(out) / 1e6))

# ------------------------------------------------------------------------------------------- index and sheets

def colours(im, n=3):
    t = im.copy(); t.thumbnail((160, 160))
    q = t.quantize(colors=6, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette(); counts = sorted(q.getcolors(), reverse=True)
    return ["#%02x%02x%02x" % tuple(pal[3 * i:3 * i + 3]) for _, i in counts[:n]]

def tall_crop(im):
    """The largest 9:16 frame in the middle of the picture, at 1080 x 1920."""
    w, h = im.size
    if w / h > 9 / 16:
        cw = round(h * 9 / 16); box = ((w - cw) // 2, 0, (w - cw) // 2 + cw, h)
    else:
        ch = round(w * 16 / 9); box = (0, (h - ch) // 2, w, (h - ch) // 2 + ch)
    return im.crop(box).resize((1080, 1920), Image.LANCZOS)

def sheet(tiles, cols, tw, th, path):
    rows = (len(tiles) + cols - 1) // cols
    s = Image.new("RGB", (cols * tw, rows * (th + 30)), (246, 244, 239))
    d = ImageDraw.Draw(s); f = font(13)
    for i, (im, label) in enumerate(tiles):
        im = im.copy(); im.thumbnail((tw - 12, th - 12))
        x, y = (i % cols) * tw, (i // cols) * (th + 30)
        s.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
        d.text((x + 6, y + th + 4), label[:int(tw / 7.5)], fill=(25, 25, 25), font=f)
    s.save(path, quality=86)

def cmd_index(a):
    meta = json.load(open(META, encoding="utf8"))
    lib, by_family = [], {}
    for p in PICKS:
        key = "%s-%s" % (p["family"], p["name"]); path = local(p)
        if not os.path.exists(path):
            print("missing", key); continue
        im = Image.open(path).convert("RGB"); m = meta[key]
        side = json.load(open(path[:-4] + ".json", encoding="utf8"))
        e = {"file": "photos/commons/" + os.path.basename(path), "family": p["family"], "family_name": FAMILIES[p["family"]],
             "title": m["title"], "author": m["author"], "year": m["year"], "licence": m["licence"], "licence_url": m["licence_url"],
             "source": m["source"], "credit": side["credit"], "width": im.width, "height": im.height,
             "good_as": p["good"], "colours": colours(im)}
        if p["crop"]:
            e["crop_from_original"] = p["crop"]
        if p["cut"] and os.path.exists(os.path.join(CUTS, p["cut"]["id"] + ".png")):
            e["cutout"] = "library/%s.png" % p["cut"]["id"]
        if p["note"]:
            e["note"] = p["note"]
        lib.append(e); by_family.setdefault(p["family"], []).append((im, os.path.basename(path)))
    json.dump(lib, open(os.path.join(COMMONS, "library.json"), "w", encoding="utf8"), indent=1, ensure_ascii=False)
    os.makedirs(SHEETS, exist_ok=True)
    for fam, items in by_family.items():
        sheet(items, 5, 380, 380, os.path.join(SHEETS, "sheet-%s.jpg" % fam))
        if fam != "small":
            sheet([(tall_crop(im), n) for im, n in items], 6, 300, 520, os.path.join(SHEETS, "sheet-%s-tall.jpg" % fam))
    cuts = [(Image.open(os.path.join(CUTS, p["cut"]["id"] + ".png")), p["cut"]["id"]) for p in PICKS
            if p["cut"] and os.path.exists(os.path.join(CUTS, p["cut"]["id"] + ".png"))]
    if cuts:
        flat = []
        for im, n in cuts:
            bg = Image.new("RGB", im.size, (128, 128, 128)); bg.paste(im, mask=im.split()[-1]); flat.append((bg, n))
        sheet(flat, 5, 380, 380, os.path.join(SHEETS, "sheet-small-cutouts.jpg"))
    mb = sum(os.path.getsize(os.path.join(COMMONS, e["file"].split("/")[-1])) for e in lib) / 1e6
    print("library.json: %d pictures, %.0f MB; %s" % (len(lib), mb, ", ".join("%s %d" % (f, len(v)) for f, v in by_family.items())))

# ------------------------------------------------------------------------------------------- cut-outs

def cmd_cutouts(a):
    if os.path.exists(LOCK):
        raise SystemExit("another heavy job holds %s: %s" % (LOCK, open(LOCK).read().strip()))
    open(LOCK, "w").write("pictures")
    try:
        only = set(a.only or [])
        for p in PICKS:
            if not p["cut"] or (only and p["cut"]["id"] not in only):
                continue
            if os.path.exists(os.path.join(CUTS, p["cut"]["id"] + ".png")) and not only:
                continue
            side = json.load(open(local(p)[:-4] + ".json", encoding="utf8"))
            cmd = [sys.executable, "-P", os.path.join(HERE, "cutout.py"), local(p), CUTS, "--id", p["cut"]["id"],
                   "--credit", side["credit"], "--licence", side["licence"]]
            for pt in p["cut"]["points"]:
                cmd += ["--point", "%g,%g" % tuple(pt)]
            for pt in p["cut"].get("neg", []):
                cmd += ["--neg", "%g,%g" % tuple(pt)]
            cmd += p["cut"].get("args", [])
            r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
            print(p["cut"]["id"], "ok" if r.returncode == 0 else "FAILED " + r.stderr[-300:], flush=True)
    finally:
        os.remove(LOCK)

# ------------------------------------------------------------------------------------------- check

def cmd_check(a):
    """Every ground a reel or still names by a part of a file name must still match exactly one photograph,
    cut-out ids must be new and file names plain ASCII."""
    jpgs = [f for f in os.listdir(COMMONS) if f.lower().endswith(".jpg")]
    ours = {"%s-%s.jpg" % (p["family"], p["name"]) for p in PICKS}
    bad = 0
    for d in ("reels", "recipes"):
        for f in sorted(os.listdir(os.path.join(HERE, d))):
            if not f.endswith(".json"):
                continue
            r = json.load(open(os.path.join(HERE, d, f), encoding="utf8"))
            for g in (r.get("grounds") or {}).values():
                part = g.get("photo") if isinstance(g, dict) else None
                hits = [j for j in jpgs if part and part.lower() in j.lower()]
                if any(h in ours for h in hits) and len(hits) > 1:
                    bad += 1; print("AMBIGUOUS now: %s/%s ground %r matches %s" % (d, f, part, hits))
    ids = [p["cut"]["id"] for p in PICKS if p["cut"]]
    if len(set(ids)) != len(ids):
        bad += 1; print("cut-out ids repeat")
    if any(not n.isascii() for n in ours):
        bad += 1; print("non-ASCII file name")
    print("check: %s" % ("fine" if not bad else "%d problems" % bad))

# ------------------------------------------------------------------------------------------- main

def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("family"); s.add_argument("query")
    s.add_argument("--n", type=int, default=24); s.add_argument("--cat", default=None)
    s.add_argument("--scratch", default=os.path.join(SHEETS, "_candidates"))
    for c in ("fetch", "cutouts"):
        sp = sub.add_parser(c)
        sp.add_argument("--only", nargs="*", help="fetch: <family>-<name> to fetch again; cutouts: ids to cut again")
        sp.add_argument("--original", action="store_true", help="fetch: try originals narrower than 3840 px too")
    for c in ("index", "check"):
        sub.add_parser(c)
    a = ap.parse_args()
    globals()["cmd_" + a.cmd](a)

if __name__ == "__main__":
    main()
