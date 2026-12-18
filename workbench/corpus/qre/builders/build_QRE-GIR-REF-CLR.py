"""QRE-GIR-REF-CLR builder (QR-REF-1): Clerical aptitude — 6 microtopics × 40 (16 · 16 · 8).

Every key is computed here, never typed:
* matching (addresses, date + city records, general clerical copies): each altered copy carries
  exactly the recorded edits (digit transposition, digit change, letter swap / drop / double, vowel
  change, word swap, punctuation change); every edit is checked to change the text, and counts are
  read off by comparing strings;
* indexing: plain dictionary order on letters (names: surname, then first name); drawer ranges are a
  contiguous partition of two-letter codes, so every name has exactly one drawer;
* word building: formability is a letter-count check against the source word; only words from the
  curated common-word list below are offered; join / prefix items are hand-checked (every distractor
  combination is a non-word);
* roll-number / code classification: the four batches are a two-level split on digit features, so they
  partition every number and each number has exactly one batch.
Band-3 indexing and roll-number items are case sets of 4 on one list / one rule table.
Calibrated (pattern / difficulty only) against the reasoning reference books.
"""
import os as _os, sys
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import itertools, random, string  # noqa: E402
from collections import Counter  # noqa: E402
from qrref_common import GirBatch, EchoError, nth  # noqa: E402

X = GirBatch("CLR")
X.clean_default = True
CLK = "reas-clerical-aptitude-842b80f5"
WBD = "reas-word-building-cf0d9916"
IDX = "reas-indexing-521d4edc"
ADR = "reas-address-matching-26879b1d"
DCM = "reas-date-and-city-matching-33f80075"
ROL = "reas-code-and-roll-number-classification-c786fbbc"
SEEN = set()


def mq(*a, **k):
    if (a[0], a[3]) in SEEN:
        return False
    try:
        X.mcq(*a, **k)
        SEEN.add((a[0], a[3]))
        return True
    except EchoError:
        return False


def loop(fn, n=800):
    for _ in range(n):
        if fn():
            return
    raise RuntimeError(fn)


def four(fn, n=4):
    for _ in range(n):
        loop(fn)


def clean_ok(micro, stem, key, cands):
    seen, pool = {key}, []
    for v, _ in cands:
        if v not in seen:
            seen.add(v)
            pool.append(v)
    return len(pool) >= 3 and any(not X.echo(micro, stem, [key, *c]) for c in itertools.combinations(pool, 3))


def count_opts(k, lo=0, hi=9):
    c = [k + d for d in (1, -1, 2, -2, 3, -3) if lo <= k + d <= hi]
    return [(v, "miscounted: " + ("one too many" if v == k + 1 else "one too few" if v == k - 1 else "check each entry character by character"))
            for v in c]


# ═══════════════════════ string edits ═══════════════════════
VOW = "aeiou"


def edit_digits(rng, s, kind):
    idx = [i for i, ch in enumerate(s) if ch.isdigit()]
    if kind == "swap":
        pairs = [(i, j) for i, j in zip(idx, idx[1:]) if j == i + 1 and s[i] != s[j]]
        if not pairs:
            return None
        i, j = rng.choice(pairs)
        return s[:i] + s[j] + s[i] + s[j + 1:]
    i = rng.choice(idx)
    d = rng.choice([x for x in "0123456789" if x != s[i]])
    return s[:i] + d + s[i + 1:]


def edit_word(rng, w, kind):
    """letter-level edit of a word (case kept); None if impossible."""
    n = len(w)
    if kind == "swap":
        opts = [i for i in range(1, n - 1) if w[i] != w[i + 1] and w[i].isalpha() and w[i + 1].isalpha()]
        if not opts:
            return None
        i = rng.choice(opts)
        return w[:i] + w[i + 1] + w[i] + w[i + 2:]
    if kind == "drop":
        opts = [i for i in range(1, n) if w[i].isalpha()]
        i = rng.choice(opts)
        return w[:i] + w[i + 1:]
    if kind == "double":
        opts = [i for i in range(1, n) if w[i].isalpha() and w[i] != w[i - 1]]
        i = rng.choice(opts)
        return w[:i] + w[i] + w[i:]
    if kind == "vowel":
        opts = [i for i in range(1, n) if w[i].lower() in VOW]
        if not opts:
            return None
        i = rng.choice(opts)
        return w[:i] + rng.choice([v for v in VOW if v != w[i].lower()]) + w[i + 1:]


LETTER_EDITS = ["swap", "drop", "double", "vowel"]
EDIT_NAME = {"swap": "two letters swapped", "drop": "a letter dropped", "double": "a letter doubled", "vowel": "a vowel changed",
             "dswap": "two digits swapped", "dchange": "a digit changed", "word": "a word replaced", "punct": "a separator changed"}


# ═══════════════════════ data pools ═══════════════════════
CITIES = """Thiruvananthapuram Visakhapatnam Bhubaneswar Coimbatore Gandhinagar Chandigarh Ahmedabad Hyderabad Puducherry Jamshedpur
Aurangabad Vijayawada Tiruchirappalli Gorakhpur Dehradun Kozhikode Mangaluru Shillong Itanagar Darbhanga Bhagalpur Muzaffarpur Udaipur
Jodhpur Bikaner Ujjain Nagpur Kolhapur Solapur Nashik Belagavi Rajahmundry Tirunelveli Moradabad Bareilly Jalandhar Ludhiana Amritsar
Gwalior Jabalpur Raipur Bilaspur Siliguri Guwahati Dibrugarh Agartala Aizawl Kohima Imphal Srinagar Shimla Haridwar Rishikesh Varanasi
Prayagraj Lucknow Kanpur Meerut Ajmer Kota Vadodara Rajkot Bhavnagar Jamnagar Surat Panaji Madurai Thanjavur Vellore Salem Erode
Kakinada Warangal Karimnagar Nellore Kurnool Hubballi Mysuru Davanagere Ballari Kalaburagi""".split()
LOC_A = "Shanti Laxmi Rajendra Ashok Gandhi Nehru Vikas Sarojini Indira Kamla Model Patel Subhash Tilak Netaji Saket Jawahar Malviya Ganesh Krishna Sundar Prem Govind Basant".split()
LOC_B = "Nagar Vihar Colony Enclave Puram Bagh Park Layout Extension Gardens".split()
ROADS = "Station Road|Temple Street|Mill Road|Canal Road|Market Lane|College Road|Lake View Road|Church Street|Ring Road|Hospital Road".split("|")
LANDMARKS = "the water tank|the post office|the bus depot|the old fort|the clock tower|the civil hospital|the stadium|the railway crossing".split("|")
FIRST = "Anita Rohan Meena Suresh Kavita Arjun Pooja Vikram Neha Rahul Sunita Manoj Rekha Imran Farida Joseph Mary Harpreet Gurdeep Lakshmi Venkat Deepa Sanjay Ritu".split()
LAST = "Deshmukh Kulkarni Iyer Menon Banerjee Chatterjee Reddy Naidu Pillai Kapoor Malhotra Saxena Srivastava Tiwari Pandey Mishra Joshi Bhatt Patil Shinde Gill Sandhu Khan Qureshi".split()
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

