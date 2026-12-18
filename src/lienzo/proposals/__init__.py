"""lienzo's public palette library (T226, D202): basic palettes only, each from one published source and as its authors
publish it (`PUBLISHED`), with the publications they come from (`SOURCES`: citation, address, licence) and, for the
palettes taken from photographs of named natural subjects, that subject (`SUBJECTS`). Open to any user. Okabe-Ito is
also the house categorical palette (`style.CATEGORICAL`).

Nothing here is mixed, reordered, extended or tuned: combinations of these palettes by colour role, adapted versions,
added ramp stops and tuned colours belong to the pack that made them (its `proposals.py`, `adapted.py`, `custom.py`).
"""

from __future__ import annotations

# The publications (source, URL, licence) and their palettes, as their authors publish them; greys and black are
# left out (they stay neutral). Sequential maps light to dark; Crameri's sampled at 7 even stops, cividis at 9, Tol's
# iridescent at 9 of its 23 colours (even spacing).
SOURCES = {
    "Tol": ("Paul Tol (2021), Colour schemes, SRON/EPS/TN/09-002; tol_colors.py 2022.10",
            "https://sronpersonalpages.nl/~pault/", "BSD-3-Clause"),
    "Okabe-Ito": ("Okabe & Ito (2008), Color Universal Design; Wong (2011), Nature Methods 8: 441",
                  "https://jfly.uni-koeln.de/color/", "free to use (published recommendation)"),
    "Petroff": ("Petroff (2021), Accessible color sequences for data visualization, arXiv:2107.02270 "
                "(Matplotlib style petroff10)", "https://arxiv.org/abs/2107.02270", "CC BY 4.0"),
    "ColorBrewer": ("Brewer, Harrower & The Pennsylvania State University, ColorBrewer 2.0", "https://colorbrewer2.org",
                    "Apache-2.0"),
    "CARTO": ("CARTO, CARTOColors (CartoDB/CartoColor, commit 1a850e4)", "https://carto.com/carto-colors/",
              "CC BY 4.0"),
    "Crameri": ("Crameri (2018), Scientific colour maps, doi:10.5281/zenodo.1243862 (cmcrameri)",
                "https://www.fabiocrameri.ch/colourmaps/", "MIT"),
    "cividis": ("Nuñez, Anderton & Renslow (2018), PLOS ONE 13: e0199239 (Matplotlib's cividis)",
                "https://doi.org/10.1371/journal.pone.0199239", "Matplotlib licence (PSF-based)"),
    # T196 («Nature»): R packages of palettes taken from named natural subjects, read as text from their sources
    "feathers": ("Balasubramaniam, feathers: R palettes from Australian birds, 0.0.0.9000 (R/feathers.R)",
                 "https://github.com/shandiya/feathers", "MIT"),
    "fishualize": ("Schiettekatte, Brandl & Casey, fishualize 0.2.3: colour palettes from fish species "
                   "(data/fishcolors.csv)", "https://github.com/nschiett/fishualize", "GPL-2"),
    "PNWColors": ("Lawlor, PNWColors 0.1.0: palettes from photographs of the Pacific Northwest (R/PNWColors.R)",
                  "https://github.com/jakelawlor/PNWColors", "CC0"),
    # T199: more palettes from named natural subjects
    "NatParksPalettes": ("Blake, NatParksPalettes 0.2.0: palettes from photographs of national parks "
                         "(R/NatParksPalettes.R)", "https://github.com/kevinsblake/NatParksPalettes", "MIT"),
    "Manu": ("Thomson, Manu 0.0.2: palettes from photographs of New Zealand birds (R/manu.R)",
             "https://github.com/G-Thomson/Manu", "GPL-3"),
    "ochRe": ("ochRe 1.0.0: Australia-themed palettes, landscapes and birds among them (R/colors.R)",
              "https://github.com/hollylkirk/ochRe", "MIT"),
}
PUBLISHED = {   # name -> (source key, colours)
    "Tol muted": ("Tol", ["#CC6677", "#332288", "#DDCC77", "#117733", "#88CCEE", "#882255", "#44AA99", "#999933",
                          "#AA4499"]),
    "Tol bright": ("Tol", ["#4477AA", "#EE6677", "#228833", "#CCBB44", "#66CCEE", "#AA3377"]),
    "Tol vibrant": ("Tol", ["#EE7733", "#0077BB", "#33BBEE", "#EE3377", "#CC3311", "#009988"]),
    "Tol medium-contrast": ("Tol", ["#6699CC", "#004488", "#EECC66", "#994455", "#997700", "#EE99AA"]),
    "Tol light": ("Tol", ["#77AADD", "#EE8866", "#EEDD88", "#FFAABB", "#99DDFF", "#44BB99", "#BBCC33", "#AAAA00"]),
    "Okabe-Ito": ("Okabe-Ito", ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]),
    "Petroff 10": ("Petroff", ["#3F90DA", "#FFA90E", "#BD1F01", "#832DB6", "#A96B59", "#E76300", "#B9AC70", "#92DADD"]),
    "ColorBrewer Paired": ("ColorBrewer", ["#A6CEE3", "#1F78B4", "#B2DF8A", "#33A02C", "#FB9A99", "#E31A1C", "#FDBF6F",
                                           "#FF7F00", "#CAB2D6", "#6A3D9A", "#FFFF99", "#B15928"]),
    "ColorBrewer Dark2": ("ColorBrewer", ["#1B9E77", "#D95F02", "#7570B3", "#E7298A", "#66A61E", "#E6AB02", "#A6761D"]),
    "ColorBrewer Set1": ("ColorBrewer", ["#E41A1C", "#377EB8", "#4DAF4A", "#984EA3", "#FF7F00", "#FFFF33", "#A65628",
                                         "#F781BF"]),
    "ColorBrewer Set2": ("ColorBrewer", ["#66C2A5", "#FC8D62", "#8DA0CB", "#E78AC3", "#A6D854", "#FFD92F", "#E5C494"]),
    "ColorBrewer Set3": ("ColorBrewer", ["#8DD3C7", "#FFFFB3", "#BEBADA", "#FB8072", "#80B1D3", "#FDB462", "#B3DE69",
                                         "#FCCDE5", "#BC80BD", "#CCEBC5", "#FFED6F"]),
    "CARTO Pastel": ("CARTO", ["#66C5CC", "#F6CF71", "#F89C74", "#DCB0F2", "#87C55F", "#9EB9F3", "#FE88B1", "#C9DB74",
                               "#8BE0A4", "#B497E7", "#D3B484"]),
    "CARTO Antique": ("CARTO", ["#855C75", "#D9AF6B", "#AF6458", "#736F4C", "#526A83", "#625377", "#68855C", "#9C9C5E",
                                "#A06177", "#8C785D", "#467378"]),
    "CARTO Earth": ("CARTO", ["#A16928", "#BD925A", "#D6BD8D", "#B5C8B8", "#79A7AC", "#2887A1"]),
    "CARTO Fall": ("CARTO", ["#3D5941", "#778868", "#B5B991", "#EDBB8A", "#DE8A5A", "#CA562C"]),
    "CARTO Prism": ("CARTO", ["#5F4690", "#1D6996", "#38A6A5", "#0F8554", "#73AF48", "#EDAD08", "#E17C05", "#CC503E",
                              "#94346E", "#6F4070", "#994E95"]),
    "CARTO Vivid": ("CARTO", ["#E58606", "#5D69B1", "#52BCA3", "#99C945", "#CC61B0", "#24796C", "#DAA51B", "#2F8AC4",
                              "#764E9F", "#ED645A", "#CC3A8E"]),
    "CARTO Bold": ("CARTO", ["#7F3C8D", "#11A579", "#3969AC", "#F2B701", "#E73F74", "#80BA5A", "#E68310", "#008695",
                             "#CF1C90", "#F97B72", "#4B4B8F"]),
    "CARTO Safe": ("CARTO", ["#88CCEE", "#CC6677", "#DDCC77", "#117733", "#332288", "#AA4499", "#44AA99", "#999933",
                             "#882255", "#661100", "#6699CC"]),
    "Crameri batlow": ("Crameri", ["#011959", "#144E62", "#3C6D56", "#828231", "#D29343", "#FDAC9E", "#FACCFA"]),
    # sequential, light to dark
    "Tol iridescent": ("Tol", ["#FEFBE9", "#EAF0B5", "#C2E3D2", "#A8D8DC", "#81C4E7", "#88A5DD", "#9B8AC4", "#906388",
                               "#46353A"]),
    "Tol YlOrBr": ("Tol", ["#FFFFE5", "#FFF7BC", "#FEE391", "#FEC44F", "#FB9A29", "#EC7014", "#CC4C02", "#993404",
                           "#662506"]),
    "cividis": ("cividis", ["#FEE838", "#DDC858", "#BBAD6D", "#9A9376", "#7D7C78", "#61656F", "#434E6C", "#1A386F",
                            "#00224E"]),
    "ColorBrewer Blues": ("ColorBrewer", ["#F7FBFF", "#DEEBF7", "#C6DBEF", "#9ECAE1", "#6BAED6", "#4292C6", "#2171B5",
                                          "#08519C", "#08306B"]),
    "ColorBrewer OrRd": ("ColorBrewer", ["#FFF7EC", "#FEE8C8", "#FDD49E", "#FDBB84", "#FC8D59", "#EF6548", "#D7301F",
                                         "#B30000", "#7F0000"]),
    "CARTO Mint": ("CARTO", ["#E4F1E1", "#B4D9CC", "#89C0B6", "#63A6A0", "#448C8A", "#287274", "#0D585F"]),
    "CARTO Peach": ("CARTO", ["#FDE0C5", "#FACBA6", "#F8B58B", "#F59E72", "#F2855D", "#EF6A4C", "#EB4A40"]),
    "CARTO Teal": ("CARTO", ["#D1EEEA", "#A8DBD9", "#85C4C9", "#68ABB8", "#4F90A6", "#3B738F", "#2A5674"]),
    "CARTO BrwnYl": ("CARTO", ["#EDE5CF", "#E0C2A2", "#D39C83", "#C1766F", "#A65461", "#813753", "#541F3F"]),
    "Crameri bamako": ("Crameri", ["#FFE5AD", "#D2B84D", "#988D03", "#637A0A", "#365E26", "#16493A", "#003B47"]),
    "Crameri lajolla": ("Crameri", ["#FFFECB", "#F3CA5F", "#E79452", "#D9604E", "#8F403D", "#452918", "#191900"]),
    # T196: palettes named after one natural subject, in their package's order (the two PNWColors ramps reversed,
    # light to dark, as every ramp here)
    "feathers rose-crowned fruit-dove": ("feathers", ["#BD338F", "#EB8252", "#F5DC83", "#CDD4DC", "#8098A2",
                                                      "#8FA33F", "#5F7929", "#014820"]),
    "feathers bee-eater": ("feathers", ["#00346E", "#007CBF", "#06ABDF", "#EDD03E", "#F5A200", "#6D8600",
                                        "#424D0C"]),
    "fishualize Cirrhilabrus tonozukai": ("fishualize", ["#754AB3", "#0627B3", "#FDC300", "#BE245B", "#E841BD"]),
    "fishualize Callanthias australis": ("fishualize", ["#DD75D3", "#E16305", "#F2CB05", "#719F47", "#7E8CF3"]),
    "PNWColors Lake": ("PNWColors", ["#EEF3FF", "#CDE5F9", "#85B6CE", "#64A8A8", "#4A9152", "#45681E", "#54450F",
                                     "#362904"]),
    "PNWColors Mushroom": ("PNWColors", ["#FFFBDA", "#FBCC74", "#E69C4C", "#BA783E", "#865A3C", "#4F412B"]),
    # T199: more published palettes from named natural subjects, as their packages publish them
    "NatParksPalettes KingsCanyon": ("NatParksPalettes", ["#613921", "#A77652", "#F2C27B", "#AAC9ED", "#44637D",
                                                          "#8E949F"]),
    "NatParksPalettes WindCave": ("NatParksPalettes", ["#2F100E", "#6C3322", "#B07159", "#C9A197", "#E0CDCD"]),
    "NatParksPalettes Saguaro": ("NatParksPalettes", ["#127088", "#C85729", "#92874B", "#CD8A39", "#AC3414",
                                                      "#57643C"]),
    "NatParksPalettes RockyMtn": ("NatParksPalettes", ["#274C31", "#A3AEB5", "#2F4B6A", "#8F8081", "#3F7156",
                                                       "#6F89A7", "#5B5443"]),
    "NatParksPalettes SouthDowns": ("NatParksPalettes", ["#948D2A", "#D5B44D", "#89A4BF", "#F1D6B6", "#9B8358",
                                                         "#577291"]),
    "NatParksPalettes Olympic": ("NatParksPalettes", ["#3A4330", "#426737", "#75871B", "#BAB97D", "#FAF3CE",
                                                      "#FDE16A", "#F9B40E", "#E88C23", "#A25933"]),
    "NatParksPalettes Glacier": ("NatParksPalettes", ["#01353D", "#088096", "#58B3C7", "#7AD4E4", "#B8FCFC"]),
    "PNWColors Sunset": ("PNWColors", ["#41476B", "#675478", "#9E6374", "#C67B6F", "#DE9B71", "#EFBC82", "#FBDFA2"]),
    "PNWColors Shuksan2": ("PNWColors", ["#5D74A5", "#B0CBE7", "#FEF7C7", "#EBA07E", "#A8554E"]),
    "PNWColors Moth": ("PNWColors", ["#4A3A3B", "#984136", "#C26A7A", "#ECC0A1", "#F0F0E4"]),
    "feathers eastern rosella": ("feathers", ["#CD3122", "#F4C623", "#BEE183", "#6C905E", "#2F533C", "#B8C9DC",
                                              "#2F7AB9"]),
    "feathers blue-winged kookaburra": ("feathers", ["#B5EFFB", "#0B7595", "#02407C", "#06213A", "#C45829", "#9C4620",
                                                     "#622C14", "#D4D8E3", "#B8BCD8", "#AD8D9F", "#725F77"]),
    "feathers superb fairy-wren": ("feathers", ["#4F3321", "#AA7853", "#D9C4A7", "#B03F05", "#020503"]),
    "Manu Takapu": ("Manu", ["#DEB478", "#976533", "#D3D5D0", "#76716E", "#272623"]),
    "Manu Titipounamu": ("Manu", ["#3E4331", "#AD6B17", "#66743B", "#D0C471", "#CCB62F", "#BAC4C2"]),
    "Manu Kotare": ("Manu", ["#214D65", "#287DAB", "#E5BF86", "#B09771", "#624B27", "#CACFD0"]),
    "Manu Kiwi": ("Manu", ["#3E2926", "#634C54", "#8B7162", "#A9A196", "#CFAE9F", "#D3BAC0"]),
    "Manu Putangitangi": ("Manu", ["#AA988A", "#B66A40", "#2F414B", "#2B4B3C", "#7A3520", "#7B8BA5"]),
    "Manu Kea": ("Manu", ["#6C803A", "#7B5C34", "#AB7C47", "#CCAE42", "#D73202", "#272318", "#D3CDBF"]),
    "fishualize Oxymonacanthus longirostris": ("fishualize", ["#15110B", "#4A7B80", "#7AC7DB", "#E4C041", "#D9822F"]),
    "fishualize Pomacanthus imperator": ("fishualize", ["#04093A", "#0527B4", "#555DFE", "#FAF830", "#B8980F"]),
    "fishualize Hexagrammos lagocephalus": ("fishualize", ["#3E271D", "#A45019", "#FE2A02", "#D5AE06", "#637613"]),
    "fishualize Epinephelus fasciatus": ("fishualize", ["#E5D8D6", "#CA8C9F", "#7D292B", "#D7443F", "#EFAF30"]),
    "ochRe tasmania": ("ochRe", ["#A84830", "#D89060", "#604830", "#6090D8", "#C0C0D8", "#606030", "#486030"]),
}