WORDS = """able about above actor admit adopt after again agent agree ahead alarm album alert alike alive allow alone along alter among
angel anger angle angry apart apple apply april arena argue arise armed arrow aside asset audio avoid award aware badge baker basic beach
begin being below bench birth black blade blame blind block blood board boost brain brand bread break brick bride brief bring broad brown
build cabin cable camel canal candle carbon cargo carpet carrot catch cause chain chair chalk charm chart cheap chest chief child china
cider civil claim clean clear climb clock close cloud coach coast coral count court cover crane cream crime crisp cross crowd crown curve
cycle daily dance dealer delta demand dinner direct doctor donor dream dress drink drive eager eagle early earth eight elder empty enemy
enter entry equal error event exact exist extra faith false fault feast fiber field final flame fleet float floor flour focus force forest
forget frame fresh front fruit garden gather giant given glass globe grace grade grain grand grant grape grass great green group guard guest
guide habit harbor heart heavy honey horse hotel house human humor ideal image index inner input issue judge juice knife label labor
ladder lamp large laser later laugh layer learn lemon level light limit linen liver local lodge logic lover lower loyal lunch magic major
maker manor maple march marine market master match medal metal meter minor mirror model money month moral motor mount mouse mouth movie
music nation nerve never night noble noise north novel nurse ocean offer often olive onion opera orbit order organ other outer owner paint
panel paper party pasta patch peace pearl pedal piano pilot pitch place plain plane plant plate point polar pound power press price pride
prime print prize proof proud queen quiet radar radio raise ranch range rapid ratio reach ready realm rebel refer reign relax remote
rescue rider ridge right rival river roast robin robot rocket roman round route royal rumor rural saint salad salon sauce scale scene
scent scope score scout sense serve seven shade shape share sheet shelf shell shift shine shirt shore short silent silver simple sister
slate sleep slice smart smile snake solar solid sound south space spare spark speak spice spine spoon sport staff stage stain stair stamp
stand start state steam steel stone store storm story stove straw stream street strip study style sugar suite sunny super table taste
teach tenor theme tiger timer title toast token tonic total tower trace track trade trail train treat trend trial tribe trust truth
tuner twin uncle union unite upper urban usage valve vapor vital vocal voter wagon water whale wheat wheel white widow width woman world
yield young youth zebra""".split()
SOURCES = """administration international constitutional environmental parliamentary communication transportation departmental examination
registration observatory photographer championship temperature independence agriculture manufacturer electricity performance
recommendation compensation distribution entertainment encyclopaedia investigation""".split()


def counts_fit(w, src):
    c, s = Counter(w), Counter(src)
    return all(c[k] <= s[k] for k in c)


# ═══════════════════════ address matching ═══════════════════════
def address(rng, long=False):
    k = rng.randrange(4)
    house = [f"{rng.randint(1, 99)}/{rng.randint(1, 9)}", f"{rng.choice('ABCDEFGH')}-{rng.randint(101, 999)}",
             f"Flat {rng.randint(11, 999)}", f"Plot {rng.randint(10, 299)}"][k]
    loc = f"{rng.choice(LOC_A)} {rng.choice(LOC_B)}"
    city = rng.choice(CITIES)
    pin = f"{rng.randint(1, 8)}{rng.randint(10000, 99999)}"
    f = {"house": house, "road": rng.choice(ROADS) if long else None, "loc": loc, "near": f"Near {rng.choice(LANDMARKS)}" if long else None,
         "city": city, "pin": pin}
    return f


def adr_text(f):
    parts = [f["house"]] + ([f["road"]] if f["road"] else []) + [f["loc"]] + ([f["near"]] if f["near"] else []) + [f"{f['city']} {f['pin']}"]
    return ", ".join(parts)


def adr_edit(rng, f, field=None, subtle=False):
    """one recorded edit; returns (new fields, label) or None."""
    g = dict(f)
    field = field or rng.choice(["house", "loc", "city", "pin"] + (["road"] if f["road"] else []))
    if field in ("house", "pin"):
        kind = rng.choice(["dswap", "dchange"] + (["punct"] if field == "house" and "/" in f["house"] else []))
        if kind == "punct":
            new = f["house"].replace("/", "-")
        else:
            new = edit_digits(rng, f[field], "swap" if kind == "dswap" else "change")
    elif field == "loc" and not subtle and rng.random() < 0.4:
        a, b = f["loc"].split(" ", 1)
        kind = "word"
        new = f"{a} {rng.choice([x for x in LOC_B if x != b])}"
    else:
        kind = rng.choice(LETTER_EDITS)
        words = f[field].split(" ")
        j = max(range(len(words)), key=lambda t: len(words[t])) if subtle else rng.randrange(len(words))
        w2 = edit_word(rng, words[j], kind)
        if w2 is None:
            return None
        words[j] = w2
        new = " ".join(words)
    if not new or new == f[field]:
        return None
    g[field] = new
    return g, f"{field}: {EDIT_NAME[kind]}"


FIELD_NAME = {"house": "house number", "road": "road", "loc": "locality", "city": "city", "pin": "PIN code"}


def adr_items():
    rng = random.Random("QRG-CLR-ADR")

    def same(band, level, long, subtle, tag):
        def go():
            f = address(rng, long)
            key = adr_text(f)
            cands = []
            for _ in range(12):
                e = adr_edit(rng, f, subtle=subtle)
                if e:
                    cands.append((adr_text(e[0]), f"differs in the {e[1]}"))
            return mq(ADR, band, level, f"Which option is exactly the same as the given address?\n\n**{key}**", key, cands,
                      ["Compare field by field: house number, locality, city and PIN.", "Only the key matches in every character."],
                      "Compare one field at a time, digits first", "Transposed digits and a single changed letter are easy to miss.",
                      rule=f"adr-{tag}")
        four(go)

    def where(band, level, tag):
        def go():
            f = address(rng)
            fld = rng.choice(["house", "loc", "city", "pin"])
            e = adr_edit(rng, f, field=fld)
            if not e:
                return False
            key = f"In the {FIELD_NAME[fld]}"
            cands = [(f"In the {FIELD_NAME[x]}", "this field is copied correctly") for x in ("house", "loc", "city", "pin") if x != fld]
            stem = f"An address was copied from a register.\n\nOriginal: {adr_text(f)}\nCopy: {adr_text(e[0])}\n\nWhere is the copying error?"
            return mq(ADR, band, level, stem, key, cands, [f"The {e[1]}.", "Every other field matches exactly."],
                      "Compare the two lines field by field", "Check the digits of the PIN and house number as carefully as the names.",
                      rule=f"adr-{tag}")
        four(go)

    def count(band, level, n, long, tag):
        def go():
            f = address(rng, long)
            key_t = adr_text(f)
            k = rng.randint(0, n - 1)
            rows = [key_t] * k
            while len(rows) < n:
                e = adr_edit(rng, f, subtle=long)
                if e and adr_text(e[0]) not in rows:
                    rows.append(adr_text(e[0]))
            rng.shuffle(rows)
            stem = (f"Given address: **{key_t}**\n\nHow many of the following are exactly the same as the given address?\n\n" +
                    "\n".join(f"{i + 1}. {r}" for i, r in enumerate(rows)))
            return mq(ADR, band, level, stem, k, count_opts(k, 0, n),
                      [f"Exact copies: {[i + 1 for i, r in enumerate(rows) if r == key_t] or 'none'}.", f"Answer: {k}."],
                      "Check every entry against the given address, character by character", "A copy with one changed digit is not the same.",
                      rule=f"adr-{tag}")
        four(go)

    def pairs(band, level, n, long, tag):
        def go():
            k = rng.randint(0, n - 1)
            rows = []
            for i in range(n):
                f = address(rng, long)
                if i < k:
                    rows.append((adr_text(f), adr_text(f)))
                else:
                    e = None
                    while not e:
                        e = adr_edit(rng, f, subtle=long)
                    rows.append((adr_text(f), adr_text(e[0])))
            rng.shuffle(rows)
            stem = ("Each line pairs an address with its copy (copy after the bar).\n\n" +
                    "\n".join(f"{i + 1}. {a} | {b}" for i, (a, b) in enumerate(rows)) + "\n\nHow many pairs are exactly alike?")
            return mq(ADR, band, level, stem, k, count_opts(k, 0, n),
                      [f"Identical pairs: {[i + 1 for i, (a, b) in enumerate(rows) if a == b] or 'none'}.", f"Answer: {k}."],
                      "Compare the two sides of each pair field by field", "Do not stop at the first field that matches.",
                      rule=f"adr-{tag}")
        four(go)

    def errors(band, level, long, tag):
        def go():
            f = address(rng, long)
            fields = ["house", "loc", "city", "pin"] + (["road"] if long else [])
            m = rng.randint(1, 4)
            chosen = rng.sample(fields, m)
            g, notes = dict(f), []
            for fld in chosen:
                e = adr_edit(rng, g, field=fld, subtle=long)
                if not e:
                    return False
                g = e[0]
                notes.append(e[1])
            stem = f"Original: {adr_text(f)}\nCopy: {adr_text(g)}\n\nIn how many fields does the copy differ from the original?"
            return mq(ADR, band, level, stem, m, count_opts(m, 0, 5), [f"Differences — {'; '.join(notes)}.", f"Answer: {m}."],
                      "Mark each field that differs, then count", "Two errors in the same line are still two fields only if they are in different fields.",
                      rule=f"adr-{tag}")
        four(go)

    same(1, "L1", False, False, "same")
    where(1, "L1", "where")
    count(1, "L2", 4, False, "count")
    pairs(1, "L2", 5, False, "pairs")
    same(2, "L2", True, False, "same-long")
    errors(2, "L2", False, "errors")
    same(2, "L3", True, True, "same-subtle")
    pairs(2, "L3", 5, True, "pairs-long")
    count(3, "L3", 5, True, "count-long")
    errors(3, "L3", True, "errors-long")


# ═══════════════════════ date and city matching ═══════════════════════
def rec(rng):
    while True:
        d, m, y = rng.randint(1, 28), rng.randint(1, 12), rng.randint(1985, 2030)
        if f"{d:02d}" != f"{d:02d}"[::-1] or True:
            return {"d": f"{d:02d}", "m": f"{m:02d}", "y": str(y), "city": rng.choice(CITIES)}


def rtext(r):
    return f"{r['d']}-{r['m']}-{r['y']} {r['city']}"


def rec_edit(rng, r, field=None, subtle=False):
    g = dict(r)
    field = field or rng.choice(["d", "m", "y", "city"])
    if field in ("d", "m", "y"):
        kind = rng.choice(["dswap", "dchange"]) if not subtle else "dswap"
        new = edit_digits(rng, r[field], "swap" if kind == "dswap" else "change")
    else:
        kind = rng.choice(LETTER_EDITS)
        new = edit_word(rng, r["city"], kind)
    if not new or new == r[field]:
        return None
    g[field] = new
    return g, f"{ {'d': 'day', 'm': 'month', 'y': 'year', 'city': 'city'}[field]}: {EDIT_NAME[kind]}"


def dcm_items():
    rng = random.Random("QRG-CLR-DCM")

    def same(band, level, subtle, tag):
        def go():
            r = rec(rng)
            key = rtext(r)
            cands = []
            for _ in range(12):
                e = rec_edit(rng, r, subtle=subtle)
                if e:
                    cands.append((rtext(e[0]), f"differs in the {e[1]}"))
            return mq(DCM, band, level, f"Which option is exactly the same as the given record?\n\n**{key}**", key, cands,
                      ["Check day, month and year digit by digit, then the city letter by letter."],
                      "Compare the date part and the city part separately", "A swapped pair of digits in the year is easy to miss.", rule=f"dcm-{tag}")
        four(go)

    def part(band, level, tag):
        def go():
            r = rec(rng)
            fld = rng.choice(["d", "m", "y", "city"])
            e = rec_edit(rng, r, field=fld)
            if not e:
                return False
            name = {"d": "In the day", "m": "In the month", "y": "In the year", "city": "In the city name"}
            cands = [(name[x], "this part is copied correctly") for x in name if x != fld]
            stem = f"Record: {rtext(r)}\nCopy: {rtext(e[0])}\n\nWhere does the copy differ from the record?"
            return mq(DCM, band, level, stem, name[fld], cands, [f"The {e[1]}.", "Every other part matches."],
                      "Compare the parts one at a time", "Check the digits as carefully as the letters.", rule=f"dcm-{tag}")
        four(go)

    def count(band, level, n, subtle, tag):
        def go():
            r = rec(rng)
            kt = rtext(r)
            k = rng.randint(0, n - 1)
            rows = [kt] * k
            while len(rows) < n:
                e = rec_edit(rng, r, subtle=subtle)
                if e and rtext(e[0]) not in rows:
                    rows.append(rtext(e[0]))
            rng.shuffle(rows)
            stem = f"Given record: **{kt}**\n\nHow many of these match it exactly?\n\n" + "\n".join(f"{i + 1}. {x}" for i, x in enumerate(rows))
            return mq(DCM, band, level, stem, k, count_opts(k, 0, n),
                      [f"Exact matches: {[i + 1 for i, x in enumerate(rows) if x == kt] or 'none'}.", f"Answer: {k}."],
                      "Check every entry against the record", "An entry that differs in one digit does not match.", rule=f"dcm-{tag}")
        four(go)

    def words(band, level, tag):
        def go():
            r = rec(rng)
            d, m, y = int(r["d"]), int(r["m"]), r["y"]
            key = f"{d} {MONTHS[m - 1]} {y}"
            cands = [(f"{m} {MONTHS[d - 1]} {y}", "read the day as the month") if d <= 12 and d != m else (f"{d} {MONTHS[m % 12]} {y}", "month off by one"),
                     (f"{d} {MONTHS[(m - 2) % 12]} {y}", "month off by one"), (f"{d} {MONTHS[m - 1]} {y[:2] + y[3] + y[2]}", "year digits swapped"),
                     (f"{d} {MONTHS[m % 12]} {y}", "month off by one")]
            stem = f"The register writes dates as DD-MM-YYYY. Which option is the date **{r['d']}-{r['m']}-{r['y']}** written in words?"
            return mq(DCM, band, level, stem, key, cands, [f"Day {d}, month {m} = {MONTHS[m - 1]}, year {y}."],
                      "Day first, then month, then year", "Do not read DD-MM as MM-DD.", rule=f"dcm-{tag}")
        four(go)

    def pairs(band, level, n, tag):
        def go():
            k = rng.randint(0, n - 1)
            rows = []
            for i in range(n):
                r = rec(rng)
                if i < k:
                    rows.append((rtext(r), rtext(r)))
                else:
                    e = None
                    while not e:
                        e = rec_edit(rng, r, subtle=True)
                    rows.append((rtext(r), rtext(e[0])))
            rng.shuffle(rows)
            stem = "How many of these pairs are exactly alike?\n\n" + "\n".join(f"{i + 1}. {a} | {b}" for i, (a, b) in enumerate(rows))
            return mq(DCM, band, level, stem, k, count_opts(k, 0, n),
                      [f"Identical pairs: {[i + 1 for i, (a, b) in enumerate(rows) if a == b] or 'none'}.", f"Answer: {k}."],
                      "Compare each pair part by part", "Swapped digits in the year still make the pair different.", rule=f"dcm-{tag}")
        four(go)

    def order(band, level, which, tag):
        def go():
            rs = []
            while len(rs) < 5:
                r = rec(rng)
                if rng.random() < 0.5 and rs:  # near-collisions make the order harder
                    b = rng.choice(rs)
                    r = dict(r, y=b["y"]) if rng.random() < 0.5 else dict(r, y=b["y"], m=b["m"])
                if any((x["y"], x["m"], x["d"]) == (r["y"], r["m"], r["d"]) for x in rs):
                    continue
                rs.append(r)
            srt = sorted(rs, key=lambda x: (x["y"], x["m"], x["d"]))
            if which == "earliest":
                key, q = srt[0], "Which record has the earliest date?"
            elif which == "latest":
                key, q = srt[-1], "Which record has the latest date?"
            else:
                key, q = srt[2], "If the records are arranged from the earliest date to the latest, which comes third?"
            wrong_dm = sorted(rs, key=lambda x: (x["y"], x["d"], x["m"]))
            wrong_str = sorted(rs, key=rtext)
            cands = [(rtext(x), "ordered by the wrong key") for x in (wrong_dm[srt.index(key)] if which == "third" else wrong_dm[0 if which == "earliest" else -1],
                                                                   wrong_str[srt.index(key)])] + [(rtext(x), "not in that position") for x in rs]
            stem = f"Dates are written DD-MM-YYYY.\n\n" + "\n".join(f"{i + 1}. {rtext(x)}" for i, x in enumerate(rs)) + f"\n\n{q}"
            return mq(DCM, band, level, stem, rtext(key), cands, ["Sort by year, then month, then day: " + " < ".join(rtext(x)[:10] for x in srt) + "."],
                      "Compare years first, then months, then days", "Do not sort by the day digits that come first.", rule=f"dcm-{tag}")
        four(go)

    same(1, "L1", False, "same")
    part(1, "L1", "part")
    count(1, "L2", 4, False, "count")
    words(1, "L2", "in-words")
    pairs(2, "L2", 5, "pairs")
    order(2, "L2", "earliest", "earliest")
    same(2, "L3", True, "same-subtle")
    order(2, "L3", "latest", "latest")
    count(3, "L3", 5, True, "count-subtle")
    order(3, "L3", "third", "third")