# The sequential palettes of the library, light to dark (T227: the ones a ramp role may take, `style.custom`)
SEQUENTIAL = ("Tol iridescent", "Tol YlOrBr", "cividis", "ColorBrewer Blues", "ColorBrewer OrRd", "CARTO Mint",
              "CARTO Peach", "CARTO Teal", "CARTO BrwnYl", "Crameri bamako", "Crameri lajolla", "PNWColors Lake",
              "PNWColors Mushroom")


def origin(colour: str) -> list[str]:
    """The published palettes a colour belongs to."""
    return [n for n, (_, cols) in PUBLISHED.items() if colour.upper() in cols]


# Palette packages taken from photographs of named natural subjects (T196, T199)
NATURE_PACKAGES = ("NatParksPalettes", "PNWColors", "feathers", "Manu", "fishualize", "ochRe")

# The natural subject of each published natural palette (T199)
SUBJECTS = {
    "NatParksPalettes KingsCanyon": "Kings Canyon National Park, California",
    "NatParksPalettes WindCave": "Wind Cave National Park, South Dakota",
    "NatParksPalettes Saguaro": "Saguaro National Park, Arizona",
    "NatParksPalettes RockyMtn": "Rocky Mountain National Park, Colorado",
    "NatParksPalettes SouthDowns": "South Downs National Park, England",
    "NatParksPalettes Olympic": "Olympic National Park, Washington",
    "NatParksPalettes Glacier": "Glacier National Park, Montana",
    "PNWColors Sunset": "Sunset, Washington Park, Anacortes",
    "PNWColors Shuksan2": "Mount Shuksan at golden hour, North Cascades",
    "PNWColors Moth": "A moth on Vendovi Island, Washington",
    "PNWColors Lake": "Whistle Lake, Anacortes, Washington",
    "PNWColors Mushroom": "Fungi on a fallen log, Orcas Island",
    "feathers eastern rosella": "Eastern rosella, Platycercus eximius",
    "feathers blue-winged kookaburra": "Blue-winged kookaburra, Dacelo leachii",
    "feathers superb fairy-wren": "Superb fairy-wren, Malurus cyaneus",
    "feathers rose-crowned fruit-dove": "Rose-crowned fruit-dove, Ptilinopus regina",
    "feathers bee-eater": "Rainbow bee-eater, Merops ornatus",
    "Manu Takapu": "Australasian gannet (tākapu), Morus serrator",
    "Manu Titipounamu": "Rifleman (tītipounamu), Acanthisitta chloris",
    "Manu Kotare": "Sacred kingfisher (kōtare), Todiramphus sanctus",
    "Manu Kiwi": "Kiwi, Apteryx",
    "Manu Putangitangi": "Paradise shelduck (pūtangitangi), Tadorna variegata",
    "Manu Kea": "Kea, Nestor notabilis",
    "fishualize Oxymonacanthus longirostris": "Harlequin filefish, Oxymonacanthus longirostris",
    "fishualize Pomacanthus imperator": "Emperor angelfish, Pomacanthus imperator",
    "fishualize Hexagrammos lagocephalus": "Rock greenling, Hexagrammos lagocephalus",
    "fishualize Epinephelus fasciatus": "Blacktip grouper, Epinephelus fasciatus",
    "fishualize Cirrhilabrus tonozukai": "Tonozuka's fairy wrasse, Cirrhilabrus tonozukai",
    "fishualize Callanthias australis": "Splendid perch, Callanthias australis",
    "ochRe tasmania": "Bay of Fires, Cradle Mountain and Wineglass Bay, Tasmania",
}


def palette_of(colour: str) -> str | None:
    """The published natural palette a colour comes from: the first that has it, in PUBLISHED order; None for a colour
    no natural palette publishes."""
    return next((n for n, (s, cols) in PUBLISHED.items() if s in NATURE_PACKAGES and colour.upper() in cols), None)