# ═══════════════════════ indexing ═══════════════════════
def idx_words(rng, n, prefix_len):
    for _ in range(500):
        base = rng.choice(WORDS)
        p = base[:prefix_len]
        grp = [w for w in WORDS if w.startswith(p)]
        if len(grp) >= n:
            return [w.capitalize() for w in rng.sample(grp, n)]
    raise RuntimeError("idx")


def idx_items():
    rng = random.Random("QRG-CLR-IDX")

    def kth(band, level, n, plen, tag):
        def go():
            ws = idx_words(rng, n, plen)
            srt = sorted(ws, key=str.lower)
            k = rng.randint(2, n - 1)
            key = srt[k - 1]
            cands = [(srt[k - 2], "one place too early"), (srt[k], "one place too late"), (ws[k - 1], "read the list as given, not sorted")] + \
                    [(w, "not in that place") for w in srt]
            stem = f"If these words are arranged in dictionary order, which comes {nth(k)}?\n\n" + "\n".join(f"{i + 1}. {w}" for i, w in enumerate(ws))
            return mq(IDX, band, level, stem, key, cands, ["Dictionary order: " + ", ".join(srt) + "."],
                      "Compare letter by letter until two words differ", "A shorter word that is the start of a longer one comes first.", rule=f"idx-{tag}")
        four(go)

    def lastfirst(band, level, n, plen, tag):
        def go():
            ws = idx_words(rng, n, plen)
            srt = sorted(ws, key=str.lower)
            last = rng.random() < 0.5
            key = srt[-1] if last else srt[0]
            cands = [(srt[-2] if last else srt[1], "second, not the end"), (srt[0] if last else srt[-1], "the other end of the order")] + \
                    [(w, "not at that end") for w in srt[1:-1]]
            stem = f"Which word comes {'last' if last else 'first'} in dictionary order?\n\n" + "\n".join(f"{i + 1}. {w}" for i, w in enumerate(ws))
            return mq(IDX, band, level, stem, key, cands, ["Dictionary order: " + ", ".join(srt) + "."],
                      "Find the first letter where the words differ", "Words sharing a long start must be compared further along.", rule=f"idx-{tag}")
        four(go)

    def position(band, level, n, plen, tag):
        def go():
            ws = idx_words(rng, n, plen)
            srt = sorted(ws, key=str.lower)
            w = rng.choice(ws)
            k = srt.index(w) + 1
            stem = f"Arrange these words in dictionary order. In which position does **{w}** come?\n\n" + "\n".join(f"{i + 1}. {x}" for i, x in enumerate(ws))
            cands = [(nth(k + d), "one place off") for d in (1, -1, 2, -2) if 1 <= k + d <= n] + [(nth(ws.index(w) + 1), "its place in the given list")]
            return mq(IDX, band, level, stem, nth(k), cands, ["Dictionary order: " + ", ".join(srt) + "."],
                      "Sort the whole list first", "The position in the given list is not the sorted position.", rule=f"idx-{tag}")
        four(go)

    def names(band, level, same_surname, tag):
        def go():
            if same_surname:
                ln = rng.sample(LAST, 2)
                people = [(rng.choice(ln), f) for f in rng.sample(FIRST, 5)]
            else:
                people = list(zip(rng.sample(LAST, 5), rng.sample(FIRST, 5)))
            if len(set(people)) < 5:
                return False
            srt = sorted(people)
            k = rng.randint(2, 4)
            fmt = lambda p: f"{p[1]} {p[0]}"
            key = fmt(srt[k - 1])
            by_first = sorted(people, key=lambda p: (p[1], p[0]))
            cands = [(fmt(by_first[k - 1]), "sorted by first name instead of surname"), (fmt(srt[k - 2]), "one place off"),
                     (fmt(srt[k]), "one place off")] + [(fmt(p), "not in that place") for p in srt]
            stem = (f"A directory lists people by surname, then by first name. Which name comes {nth(k)}?\n\n" +
                    "\n".join(f"{i + 1}. {fmt(p)}" for i, p in enumerate(people)))
            return mq(IDX, band, level, stem, key, cands, ["Directory order: " + "; ".join(f"{p[0]}, {p[1]}" for p in srt) + "."],
                      "Sort on the surname; use the first name only to break ties", "Do not sort on the first word as printed.", rule=f"idx-{tag}")
        four(go)

    def drawer(band, level, tag):
        codes = [a + b for a in string.ascii_lowercase for b in string.ascii_lowercase]

        def go():
            cuts = sorted(rng.sample(range(40, len(codes) - 40), 3))
            rngs = [(0, cuts[0]), (cuts[0] + 1, cuts[1]), (cuts[1] + 1, cuts[2]), (cuts[2] + 1, len(codes) - 1)]
            lab = [f"{codes[a].capitalize()}–{codes[b].capitalize()}" for a, b in rngs]
            name = rng.choice(LAST + [w.capitalize() for w in WORDS])
            c = codes.index(name[:2].lower())
            i = next(j for j, (a, b) in enumerate(rngs) if a <= c <= b)
            near = [j for j in range(4) if j != i]
            stem = ("A filing cabinet has four drawers, labelled by the first two letters of the names they hold:\n\n" +
                    "\n".join(f"Drawer {j + 1}: {lab[j]}" for j in range(4)) + f"\n\nIn which drawer should **{name}** be filed?")
            cands = [(f"Drawer {j + 1}", "its first two letters fall outside that range") for j in near]
            return mq(IDX, band, level, stem, f"Drawer {i + 1}", cands, [f"'{name[:2]}' lies in {lab[i]}."],
                      "Compare the first two letters with each range", "Look at the second letter when the first letters tie.", rule=f"idx-{tag}")
        four(go)

    def between(band, level, n, plen, tag):
        def go():
            ws = idx_words(rng, n, plen)
            srt = sorted(ws, key=str.lower)
            a, b = sorted(rng.sample(range(n), 2))
            if b - a < 2:
                return False
            k = b - a - 1
            stem = (f"Arrange these words in dictionary order. How many words come between **{srt[a]}** and **{srt[b]}**?\n\n" +
                    "\n".join(f"{i + 1}. {x}" for i, x in enumerate(ws)))
            ga, gb = sorted((ws.index(srt[a]), ws.index(srt[b])))
            cands = [(gb - ga - 1, "counted in the given list, not the sorted one")] + count_opts(k, 0, n)
            return mq(IDX, band, level, stem, k, cands, ["Dictionary order: " + ", ".join(srt) + ".", f"Between them: {k}."],
                      "Sort first, then count the words strictly between", "Do not count the two named words.", rule=f"idx-{tag}")
        four(go)

    kth(1, "L1", 5, 1, "kth")
    lastfirst(1, "L1", 5, 2, "first-last")
    position(1, "L2", 5, 2, "position")
    names(1, "L2", False, "names")
    kth(2, "L2", 6, 2, "kth-close")
    drawer(2, "L2", "drawer")
    names(2, "L3", True, "names-same-surname")
    between(2, "L3", 7, 2, "between")
    idx_sets(rng)


def idx_sets(rng):
    for si in range(2):
        for _ in range(400):
            ws = idx_words(rng, 7, 2)
            srt = sorted(ws, key=str.lower)
            head = "Answer the questions on this list, arranged in dictionary order.\n\n" + "\n".join(f"{i + 1}. {w}" for i, w in enumerate(ws))
            k = rng.randint(2, 6)
            w = rng.choice([x for x in ws if x not in (srt[k - 1],)])
            p = srt.index(w) + 1
            a, b = sorted(rng.sample(range(7), 2))
            if b - a < 2:
                continue
            qs = [(f"Which word comes {nth(k)}?", srt[k - 1], [(srt[k - 2], "one place early"), (srt[k], "one place late"), (ws[k - 1], "the given list, unsorted")]),
                  ("Which word comes last?", srt[-1], [(srt[-2], "second last"), (srt[0], "first, not last"), (ws[-1], "the given list, unsorted")]),
                  (f"In which position does {w} come?", nth(p), [(nth(x), "one place off") for x in (p - 1, p + 1, p + 2, p - 2) if 1 <= x <= 7]),
                  (f"How many words come between {srt[a]} and {srt[b]}?", str(b - a - 1), [(str(v), e) for v, e in count_opts(b - a - 1, 0, 7)])]
            if not all(clean_ok(IDX, head + f"\n\n{q}", key, c) for q, key, c in qs):
                continue
            for q, key, c in qs:
                X.mcq(IDX, 3, "L4", head + f"\n\n{q}", key, c, ["Dictionary order: " + ", ".join(srt) + "."],
                      "Sort the list once, then answer every question from the sorted list", "Do not answer from the list as printed.",
                      group=f"QRGCLR-IDX-{si + 1:02d}")
            break
        else:
            raise RuntimeError("idx set")


# ═══════════════════════ word building ═══════════════════════
JOIN = [("PEN + CIL", ["CIL + PEN", "PEN + TOR", "RUB + CIL"]), ("WIN + DOW", ["DOW + WIN", "WIN + LOM", "SAP + DOW"]),
        ("BUT + TON", ["TON + BUT", "BUT + MEL", "RIB + TON"]), ("GAR + DEN", ["DEN + GAR", "GAR + POT", "LAM + DEN"])]
PREFIX = [(("RAIN", "ROW", "RIDGE"), "B", [("G", "RIDGE"), ("D", "ROW"), ("T", "RIDGE")]),
          (("LOCK", "LAP", "LIMB"), "C", [("F", "LIMB"), ("S", "LOCK"), ("B", "LAP")]),
          (("OVER", "EAT", "AND"), "H", [("M", "AND"), ("S", "OVER"), ("R", "EAT")]),
          (("LASS", "RAIN", "LOW"), "G", [("B", "LASS"), ("C", "RAIN"), ("D", "LASS")])]
THREE = [("IMPORTANT", ["IM", "POR", "TANT"]), ("HOSPITAL", ["HOS", "PI", "TAL"]), ("CALENDAR", ["CAL", "EN", "DAR"]),
         ("UMBRELLA", ["UM", "BREL", "LA"]), ("DIRECTOR", ["DI", "REC", "TOR"]), ("BEAUTIFUL", ["BEAU", "TI", "FUL"])]


def wbd_items():
    rng = random.Random("QRG-CLR-WBD")

    def fit_lists(src):
        ok = [w for w in WORDS if counts_fit(w, src)]
        no = [w for w in WORDS if not counts_fit(w, src) and sum((Counter(w) - Counter(src)).values()) == 1]
        return ok, no

    def miss(w, src):
        d = Counter(w) - Counter(src)
        ch = next(iter(d))
        art = "another" if ch in src else ("an" if ch.upper() in "AEFHILMNORSX" else "a")
        return f"needs {art} '{ch.upper()}'"

    def can(band, level, tag, hard=False):
        def go():
            src = rng.choice(SOURCES)
            ok, no = fit_lists(src)
            if hard:
                no = [w for w in no if any(c in src for c in (Counter(w) - Counter(src)))]  # short of a repeated letter
            if not ok or len(no) < 3:
                return False
            key = rng.choice(ok).upper()
            cands = [(w.upper(), miss(w, src)) for w in rng.sample(no, min(6, len(no)))]
            stem = f"Which of these words can be formed from the letters of **{src.upper()}**? Each letter may be used only as often as it appears."
            return mq(WBD, band, level, stem, key, cands, [f"{key}: every letter is available in {src.upper()} often enough."],
                      "Tick off each letter of the option against the source word", "A letter needed twice must appear twice in the source.", rule=f"wbd-{tag}")
        four(go)

    def cannot(band, level, tag, hard=False):
        def go():
            src = rng.choice(SOURCES)
            ok, no = fit_lists(src)
            if hard:
                no = [w for w in no if any(c in src for c in (Counter(w) - Counter(src)))]
            if len(ok) < 3 or not no:
                return False
            w = rng.choice(no)
            key = w.upper()
            cands = [(x.upper(), "can be formed: every letter is available") for x in rng.sample(ok, min(6, len(ok)))]
            stem = f"Which of these words can NOT be formed from the letters of **{src.upper()}**? Each letter may be used only as often as it appears."
            return mq(WBD, band, level, stem, key, cands, [f"{key} {miss(w, src)}, which {src.upper()} does not supply."],
                      "Check each option's letters, with counts, against the source word", "Count repeated letters, not just which letters appear.",
                      rule=f"wbd-{tag}")
        four(go)

    def count(band, level, tag):
        def go():
            src = rng.choice(SOURCES)
            ok, no = fit_lists(src)
            k = rng.randint(1, 4)
            if len(ok) < k or len(no) < 5 - k:
                return False
            ws = rng.sample(ok, k) + rng.sample(no, 5 - k)
            rng.shuffle(ws)
            stem = (f"How many of these words can be formed from the letters of **{src.upper()}**, using each letter only as often as it appears?\n\n" +
                    ", ".join(w.upper() for w in ws))
            return mq(WBD, band, level, stem, k, count_opts(k, 0, 5),
                      [f"Can be formed: {', '.join(w.upper() for w in ws if counts_fit(w, src))}.", f"Answer: {k}."],
                      "Check every word separately", "Letter counts matter.", rule=f"wbd-{tag}")
        four(go)

    def pair_words(band, level, tag):
        def go():
            src = rng.choice(SOURCES)
            ok, _ = fit_lists(src)
            if len(ok) < 6:
                return False
            both = [(a, b) for a, b in itertools.combinations(ok, 2) if counts_fit(a + b, src)]
            notboth = [(a, b) for a, b in itertools.combinations(ok, 2) if not counts_fit(a + b, src)]
            if not both or len(notboth) < 3:
                return False
            a, b = rng.choice(both)
            key = f"{a.upper()} and {b.upper()}"
            cands = [(f"{x.upper()} and {y.upper()}", "each word can be formed alone, but together they need more letters than the source has")
                     for x, y in rng.sample(notboth, min(6, len(notboth)))]
            stem = f"Which pair of words can BOTH be formed at the same time from the letters of **{src.upper()}**, each letter used at most as often as it appears?"
            return mq(WBD, band, level, stem, key, cands, [f"{a.upper()} + {b.upper()} together fit within the letters of {src.upper()}."],
                      "Add the letter counts of the two words and compare with the source", "Both words draw on the same stock of letters.",
                      rule=f"wbd-{tag}")
        four(go)

    def longest(band, level, tag):
        def go():
            src = rng.choice(SOURCES)
            ok, no = fit_lists(src)
            by = sorted(ok, key=len)
            if len(by) < 4:
                return False
            L = len(by[-1])
            top = [w for w in ok if len(w) == L]
            if len(top) != 1:
                return False
            key = top[0].upper()
            longer_no = [w for w in no if len(w) >= L]
            cands = [(w.upper(), f"cannot be formed: it {miss(w, src)}") for w in longer_no[:3]] + [(w.upper(), "can be formed but is shorter") for w in by[-4:-1]]
            stem = f"Which of the options is the longest word that can be formed from the letters of **{src.upper()}** (each letter used at most as often as it appears)?"
            return mq(WBD, band, level, stem, key, cands, [f"{key} ({L} letters) can be formed; the longer options cannot."],
                      "Check formability first, then compare lengths", "A longer option that cannot be formed does not count.", rule=f"wbd-{tag}")
        four(go)

    def join(band, level, tag):
        for key, wr in JOIN:
            w = key.replace(" + ", "")
            X.mcq(WBD, band, level, "Which pair of parts, joined in the order given, makes a common English word?", key,
                  [(x, f"'{x.replace(' + ', '')}' is not a word") for x in wr], [f"{key} = {w}."],
                  "Join each pair in the order shown and read the result", "Order matters: the reversed pair is not a word.", rule=f"wbd-{tag}")

    def prefix(band, level, tag):
        for parts, key, wr in PREFIX:
            X.mcq(WBD, band, level, "Which single letter, placed in front of each part, makes a new English word every time?\n\n" + "   ".join(f"_{p}" for p in parts),
                  key, [(c, f"'{c}{bad}' is not a word") for c, bad in wr], [" ".join(f"{key}{p}" for p in parts) + " are all words."],
                  "Try each letter on every part", "A letter that works for two parts but not the third is wrong.", rule=f"wbd-{tag}")

    def three(band, level, tag):
        picks = rng.sample(THREE, 4)
        for word, parts in picks:
            perms = [p for p in itertools.permutations(parts) if "".join(p) != word]
            rng.shuffle(perms)
            key = "–".join(parts)
            shuffled = sorted(parts, key=lambda s: rng.random())
            X.mcq(WBD, band, level, f"In which order do the parts {', '.join(shuffled)} make a common English word?", key,
                  [("–".join(p), f"'{''.join(p)}' is not a word") for p in perms[:3]], [f"{key} = {word}."],
                  "Try the orders and read each aloud", "Only one order gives a real word.", rule=f"wbd-{tag}")

    can(1, "L1", "can")
    cannot(1, "L1", "cannot")
    join(1, "L2", "join")
    prefix(1, "L2", "prefix-letter")
    count(2, "L2", "count")
    three(2, "L2", "three-parts")
    pair_words(2, "L3", "two-words")
    longest(2, "L3", "longest")
    cannot(3, "L3", "cannot-repeat", hard=True)
    can(3, "L3", "can-repeat", hard=True)


# ═══════════════════════ roll-number / code classification ═══════════════════════
def ds(n):
    return sum(map(int, str(n)))


FEAT = {
    "first_odd": (lambda n: int(str(n)[0]) % 2 == 1, "begins with an odd digit", "begins with an even digit"),
    "last_odd": (lambda n: n % 2 == 1, "ends with an odd digit", "ends with an even digit"),
    "sum_even": (lambda n: ds(n) % 2 == 0, "has an even digit sum", "has an odd digit sum"),
    "sum3": (lambda n: ds(n) % 3 == 0, "has a digit sum divisible by 3", "has a digit sum not divisible by 3"),
    "first_gt_last": (lambda n: int(str(n)[0]) > n % 10, "has a first digit greater than its last digit", "has a first digit not greater than its last digit"),
    "has0": (lambda n: "0" in str(n), "contains the digit 0", "does not contain the digit 0"),
    "mid_gt4": (lambda n: int(str(n)[len(str(n)) // 2]) > 4, "has a middle digit greater than 4", "has a middle digit of 4 or less"),
}
BATCH = ["Batch K", "Batch L", "Batch M", "Batch N"]


def table(rng, d=5):
    f1, f2, f3 = rng.sample([f for f in FEAT if d == 5 or f != "mid_gt4"], 3)
    rules = [(f1, True, f2, True), (f1, True, f2, False), (f1, False, f3, True), (f1, False, f3, False)]

    def batch(n):
        for i, (a, va, b, vb) in enumerate(rules):
            if FEAT[a][0](n) == va and FEAT[b][0](n) == vb:
                return i
    text = "\n".join(f"- **{BATCH[i]}:** {FEAT[a][1 if va else 2]} and {FEAT[b][1 if vb else 2]};" for i, (a, va, b, vb) in enumerate(rules))
    return batch, text, rules


def why(n, rules, i):
    a, va, b, vb = rules[i]
    return f"{n} {FEAT[a][1 if va else 2]} and {FEAT[b][1 if vb else 2]} (digit sum {ds(n)})"


def num(rng, d):
    return rng.randint(10 ** (d - 1), 10 ** d - 1)


# alphanumeric staff codes: two letters + four digits
AFEAT = {
    "vowel_first": (lambda c: c[0] in "AEIOU", "starts with a vowel", "starts with a consonant"),
    "letters_up": (lambda c: c[0] < c[1], "has its two letters in alphabetical order", "does not have its two letters in alphabetical order"),
    "dsum_even": (lambda c: ds(int(c[2:])) % 2 == 0, "has an even sum of digits", "has an odd sum of digits"),
    "last_gt5": (lambda c: int(c[-1]) > 5, "ends in a digit greater than 5", "ends in a digit of 5 or less"),
}


def atable(rng):
    f1, f2, f3 = rng.sample(list(AFEAT), 3)
    rules = [(f1, True, f2, True), (f1, True, f2, False), (f1, False, f3, True), (f1, False, f3, False)]

    def batch(c):
        for i, (a, va, b, vb) in enumerate(rules):
            if AFEAT[a][0](c) == va and AFEAT[b][0](c) == vb:
                return i
    text = "\n".join(f"- **{BATCH[i]}:** {AFEAT[a][1 if va else 2]} and {AFEAT[b][1 if vb else 2]};" for i, (a, va, b, vb) in enumerate(rules))
    return batch, text, rules


def code(rng):
    return rng.choice(string.ascii_uppercase) + rng.choice(string.ascii_uppercase) + f"{rng.randint(1000, 9999)}"


def awhy(c, rules, i):
    a, va, b, vb = rules[i]
    return f"{c} {AFEAT[a][1 if va else 2]} and {AFEAT[b][1 if vb else 2]}"


def rol_items():
    rng = random.Random("QRG-CLR-ROL")

    def which(band, level, d, tag, alnum=False):
        def go():
            batch, text, rules = atable(rng) if alnum else table(rng, d)
            n = code(rng) if alnum else num(rng, d)
            i = batch(n)
            noun = "Staff code" if alnum else "Roll number"
            stem = f"{noun}s are sorted into batches as follows:\n{text}\n\nWhich batch does {noun.lower()} **{n}** belong to?"
            cands = [(BATCH[j], "it fails one of that batch's two conditions") for j in range(4) if j != i]
            return mq(ROL, band, level, stem, BATCH[i], cands, [(awhy if alnum else why)(n, rules, i) + "."],
                      "Check the first condition, then the second", "Both conditions of a batch must hold.", rule=f"rol-{tag}")
        four(go)

    def member(band, level, d, tag, alnum=False):
        def go():
            batch, text, rules = atable(rng) if alnum else table(rng, d)
            t = rng.randrange(4)
            pool = {}
            for _ in range(300):
                n = code(rng) if alnum else num(rng, d)
                pool.setdefault(batch(n), []).append(n)
            if any(len(pool.get(j, [])) < 1 for j in range(4)):
                return False
            key = rng.choice(pool[t])
            cands = [(str(rng.choice(pool[j])), f"belongs to {BATCH[j]}") for j in range(4) if j != t] + \
                    [(str(rng.choice(pool[j])), f"belongs to {BATCH[j]}") for j in range(4) if j != t]
            noun = "staff code" if alnum else "roll number"
            stem = f"{noun.capitalize()}s are sorted into batches as follows:\n{text}\n\nWhich {noun} belongs to **{BATCH[t]}**?"
            return mq(ROL, band, level, stem, str(key), cands, [(awhy if alnum else why)(key, rules, t) + "."],
                      "Test each option against both conditions of the batch", "An option meeting only one condition belongs elsewhere.", rule=f"rol-{tag}")
        four(go)

    def count(band, level, d, n_items, tag):
        def go():
            batch, text, rules = table(rng, d)
            t = rng.randrange(4)
            ns = [num(rng, d) for _ in range(n_items)]
            k = sum(batch(x) == t for x in ns)
            stem = (f"Roll numbers are sorted into batches as follows:\n{text}\n\nHow many of these roll numbers belong to **{BATCH[t]}**?\n\n" +
                    ", ".join(map(str, ns)))
            return mq(ROL, band, level, stem, k, count_opts(k, 0, n_items),
                      [f"{x}: {BATCH[batch(x)]}" for x in ns] + [f"Answer: {k}."],
                      "Classify every number, then count", "Check both conditions for every number.", rule=f"rol-{tag}")
        four(go)

    which(1, "L1", 4, "which")
    member(1, "L1", 4, "member")
    count(1, "L2", 4, 5, "count")
    which(1, "L2", 0, "which-code", alnum=True)
    which(2, "L2", 5, "which-5")
    member(2, "L2", 0, "member-code", alnum=True)
    count(2, "L3", 5, 6, "count-5")
    member(2, "L3", 5, "member-5")
    rol_sets(rng)


def rol_sets(rng):
    for si in range(2):
        for _ in range(400):
            alnum = si == 1
            batch, text, rules = atable(rng) if alnum else table(rng)
            mk = (lambda: code(rng)) if alnum else (lambda: num(rng, 5))
            noun = "staff code" if alnum else "roll number"
            head = f"{noun.capitalize()}s are sorted into batches as follows:\n{text}\n\nAnswer the questions using these rules."
            pool = {}
            for _ in range(400):
                n = mk()
                pool.setdefault(batch(n), []).append(n)
            if any(len(pool.get(j, [])) < 3 for j in range(4)):
                continue
            a = mk()
            t = rng.randrange(4)
            ns = [mk() for _ in range(6)]
            t2 = rng.randrange(4)
            k = sum(batch(x) == t2 for x in ns)
            b = mk()
            qs = [(f"Which batch does {a} belong to?", BATCH[batch(a)], [(BATCH[j], "fails one of its conditions") for j in range(4) if j != batch(a)]),
                  (f"Which {noun} belongs to {BATCH[t]}?", str(pool[t][0]), [(str(pool[j][1]), f"belongs to {BATCH[j]}") for j in range(4) if j != t]),
                  (f"How many of these belong to {BATCH[t2]}: {', '.join(map(str, ns))}?", str(k), [(str(v), e) for v, e in count_opts(k, 0, 6)]),
                  (f"Which batch does {b} belong to?", BATCH[batch(b)], [(BATCH[j], "fails one of its conditions") for j in range(4) if j != batch(b)])]
            if qs[0][0] == qs[3][0] or not all(clean_ok(ROL, head + f"\n\n{q}", key, c) for q, key, c in qs):
                continue
            ex = awhy if alnum else why
            steps = [[ex(a, rules, batch(a)) + "."], [ex(pool[t][0], rules, t) + "."], [f"{x}: {BATCH[batch(x)]}" for x in ns], [ex(b, rules, batch(b)) + "."]]
            for (q, key, c), st in zip(qs, steps):
                X.mcq(ROL, 3, "L4", head + f"\n\n{q}", key, c, st, "Classify each item against both conditions of a batch",
                      "A batch needs both of its conditions.", group=f"QRGCLR-ROL-{si + 1:02d}")
            break
        else:
            raise RuntimeError("rol set")


# ═══════════════════════ clerical aptitude (general) ═══════════════════════
FIELDS = ["Name", "Account number", "Amount", "Date", "Branch", "Cheque number"]
ITEMS = ["Notebook", "Ball pen", "Stapler", "File cover", "Marker", "Envelope pack", "Glue stick", "Ruler", "Eraser", "Register"]


def record(rng):
    return {"Name": f"{rng.choice(FIRST)} {rng.choice(LAST)}", "Account number": f"{rng.randint(10 ** 10, 10 ** 11 - 1)}",
            "Amount": f"₹{rng.randint(1000, 99999):,}", "Date": f"{rng.randint(1, 28):02d}-{rng.randint(1, 12):02d}-{rng.randint(2015, 2030)}",
            "Branch": rng.choice(CITIES), "Cheque number": f"{rng.randint(100000, 999999)}"}


def rec_field_edit(rng, r, fld):
    v = r[fld]
    if any(ch.isdigit() for ch in v):
        new = edit_digits(rng, v, rng.choice(["swap", "change"]))
    else:
        words = v.split(" ")
        j = rng.randrange(len(words))
        w2 = edit_word(rng, words[j], rng.choice(LETTER_EDITS))
        if not w2:
            return None
        words[j] = w2
        new = " ".join(words)
    return None if (not new or new == v) else new


def clk_items():
    rng = random.Random("QRG-CLR-CLK")

    def pairs(band, level, n, kind, tag):
        def go():
            k = rng.randint(0, n - 1)
            rows = []
            for i in range(n):
                if kind == "names":
                    a = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
                    fn, ln = a.split(" ")
                    b = a if i < k else (edit_word(rng, fn, rng.choice(LETTER_EDITS)) or edit_word(rng, fn, "double")) + " " + ln
                else:
                    a = "".join(rng.choice(string.ascii_uppercase) for _ in range(3)) + "-" + str(rng.randint(10 ** 6, 10 ** 7 - 1))
                    if i < k:
                        b = a
                    else:
                        b = edit_digits(rng, a, rng.choice(["swap", "change"])) if rng.random() < 0.6 else (edit_word(rng, a, "swap") or a.replace("-", "_"))
                if i >= k and a == b:
                    return False
                rows.append((a, b))
            rng.shuffle(rows)
            stem = "How many of these pairs are exactly alike?\n\n" + "\n".join(f"{i + 1}. {a} | {b}" for i, (a, b) in enumerate(rows))
            return mq(CLK, band, level, stem, k, count_opts(k, 0, n),
                      [f"Identical pairs: {[i + 1 for i, (a, b) in enumerate(rows) if a == b] or 'none'}.", f"Answer: {k}."],
                      "Compare each pair character by character", "Look at every character, not just the first and last.", rule=f"clk-{tag}")
        four(go)

    def field(band, level, tag, count_mode=False):
        def go():
            r = record(rng)
            flds = rng.sample(FIELDS, 4)
            if count_mode:
                m = rng.randint(1, 4)
                bad = rng.sample(flds, m)
            else:
                bad = [rng.choice(flds)]
            c = dict(r)
            for f in bad:
                v = rec_field_edit(rng, r, f)
                if not v:
                    return False
                c[f] = v
            show = lambda d: " | ".join(f"{f}: {d[f]}" for f in flds)
            if count_mode:
                stem = f"Original: {show(r)}\nCopy: {show(c)}\n\nIn how many fields was the copy made wrongly?"
                return mq(CLK, band, level, stem, len(bad), count_opts(len(bad), 0, 4), [f"Wrong fields: {', '.join(bad)}.", f"Answer: {len(bad)}."],
                          "Compare field by field", "Two errors can sit in neighbouring fields.", rule=f"clk-{tag}")
            stem = f"Original: {show(r)}\nCopy: {show(c)}\n\nWhich field was copied wrongly?"
            return mq(CLK, band, level, stem, bad[0], [(f, "copied correctly") for f in flds if f != bad[0]],
                      [f"{bad[0]}: '{r[bad[0]]}' became '{c[bad[0]]}'."], "Compare field by field", "Check digits as carefully as letters.", rule=f"clk-{tag}")
        four(go)

    def bill(band, level, tag, total=False):
        def go():
            its = rng.sample(ITEMS, 4)
            q = [rng.randint(2, 12) for _ in its]
            p = [rng.randint(5, 120) for _ in its]
            tot = [a * b for a, b in zip(q, p)]
            j = rng.randrange(4)
            wrong = list(tot)
            wrong[j] = int(str(tot[j])[::-1]) if len(str(tot[j])) > 1 and str(tot[j]) != str(tot[j])[::-1] and rng.random() < 0.5 else tot[j] + rng.choice([-10, 10, -20, 20])
            if wrong[j] <= 0 or wrong[j] == tot[j]:
                return False
            lines = "\n".join(f"{its[i]}: {q[i]} × ₹{p[i]} = ₹{wrong[i]}" for i in range(4))
            if total:
                key = sum(tot)
                stem = f"A clerk wrote this bill. One line total is wrong.\n\n{lines}\n\nWhat should the correct grand total be?"
                cands = [(sum(wrong), "added the printed line totals, error included"), (key + 10, "slip in the addition"),
                         (key - 10, "slip in the addition"), (sum(wrong) + 10, "slip in the addition")]
                return mq(CLK, band, level, stem, f"₹{key}", [(f"₹{v}", e) for v, e in cands],
                          [f"{its[j]}: {q[j]} × {p[j]} = {tot[j]}, not {wrong[j]}.", f"Correct total = {' + '.join(map(str, tot))} = {key}."],
                          "Recompute every line, then add", "Do not trust the printed line totals.", rule=f"clk-{tag}")
            stem = f"A clerk wrote this bill.\n\n{lines}\n\nWhich line total is wrong?"
            return mq(CLK, band, level, stem, its[j], [(its[i], f"{q[i]} × {p[i]} = {tot[i]} is correct") for i in range(4) if i != j],
                      [f"{its[j]}: {q[j]} × {p[j]} = {tot[j]}, not {wrong[j]}."], "Recompute each line: quantity × rate",
                      "A reversed pair of digits is a common copying slip.", rule=f"clk-{tag}")
        four(go)

    def missing(band, level, two, tag):
        def go():
            start = rng.randint(1000, 9989) * 10
            nums = list(range(start, start + 12))
            gone = sorted(rng.sample(nums[1:-1], 2 if two else 1))
            shown = [x for x in nums if x not in gone]
            rng.shuffle(shown)
            if two:
                key = f"{gone[0]} and {gone[1]}"
                pres = [x for x in shown]
                cands = [(f"{gone[0]} and {rng.choice(pres)}", "only the first of these is missing"), (f"{rng.choice(pres)} and {gone[1]}", "only the second of these is missing"),
                         (f"{gone[0] - 1 if gone[0] - 1 in pres else gone[0] + 1} and {gone[1] + 1 if gone[1] + 1 in pres else gone[1] - 1}", "these are both present"),
                         (f"{start - 1} and {start + 12}", "these lie outside the series")]
                stem = (f"Receipts numbered {start} to {start + 11} should all be in the file. These were found:\n\n" + ", ".join(map(str, shown)) +
                        "\n\nWhich two receipts are missing?")
            else:
                key = str(gone[0])
                cands = [(str(gone[0] + 1), "this receipt is present"), (str(gone[0] - 1), "this receipt is present"), (str(start + 12), "this lies outside the series"),
                         (str(start - 1), "this lies outside the series")]
                stem = (f"Receipts numbered {start} to {start + 11} should all be in the file. These were found:\n\n" + ", ".join(map(str, shown)) +
                        "\n\nWhich receipt is missing?")
            return mq(CLK, band, level, stem, key, cands, [f"Ticking off {start}–{start + 11}, the missing: {', '.join(map(str, gone))}."],
                      "Sort or tick off the numbers in order", "Do not stop at the first gap.", rule=f"clk-{tag}")
        four(go)

    def duplicate(band, level, tag, n=7):
        def go():
            base = [str(rng.randint(10 ** 7, 10 ** 8 - 1)) for _ in range(n)]
            if n > 7:  # harder: several numbers share their first four digits
                head = base[0][:4]
                base = [head + b[4:] if i % 2 == 0 else b for i, b in enumerate(base)]
                if len(set(base)) < n:
                    return False
            dup = rng.choice(base)
            near = edit_digits(rng, dup, "swap")
            if not near or near in base:
                return False
            lst = base + [dup]
            rng.shuffle(lst)
            cands = [(near, "looks like the repeated number but has two digits swapped; it is not in the list")] + \
                    [(x, "appears only once") for x in base if x != dup]
            stem = "One account number appears twice in this list. Which is it?\n\n" + ", ".join(lst)
            return mq(CLK, band, level, stem, dup, cands, [f"{dup} appears twice."],
                      "Compare numbers that start with the same digits", "A near-copy with swapped digits is a different number.", rule=f"clk-{tag}")
        four(go)

    pairs(1, "L1", 5, "names", "pairs-names")
    field(1, "L1", "wrong-field")
    bill(1, "L2", "bill-line")
    missing(1, "L2", False, "missing-receipt")
    duplicate(2, "L2", "duplicate")
    field(2, "L2", "wrong-field-count", count_mode=True)
    bill(2, "L3", "bill-total", total=True)
    missing(2, "L3", True, "missing-two")
    pairs(3, "L3", 6, "codes", "pairs-codes")
    duplicate(3, "L3", "duplicate-hard", n=10)


clk_items()
wbd_items()
idx_items()
adr_items()
dcm_items()
rol_items()
X.finish()
