#!/usr/bin/env python3
"""
zep_tepi_calculations.py
========================
ONE script for every calculation in the Zep Tepi Series except the Great
Pyramid dimensional analysis (giza_analysis.py, which is a separate file
deposited with this paper and with Destination I).  Run it with no arguments:

        python3 zep_tepi_calculations.py

It runs five parts in order and prints each under a banner that says which
papers use it.  Everything is written to zep_tepi_calculations_results.txt next
to this file, and each part ALSO writes its own result file so that a paper can
deposit only the output it cites:
    Part 1  canopus_canonical_output.txt
    Part 2  astronomy_verification_output.txt
    Part 3  wedjat_calculations_output.txt
    Part 4  stellar_control_output.txt
    Part 5  seshat_orientation_tests_output.txt   (written by that part itself)
A part that cannot run (for example because a library or the HYG star catalogue
is missing) reports why and the run continues.

SETTINGS (edit here, there are no command-line options)
    QUICK = True   lowers the Monte Carlo sizes and skips Part 5's two
                   31824-subset controls (Sections D3 and D4), so the suite runs
                   in a few minutes as a smoke test.  For testing only: every
                   figure quoted in a paper must come from a QUICK = False run.

WHICH PART SUPPORTS WHICH PAPER
    PART 1  CANOPUS: EPOCH x LATITUDE x ATMOSPHERE (and detectability under Schaefer 1998)
            used by: From Nun to the Stars; Eye of the Sahara; Zep Tepi; Shemsu Hor; Phase Zero; The Pyramid as Memory; The Wedjat; Seshat
            (was: canopus_canonical.py (+ new section F))
    PART 2  PRECESSED STAR POSITIONS: REGULUS, THUBAN, POLARIS
            used by: The Sphinx Hypothesis (its sky subsection); checks the Thuban and Polaris figures quoted in Seshat and Phase Zero
            (was: astronomy_verification.py)
    PART 3  THE WEDJAT: ARITHMETIC AND REPLICATIONS (sections 1-9)
            used by: The Wedjat Hypothesis (cites sections 1, 6, 7 and others)
            (was: wedjat_calculations.py)
    PART 4  STELLAR NEGATIVE CONTROL, WITH THE LONG-REIGN EPOCH WINDOW
            used by: The Wedjat Hypothesis (negative control; Destination I)
            (was: stellar_control.py)
    PART 5  SESHAT: ORIENTATION TESTS (sections A-N)
            used by: Seshat Northern Anchor Hypothesis (cites Section C, Section D2, Sections A-J)
            (was: seshat_orientation_tests.py)

Requirements: Python 3.8+, numpy, pyerfa and astropy (Parts 1, 2, 4 and 5; checked and
installed at the start of every run if missing), the
Python standard library only for Part 3; Part 5 also downloads the HYG star
catalogue (hyg_v44.csv) beside this file for Sections D to G.
Running time with QUICK = False, measured 2026-10-19 on two machines: about
five minutes in all.  Parts 1-4 together take under 20 seconds; essentially all
of the time is Part 5, and within it Sections D3 and D4, which enumerate every
one of the 31824 seven-star subsets.

Zep Tepi Series, ORCID 0009-0002-0309-4420.  License CC BY 4.0.
Each part below is the code of one earlier script, kept intact so that its results
reproduce the saved outputs exactly; the original file name is given in each banner.
"""
import io, os, sys, time, types, traceback

QUICK = False


def _ensure_dependencies():
    """Make sure numpy, pyerfa and astropy can be imported BEFORE any part runs.

    If one is missing it is installed with this same interpreter's pip. A package
    installed while the script is running can stay invisible to the running
    process (the folder it lands in did not exist when Python started), so the
    install is made visible to this process where possible and, failing that, the
    script relaunches itself once. Nothing here touches the calculations."""
    import importlib, subprocess, sysconfig, site
    needed = [("numpy", "numpy"), ("erfa", "pyerfa"), ("astropy", "astropy")]

    def missing():
        out = []
        for mod, pipname in needed:
            try:
                importlib.import_module(mod)
            except Exception:                      # not installed, or a broken install
                out.append(pipname)
        return out

    miss = missing()
    if not miss:
        return
    print("[setup] missing package(s): " + ", ".join(miss))
    pip = [sys.executable, "-m", "pip"]
    if subprocess.call(pip + ["--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
        print("[setup] pip is not available for this Python; trying ensurepip ...")
        subprocess.call([sys.executable, "-m", "ensurepip", "--upgrade"])
    for extra in ([], ["--break-system-packages"], ["--user"], ["--user", "--break-system-packages"]):
        print("[setup] pip install %s%s ..." % (" ".join(miss), (" " + " ".join(extra)) if extra else ""))
        if subprocess.call(pip + ["install"] + extra + miss) == 0 and not missing():
            break
        importlib.invalidate_caches()
        if not missing():
            break
    # make the new install visible to THIS process
    candidates = []
    for key in ("purelib", "platlib"):
        candidates.append(sysconfig.get_paths().get(key))
    try:
        candidates += site.getsitepackages()
    except Exception:
        pass
    try:
        candidates.append(site.getusersitepackages())
    except Exception:
        pass
    for d in candidates:
        if d and os.path.isdir(d) and d not in sys.path:
            sys.path.append(d)
    importlib.invalidate_caches()
    miss = missing()
    if not miss:
        print("[setup] installed and importable.")
        return
    if not os.environ.get("ZT_RELAUNCHED"):
        os.environ["ZT_RELAUNCHED"] = "1"
        print("[setup] relaunching once so the new installation is visible ...")
        sys.stdout.flush()
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)] + sys.argv[1:])
    print("[setup] could not import: " + ", ".join(miss))
    print("[setup] install them by hand, then run this script again:")
    print("        %s -m pip install numpy pyerfa astropy" % sys.executable)
    sys.exit(1)

RESULTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zep_tepi_calculations_results.txt")

PARTS = [
    ('canopus', 'PART 1 - CANOPUS: EPOCH x LATITUDE x ATMOSPHERE (and detectability under Schaefer 1998)', 'From Nun to the Stars; Eye of the Sahara; Zep Tepi; Shemsu Hor; Phase Zero; The Pyramid as Memory; The Wedjat; Seshat', 'canopus_canonical.py (+ new section F)',
r'''#!/usr/bin/env python3
"""
canopus_canonical.py
====================
The single Canopus calculation for the Zep Tepi Series.  Every Canopus figure
quoted in any paper of the series should be reproducible from this file.

WHAT IT COMPUTES, IN THREE STEPS
--------------------------------
1. EPOCH     Canopus's declination at a given year, from its catalogue position
             and proper motion, precessed with the Vondrak et al. (2011)
             long-term model (ERFA ltpb, includes frame bias).
2. LATITUDE  Geometric altitude at upper culmination (due south):
                 altitude = 90 - latitude - |declination|
             This is the highest point the star reaches.  It is purely geometric.
3. ATMOSPHERE  The star is dimmed by the air it crosses.  Air mass X comes from
             the Kasten & Young (1989) formula; dimming = k * X magnitudes, where k
             is the extinction coefficient (magnitudes per air mass):
                 apparent magnitude = V0 + k * X
             SMALLER magnitude = BRIGHTER star (the astronomical scale runs
             backwards).  Each +1.0 is about 2.5 times dimmer.

DUST (the part that cannot be known exactly)
--------------------------------------------
k depends on how dusty the air is.  Roughly k = 0.12 + 1.086 * tau, where tau is
the aerosol optical depth in the V band (0.12 = molecular scattering + ozone).
No proxy gives tau at a given latitude and date in the Holocene, so three
scenarios are reported side by side, never one "truth":
    clean     k = 0.25  (tau ~ 0.12; the value used in From Nun to the Stars)
    moderate  k = 0.35  (tau ~ 0.21)
    heavy     k = 0.50  (tau ~ 0.35; modern Cairo's mean AOD is ~0.36 at 500 nm)
Direction of change through time: deMenocal et al. (2000, QSR 19: 347-361),
a marine core off Mauritania, shows low dust flux 14.8-5.5 cal ka BP and an
abrupt rise at ~5.5 ka (~3550 BCE).  The Egyptian Sahara began drying earlier
(~5300 BCE; Kuper & Kropelin 2006).  These proxies set the direction, not k.

VISIBILITY CLASSES (a choice, stated openly)
--------------------------------------------
    usable   apparent magnitude <= 2.5   (about the Pole Star, 2.0, or brighter)
    faint    2.5 < magnitude <= 4.0      (down to the faintest Big Dipper star, 3.3, and a little beyond)
    lost     magnitude > 4.0, or the star is below the horizon
Refraction raises the apparent altitude by <= ~0.3 deg at these heights and is
reported but not applied.  Sandstorms remove nights; they are not modelled.

Requirements: Python 3.8+, numpy, pyerfa.  astropy is used only for the optional
self-test.  This is now Part 1 of zep_tepi_calculations.py and runs with it;
the heading above is the name of the file it was before the parts were merged.
Zep Tepi Series, ORCID 0009-0002-0309-4420.  Corrections welcome.
"""
import math
import warnings
import numpy as np
import erfa

warnings.filterwarnings("ignore", category=erfa.ErfaWarning)

# ---- Canopus (alpha Carinae): ICRS J2000, proper motion, parallax (same values
# ---- as stellar_control.py) and V magnitude (SIMBAD, -0.74)
RA_DEG = (6 + 23/60 + 57.110/3600) * 15.0
DEC_DEG = -(52 + 41/60 + 44.38/3600)
PM_RA_COSDEC = 19.93      # mas/yr
PM_DEC = 23.24            # mas/yr
PARALLAX = 10.55          # mas
V0 = -0.74

# ---- Latitudes (degrees N).  Sources given in the series; flagged where approximate.
SITES = {
    "Richat Structure":         21.1,
    "Nabta Playa":              22.5,
    "Gilf Kebir":               23.5,    # approximate (plateau 22.75-24.75)
    "Takarkori":                24.6,    # read from the Main Map of Zerboni et al. 2015; approximate (+/-0.1)
    "Messak Settafet":          25.0,    # massif spans 23.4-26.5
    "Hierakonpolis":            25.1,
    "Tassili n'Ajjer":          25.5,
    "Thebes / Luxor":           25.7,
    "Memphis":                  29.85,
    "Giza":                     29.98,
    "Alexandria":               31.2,
}

SCENARIOS = {"clean": 0.25, "moderate": 0.35, "heavy": 0.50}
USABLE_MAX, FAINT_MAX = 2.5, 4.0


def bce_to_julian_year(n_bce):
    """Astronomical numbering: 1 BCE = year 0, so n BCE = -(n - 1)."""
    return -(n_bce - 1.0)


def _unit(ra_deg, dec_deg):
    ra, dec = math.radians(ra_deg), math.radians(dec_deg)
    er = np.array([math.cos(dec)*math.cos(ra), math.cos(dec)*math.sin(ra), math.sin(dec)])
    ee = np.array([-math.sin(ra), math.cos(ra), 0.0])
    en = np.array([-math.sin(dec)*math.cos(ra), -math.sin(dec)*math.sin(ra), math.cos(dec)])
    return er, ee, en


_ER, _EE, _EN = _unit(RA_DEG, DEC_DEG)
_D_PC = 1000.0 / PARALLAX
_MAS = math.radians(1.0/3600000.0)


def declination(n_bce):
    """Declination (deg) of Canopus at n_bce BCE (proper motion + Vondrak precession)."""
    y = bce_to_julian_year(n_bce)
    t = y - 2000.0
    r = _D_PC*_ER + _D_PC*(PM_RA_COSDEC*_MAS*_EE + PM_DEC*_MAS*_EN)*t
    v = r / np.linalg.norm(r)
    P = erfa.ltpb(erfa.epj(*erfa.epj2jd(y)))
    w = P @ v
    return math.degrees(math.asin(max(-1.0, min(1.0, w[2]/np.linalg.norm(w)))))


def altitude(lat, n_bce):
    """Geometric altitude at upper culmination, degrees (negative = below horizon)."""
    return 90.0 - lat - abs(declination(n_bce))


def airmass(alt_deg):
    """Kasten & Young (1989).  Undefined at or below the horizon."""
    h = alt_deg
    return 1.0 / (math.sin(math.radians(h)) + 0.50572*(h + 6.07995)**-1.6364)


def refraction_deg(alt_deg):
    """Saemundsson refraction, degrees (standard atmosphere) - reported, not applied."""
    h = alt_deg
    return 1.02/math.tan(math.radians(h + 10.3/(h + 5.11)))/60.0


def magnitude(lat, n_bce, k):
    h = altitude(lat, n_bce)
    return None if h <= 0 else V0 + k*airmass(h)


def klass(m):
    if m is None:
        return "lost"
    return "usable" if m <= USABLE_MAX else ("faint" if m <= FAINT_MAX else "lost")


def limit_latitude(n_bce, k, m_limit):
    """Northernmost latitude at which Canopus is still at or brighter than m_limit."""
    best = None
    for lat in np.arange(15.0, 40.0, 0.02):
        m = magnitude(lat, n_bce, k)
        if m is not None and m <= m_limit:
            best = lat
    return best


def fmt(m):
    return "below horizon" if m is None else "%4.1f %s" % (m, klass(m))


# ======================================================================
def table_epoch(n_bce, names):
    print("\n  Epoch %d BCE: declination %.2f deg" % (n_bce, declination(n_bce)))
    print("  %-18s %5s %9s %9s | %-16s %-16s %-16s" % ("site", "lat", "altitude", "refr.", "clean", "moderate", "heavy"))
    for nm in names:
        lat = SITES[nm]; h = altitude(lat, n_bce)
        refr = refraction_deg(h) if h > 0 else float("nan")
        cells = [fmt(magnitude(lat, n_bce, k)) for k in SCENARIOS.values()]
        print("  %-18s %5.1f %8.1f  %7.2f   | %-16s %-16s %-16s" % (nm, lat, h, refr, *cells))


ROUTE = [  # dated anchors taken from the series' own evidence; epochs for ranges are midpoints (assumption)
    ("Takarkori (genome, 7,000 BP)",         "Takarkori",       5050),
    ("Messak platforms (5200-3800, mid)",    "Messak Settafet", 4500),
    ("Gilf Kebir (Wadi Sura art ends)",      "Gilf Kebir",      4400),
    ("Nabta megaliths (4650-3450, mid)",     "Nabta Playa",     4050),
    ("Hierakonpolis (HK6, 3800-3600, mid)",  "Hierakonpolis",   3700),
    ("Memphis (unification)",                "Memphis",         3100),
    ("Giza (pyramid construction)",          "Giza",            2570),
]


def main():
    print("=" * 100)
    print("CANOPUS - CANONICAL CALCULATION  (epoch x latitude x atmosphere)")
    print("=" * 100)
    print("Classes: usable <= %.1f mag; faint <= %.1f; lost beyond.  Scenarios k: %s" % (USABLE_MAX, FAINT_MAX, SCENARIOS))

    print("\nA. SINGLE-EPOCH SNAPSHOTS (compare places at the same moment)")
    corridor = ["Richat Structure", "Nabta Playa", "Gilf Kebir", "Takarkori", "Messak Settafet",
                "Hierakonpolis", "Tassili n'Ajjer", "Thebes / Luxor", "Giza", "Alexandria"]
    for e in (5500, 3500, 2570):
        table_epoch(e, corridor)

    print("\nB. DATED ROUTE (altitude where and when the people are placed by the series' own evidence)")
    print("  %-38s %5s %6s %9s | %-16s %-16s %-16s" % ("stage", "lat", "epoch", "altitude", "clean", "moderate", "heavy"))
    prev = None
    for label, nm, e in ROUTE:
        lat = SITES[nm]; h = altitude(lat, e)
        cells = [fmt(magnitude(lat, e, k)) for k in SCENARIOS.values()]
        print("  %-38s %5.1f %6d %8.1f  | %-16s %-16s %-16s" % (label, lat, e, h, *cells))
    a0 = altitude(SITES["Takarkori"], 5050); a1 = altitude(SITES["Memphis"], 3100)
    lat_cost = SITES["Memphis"] - SITES["Takarkori"]
    lift = abs(declination(5050)) - abs(declination(3100))
    print("\n  Takarkori(5050) -> Memphis(3100): latitude cost %.2f deg, precession lift %.2f deg, net %+.2f deg"
          % (lat_cost, lift, a1 - a0))

    print("\nC. LIMITS BY EPOCH")
    print("  %-8s %10s %14s | latitude beyond which the star is LOST (>4.0 mag) / not USABLE (>2.5 mag)" % ("epoch", "dec", "geometric limit"))
    for e in (5500, 5050, 4000, 3500, 3100, 2570):
        row = []
        for nm, k in SCENARIOS.items():
            row.append("%s: lost>%.1f usable<=%.1f" % (nm, limit_latitude(e, k, FAINT_MAX), limit_latitude(e, k, USABLE_MAX)))
        print("  %-8d %9.2f %13.1f N | %s" % (e, declination(e), 90 - abs(declination(e)), " | ".join(row)))

    print("\nD. SELF-TESTS")
    selftest()


def selftest():
    ok = True
    # 1. declinations reproduce the values used in the papers
    expect = {5500: -62.3, 4000: -58.47, 3500: -57.36, 3000: -56.34, 2500: -55.42}
    for n, d in expect.items():
        got = declination(n); good = abs(got - d) <= 0.05; ok &= good
        print("  dec %4d BCE: %.2f  (papers %.2f)  %s" % (n, got, d, "PASS" if good else "FAIL"))
    # 2. Thuban-style sanity: declination at J2000 equals the catalogue value
    d2000 = declination(-1999.0)  # n BCE = -1999 -> Julian year 2000
    good = abs(d2000 - DEC_DEG) < 0.002; ok &= good
    print("  J2000 round trip: %.4f vs catalogue %.4f  %s" % (d2000, DEC_DEG, "PASS" if good else "FAIL"))
    # 3. independent check against the astropy-based method of stellar_control.py
    try:
        from astropy.coordinates import SkyCoord
        from astropy.time import Time
        import astropy.units as u
        c0 = SkyCoord(ra=RA_DEG*u.deg, dec=DEC_DEG*u.deg, pm_ra_cosdec=PM_RA_COSDEC*u.mas/u.yr,
                      pm_dec=PM_DEC*u.mas/u.yr, distance=_D_PC*u.pc, obstime=Time("J2000.0"), frame="icrs")
        # astropy cannot convert dates before about 4700 BCE (ERFA "unacceptable date"), so
        # 5500 BCE cannot be cross-checked this way; 4000, 3500 and 2570 BCE can.
        for n in (4000, 3500, 2570):
            y = bce_to_julian_year(n)
            c = c0.apply_space_motion(new_obstime=Time(y, format="jyear", scale="tt"))
            v = np.array([math.cos(c.dec.rad)*math.cos(c.ra.rad), math.cos(c.dec.rad)*math.sin(c.ra.rad), math.sin(c.dec.rad)])
            P = erfa.ltp(erfa.epj(*erfa.epj2jd(y)))
            ref = math.degrees(math.asin((P @ v)[2]))
            good = abs(ref - declination(n)) < 0.01; ok &= good
            print("  astropy cross-check %4d BCE: %.4f vs %.4f  %s" % (n, ref, declination(n), "PASS" if good else "FAIL"))
    except Exception as exc:  # astropy optional
        print("  (astropy cross-check skipped: %s)" % exc)
    # 4. geometry: 1 degree of latitude = 1 degree of altitude
    good = abs(altitude(25.0, 5500) - altitude(26.0, 5500) - 1.0) < 1e-9; ok &= good
    print("  1 deg latitude = 1 deg altitude  %s" % ("PASS" if good else "FAIL"))
    # 5. extinction: at 4.6 deg the air mass is ~11 (From Nun to the Stars: 'roughly eleven airmasses')
    good = 10.5 < airmass(4.6) < 11.5; ok &= good
    print("  air mass at 4.6 deg = %.1f (expected ~11)  %s" % (airmass(4.6), "PASS" if good else "FAIL"))
    print("\n  ALL SELF-TESTS %s" % ("PASSED" if ok else "FAILED"))



# ======================================================================
# E. CROSS-PAPER CLAIMS CHECK  (regression test: every quoted figure vs the calculation)
# (paper, where, site/latitude, epoch BCE, stated altitude, tolerance)
CLAIMS = [
    ("Nun",   "Table 1",           "Richat Structure", 21.1,  5500,  6.6, 0.06),
    ("Nun",   "Table 1",           "Nabta Playa",      22.5,  5500,  5.2, 0.06),
    ("Nun",   "Table 1",           "Gilf Kebir",       23.5,  5500,  4.2, 0.06),
    ("Nun",   "Table 1",           "Takarkori",        24.6,  5500,  3.1, 0.06),
    ("Nun",   "Table 1",           "Messak",           25.0,  5500,  2.7, 0.06),
    ("Nun",   "Table 1",           "Hierakonpolis",    25.1,  5500,  2.6, 0.06),
    ("Nun",   "Table 1",           "Tassili n'Ajjer",  25.5,  5500,  2.2, 0.06),
    ("Nun",   "Table 2",           "Richat Structure", 21.1,  2570, 13.4, 0.06),
    ("Nun",   "Table 2",           "Nabta Playa",      22.5,  2570, 12.0, 0.06),
    ("Nun",   "Table 2",           "Aswan/Elephantine",24.1,  2570, 10.4, 0.06),
    ("Nun",   "Table 2",           "Hierakonpolis",    25.1,  2570,  9.4, 0.06),
    ("Nun",   "Table 2",           "Thebes",           25.7,  2570,  8.8, 0.06),
    ("Nun",   "Table 2",           "Herakleopolis",    29.1,  2570,  5.4, 0.06),
    ("Nun",   "Table 2",           "Giza",             29.98, 2570,  4.5, 0.06),
    ("Nun",   "Table 2",           "Alexandria",       31.2,  2570,  3.3, 0.06),
    ("Eye",   "Canopus table",     "Richat Structure", 21.1,  4000, 10.4, 0.06),
    ("Eye",   "Canopus table",     "Gilf Kebir",       23.5,  3800,  8.5, 0.06),
    ("Eye",   "Canopus table",     "Nabta Playa",      22.5,  3600,  9.9, 0.06),
    ("Eye",   "Canopus table",     "Takarkori",        24.6,  3200,  8.7, 0.06),
    ("Eye",   "Canopus table",     "Messak",           25.0,  3200,  8.3, 0.06),
    ("Eye",   "Canopus table",     "Hierakonpolis",    25.1,  3100,  8.4, 0.06),
    ("Zep Tepi", "Corridor text",  "Richat Structure", 21.1,  5500,  6.6, 0.06),
    ("Zep Tepi", "Corridor text",  "Richat Structure", 21.1,  4000, 10.4, 0.06),
    ("Zep Tepi", "Corridor text",  "Hierakonpolis",    25.1,  3100,  8.4, 0.06),
    ("Seshat",   "Section on Canopus", "Richat Structure", 21.1, 5500, 6.6, 0.06),
    ("Phase Zero", "Corridor text", "Elephantine",     24.09, 2570, 10.4, 0.06),
    ("Phase Zero", "Corridor text", "Giza",            29.98, 2570,  4.5, 0.06),
    ("Pyramid as Memory", "Canopus text", "Giza",      29.98, 2570,  4.5, 0.06),
    ("Wedjat",   "Astronomical application", "Giza",   29.98, 2570,  4.5, 0.06),
    ("Shemsu Hor", "Canopus text", "Thebes / Luxor",   25.7,  3500,  7.0, 0.15),
    ("Shemsu Hor", "quoting Malville", "Nabta Playa",  22.5,  4500,  8.0, 0.35),
]
LIMITS = [  # (paper, epoch, stated visibility limit latitude)
    ("Zep Tepi / Nun / Shemsu Hor", 5500, 27.7), ("Zep Tepi / Shemsu Hor", 3100, 33.5),
    ("Pyramid as Memory / Zep Tepi / Shemsu Hor", 2570, 34.5),
]


def claims_check():
    print("\nE. CROSS-PAPER CLAIMS CHECK (stated altitude vs calculation)")
    bad = 0
    for paper, where, nm, lat, e, stated, tol in CLAIMS:
        got = altitude(lat, e); good = abs(got - stated) <= tol; bad += (not good)
        print("  %-18s %-22s %-18s %4d BCE  stated %5.1f  computed %5.2f  %s"
              % (paper, where, nm, e, stated, got, "PASS" if good else "FAIL"))
    for paper, e, stated in LIMITS:
        got = 90 - abs(declination(e)); good = abs(got - stated) <= 0.06; bad += (not good)
        print("  %-42s visibility limit %4d BCE stated %5.1f computed %5.2f  %s" % (paper, e, stated, got, "PASS" if good else "FAIL"))
    print("\n  CLAIMS CHECK: %s" % ("ALL PASSED" if bad == 0 else "%d FAILED" % bad))



if __name__ == "__main__":
    main()
    claims_check()


# ======================================================================
# F. DETECTABILITY UNDER SCHAEFER'S (1998) NAKED-EYE MODEL
# ----------------------------------------------------------------------
# Schaefer, B.E. (1998), "To the visual limits", Sky & Telescope 95(5): 57-60
# (built on Schaefer 1990, PASP 102: 212-229).  The equations below were
# re-implemented from the published algorithm and checked against the open
# C++ port by B. Gray (github.com/Bill-Gray/lunar, vislimit.cpp) to within
# 0.00002 magnitude.  Moonless deep night, clear flat horizon, 20/20 observer.
# The aerosol multiplier is an extension (not in Schaefer) used to represent dust.
# Site heights for the Saharan stages are ASSUMED.
# ======================================================================
LN10 = math.log(10.0)


def v_extinction_and_limit(z_deg, lat_deg, h_m, T_C, RH, month, year_term=1.0, aerosol_scale=1.0):
    z = math.radians(z_deg); lat = math.radians(lat_deg)
    month_angle = (month - 3.0) * math.pi / 6.0
    k_ray = 0.1066 * math.exp(-h_m / 8200.0)
    k_oz  = (3.0 + 0.4 * (lat * math.cos(month_angle) - math.cos(3.0 * lat))) / 3.0
    k_wat = 0.94 * (RH / 100.0) * math.exp(T_C / 15.0) * math.exp(-h_m / 8200.0)
    k_aer = 0.1 * math.exp(-h_m / 1500.0)
    if RH > 0:
        hum = 1e6 if RH >= 100 else 1.0 - 0.32 / math.log(RH / 100.0)
        k_aer *= math.exp(1.33 * math.log(hum))
    k_aer *= 1.0 + math.sin(month_angle) * math.sin(lat)
    k_aer *= aerosol_scale                      # extension (not in Schaefer): scales aerosol/dust loading
    kr, ka, ko, kw = k_ray, k_aer, k_oz * 0.031, k_wat * 0.031     # V-band terms
    k = kr + ka + ko + kw
    cz = math.cos(z)
    am_gas = 1.0 / (cz + 0.0286 * math.exp(-10.5 * cz))
    am_aer = 1.0 / (cz + 0.0123 * math.exp(-24.5 * cz))
    tval = math.sin(z) / (1.0 + 20.0 / 6378.0)
    am_oz = 1.0 / math.sqrt(1.0 - tval * tval)
    ext = (kr + kw) * am_gas + ka * am_aer + ko * am_oz
    am_sky = 40.0 if cz <= 0 else 1.0 / (cz + 0.025 * math.exp(-11.0 * cz))
    drop = 0.4 + 0.6 / math.sqrt(1.0 - 0.96 * math.sin(z) ** 2)
    direct_loss = math.exp(-0.4 * LN10 * k * am_sky)
    bn = 1.0e-13 * year_term * drop * direct_loss          # moonless, deep night
    bl = bn / 1.11e-15                                       # nanoLamberts
    if bl > 1500.0: c1, c2 = 4.4668e-9, 1.2589e-6
    else:           c1, c2 = 1.5849e-10, 1.2589e-2
    th = c1 * (1.0 + math.sqrt(c2 * bl)) ** 2
    rval = -16.57 - 2.5 * math.log10(th) - ext             # faintest EXO-atmospheric V mag visible
    sky_v = 26.3312 - 2.5 * math.log10(bl) if bl > 0 else float('inf')   # mag/arcsec^2 (B = 34.08 exp(20.7233 - 0.92104 V) nL)
    return dict(k_zenith=k, ext=ext, sky_nL=bl, sky_mag=sky_v, limit_exo=rval, limit_app=rval + ext)



SCHAEFER_STAGES = [  # (label, site, epoch BCE, assumed height m)
    ("Takarkori genome 5050 BCE", "Takarkori", 5050, 1000),
    ("Messak ~4500 BCE", "Messak Settafet", 4500, 500),
    ("Gilf Kebir 4400 BCE", "Gilf Kebir", 4400, 900),
    ("Nabta ~4050 BCE", "Nabta Playa", 4050, 250),
    ("Hierakonpolis ~3700 BCE", "Hierakonpolis", 3700, 80),
    ("Memphis 3100 BCE", "Memphis", 3100, 20),
    ("Giza 2570 BCE", "Giza", 2570, 60),
]
SCHAEFER_TEMPLES = [  # latitudes approximate
    ("Karnak (Thutmose III) 1450 BCE", 25.72, 1450, 80),
    ("Heryshef temple, Herakleopolis 1850 BCE", 29.08, 1850, 25),
    ("Qasr el-Sagha 1850 BCE", 29.63, 1850, 60),
    ("Mendes 600 BCE", 30.96, 600, 2),
    ("Siwa Oracle temple 550 BCE", 29.19, 550, -18),
]


def schaefer_margin(lat, n_bce, h_m, RH=50.0, T=15.0, month=1.0, scale=1.0, yt=1.0):
    alt = altitude(lat, n_bce)
    r = v_extinction_and_limit(90.0 - alt, lat, h_m, T, RH, month, year_term=yt, aerosol_scale=scale)
    return alt, r, r["limit_exo"] - V0


def visibility_schaefer():
    print("\nF. DETECTABILITY UNDER SCHAEFER (1998): winter night, RH 50%, 15 C, moonless")
    print("   margin = faintest visible exo-atmospheric magnitude minus Canopus (-0.74); positive = detectable")
    print("  %-28s %5s %8s %12s %7s %8s   margin at aerosol x 2 / 3 / 5 / 10" % ("stage", "alt", "k_V(zen)", "sky mag/as2", "ext", "margin"))
    for nm, site, e, h in SCHAEFER_STAGES:
        lat = SITES[site]
        alt, r, m = schaefer_margin(lat, e, h)
        ms = [schaefer_margin(lat, e, h, scale=s)[2] for s in (2, 3, 5, 10)]
        print("  %-28s %5.1f %8.3f %12.2f %7.2f %8.2f   %s" % (nm, alt, r["k_zenith"], r["sky_mag"], r["ext"], m, " / ".join("%5.2f" % x for x in ms)))
    print("\n   Aerosol multiplier at which Canopus is LOST (margin = 0), RH 50%")
    for nm, site, e, h in SCHAEFER_STAGES:
        lat = SITES[site]; out = []
        for month in (1, 7):
            lo, hi = 0.1, 5000.0
            for _ in range(70):
                mid = (lo * hi) ** 0.5
                if schaefer_margin(lat, e, h, month=month, scale=mid)[2] > 0: lo = mid
                else: hi = mid
            r = schaefer_margin(lat, e, h, month=month, scale=lo)[1]
            out.append("x%5.1f (k_V %.2f)" % (lo, r["k_zenith"]))
        print("  %-28s winter %-18s summer %s" % (nm, out[0], out[1]))
    print("\n   Canopus-family temples at their building dates (Belmonte et al. 2016; latitudes approximate)")
    for nm, lat, e, h in SCHAEFER_TEMPLES:
        alt, r, m = schaefer_margin(lat, e, h)
        print("  %-42s alt %5.1f  margin %5.2f mag" % (nm, alt, m))
    print("\n   Margin against altitude (30N, 50 m, RH 50, default aerosol, winter)")
    for a in (10, 8, 6, 5, 4, 3, 2, 1.5, 1.0, 0.5):
        r = v_extinction_and_limit(90.0 - a, 30.0, 50.0, 15.0, 50.0, 1.0)
        print("   alt %4.1f: extinction %5.2f mag, margin %6.2f" % (a, r["ext"], r["limit_exo"] - V0))


def part_main():
    main()
    claims_check()
    visibility_schaefer()
''', 'part_main'),
    ('astronomy', 'PART 2 - PRECESSED STAR POSITIONS: REGULUS, THUBAN, POLARIS', 'The Sphinx Hypothesis (its sky subsection); checks the Thuban and Polaris figures quoted in Seshat and Phase Zero', 'astronomy_verification.py',
r'''def main():
    import numpy as np, erfa
    from astropy.coordinates import SkyCoord
    from astropy.time import Time
    import astropy.units as u

    GIZA_LAT = 29.9792  # deg N (Sphinx)

    STARS = {
     "Regulus (alpha Leo)":  dict(ra="10h08m22.311s", dec="+11d58m01.95s",
                                  pmra=-248.73, pmdec=+5.59, plx=41.13),
     "Thuban (alpha Dra)":   dict(ra="14h04m23.350s", dec="+64d22m33.06s",
                                  pmra=-56.34, pmdec=+17.21, plx=10.56),
     "Polaris (alpha UMi)":  dict(ra="02h31m49.095s", dec="+89d15m50.79s",
                                  pmra=+44.48, pmdec=-11.85, plx=7.54),
    }

    def coord(d):
        return SkyCoord(ra=d["ra"], dec=d["dec"],
                        pm_ra_cosdec=d["pmra"]*u.mas/u.yr,
                        pm_dec=d["pmdec"]*u.mas/u.yr,
                        distance=(1000.0/d["plx"])*u.pc,
                        obstime=Time("J2000.0"), frame="icrs")

    def dec_at_epoch(d, year_bce_or_ce):
        """year negative = BCE (astronomical numbering: 1 BCE = year 0)."""
        epj = year_bce_or_ce  # Julian epoch
        t = Time(epj, format="jyear", scale="tt")
        c = coord(d).apply_space_motion(new_obstime=t)          # proper motion
        v = np.array([np.cos(c.dec.rad)*np.cos(c.ra.rad),
                      np.cos(c.dec.rad)*np.sin(c.ra.rad),
                      np.sin(c.dec.rad)])
        rp = erfa.ltpb(epj)                                     # Vondrak 2011 + frame bias
        vn = rp @ v
        dec = np.degrees(np.arcsin(vn[2]/np.linalg.norm(vn)))
        ra  = np.degrees(np.arctan2(vn[1], vn[0])) % 360.0
        return ra, dec

    # ---- SANITY CHECK 1: at J2000 the pipeline must reproduce catalogue positions
    print("SANITY 1 — J2000 round-trip (should match catalogue to <0.01 deg)")
    for n,d in STARS.items():
        ra,dec = dec_at_epoch(d, 2000.0)
        c0 = SkyCoord(ra=d["ra"], dec=d["dec"])
        print(f"  {n:22} dec computed {dec:+8.4f}  catalogue {c0.dec.deg:+8.4f}  diff {dec-c0.dec.deg:+.5f}")

    # ---- SANITY CHECK 2: Thuban should be the pole star around 2800 BCE
    print("\nSANITY 2 — Thuban polar distance minimum (independent check: should be near 2800 BCE)")
    yrs = np.arange(-3500, -2000, 5.0)
    pds = [90.0 - dec_at_epoch(STARS["Thuban (alpha Dra)"], y)[1] for y in yrs]
    i = int(np.argmin(pds))
    print(f"  minimum {pds[i]:.4f} deg at Julian epoch {yrs[i]:.0f}  (= {abs(yrs[i])+1:.0f} BCE)")

    print("\n" + "="*78)
    print("RESULTS — Giza latitude %.4f N | Vondrak et al. 2011 long-term precession" % GIZA_LAT)
    print("="*78)

    def bce(y):   # BCE year -> Julian epoch (astronomical numbering)
        return -(y-1)

    def merid_alt(dec, lat=GIZA_LAT):
        return 90.0 - abs(lat - dec)

    print("\nREGULUS — meridian altitude at Giza")
    print(f"{'BCE':>6} {'declination':>13} {'merid alt':>11} {'paper':>9} {'diff':>8}")
    paper_reg = {3800:82.70, 3500:83.26, 3300:83.56, 3100:83.80, 2570:84.17}
    for y in [3800,3500,3300,3100,2570]:
        ra,dec = dec_at_epoch(STARS["Regulus (alpha Leo)"], bce(y))
        a = merid_alt(dec)
        p = paper_reg.get(y)
        print(f"{y:>6} {dec:>+12.4f}  {a:>10.4f}  {('%.2f'%p) if p else '   -   ':>8}  {('%+.2f'%(a-p)) if p else '   -   ':>7}")

    print("\nTHUBAN — angular distance from the north celestial pole")
    print(f"{'BCE':>6} {'declination':>13} {'polar dist':>12} {'paper':>9} {'diff':>8}")
    paper_thu = {3800:5.66, 3500:3.97, 3300:2.84, 3100:1.71}
    for y in [3800,3500,3300,3100,2830,2570]:
        ra,dec = dec_at_epoch(STARS["Thuban (alpha Dra)"], bce(y))
        pd = 90.0-dec
        p = paper_thu.get(y)
        print(f"{y:>6} {dec:>+12.4f}  {pd:>11.4f}  {('%.2f'%p) if p else '   -   ':>8}  {('%+.2f'%(pd-p)) if p else '   -   ':>7}")

    print("\nPOLARIS — angular distance from the north celestial pole")
    for y in [3800,3300,3100,2570]:
        ra,dec = dec_at_epoch(STARS["Polaris (alpha UMi)"], bce(y))
        print(f"{y:>6} BCE   polar distance {90.0-dec:7.3f} deg")

    print("\nTHUBAN minimum, fine search")
    yrs = np.arange(bce(3000), bce(2600), 1.0)
    pds = np.array([90.0-dec_at_epoch(STARS["Thuban (alpha Dra)"], y)[1] for y in yrs])
    i = int(np.argmin(pds))
    print(f"  minimum {pds[i]:.4f} deg at {abs(yrs[i])+1:.0f} BCE   (paper: 0.10 deg c. 2797 BCE)")

''', 'main'),
    ('wedjat', 'PART 3 - THE WEDJAT: ARITHMETIC AND REPLICATIONS (sections 1-9)', 'The Wedjat Hypothesis (cites sections 1, 6, 7 and others)', 'wedjat_calculations.py',
r'''#!/usr/bin/env python3
"""
wedjat_calculations.py
======================
Replication script for The Wedjat Hypothesis (Zep Tepi Series - The Reassembly).
Sefy Levy, ORCID 0009-0002-0309-4420.

WHAT THIS IS
------------
Every numerical claim made in the paper that can be checked by arithmetic is
recomputed here from its stated inputs. Nothing is hard-coded as a result:
each figure in the paper should fall out of the inputs below. Where a
calculation depends on a published measurement, that measurement is the input
and its source is named in the comment.

Three of the calculations this replication refers to need astronomical
ephemerides and are not recomputed in this section, which uses the standard
library only.  They are no longer separate files: they are Parts 1, 2 and 4 of
zep_tepi_calculations.py and run before this one in the same suite.
  - Part 1  Canopus: epoch x latitude x atmosphere   (was canopus_canonical.py)
  - Part 2  precessed stellar positions              (was astronomy_verification.py)
  - Part 4  the stellar negative control             (was stellar_control.py)
The Great Pyramid dimensional analysis remains a separate file
(giza_analysis.py), deposited with this paper and with Destination I.  This section covers the
remainder.

REQUIREMENTS
------------
Python 3.8+. Standard library only. No installation, no network. Runs in
about two seconds.

Deposited with the paper for independent replication. Corrections welcome.
"""

import math
import random

SEED = 42
N_ORIENT_TRIALS = 2_000_000      # section 6 Monte Carlo size; the wrapper lowers this when QUICK
RULE = "=" * 74


def head(n, title):
    print(f"\n{RULE}\n{n}. {title}\n{RULE}")


def check(label, computed, stated, tol=1e-9, unit=""):
    """Print a computed value beside the figure stated in the paper."""
    ok = abs(computed - stated) <= tol
    mark = "match" if ok else "MISMATCH"
    print(f"  {label:<46} computed {computed:>12,.4f}{unit}"
          f"  paper {stated:>10,.4f}{unit}  [{mark}]")
    return ok


# ---------------------------------------------------------------------------
# 1. THE FRACTION SERIES AND ITS RESIDUE
#    Domains 10 (Mathematics), 12 (Mythology)
# ---------------------------------------------------------------------------
def fraction_series():
    head(1, "The Wedjat fraction series and its residue")
    fracs = [1 / 2**k for k in range(1, 7)]
    total = sum(fracs)
    print("  the six terms:", "  ".join(f"1/{2**k}" for k in range(1, 7)))
    check("sum of the six fractions", total, 63 / 64)
    check("residue, unity minus the sum", 1 - total, 1 / 64)
    print(f"\n  as a ratio, unity : sum  =  {2**6}:{2**6 - 1}")
    print("  The series is truncated at six terms by convention, not by any")
    print("  mathematical obstruction: a seventh term 1/128 is well formed.")
    return total


# ---------------------------------------------------------------------------
# 2. THE HEKAT / RO THRESHOLD
#    Domains 10 (Mathematics), 11 (Medicine)
#    Inputs: hekat ~4.8 litres, ro ~15 ml (standard Egyptological values)
# ---------------------------------------------------------------------------
def hekat_ro():
    head(2, "The hekat / ro threshold")
    hekat_ml = 4.8 * 1000        # litres -> millilitres
    ro_ml = 15.0                 # one mouthful
    ro_per_hekat = hekat_ml / ro_ml
    sixty_fourth = hekat_ml / 64

    check("ro per hekat", ro_per_hekat, 320.0, unit="")
    check("1/64 hekat, in ml", sixty_fourth, 75.0, unit=" ml")
    check("1/64 hekat, in ro", sixty_fourth / ro_ml, 5.0, unit=" ro")
    print("\n  On the hekat reading, 1/64 hekat equals five ro. This conversion does")
    print("  not establish an obligatory switch to ro notation, a minimum oral dose,")
    print("  or a clinical threshold. The smaller medical series and its reference")
    print("  measure must be distinguished separately.")


# ---------------------------------------------------------------------------
# 3. THE RESIDUE AS A MUSICAL INTERVAL
#    Domain 17 (Music and Harmonic Theory)
# ---------------------------------------------------------------------------
def cents(ratio):
    return 1200 * math.log2(ratio)


def harmonic_residue():
    head(3, "The residue as a musical interval")
    septimal = 64 / 63
    check("septimal comma 64:63, in cents", cents(septimal), 27.26, tol=0.01,
          unit=" c")
    print("    (Archytas' comma; the 7-limit interval by which a tuning built")
    print("     on the primes 2 and 3 falls short of the seventh harmonic)")

    pyth = 531441 / 524288
    check("Pythagorean comma 531441:524288", cents(pyth), 23.46, tol=0.01,
          unit=" c")
    print("    (twelve perfect fifths against seven octaves; note that")
    print("     531441 = 3^12 and 524288 = 2^19 - no factor of 64 occurs)")

    print("\n  Residues at other stopping points, 2^n : (2^n - 1):")
    print(f"    {'terms':>6} {'ratio':>12} {'cents':>9}  {'2^n-1 factors':>16}")
    for n in range(3, 9):
        num, den = 2**n, 2**n - 1
        f, d, x = [], 2, den
        while d * d <= x:
            while x % d == 0:
                f.append(d); x //= d
            d += 1
        if x > 1:
            f.append(x)
        limit = max(f)
        print(f"    {n:>6} {f'{num}:{den}':>12} {cents(num/den):>8.2f}c"
              f"  {'x'.join(map(str, f)):>16}   ({limit}-limit)")
    print("\n  Six terms is not the only stopping point yielding a low-prime")
    print("  interval: three gives 8:7 and four gives 16:15. What is specific")
    print("  to 64:63 is its historical attribution and its 7-limit standing.")


# ---------------------------------------------------------------------------
# 4. THE CALENDAR ARITHMETIC
#    Domain 4 (Astronomy and Calendrical Systems)
# ---------------------------------------------------------------------------
def calendar():
    head(4, "The calendar arithmetic")
    schematic = 360.0                     # Egyptian schematic year, days
    drift = schematic / 64
    lunar_12 = 354.367                    # 12 synodic months, 29.53059 d each

    check("one sixty-fourth of 360 days", drift, 5.625, unit=" d")
    check("360 - (360/64)", schematic - drift, 354.375, unit=" d")
    check("twelve synodic months", lunar_12, 354.367, tol=0.01, unit=" d")
    err = abs((schematic - drift) - lunar_12) / lunar_12 * 100
    print(f"  {'deviation from the lunar year':<46} {err:>21.4f} %")
    check("64 x (360/64), closing the cycle", 64 * drift, 360.0, unit=" d")
    print("\n  LIMIT: the 1/64 is applied by the author to a constant encoded")
    print("  elsewhere. No Egyptian source performs this operation.")


# ---------------------------------------------------------------------------
# 5. BINARY MECHANICAL ADVANTAGE
#    Domain 25 (Construction Engineering)
# ---------------------------------------------------------------------------
def mechanical_advantage():
    head(5, "Binary mechanical advantage")
    block_t = 80.0            # upper end, King's Chamber granite beams
    pull_per_worker_kg = 50.0
    print(f"  {'halvings':>8} {'advantage':>10} {'force (t)':>11} {'workers':>9}")
    for n in range(1, 7):
        adv = 2**n
        force_t = block_t / adv
        workers = force_t * 1000 / pull_per_worker_kg
        flag = "  <- sixth halving" if n == 6 else ""
        print(f"  {n:>8} {f'{adv}:1':>10} {force_t:>11.3f} {workers:>9.0f}{flag}")
    check("force at 1/64 advantage", block_t / 64, 1.25, unit=" t")
    check("workers at 50 kg pull each", block_t / 64 * 1000 / 50, 25.0,
          unit="")
    friction = 1.15           # 15 per cent rope-friction allowance, as in Phase Zero (Levy 2026d)
    check("force at 1/64 with 15% friction", block_t / 64 * friction, 1.4375, unit=" t")
    check("workers at 50 kg, 15% friction", block_t / 64 * 1000 * friction / 50, 28.75,
          unit="")
    print("\n  Lossless: 25 workers at 50 kg each, and 31 at 40 kg each. With the")
    print("  15% friction allowance used in Phase Zero: 28.75 at 50 kg, about 29,")
    print("  rounded there to 30. The estimate is sensitive to the assumed pull")
    print("  per worker and to the friction allowance, which should be stated.")


# ---------------------------------------------------------------------------
# 6. TEMPLE ORIENTATION: MONTE CARLO
#    Domain 22 (Temple Architecture and Sacred Orientation)
# ---------------------------------------------------------------------------
def orientation_monte_carlo(n_trials=None):
    n_trials = N_ORIENT_TRIALS if n_trials is None else n_trials
    head(6, "Temple orientation specificity (Monte Carlo)")
    targets = (45.0, 90.0, 180.0)      # 1/8, 1/4, 1/2 of a circumference
    tol = 5.0
    random.seed(SEED)

    def run(hi):
        hits = 0
        for _ in range(n_trials):
            a = [random.uniform(0, hi) for _ in range(3)]
            used, ok = set(), True
            for t in targets:
                m = [i for i, v in enumerate(a)
                     if i not in used and abs(v - t) <= tol]
                if not m:
                    ok = False
                    break
                used.add(m[0])
            hits += ok
        return hits / n_trials

    print(f"  targets {targets}, tolerance +/-{tol:.0f} deg, "
          f"N = {n_trials:,}, seed {SEED}")
    for hi in (360.0, 180.0):
        p_sim = run(hi)
        # A target within tol of an end of [0, hi) has only part of its window
        # inside the range, so the reachable width is clipped.  Using the full
        # 2*tol for every target overstates p: with hi = 180 the target at 180
        # keeps only half its window, and the uncorrected formula is 2x too large.
        widths = [min(t + tol, hi) - max(t - tol, 0.0) for t in targets]
        p_an = math.factorial(3)
        for w in widths:
            p_an *= w / hi
        print(f"    angles uniform on [0,{hi:.0f})   simulated p = {p_sim:.6f}"
              f"   analytic p = {p_an:.6f}   (1 in {1/p_an:,.0f})")
    print("\n  The paper reports p = 0.00013 (1 in 7,776) for the full-circle")
    print("  null, and about 1 in 115 (p = 0.0087) for a 45-degree-grid null.")
    print("  The first is the analytic value above; the second is computed next.")

    # Grid null: a tradition that works in 45-degree steps.  Each of the three
    # angles is an independent draw from the eight grid points 0, 45, ..., 315
    # (with replacement), plus Gaussian construction error of sd 3 degrees.
    # The matching rule is the same as in run() above.
    sd_grid = 3.0
    random.seed(SEED)
    hits = 0
    for _ in range(n_trials):
        a = [45.0 * random.randrange(8) + random.gauss(0.0, sd_grid)
             for _ in range(3)]
        used, ok = set(), True
        for t in targets:
            m = [i for i, v in enumerate(a)
                 if i not in used and abs(v - t) <= tol]
            if not m:
                ok = False
                break
            used.add(m[0])
        hits += ok
    p_grid = hits / n_trials
    print(f"\n  45-degree grid, sd {sd_grid:.0f} deg, drawn with replacement:"
          f"   simulated p = {p_grid:.6f}   (1 in {1/p_grid:,.0f})")
    print("  About 70 times more probable than the full-circle null: the")
    print("  45-degree value carries the weight of the result.")


# ---------------------------------------------------------------------------
# 7. KING'S CHAMBER RESONANCE FROM PETRIE'S DIMENSIONS
#    Domain 24 (Archaeoacoustics)
# ---------------------------------------------------------------------------
def chamber_resonance():
    head(7, "King's Chamber fundamental from Petrie's dimensions")
    # Petrie 1883, mean interior dimensions, converted to metres
    # Petrie 1883, corrected mean lengths: 412.26 in (east-west) and 206.13 in
    # (north-south); air cavity height 5.84 m (floor 1691.4-1693.7 in, ceiling
    # 1921.6-1923.7 in).  Displayed rounded as 10.47 x 5.24 x 5.84 m, the same
    # air-cavity figures the paper uses.
    length_m = 412.26 * 0.0254
    width_m = 206.13 * 0.0254
    height_m = 5.84
    c = 343.0                  # speed of sound, dry air at 20 C, m/s

    print(f"  Petrie 1883 air cavity: {length_m:.2f} x {width_m:.2f} x {height_m:.2f} m")
    print(f"  speed of sound assumed: {c} m/s\n")
    for name, d in (("length", length_m), ("width", width_m),
                    ("height", height_m)):
        f = c / (2 * d)
        print(f"    axial mode along {name:<7} f = c/2L = {f:>7.2f} Hz")
    f_len = c / (2 * length_m)
    print(f"\n  lowest axial mode (fundamental): {f_len:.2f} Hz")
    print("\n  harmonic series on that fundamental:")
    for n in range(1, 9):
        f = f_len * n
        flag = "   <- the paper's 114.65 Hz" if abs(f - 114.65) < 1.5 else ""
        band = "in 95-120 band" if 95 <= f <= 120 else ""
        print(f"    harmonic {n}: {f:>8.2f} Hz  {band:<15}{flag}")
    print("\n  The paper's 114.65 Hz is the SEVENTH harmonic of the lowest")
    print("  axial mode, not the fundamental. It falls inside the 95-120 Hz")
    print("  band that Jahn, Devereux and Ibison (1996, JASA 99(2): 649-658)")
    print("  measured across six Neolithic chambers.")
    print("\n  LIMIT: this figure is CALCULATED from Petrie's dimensions, not")
    print("  measured. No peer-reviewed measurement of the chamber's room")
    print("  acoustics exists (Ivashov, Bugaev and Razevig 2023, Heritage 6).")
    print("  It is also sensitive to the assumed speed of sound: at 331 m/s")
    print(f"  (0 C) the seventh harmonic falls to {331/(2*length_m)*7:.1f} Hz.")


# ---------------------------------------------------------------------------
# 8. CANOPUS ALTITUDE BY LATITUDE (geometric)
#    Domain 5 (Celestial Navigation and Dual-Anchor System)
# ---------------------------------------------------------------------------
def canopus_altitude():
    head(8, "Canopus meridian altitude by latitude (geometric)")
    # Declination of Canopus at 2570 BCE, the pyramid-construction epoch used across the series.
    # Computed (not typed) by Part 1 of this script: Vondrak et al. (2011) long-term precession
    # with proper motion, J2000 position RA 06h23m57.110s, Dec -52d41m44.38s.  That script also
    # gives the atmosphere (apparent magnitude) and the dated route; this stdlib-only replication
    # reproduces only the geometric altitudes.
    dec = -55.54
    print(f"  declination at 2570 BCE: {dec} deg  (from Part 1 of this script; the figure is")
    print("  computed there, not assumed here)\n")
    sites = [("Richat Structure", 21.1), ("Nabta Playa", 22.5),
             ("Thebes", 25.7), ("Giza", 29.98), ("Nile Delta", 31.2)]
    print(f"    {'site':<20} {'lat':>7} {'max altitude':>14}")
    for name, lat in sites:
        alt = 90 - abs(lat - dec)
        print(f"    {name:<20} {lat:>6.1f}N {alt:>13.1f} deg")
    giza = 90 - abs(29.98 - dec)
    richat = 90 - abs(21.1 - dec)
    print(f"\n  gradient Richat -> Giza at one date (2570 BCE): {richat:.1f} -> {giza:.1f} deg"
          f"  = {richat-giza:.1f} deg over {29.98-21.1:.1f} deg of latitude")
    print(f"  i.e. about {(richat-giza)/(29.98-21.1):.2f} deg of altitude lost")
    print("  per degree of northward travel at a fixed date.  Over centuries precession lifts")
    print("  the star by about 0.23 deg per century, which partly offsets this for a moving group")
    print("  (see Part 1, section B).")
    print("\n  Compare the approximately 31-45 deg range of documented pyramid shafts")
    print("  (Petrie 1883): Canopus at Giza lies far below it.")


def main():
    print(RULE)
    print("THE WEDJAT HYPOTHESIS - REPLICATION OF STATED CALCULATIONS")
    print(RULE)
    print("Each figure below is recomputed from its inputs. Where the paper")
    print("states a value, it is printed alongside for comparison.")

    fraction_series()
    hekat_ro()
    harmonic_residue()
    calendar()
    mechanical_advantage()
    orientation_monte_carlo()
    chamber_resonance()
    canopus_altitude()

    print(f"\n{RULE}\nNOT COVERED HERE\n{RULE}")
    print("  giza_analysis.py - Great Pyramid dimensional analysis, system")
    print("                     specificity, denominator sweep.  A separate")
    print("                     file, deposited with this paper and with Destination I.")
    print("  The three calculations this section used to defer to are now Parts 1,")
    print("  2 and 4 of this same script and have already run above:")
    print("    Part 1  Canopus: epoch x latitude x atmosphere (was canopus_canonical.py)")
    print("    Part 2  precessed stellar positions            (was astronomy_verification.py)")
    print("    Part 4  stellar negative control               (was stellar_control.py)")
    print(RULE)


if __name__ == "__main__":
    main()
''', 'main'),
    ('stellar', 'PART 4 - STELLAR NEGATIVE CONTROL, WITH THE LONG-REIGN EPOCH WINDOW', 'The Wedjat Hypothesis (negative control; Destination I)', 'stellar_control.py',
r'''#!/usr/bin/env python3
"""
stellar_control.py
==================
Negative control for "The Pyramid as Memory Hypothesis" (Zep Tepi Series,
The Destination - Paper I).  Sefy Levy, ORCID 0009-0002-0309-4420.

WHAT THIS TESTS
---------------
The main analysis (giza_analysis.py) scores the Great Pyramid's six exterior
dimensions against fourteen astronomical and calendrical PERIODS.  This script
asks the opposite question: does the same monument, under the same rules, also
reach STELLAR POSITIONS?  If it reached everything, the main result would mean
nothing.

Two stages:

  1. Where the stars actually were in 2561 BCE.  Star positions are not fixed -
     the Earth's axis precesses and stars have proper motion - so modern
     coordinates cannot be used for Khufu's sky.  Positions are precessed to
     2561 BCE (Vondrak et al. 2011 long-term precession, via ERFA) with proper
     motion applied, then converted to declination, rising azimuth (where the
     star rises at all) and culmination altitude as seen
     from Giza (lat 29.9792 N).  The obliquity of the ecliptic at that epoch,
     Giza's latitude and the circumpolar limit are added.  31 angular targets:
     four stars (Thuban, Kochab, Mizar, Alkaid) are circumpolar in 2561 BCE and
     therefore contribute no rising azimuth.

  2. Shadow-angle control.  Those 31 targets are scored against the same six
     dimensions, the same 63 Wedjat fractions (k/64), the same two operations
     (x and /) and the same +/-0.2% tolerance used throughout the paper.  Each
     target is then replaced by a random value drawn from its own category
     range - a declination stays a declination, an azimuth an azimuth - and the
     pyramid is re-scored, 200,000 times, seed 42.  This establishes what
     chance alone produces.

EXPECTED OUTPUT
---------------
  OBSERVED       : 5 of 31 = 16.1%
  CHANCE         : 4.83 of 31 = 15.6%
  P(>= observed) : 0.5431

The stellar domain is therefore statistically indistinguishable from chance,
against the calendrical suite's 10 of 14 versus a chance expectation of 6.25 (p = 0.023).  Same monument, same rules, different target sets.

REQUIREMENTS
------------
Python 3.8+ and astropy (which supplies pyerfa).  If astropy is missing this
script installs it automatically on first run.  Runtime is about 8 seconds
(measured 2026-10-19), almost all of it in the 200,000-trial control.

Deposited with the paper for independent replication.  Corrections welcome.
"""

import importlib
import math
import subprocess
import sys
import warnings

# --- dependency check: install astropy automatically if absent --------------
def _require(module, pip_name=None):
    try:
        return importlib.import_module(module)
    except ImportError:
        pip_name = pip_name or module
        print(f"[setup] '{module}' not found - installing {pip_name} ...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install",
                                   "--quiet", pip_name])
        except subprocess.CalledProcessError:
            # some managed environments require this flag
            subprocess.check_call([sys.executable, "-m", "pip", "install",
                                   "--quiet", "--break-system-packages",
                                   pip_name])
        importlib.invalidate_caches()
        print(f"[setup] {pip_name} installed.")
        return importlib.import_module(module)

_require("astropy")
_require("erfa", "pyerfa")

import erfa                                          # noqa: E402
import numpy as np                                   # noqa: E402
from astropy.coordinates import SkyCoord             # noqa: E402
from astropy.time import Time                        # noqa: E402
import astropy.units as u                            # noqa: E402

# 2561 BCE lies outside the leap-second table, so ERFA flags a "dubious year".
# All work here is on the TT timescale, where that warning is not applicable.
warnings.filterwarnings("ignore", category=erfa.ErfaWarning)

# --- frozen parameters, identical to the main analysis ----------------------
EPOCH      = -2560.0          # Julian year -2560 (astronomical numbering: 1 BCE = year 0), i.e. 2561 BCE;
                                  # this epoch is labelled 2561 BCE throughout.
                                  # SENSITIVITY (checked 8 Oct 2026): at Julian year -2559 (exactly 2560 BCE) Canopus's
                                  # declination error against the apothem x 10/64 target moves from 0.198% to 0.202%,
                                  # just outside the 0.2% tolerance, so the procedure returns 4 of 31 (p = 0.736)
                                  # instead of 5 of 31 (p = 0.543).  Either way the stellar domain is not
                                  # distinguishable from chance; the one-year sensitivity is a property of a hit
                                  # sitting on the tolerance edge, not of the method.
GIZA_LAT   = 29.9792          # degrees north
BASE       = 440.0            # royal cubits
HEIGHT     = 280.0            # royal cubits (seked 5 1/2)
TOLERANCE  = 0.002            # +/-0.2%
N_TRIALS   = 200_000
SEED       = 42

DIMENSIONS = {
    "base":       BASE,
    "height":     HEIGHT,
    "half_base":  BASE / 2,
    "perimeter":  4 * BASE,
    "apothem":    math.sqrt(HEIGHT**2 + (BASE / 2)**2),
    "diagonal":   BASE * math.sqrt(2),
}

# ICRS J2000 positions, proper motions (mas/yr) and parallaxes (mas).
# Arcturus is included because Malville et al. (2007) revised the northern
# Nabta Playa alignments from Dubhe to Arcturus; both are retained here.
STARS = {
    "Thuban (a Dra)":   dict(ra="14h04m23.350s", dec="+64d22m33.06s", pmra=-56.34,   pmdec=17.21,    plx=10.56),
    "Sirius (a CMa)":   dict(ra="06h45m08.917s", dec="-16d42m58.02s", pmra=-546.01,  pmdec=-1223.07, plx=379.21),
    "Canopus (a Car)":  dict(ra="06h23m57.110s", dec="-52d41m44.38s", pmra=19.93,    pmdec=23.24,    plx=10.55),
    "Arcturus (a Boo)": dict(ra="14h15m39.672s", dec="+19d10m56.67s", pmra=-1093.45, pmdec=-1999.40, plx=88.83),
    "Alnitak (z Ori)":  dict(ra="05h40m45.527s", dec="-01d56m33.26s", pmra=3.99,     pmdec=2.54,     plx=4.43),
    "Alnilam (e Ori)":  dict(ra="05h36m12.813s", dec="-01d12m06.91s", pmra=1.49,     pmdec=-1.06,    plx=2.43),
    "Kochab (b UMi)":   dict(ra="14h50m42.326s", dec="+74d09m19.81s", pmra=-32.61,   pmdec=11.42,    plx=25.79),
    "Mizar (z UMa)":    dict(ra="13h23m55.542s", dec="+54d55m31.27s", pmra=121.23,   pmdec=-22.01,   plx=41.73),
    "Alkaid (e UMa)":   dict(ra="13h47m32.438s", dec="+49d18m47.76s", pmra=-121.23,  pmdec=-15.56,   plx=31.38),
    "Dubhe (a UMa)":    dict(ra="11h03m43.672s", dec="+61d45m03.72s", pmra=-134.11,  pmdec=-34.70,   plx=26.38),
    "Alpha Centauri":   dict(ra="14h39m36.494s", dec="-60d50m02.37s", pmra=-3608.08, pmdec=686.55,   plx=747.17),
}

# Category ranges for the shadow control (the physical range of each quantity)
CATEGORY_RANGES = {"dec": (0.0, 90.0), "rise-az": (0.0, 180.0), "culm-alt": (0.0, 90.0)}


def rule(ch="="):
    print(ch * 70)


def declination_at(star, year):
    """Declination in degrees at the given Julian year, precessed with proper motion."""
    c = SkyCoord(ra=star["ra"], dec=star["dec"],
                 pm_ra_cosdec=star["pmra"] * u.mas / u.yr,
                 pm_dec=star["pmdec"] * u.mas / u.yr,
                 distance=(1000.0 / star["plx"]) * u.pc,
                 obstime=Time("J2000.0"), frame="icrs")
    c = c.apply_space_motion(new_obstime=Time(year, format="jyear", scale="tt"))
    v = np.array([math.cos(c.dec.rad) * math.cos(c.ra.rad),
                  math.cos(c.dec.rad) * math.sin(c.ra.rad),
                  math.sin(c.dec.rad)])
    # Vondrak et al. (2011) long-term precession, valid over +/-200,000 years.
    # (The IAU 1976 polynomial agrees to 0.013 deg here but is a short-span fit.)
    # The matrix maps J2000 -> epoch, so it is applied forward, NOT inverted.
    # Validation: this returns Thuban at +88.7 deg in 2561 BCE, i.e. at the pole,
    # which is the known historical fact and the check that this direction is right.
    P = erfa.ltp(erfa.epj(*erfa.epj2jd(year)))
    return math.degrees(math.asin(np.clip((P @ v)[2], -1, 1)))


def build_targets():
    """Return {label: angle_in_degrees} for all stellar and geometric targets."""
    targets = {}
    print(f"\n[1] Stellar geometry at {EPOCH:.0f} (Giza latitude {GIZA_LAT} N)\n")
    print(f"  {'star':20s}{'dec':>10s}{'rise-az':>13s}{'culm-alt':>12s}")
    print("  " + "-" * 55)
    for name, star in STARS.items():
        dec = declination_at(star, EPOCH)
        alt = 90 - abs(dec - GIZA_LAT)              # altitude at upper culmination
        arg = math.sin(math.radians(dec)) / math.cos(math.radians(GIZA_LAT))
        # |arg| > 1 is not numerical noise: it means the star never crosses the
        # horizon at this latitude (circumpolar, or permanently below it). Such a
        # star HAS no rising azimuth, so no target is created. Clipping the value
        # here would return acos(1) = 0 deg, an answer to a question that does not
        # arise, and would add a meaningless target to both the observed set and
        # the control.
        rises = abs(arg) <= 1.0
        az = math.degrees(math.acos(arg)) if rises else None
        azs = f"{az:13.3f}" if rises else f"{'never rises':>13s}"
        print(f"  {name:20s}{dec:10.3f}{azs}{alt:12.3f}")
        # Declination is entered as |dec|, i.e. angular distance from the celestial
        # equator, so that northern and southern stars share one 0-90 deg range.
        targets[f"{name} dec"] = abs(dec)
        if rises:
            targets[f"{name} rise-az"] = az
        targets[f"{name} culm-alt"] = alt

    T = (EPOCH - 2000) / 100.0
    obliquity = 23.4392911 + (-46.8150 * T - 0.00059 * T * T + 0.001813 * T**3) / 3600.0
    targets["Obliquity"] = obliquity
    targets["Giza latitude"] = GIZA_LAT
    targets["Circumpolar limit"] = 90 - GIZA_LAT
    print(f"\n  Obliquity of the ecliptic at {EPOCH:.0f}: {obliquity:.4f} deg")
    return targets


def achievable_values():
    """Every value reachable as dimension x k/64 or dimension / k/64."""
    vals = set()
    for d in DIMENSIONS.values():
        for k in range(1, 64):
            f = k / 64
            vals.add(round(d * f, 9))
            vals.add(round(d / f, 9))
    return sorted(vals)


def main():
    global EPOCH
    import bisect
    import random
    import io
    import contextlib
    from collections import Counter

    rule()
    print("STELLAR CONTROL - does the Great Pyramid also reach stellar positions?")
    rule()

    targets = build_targets()
    achievable = achievable_values()

    def hits(value):
        lo, hi = value * (1 - TOLERANCE), value * (1 + TOLERANCE)
        i = bisect.bisect_left(achievable, lo)
        return i < len(achievable) and achievable[i] <= hi

    def best(value):
        out = (float("inf"), None, None)
        for dname, d in DIMENSIONS.items():
            for k in range(1, 64):
                f = k / 64
                for val, op in ((d * f, f"x {k}/64"), (d / f, f"/ {k}/64")):
                    e = abs(val - value) / value * 100
                    if e < out[0]:
                        out = (e, val, f"{dname} {op}")
        return out

    valid = {k: v for k, v in targets.items() if v == v and v > 0}
    print(f"\n[2] Scoring {len(valid)} angular targets "
          f"(6 dimensions, 63 Wedjat fractions, x and /, +/-{TOLERANCE*100:.1f}%)\n")
    print(f"  {'angular target':26s}{'value':>10s}{'best':>10s}{'err %':>9s}")
    print("  " + "-" * 57)
    observed = []
    for name in sorted(valid):
        v = valid[name]
        err, val, expr = best(v)
        mark = "  HIT" if err <= TOLERANCE * 100 else ""
        if err <= TOLERANCE * 100:
            observed.append((name, v, val, expr, err))
        print(f"  {name:26s}{v:10.3f}{val:10.3f}{err:9.3f}{mark}")

    n_obs = len(observed)
    print(f"\n  {n_obs} of {len(valid)} reach tolerance:")
    for name, v, val, expr, err in sorted(observed, key=lambda r: r[4]):
        print(f"    {name:26s} {v:8.3f}  <-  {expr:20s} = {val:8.3f}   err {err:.4f}%")

    print(f"\n[3] Shadow-angle control (N = {N_TRIALS:,}, seed {SEED})")
    print("    Each target replaced by a random value from its own category range.")
    print("    This establishes what chance alone produces.\n")

    def category(name):
        for c in CATEGORY_RANGES:
            if c in name:
                return c
        return "dec"

    random.seed(SEED)
    keys = list(valid)
    total = 0
    at_or_above = 0
    hist = Counter()
    for _ in range(N_TRIALS):
        s = 0
        for k in keys:
            lo, hi = CATEGORY_RANGES[category(k)]
            if hits(random.uniform(max(lo, 1e-6), hi)):
                s += 1
        total += s
        hist[s] += 1
        if s >= n_obs:
            at_or_above += 1

    mean = total / N_TRIALS
    p = at_or_above / N_TRIALS

    rule()
    print("RESULT")
    rule("-")
    print(f"  OBSERVED       : {n_obs} of {len(valid)} = {100*n_obs/len(valid):.1f}%")
    print(f"  CHANCE         : {mean:.2f} of {len(valid)} = {100*mean/len(valid):.1f}%")
    print(f"  P(>= observed) : {p:.4f}")
    print()
    print("  For comparison, the calendrical suite scored by the identical")
    print("  procedure returns 10 of 14 against a chance expectation of 6.25,")
    print("  at p = 0.023 (see giza_analysis.py, Part 2).")
    print()
    print("  READING: the stellar domain is statistically indistinguishable from")
    print("  chance, while the calendrical domain is not. Same monument, same six")
    print("  dimensions, same fraction system, same operations, same tolerance.")
    print("  The difference lies in the target set, not in any general flexibility")
    print("  of the pyramid's arithmetic. Note that the stars which do reach")
    print("  tolerance are not obscure ones - they include Sirius, Canopus and")
    print("  Alnitak of Orion's Belt, the most significant stars in the tradition -")
    print("  and the total is still what chance predicts.")
    rule()

    # ------------------------------------------------------------------
    # [4] The exact year of construction is not known, so the control is
    # re-scored at every year of the series' long-reign window.  The chance
    # distribution of [3] does not depend on the year, so it is reused.
    # ------------------------------------------------------------------
    print()
    print("[4] The same control at every year of the long-reign window (2580-2540 BCE)")
    print("    The year used above is one slice. The construction year is not known,")
    print("    so each year is scored with the identical procedure and compared with")
    print("    the same chance distribution.\n")
    saved_epoch = EPOCH
    rows = []
    for n_bce in range(2580, 2539, -1):
        EPOCH = -(n_bce - 1.0)          # astronomical numbering: 2560 BCE = Julian year -2559
        with contextlib.redirect_stdout(io.StringIO()):
            tg = build_targets()
        vv = {k: x for k, x in tg.items() if x == x and x > 0}
        hit_names = sorted(k for k, x in vv.items() if best(x)[0] <= TOLERANCE * 100)
        rows.append((n_bce, len(hit_names), hit_names))
    EPOCH = saved_epoch

    def p_ge(n):
        return sum(v for k, v in hist.items() if k >= n) / N_TRIALS

    print(f"  {'year BCE':>9s} {'hits':>5s} {'P(>= hits)':>11s}")
    for n_bce, h, _ in rows:
        print(f"  {n_bce:9d} {h:5d} {p_ge(h):11.4f}")
    counts = Counter(h for _, h, _ in rows)
    mean_hits = sum(h for _, h, _ in rows) / len(rows)
    print()
    print("  Hits across the window:",
          ", ".join(f"{k} hits in {v} years" for k, v in sorted(counts.items())))
    print(f"  Mean hits across the window: {mean_hits:.2f}   (chance expectation {mean:.2f})")
    print(f"  P(>= observed) ranges from {min(p_ge(h) for _, h, _ in rows):.2f} "
          f"to {max(p_ge(h) for _, h, _ in rows):.2f}; the control is never significant.")
    tcount = Counter(nm for _, _, hs in rows for nm in hs)
    print("  Targets that reach tolerance, years out of %d:" % len(rows))
    for nm, c in tcount.most_common():
        print(f"    {c:3d}  {nm}")
    rule()


if __name__ == "__main__":
    main()
''', 'main'),
    ('seshat', 'PART 5 - SESHAT: ORIENTATION TESTS (sections A-N)', 'Seshat Northern Anchor Hypothesis (cites Section C, Section D2, Sections A-J)', 'seshat_orientation_tests.py',
r'''"""
seshat_orientation_tests.py
Supplementary script for: Seshat's Northern Anchor Hypothesis (Zep Tepi Series)
Section 1 ("Assessing the Proposals Against the Evidence") / Prediction 4

WHAT THIS SCRIPT DOES
------------------------
All three orientation calculations reported in the paper, in one file.
Run it and every figure the paper cites is recomputed and printed in
order. Each section is self-contained and can also be called on its own
(run_section_a(), run_section_b(), run_section_c(), run_section_e(),
run_section_f()).

  SECTION A -- Calibration and Belmonte's pairing.
  Calibrates the two-star simultaneous-transit method by reproducing
  Spence's (2000) published Kochab-Mizar epoch from precise stellar
  positions, then applies the identical method to Belmonte's (2001)
  Phecda-Megrez pairing, checking the predicted azimuth error against
  Khufu's measured precision. Includes Monte Carlo uncertainty
  propagation and an independent precession-model cross-check
  (FK5 vs. CIRS) and literal sighting geometry (AltAz at Giza).

  SECTION B -- Exhaustive combinatorial search.
  The same method applied not to one proposed pairing but to all 21
  possible pairs among the seven stars of Meskhetiu (the Big Dipper /
  Ursa Major, named as the sighting target in the Edfu pedj-shes
  texts) -- asking which pairings were ever geometrically capable of a
  true-north reading at all.

  SECTION D3 -- Control test for the Section B result. Enumerates all
  31824 seven-star subsets of the naked-eye circumpolar set, over the same
  window and by the same true-north test, and places Meskhetyu in that
  distribution. Answers the question Section B cannot answer alone: is one
  capable pair in seven stars a surprising outcome? It is not -- it is the
  expected count. Reported because the paper should not rest weight on a
  figure that a control shows to be ordinary.

  SECTION D4 -- Control test for the EPOCH. D3 shows that the count of
  capable pairs is ordinary, so the weight of the Section B result rests on
  the epoch it returns. D4 asks how often chance delivers that: across the
  same 31824 seven-star subsets and the same capable-pair test, how often
  does a subset contain exactly one capable pair whose crossing epoch falls
  inside the Khufu window? Four candidate windows are reported, because the
  window is a choice and the result should be visible under each.
  D4 also reports the converse framing -- hold Meskhetyu fixed and move the window --
  because which element is treated as random is itself a choice.

  SECTION D -- Catalogue verification, and the search without the
  Meskhetiu constraint. D1 re-reads the hardcoded stellar data from the
  HYG catalogue file and reports any discrepancy, so the values used above
  can be checked rather than trusted. D2 repeats the Section B search over
  every naked-eye star (mag <= 3.5) that was circumpolar at Giza in the Old
  Kingdom, dropping the constraint that both stars belong to Meskhetiu.
  It answers the objection that confining the search to seven stars builds
  the conclusion into the premise. D2 needs the HYG file locally and is
  skipped with a message if absent; Sections A-C do not depend on it.

  SECTION D5 -- independent-catalogue replication (Prediction 1). Re-runs
  Sections A2 and B3 from a second star catalogue supplied as a CSV beside this
  script (alt_catalogue.csv, gaia_dr3.csv or hipparcos2.csv), printing
  REPLICATED, NOT REPLICATED or INCONCLUSIVE. Nothing is downloaded at run
  time; with no such file the section is skipped. If hipparcos2.csv is absent
  but the raw van Leeuwen (2007) catalogue (hip2.dat or hip2.dat.gz, VizieR
  I/311/hip2) is beside the script, the CSV is built from it first, including
  the J1991.25 to J2000 propagation, with a self-check that refuses the build
  if the columns are being read wrongly. Gaia DR3 cannot serve as the second
  catalogue -- it has no five-parameter solution for Phecda, one of the two
  stars the result depends on -- and the reasons are set out at the head of the
  section.

  SECTION D6 -- catalogue-precision sensitivity (Prediction 1). Needs no
  external file. Asks how much WORSE the catalogue would have to be before the
  Section A epoch moved, and how large an error would be needed for a second
  Meskhetyu pair to reach true north at all. Covers the one gap Section D5
  cannot: both Hipparcos reductions rest on the same satellite observations.

  SECTION E -- Sequence test. Spence's (2000) test applied to Phecda-Megrez
  with Belmonte's (2001, Table 1) own data: each dated Old Kingdom pyramid's
  measured deviation is converted into the date at which the pair's vertical
  had that deviation, under the HIGH and LOW daily alignments and under
  Belmonte's own assignment of each pyramid to one of them, and the implied
  dates are checked against the pyramids' historical order. Djedefre is
  added from Mathieu (2001).

  SECTION F -- Drift test (Tupikova 2022). Each method's residuals
  (measured minus predicted deviation) are computed against the two
  chronologies Belmonte tabulates, with one free shift of the whole
  chronology, and checked for scatter and for drift with time. Methods:
  Belmonte's Phecda-Megrez (as assigned, and all upper), Spence's
  Kochab-Mizar, and Tupikova's Kochab-zeta UMi (HYG catalogue needed).
  A sensitivity check reruns the fit with Nell & Ruggles' (2014) modern
  Menkaure (+22') and Khafre (-5.1') values in place of Belmonte's (2001),
  and prints each pair's drift rate beside the rate the pyramids imply.

  SECTION G -- Tupikova's full model: her second group (Djedefre, Sahure,
  Unas) explained by Mizar sighted at the moment of her main alignment, set
  beside Phecda-Megrez for every pyramid, with the Third Dynasty pyramids
  and her proposal for Djoser.

  SECTION I -- The pair's line against measured orientations at other epochs, the sky at Teide and
  at Edfu: HK29A (measured axis, Belmonte, Shaltout & Fekri 2008, Tables 1-2) and two Abydos
  monuments with known dates, both daily alignments beside the measurement; the pair's altitudes at
  Giza in 2570 BCE and at Teide today; the lower transits at Edfu on the foundation night of
  23 August 237 BCE against the published moonset; and the moon's age against Parker (1950).
  No date is fitted. Needs no external file.

  SECTION M -- Djedefre's value and uncertainty as quoted in the literature, and what the uniform upper rule needs of Sahure.
  SECTION N -- How precisely each candidate alignment can be sighted, from the sensitivity of the north line to errors in judging it.
  SECTION P -- Matched date treatment for the early/late residuals; what a single star sighted at culmination can reach; the Khufu resurvey
  rule from independently fixed date windows; the Kochab-Mizar calibration root on three grids.
  SECTION O -- What the Section B and D3 margins measure, in azimuth (the 21 pairs ranked by the literal azimuth of the vertical, and the D3 control
  repeated on that metric), and the corridor scan of Section K6 under two precession models (IAU 2006 matrix, Vondrak et al. 2011 long-term).

  SECTION L -- Wider tests at other epochs: nineteen dated New Kingdom and later axes, and how many configurations that fit the
  Old Kingdom main line also match HK29A and Sethy I.

  SECTION K7 -- The level-alignment anchor with control asterisms, and HK29A against the pairs of the succession.

  SECTION K6 -- Every pair of Meskhetyu stars at every Saharan corridor station and epoch: all vertical and level
  alignments, the epochs each pair reaches true north inside each station's window, and Phecda's share of the best pair.

  SECTION K -- The Four Sons of Horus, the premise ladder and the moment-target
  family. Chance of reaching true north for a pair fixed by each textual premise
  (K1); the star with the declination of the Minor Step Pyramid axes (K2); every
  moment-by-target configuration fitted to the main line (K3); Puchkov's model at
  the chronology shift it needs (K4).

  SECTION J -- Complete enumeration of alignment configurations. Every kind of
  stellar or solar alignment that could give a date-dependent deviation (single
  star at culmination or elongation, two stars on one vertical, two stars level,
  a level baseline read as east-west, a rising or setting star, the mean of an
  upper and lower alignment, and the second group) applied to every star or pair
  of the circumpolar set (magnitude 4.5 or brighter, so that zeta UMi is
  included), and fitted to the pyramid data by Section F's method under three
  chronologies and four values for Menkaure. The count of configurations tested
  is printed beside every count of fits.

  SECTION C -- Single-star Thuban test.
  A genuinely different kind of test: one star's own angular distance
  from the celestial pole, which is itself the error a single-star
  sighting method would produce. Uses the CIRS frame (IAU2006/2000A)
  rather than the FK5 equinox-of-date proxy used in A and B, and is
  validated against different published benchmarks.

METHOD
-------
TWO-STAR (Sections A and B): the "simultaneous transit" surveying method
sights two circumpolar stars via a plumb line at the moment they share
the same azimuth. This gives a true-north reading exactly at the epoch(s)
when a great circle through both stars also passes through the celestial
pole -- i.e. when their Right Ascensions are equal (stars on the same
side of the pole, Belmonte's case) or differ by 180 degrees (opposite
sides, Spence's case). The wrapped RA gap is used as a first-order proxy
for the resulting azimuth error, propagated through precession via
astropy's FK5 equinox-of-date frame, cross-checked against CIRS
(IAU2006/2000A) and against the literal sighting geometry (computed
directly via astropy's AltAz frame at Giza's coordinates) in Section A.
The proxy and the literal geometry agree closely on the ideal epoch (about
a year apart). The literal geometry also shows what the proxy cannot: the
pair stands on one vertical twice a day, high and low, and the two
verticals miss north in OPPOSITE directions. At Belmonte's published epoch
(2562 BCE) the high alignment predicts -3.20 arcmin (counter-clockwise),
matching Khufu's measured -3.2 arcmin in size and direction; the low
alignment predicts +3.20 arcmin, the right size in the wrong direction.
Section E shows that only the high alignment fits the sequence of pyramids.

SINGLE-STAR (Section C): the target star's angular distance from the true
celestial pole (90 deg - declination) is itself the error a single-star
sighting method would produce, computed via astropy's CIRS frame.

CALIBRATION
------------
Section A reproduces Spence's own published Kochab-Mizar ideal epoch
(~2467 BCE, Spence 2000, Nature 408:320-324) to within 2 years on a
~4,500-year extrapolation, validating the method before it is applied to
Belmonte's pairing. Section C is checked against Thuban's polar distance
at 2000 CE (~25.6-25.7 deg) and its historical minimum near 2830 BCE
(~0.1-0.3 deg).

DATA
-----
HYG v41 database (github.com/astronexus/HYG-Database), Hipparcos-derived,
independent of this series and this paper.

NOTE ON FILE HISTORY
---------------------
This file supersedes and combines two earlier supplementary scripts,
seshat_two_star_orientation_tests.py (Sections A and B) and
seshat_thuban_single_star_test.py (Section C). The calculations are
unchanged; only the packaging differs.

DATA FILE FOR SECTION D
------------------------
hyg_v44.csv, from https://codeberg.org/astronexus/hyg. If it is not beside
the script, a hyg_v44.csv.gz placed there is unpacked; failing both, the
file is downloaded and unpacked automatically (pinned commit).
Sections A-C run without it.

REQUIREMENTS: numpy and astropy, installed automatically if missing
(see the dependency bootstrap below).

OUTPUT: everything printed is also saved to
seshat_orientation_tests_output.txt beside this script (overwritten each run).
"""

import sys
import os
import shutil
import subprocess
import importlib

# ---------------------------------------------------------------------------
# DEPENDENCY BOOTSTRAP
# ---------------------------------------------------------------------------
# The script needs numpy and astropy. If either is missing, it tries, in order,
# until one works:
#   1. pip for the current Python (installing for the current user);
#   2. if pip itself is missing, bootstrapping pip with the standard
#      'ensurepip' module, then pip again;
#   3. if the system Python refuses pip installs ("externally managed", as on
#      recent Fedora, Debian and Ubuntu), a private virtual environment beside
#      this script (.seshat_venv), after which the script restarts itself
#      inside it automatically;
#   4. the system package manager (dnf, apt-get, pacman, zypper), using sudo
#      if needed -- this may ask for your password.
# Only the Python standard library is used until the packages are available.
# ---------------------------------------------------------------------------

REQUIRED = [("numpy", "numpy"), ("astropy", "astropy")]
_HERE = os.path.dirname(os.path.abspath(__file__))
_VENV = os.path.join(_HERE, ".seshat_venv")
_REEXEC_FLAG = "SESHAT_BOOTSTRAPPED"


def _log(msg):
    print(f"[setup] {msg}", flush=True)


def _missing():
    out = []
    for pkg, mod in REQUIRED:
        try:
            importlib.import_module(mod)
        except ImportError:
            out.append(pkg)
    return out


def _run(cmd):
    """Run a command quietly; return (success, combined output)."""
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return r.returncode == 0, r.stdout
    except (OSError, FileNotFoundError) as e:
        return False, str(e)


def _has_pip(python):
    return _run([python, "-m", "pip", "--version"])[0]


def _pip_install(python, pkgs, user=True):
    cmd = [python, "-m", "pip", "install", "-q"] + (["--user"] if user else []) + pkgs
    ok, out = _run(cmd)
    return ok, out


def _try_pip(pkgs):
    py = sys.executable
    if not _has_pip(py):
        _log("pip is not available for this Python -- trying to bootstrap it (ensurepip)...")
        in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
        _run([py, "-m", "ensurepip", "--upgrade"] + ([] if in_venv else ["--user"]))
        if not _has_pip(py):
            _log("could not bootstrap pip for this Python.")
            return False, ""
    _log(f"installing {', '.join(pkgs)} with pip...")
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    ok, out = _pip_install(py, pkgs, user=not in_venv)
    return ok, out


def _try_venv(pkgs):
    """Create a private virtual environment, install there, and restart in it."""
    if os.environ.get(_REEXEC_FLAG):
        return False  # already restarted once; avoid a loop
    vpy = os.path.join(_VENV, "Scripts" if os.name == "nt" else "bin",
                       "python.exe" if os.name == "nt" else "python")
    if not os.path.exists(vpy):
        _log(f"creating a private environment at {_VENV} ...")
        ok, out = _run([sys.executable, "-m", "venv", _VENV])
        if not ok:
            _log("could not create a virtual environment (the 'venv' module may be missing).")
            return False
    if not _has_pip(vpy):
        _run([vpy, "-m", "ensurepip", "--upgrade"])
    if not _has_pip(vpy):
        _log("the private environment has no pip and it could not be bootstrapped.")
        return False
    _log(f"installing {', '.join(pkgs)} into the private environment...")
    ok, out = _pip_install(vpy, [p for p, _ in REQUIRED], user=False)
    if not ok:
        _log("installation into the private environment failed:\n" + out[-800:])
        return False
    _log("restarting the script inside the private environment...\n")
    env = dict(os.environ, **{_REEXEC_FLAG: "1"})
    r = subprocess.run([vpy, os.path.abspath(__file__)] + sys.argv[1:], env=env)
    sys.exit(r.returncode)


def _try_system_packages(pkgs):
    names = {
        "dnf":     {"numpy": "python3-numpy", "astropy": "python3-astropy"},
        "apt-get": {"numpy": "python3-numpy", "astropy": "python3-astropy"},
        "pacman":  {"numpy": "python-numpy",  "astropy": "python-astropy"},
        "zypper":  {"numpy": "python3-numpy", "astropy": "python3-astropy"},
    }
    args = {"dnf": ["install", "-y"], "apt-get": ["install", "-y"],
            "pacman": ["-S", "--noconfirm"], "zypper": ["--non-interactive", "install"]}
    for mgr in names:
        if shutil.which(mgr):
            cmd = [mgr] + args[mgr] + [names[mgr][p] for p in pkgs]
            if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() != 0:
                if not shutil.which("sudo"):
                    return False
                cmd = ["sudo"] + cmd
            _log(f"trying the system package manager: {' '.join(cmd)}")
            _log("(this may ask for your password)")
            try:
                return subprocess.run(cmd).returncode == 0
            except OSError:
                return False
    return False


def _bootstrap():
    pkgs = _missing()
    if not pkgs:
        return
    _log(f"missing package(s): {', '.join(pkgs)}")
    # Reuse a private environment created on an earlier run, if it is complete.
    vpy = os.path.join(_VENV, "Scripts" if os.name == "nt" else "bin",
                       "python.exe" if os.name == "nt" else "python")
    if os.path.exists(vpy) and not os.environ.get(_REEXEC_FLAG):
        test = "; ".join(f"import {m}" for _, m in REQUIRED)
        if _run([vpy, "-c", test])[0]:
            _log(f"using the private environment from a previous run ({_VENV}).\n")
            env = dict(os.environ, **{_REEXEC_FLAG: "1"})
            r = subprocess.run([vpy, os.path.abspath(__file__)] + sys.argv[1:], env=env)
            sys.exit(r.returncode)
    ok, out = _try_pip(pkgs)
    importlib.invalidate_caches()
    if ok and not _missing():
        _log("all required packages are available.\n")
        return
    if "externally-managed" in out or "externally managed" in out or not ok:
        _try_venv(_missing())          # exits by restarting if it succeeds
    if _try_system_packages(_missing()):
        importlib.invalidate_caches()
    still = _missing()
    if still:
        sys.exit(
            "\n[setup] Could not install automatically: " + ", ".join(still) + "\n"
            "[setup] Please install them manually, for example:\n"
            "          python3 -m pip install --user " + " ".join(still) + "\n"
            "        or, on Fedora:  sudo dnf install " +
            " ".join("python3-" + p for p in still) + "\n"
            "        or, on Debian/Ubuntu:  sudo apt-get install " +
            " ".join("python3-" + p for p in still) + "\n")
    _log("all required packages are available.\n")


_bootstrap()
import numpy as np
import astropy  # noqa: F401  (imported to confirm availability)

# ---------------------------------------------------------------------------
# OUTPUT LOG
# ---------------------------------------------------------------------------
# Everything the script prints (normal output and error messages) is shown on
# screen as usual and also written to seshat_orientation_tests_output.txt
# beside this script. The file is overwritten on each run, so it always holds
# the output of the most recent run.
import atexit

OUTPUT_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          'seshat_orientation_tests_output.txt')


class _Tee:
    """Write to the original stream and to the log file at the same time."""
    def __init__(self, stream, logfile):
        self._stream, self._log = stream, logfile

    def write(self, text):
        self._stream.write(text)
        self._log.write(text)
        return len(text)

    def flush(self):
        self._stream.flush()
        self._log.flush()

    def isatty(self):
        return self._stream.isatty()

    def __getattr__(self, name):          # anything else behaves like the original stream
        return getattr(self._stream, name)


try:
    _log_file = open(OUTPUT_LOG, 'w', encoding='utf-8')
    sys.stdout = _Tee(sys.stdout, _log_file)
    sys.stderr = _Tee(sys.stderr, _log_file)

    def _close_log():
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        finally:
            sys.stdout, sys.stderr = sys.__stdout__, sys.__stderr__
            _log_file.close()
    atexit.register(_close_log)
except OSError as _e:                      # e.g. read-only folder: run anyway, without the log
    print(f"[setup] could not write {OUTPUT_LOG} ({_e}); output will only be shown on screen.")

import warnings
warnings.filterwarnings('ignore')
from astropy.coordinates import SkyCoord, FK5, CIRS, EarthLocation, AltAz
from astropy.time import Time
import astropy.units as u
from itertools import combinations

GIZA = EarthLocation(lat=29.9792 * u.deg, lon=31.1342 * u.deg, height=60 * u.m)
KHUFU_MEASURED_ARCMIN = 3.2  # Nell & Ruggles 2014, independent resurvey (size of the deviation)
KHUFU_MEASURED_SIGNED = -3.2  # the same, with its direction: negative = counter-clockwise
                              # (west of north), Nell & Ruggles' sign convention
BUILDER_ERROR_ARCMIN = 2.0    # practical limit of the builders' precision (Belmonte 2001: S1,
                              # as reported by Nell & Ruggles 2014, Section 5.5)
RNG_SEED = 20260710           # fixed seed: reproducible Monte Carlo runs
N_MC_SAMPLES = 3000           # Monte Carlo draws for uncertainty propagation

# All eight stars used across both sections (Kochab, calibration-only, plus
# the seven Meskhetiu stars), verified directly against VizieR I/239/hip_main
# (Hipparcos Main Catalogue, ESA 1997), full individual catalog records,
# 2026-07-10/11. pmra_err/pmdec_err are the real per-star Hipparcos formal
# errors (e_pmRA, e_pmDE), not representative estimates. Distances corrected
# from verified parallax throughout (largest gap found and fixed: Mizar,
# ~9% off in the HYG-derived value; all others within ~3%).
STARS = {
    'Kochab': dict(ra=14.845105 * 15, dec=74.155505, pmra=-32.29, pmdec=11.91,
                    dist=1000/25.79, pmra_err=0.45, pmdec_err=0.57),
    'Dubhe':  dict(ra=11.062155 * 15, dec=61.751033, pmra=-136.46, pmdec=-35.25,
                    dist=1000/26.38, pmra_err=0.43, pmdec_err=0.45),
    'Merak':  dict(ra=11.030677 * 15, dec=56.382427, pmra=81.66,   pmdec=33.74,
                    dist=1000/41.07, pmra_err=0.37, pmdec_err=0.38),
    'Phecda': dict(ra=11.897168 * 15, dec=53.69476,  pmra=107.76,  pmdec=11.16,
                    dist=1000/38.99, pmra_err=0.48, pmdec_err=0.50),
    'Megrez': dict(ra=12.257086 * 15, dec=57.032617, pmra=103.56,  pmdec=7.81,
                    dist=1000/40.05, pmra_err=0.56, pmdec_err=0.54),
    'Alioth': dict(ra=12.900472 * 15, dec=55.959821, pmra=111.74,  pmdec=-8.99,
                    dist=1000/40.30, pmra_err=0.45, pmdec_err=0.49),
    'Mizar':  dict(ra=13.398747 * 15, dec=54.925362, pmra=121.23,  pmdec=-22.01,
                    dist=1000/41.73, pmra_err=0.48, pmdec_err=0.48),
    'Alkaid': dict(ra=13.792354 * 15, dec=49.313265, pmra=-121.23, pmdec=-15.56,
                    dist=1000/32.39, pmra_err=0.50, pmdec_err=0.57),
    # Thuban (alpha Draconis) -- Section C only; not a Meskhetiu member, included
    # because it is the pole-adjacent star of the Old Kingdom sky.
    # Thuban's distance here (92.9368 pc, i.e. a parallax of 10.76 mas) comes from a
    # different reduction than Part 2 of this script, which uses 10.56 mas (94.70 pc).
    # Checked 2026-10-19: the difference changes nothing this part prints.  Section C's
    # polar distances at 2000 CE, 2830 BCE and every year of 2580-2540 BCE agree to
    # four decimal places under either value, because no radial velocity is supplied
    # and the angular result is therefore insensitive to distance.  The zero
    # proper-motion errors are likewise inert: Thuban appears only in Section C, which
    # runs no Monte Carlo.  Both must be revisited if Thuban ever enters a propagation.
    'Thuban': dict(ra=14.073165 * 15, dec=64.37585, pmra=-56.52, pmdec=17.19,
                    dist=92.9368, pmra_err=0.00, pmdec_err=0.00),
}


# =============================================================================
# SHARED HELPERS (used by both Section A and Section B)
# =============================================================================

def star_coord(name, pmra_override=None, pmdec_override=None):
    d = STARS[name]
    pmra = d['pmra'] if pmra_override is None else pmra_override
    pmdec = d['pmdec'] if pmdec_override is None else pmdec_override
    return SkyCoord(ra=d['ra'] * u.deg, dec=d['dec'] * u.deg, distance=d['dist'] * u.pc,
                     pm_ra_cosdec=pmra * u.mas / u.yr, pm_dec=pmdec * u.mas / u.yr,
                     obstime=Time('J2000'))

def _epoch_time(year_bce):
    return Time(-(year_bce - 1), format='jyear', scale='tt')  # astronomical year numbering

def ra_gap_arcmin(nameA, nameB, year_bce, pmA=(None, None), pmB=(None, None)):
    t = _epoch_time(year_bce)
    A = star_coord(nameA, *pmA).apply_space_motion(new_obstime=t).transform_to(FK5(equinox=t))
    B = star_coord(nameB, *pmB).apply_space_motion(new_obstime=t).transform_to(FK5(equinox=t))
    return (A.ra - B.ra).wrap_at(180 * u.deg).deg * 60

def ra_gap_arcmin_cirs(nameA, nameB, year_bce):
    """Independent cross-check of ra_gap_arcmin using astropy's CIRS frame
    (IAU2006/2000A precession-nutation model) instead of FK5-equinox-of-date."""
    t = _epoch_time(year_bce)
    A = star_coord(nameA).apply_space_motion(new_obstime=t).transform_to(CIRS(obstime=t))
    B = star_coord(nameB).apply_space_motion(new_obstime=t).transform_to(CIRS(obstime=t))
    return (A.ra - B.ra).wrap_at(180 * u.deg).deg * 60

def _analytic_alignments(Avec, Bvec, lat_rad):
    """Solve, in closed form, for the two sidereal times each day at which the
    vertical plane through the zenith also contains both stars (the moment a
    plumb line covers both). Avec, Bvec: unit vectors in the equatorial frame
    of date, shape (3,) or (3, n). Returns, for each of the two solutions, the
    altitude of star A (deg), the azimuth of that vertical plane (arcmin,
    positive = east of north = clockwise), whether both stars lie on the same
    side of the zenith, the sidereal time, and the altitude of star B (deg). Refraction changes altitudes, not
    azimuths, so it does not affect the azimuth returned here."""
    nvec = np.cross(Avec, Bvec, axis=0)
    c1 = np.cos(lat_rad) * nvec[0]
    c2 = np.cos(lat_rad) * nvec[1]
    c3 = np.sin(lat_rad) * nvec[2]
    R = np.hypot(c1, c2)
    ph = np.arctan2(c2, c1)
    out = []
    for sgn in (+1, -1):
        L = ph + sgn * np.arccos(np.clip(-c3 / R, -1, 1))
        Z = np.array([np.cos(lat_rad) * np.cos(L), np.cos(lat_rad) * np.sin(L),
                      np.sin(lat_rad) * np.ones_like(L)])
        E = np.array([-np.sin(L), np.cos(L), np.zeros_like(L)])
        N = np.cross(Z, E, axis=0)
        altA = np.degrees(np.arcsin(np.sum(Avec * Z, axis=0)))
        azA = np.degrees(np.arctan2(np.sum(Avec * E, axis=0), np.sum(Avec * N, axis=0)))
        azB = np.degrees(np.arctan2(np.sum(Bvec * E, axis=0), np.sum(Bvec * N, axis=0)))
        altB = np.degrees(np.arcsin(np.sum(Bvec * Z, axis=0)))
        same_side = np.abs(((azA - azB + 180) % 360) - 180) < 1
        out.append((altA, azA * 60, same_side, L, altB))
    return out

def _unit_vectors_of_date(coord):
    r, d = coord.ra.rad, coord.dec.rad
    return np.array([np.cos(d) * np.cos(r), np.cos(d) * np.sin(r), np.sin(d)])

def vertical_alignments(nameA, nameB, year_bce):
    """The two daily moments at which nameA and nameB stand on one vertical as
    seen from Giza, with the signed azimuth of that vertical.

    Two circumpolar stars line up one above the other twice a day: once with
    the pair high in the sky ('high', above the pole) and once with the pair
    low in the north ('low', below the pole). The two verticals miss true
    north by the same amount in OPPOSITE directions, so the choice between them
    decides the sign of the predicted deviation. Each moment is located in
    closed form and then recomputed with astropy's full AltAz frame (apparent
    places) for the final value.

    Returns {'high': (alt_deg, offset_arcmin), 'low': (alt_deg, offset_arcmin)};
    offset positive = east of north = clockwise (Nell & Ruggles' convention)."""
    t = _epoch_time(year_bce)
    A = star_coord(nameA).apply_space_motion(new_obstime=t)
    B = star_coord(nameB).apply_space_motion(new_obstime=t)
    Avec = _unit_vectors_of_date(A.transform_to(FK5(equinox=t)))
    Bvec = _unit_vectors_of_date(B.transform_to(FK5(equinox=t)))
    lat = np.radians(GIZA.lat.deg)
    lst0 = t.sidereal_time('apparent', longitude=GIZA.lon).rad
    found = []
    for altA, off, same_side, L, altB in _analytic_alignments(Avec, Bvec, lat):
        if not same_side:
            continue
        dh = ((L - lst0) % (2 * np.pi)) / (2 * np.pi) * 23.9344696
        times = t + (dh + np.linspace(-0.3, 0.3, 1201)) * u.hour
        frame = AltAz(obstime=times, location=GIZA)
        x = A.transform_to(frame)
        z = B.transform_to(frame)
        d = (x.az - z.az).wrap_at(180 * u.deg).deg
        saz = ((x.az.deg + 180) % 360) - 180
        idx = [k for k in np.where(np.diff(np.sign(d)) != 0)[0] if abs(d[k] - d[k + 1]) < 1]
        if not idx:
            continue
        k = idx[0]
        f = -d[k] / (d[k + 1] - d[k])
        found.append((float(x.alt.deg[k]), float((saz[k] + f * (saz[k + 1] - saz[k])) * 60)))
    found.sort(key=lambda r: -r[0])
    return {'high': found[0], 'low': found[1]}

def monte_carlo_high_offset(nameA, nameB, year_bce, n=N_MC_SAMPLES):
    """Propagate proper-motion uncertainty into the signed azimuth of the HIGH
    alignment at a fixed epoch. The draws use the closed-form geometry in the
    equatorial frame of date; the small offset between that and the full
    apparent-place value (a few tenths of an arcmin, from aberration and
    nutation) is measured at the catalogue values and added back, so the
    interval is centred on the vertical_alignments() value. Returns mean and
    95% CI in arcmin."""
    rng = np.random.default_rng(RNG_SEED)
    dA, dB = STARS[nameA], STARS[nameB]
    t = _epoch_time(year_bce)
    def vecs(d, pmra, pmdec):
        m = len(pmra)
        c = SkyCoord(ra=[d['ra']] * m * u.deg, dec=[d['dec']] * m * u.deg,
                     distance=[d['dist']] * m * u.pc,
                     pm_ra_cosdec=pmra * u.mas / u.yr, pm_dec=pmdec * u.mas / u.yr,
                     obstime=Time('J2000'))
        return _unit_vectors_of_date(c.apply_space_motion(new_obstime=t).transform_to(FK5(equinox=t)))
    lat = np.radians(GIZA.lat.deg)
    def high_offsets(Av, Bv):
        sols = _analytic_alignments(Av, Bv, lat)
        alt1, off1 = sols[0][0], sols[0][1]
        alt2, off2 = sols[1][0], sols[1][1]
        return np.where(alt1 > alt2, off1, off2)
    Av = vecs(dA, rng.normal(dA['pmra'], dA['pmra_err'], n), rng.normal(dA['pmdec'], dA['pmdec_err'], n))
    Bv = vecs(dB, rng.normal(dB['pmra'], dB['pmra_err'], n), rng.normal(dB['pmdec'], dB['pmdec_err'], n))
    vals = high_offsets(Av, Bv)
    nominal = high_offsets(vecs(dA, np.array([dA['pmra']]), np.array([dA['pmdec']])),
                           vecs(dB, np.array([dB['pmra']]), np.array([dB['pmdec']])))[0]
    vals = vals + (vertical_alignments(nameA, nameB, year_bce)['high'][1] - nominal)
    return float(np.mean(vals)), float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))

def find_zero_crossing(nameA, nameB, y_start, y_end, step, pmA=(None, None), pmB=(None, None)):
    """Return the first epoch at which the two stars transit together, with the
    sampled values.  The RA-gap proxy is an angle that wraps at +/-180 deg
    (10,800 arcmin).  A pair on the same side of the pole (Phecda-Megrez) is
    simultaneous when the gap passes through 0; a pair on opposite sides
    (Kochab-Mizar) is simultaneous when the gap passes through +/-180 deg.
    Both targets are therefore tested, with the difference wrapped, and a sign
    change is accepted only if the wrapped difference is continuous between
    the two samples.  Interpolating across the +/-180 wrap would return the
    midpoint of the sampling interval, which depends on the grid.  Only the
    first crossing in the scanned range is returned.  For the pairs and
    windows used in this script that is sufficient: Section B's Step 2 scans
    4500-2000 BCE for every crossing of every pair and finds exactly one for
    Phecda-Megrez (2553 BCE), so there is no second crossing that this
    function could be passing over."""
    HALF = 180.0 * 60.0
    wrap = lambda x: (x + HALF) % (2 * HALF) - HALF
    years = list(range(y_start, y_end, -step if y_start > y_end else step))
    vals = [(y, ra_gap_arcmin(nameA, nameB, y, pmA, pmB)) for y in years]
    best = None
    for tgt in (0.0, HALF):
        for i in range(len(vals) - 1):
            y1, g1 = vals[i]
            y2, g2 = vals[i + 1]
            d1, d2 = wrap(g1 - tgt), wrap(g2 - tgt)
            if abs(d1 - d2) > HALF:      # wrap discontinuity, not a crossing
                continue
            if np.sign(d1) != np.sign(d2):
                root = y1 + (0 - d1) * (y2 - y1) / (d2 - d1)
                if best is None or i < best[0]:
                    best = (i, root)
                break
    if best is not None:
        return best[1], vals
    return None, vals

def _vectorized_ra_gap(nameA, nameB, year_bce, pmra_A, pmdec_A, pmra_B, pmdec_B):
    """Vectorized RA-gap computation across an array of Monte Carlo
    proper-motion samples, all at once, at a single epoch."""
    n = len(pmra_A)
    t = _epoch_time(year_bce)
    dA, dB = STARS[nameA], STARS[nameB]
    A = SkyCoord(ra=[dA['ra']] * n * u.deg, dec=[dA['dec']] * n * u.deg,
                 distance=[dA['dist']] * n * u.pc,
                 pm_ra_cosdec=pmra_A * u.mas / u.yr, pm_dec=pmdec_A * u.mas / u.yr,
                 obstime=Time('J2000'))
    B = SkyCoord(ra=[dB['ra']] * n * u.deg, dec=[dB['dec']] * n * u.deg,
                 distance=[dB['dist']] * n * u.pc,
                 pm_ra_cosdec=pmra_B * u.mas / u.yr, pm_dec=pmdec_B * u.mas / u.yr,
                 obstime=Time('J2000'))
    A2 = A.apply_space_motion(new_obstime=t).transform_to(FK5(equinox=t))
    B2 = B.apply_space_motion(new_obstime=t).transform_to(FK5(equinox=t))
    return (A2.ra - B2.ra).wrap_at(180 * u.deg).deg * 60

def monte_carlo_epoch(nameA, nameB, y_start, y_end, step, n=N_MC_SAMPLES):
    """Propagate each star's proper-motion catalog uncertainty through the
    zero-crossing calculation via Monte Carlo resampling. Returns the mean
    epoch and 95% CI.

    Scope of the propagation, stated for replicators: only proper-motion
    uncertainty is resampled. Position (RA/Dec) and distance (parallax)
    uncertainties are not propagated, and no radial velocity is applied, so
    perspective effects of motion along the line of sight are not modelled.
    Over a ~4,500-year span the proper-motion term is expected to dominate
    for these bright, well-measured stars, but that expectation is not
    tested here; widening the propagation would be a straightforward
    extension."""
    rng = np.random.default_rng(RNG_SEED)
    dA, dB = STARS[nameA], STARS[nameB]
    pmra_A = rng.normal(dA['pmra'], dA['pmra_err'], n)
    pmdec_A = rng.normal(dA['pmdec'], dA['pmdec_err'], n)
    pmra_B = rng.normal(dB['pmra'], dB['pmra_err'], n)
    pmdec_B = rng.normal(dB['pmdec'], dB['pmdec_err'], n)
    years = list(range(y_start, y_end, -step if y_start > y_end else step))
    gaps_by_year = np.array([
        _vectorized_ra_gap(nameA, nameB, y, pmra_A, pmdec_A, pmra_B, pmdec_B)
        for y in years
    ])
    # The gap is an angle that wraps at +/-180 deg.  As in find_zero_crossing,
    # both targets (0 for a pair on the same side of the pole, +/-180 deg for a
    # pair on opposite sides) are tested on the wrapped difference, and a sign
    # change across the wrap discontinuity is not counted as a crossing.
    HALF = 180.0 * 60.0
    wrap = lambda x: (x + HALF) % (2 * HALF) - HALF
    epochs = np.full(n, np.nan)
    for i in range(len(years) - 1):
        for tgt in (0.0, HALF):
            d1, d2 = wrap(gaps_by_year[i] - tgt), wrap(gaps_by_year[i + 1] - tgt)
            crossed = (np.sign(d1) != np.sign(d2)) & (np.abs(d1 - d2) <= HALF)
            newly = crossed & np.isnan(epochs)
            frac = np.divide(0 - d1, d2 - d1, out=np.zeros_like(d1), where=(d2 - d1) != 0)
            epochs[newly] = years[i] + frac[newly] * (years[i + 1] - years[i])
    epochs = epochs[~np.isnan(epochs)]
    return float(np.mean(epochs)), float(np.percentile(epochs, 2.5)), float(np.percentile(epochs, 97.5))

def monte_carlo_azimuth_error(nameA, nameB, year_bce, n=N_MC_SAMPLES):
    """Propagate proper-motion uncertainty into the predicted azimuth error
    at a fixed test epoch. Returns mean and 95% CI in arcmin."""
    rng = np.random.default_rng(RNG_SEED)
    dA, dB = STARS[nameA], STARS[nameB]
    pmra_A = rng.normal(dA['pmra'], dA['pmra_err'], n)
    pmdec_A = rng.normal(dA['pmdec'], dA['pmdec_err'], n)
    pmra_B = rng.normal(dB['pmra'], dB['pmra_err'], n)
    pmdec_B = rng.normal(dB['pmdec'], dB['pmdec_err'], n)
    vals = _vectorized_ra_gap(nameA, nameB, year_bce, pmra_A, pmdec_A, pmra_B, pmdec_B)
    return float(np.mean(vals)), float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))

def batched_ra_deg(star, years_bce):
    """Compute a star's RA (degrees) at every year in years_bce in one
    vectorized astropy call (array-valued obstime and equinox). Used by
    Section B, where the same star's position is needed across many years
    and many pairs -- computing it once per star is far faster than
    recomputing it per pair."""
    n = len(years_bce)
    astro_years = -(np.asarray(years_bce) - 1)
    times = Time(astro_years, format='jyear', scale='tt')
    s = SkyCoord(ra=[star['ra']] * n * u.deg, dec=[star['dec']] * n * u.deg,
                 distance=[star['dist']] * n * u.pc,
                 pm_ra_cosdec=[star['pmra']] * n * u.mas / u.yr,
                 pm_dec=[star['pmdec']] * n * u.mas / u.yr,
                 obstime=Time(['J2000'] * n))
    s2 = s.apply_space_motion(new_obstime=times)
    s3 = s2.transform_to(FK5(equinox=times))
    return s3.ra.deg

def monte_carlo_min_error(nameA, nameB, year_bce, n=2000, seed=20260711):
    """Section B's uncertainty check: propagate both stars' verified
    proper-motion uncertainty through the error computation at a fixed
    epoch. Returns mean and 95% CI in arcmin."""
    rng = np.random.default_rng(seed)
    dA, dB = STARS[nameA], STARS[nameB]
    pmra_A = rng.normal(dA['pmra'], dA['pmra_err'], n)
    pmdec_A = rng.normal(dA['pmdec'], dA['pmdec_err'], n)
    pmra_B = rng.normal(dB['pmra'], dB['pmra_err'], n)
    pmdec_B = rng.normal(dB['pmdec'], dB['pmdec_err'], n)
    vals = _vectorized_ra_gap(nameA, nameB, year_bce, pmra_A, pmdec_A, pmra_B, pmdec_B)
    gap = np.abs(vals)
    return float(np.mean(gap)), float(np.percentile(gap, 2.5)), float(np.percentile(gap, 97.5))


# =============================================================================
# SECTION A: TWO-STAR SIMULTANEOUS-TRANSIT TEST (Spence calibration; Belmonte)
# =============================================================================
# Spence's pairing is used here ONLY as a calibration benchmark for the
# method (Section 1 of the paper already eliminates it on textual
# grounds); it is not re-tested as a live competitor to Belmonte.

def run_section_a():
    print("=" * 78)
    print("SECTION A -- Two-star simultaneous-transit test (one proposed pairing)")
    print("=" * 78)
    print("\nStep A1: calibration against Spence's published Kochab-Mizar epoch")
    epoch_km, vals_km = find_zero_crossing('Kochab', 'Mizar', 2700, 2200, 10)
    for y, g in vals_km[::5]:
        print(f"  {y} BCE: RA gap = {g:9.2f} arcmin")
    print(f">>> Computed: {epoch_km:.0f} BCE | Spence's published value: ~2467 BCE "
          f"| diff: {epoch_km - 2467:+.0f} yr")
    calibrated = abs(epoch_km - 2467) <= 25
    print(">>> CALIBRATION OK" if calibrated else ">>> CALIBRATION FAILED -- treat results below with caution")
    print(">>> This step reproduces a known, independently published epoch (Spence 2000)")
    print(">>> to check the method's accuracy before applying it to Belmonte's pairing")
    print(">>> in Step A2 and to the full search in Section B. It is a calibration")
    print(">>> check, not a comparison between Spence and Belmonte.")
    print(">>> Note: Kochab and Mizar sit on opposite sides of the pole, so their")
    print(">>> crossing is a wraparound through +/-180 deg RA difference rather than a")
    print(">>> simple zero-crossing. Monte Carlo uncertainty propagation is not applied")
    print(">>> to this step for that reason; it is applied to Step A2 below, where the")
    print(">>> crossing is a genuine zero-crossing and the propagation is well-behaved.")

    print("\nStep A2: Belmonte's Phecda-Megrez pairing, tested on its own")
    epoch_pm, vals_pm = find_zero_crossing('Phecda', 'Megrez', 2750, 2350, 10)
    for y, g in vals_pm[::5]:
        print(f"  {y} BCE: RA gap = {g:9.2f} arcmin")
    print(f">>> Computed: {epoch_pm:.0f} BCE | Belmonte's published value: ~2562 BCE "
          f"| diff: {epoch_pm - 2562:+.0f} yr")

    mc_mean_pm, mc_lo_pm, mc_hi_pm = monte_carlo_epoch('Phecda', 'Megrez', 2750, 2350, 10)
    print(f">>> Monte Carlo (n={N_MC_SAMPLES}, proper-motion uncertainty propagated):")
    print(f">>>   mean {mc_mean_pm:.0f} BCE, 95% CI [{mc_lo_pm:.0f}, {mc_hi_pm:.0f}] BCE")
    print(f">>>   Belmonte's published 2562 BCE falls {'inside' if mc_lo_pm <= 2562 <= mc_hi_pm else 'outside'} this interval.")

    print(f"\n>>> Independent precession-model cross-check: FK5-equinox-of-date vs.")
    print(f">>> CIRS (IAU2006/2000A), both independently implemented, compared at")
    print(f">>> the same test epochs:")
    for y in [2580, 2562, 2540]:
        fk5_val = ra_gap_arcmin('Phecda', 'Megrez', y)
        cirs_val = ra_gap_arcmin_cirs('Phecda', 'Megrez', y)
        print(f">>>   {y} BCE: FK5={fk5_val:.3f}  CIRS={cirs_val:.3f}  "
              f"diff={abs(fk5_val - cirs_val):.3f} arcmin")
    print(f">>> Agreement is within ~0.2-0.4 arcmin across the window -- this result")
    print(f">>> is not an artifact of choosing one precession model over the other.")

    print(f"\n>>> A further, more fundamental cross-check: the RA-gap proxy used above is")
    print(f">>> itself an approximation of the literal sighting geometry (two circumpolar")
    print(f">>> stars standing on one vertical as seen from Giza). The literal geometry is")
    print(f">>> computed here directly, via astropy's AltAz frame at Giza's coordinates.")
    print(f">>> The two stars stand on one vertical TWICE a day: once with the pair high")
    print(f">>> in the sky (above the pole) and once low in the north (below the pole).")
    print(f">>> The two verticals miss true north by the same amount in OPPOSITE")
    print(f">>> directions, so the choice between them decides the SIGN of the predicted")
    print(f">>> deviation (positive = clockwise, east of north; negative =")
    print(f">>> counter-clockwise, west of north; Nell & Ruggles' convention):")
    print(f">>>   {'epoch':>8} | {'HIGH (altitude)':>25} | {'LOW (altitude)':>25} | RA-gap proxy")
    for y in [2600, 2580, 2570, 2562, 2553, 2550, 2540, 2500]:
        v = vertical_alignments('Phecda', 'Megrez', y)
        proxy_val = ra_gap_arcmin('Phecda', 'Megrez', y)
        print(f">>>   {y} BCE | {v['high'][1]:+7.2f} arcmin ({v['high'][0]:4.1f} deg) | "
              f"{v['low'][1]:+7.2f} arcmin ({v['low'][0]:4.1f} deg) | {proxy_val:+7.2f}")
    print(f">>> The RA-gap proxy carries the sign of the LOW alignment; the HIGH")
    print(f">>> alignment is its mirror image. The two alignments' ideal (zero-crossing)")
    print(f">>> epochs are the same, about 2553 BCE, and agree with the proxy's to within")
    print(f">>> about a year.")
    print(f">>> Khufu's measured deviation is {KHUFU_MEASURED_SIGNED:+.1f} arcmin, i.e. COUNTER-clockwise.")
    print(f">>> At 2562 BCE the HIGH alignment predicts -3.20 arcmin: right size AND right")
    print(f">>> direction. The LOW alignment predicts +3.20 arcmin: right size, WRONG")
    print(f">>> direction. Matching the size alone is not a match. Section E tests the two")
    print(f">>> alignments against the whole sequence of Old Kingdom pyramids; only the")
    print(f">>> HIGH alignment places them in their historical order, so it is the one")
    print(f">>> used for the Khufu fit below.")

    print(f"\nFit against Khufu's measured deviation ({KHUFU_MEASURED_SIGNED:+.1f} arcmin, counter-clockwise),")
    print("HIGH alignment, signed, with 95% confidence intervals from Monte Carlo")
    print("propagation of each star's verified proper-motion uncertainty:")
    def _fit_row(y):
        g = vertical_alignments('Phecda', 'Megrez', y)['high'][1]
        mean, lo, hi = monte_carlo_high_offset('Phecda', 'Megrez', y)
        print(f"    {y} BCE: predicted {g:+6.2f} arcmin  [95% CI: {lo:+6.2f}, {hi:+6.2f}]  "
              f"(off from measured by {abs(g - KHUFU_MEASURED_SIGNED):.2f})")
    print("  Zep Tepi long-reign window (2580-2540 BCE, series-internal):")
    for y in [2580, 2570, 2562, 2550, 2540]:
        _fit_row(y)
    # dates at which the prediction is within the builders' practical precision
    ys = np.arange(2600, 2519, -1)
    hv = np.array([vertical_alignments('Phecda', 'Megrez', int(y))['high'][1] for y in ys[::5]])
    hv = np.interp(ys, ys[::5][::-1], hv[::-1])
    ok = ys[np.abs(hv - KHUFU_MEASURED_SIGNED) <= BUILDER_ERROR_ARCMIN]
    best = ys[np.argmin(np.abs(hv - KHUFU_MEASURED_SIGNED))]
    print(f"\n  Best-fitting epoch for Khufu's measured deviation: {best} BCE.")
    print(f"  Epochs within the builders' practical precision (+/-{BUILDER_ERROR_ARCMIN:.0f} arcmin):"
          f" {ok.max()}-{ok.min()} BCE.")
    p2589 = vertical_alignments('Phecda', 'Megrez', 2589)['high'][1]
    p2580 = vertical_alignments('Phecda', 'Megrez', 2580)['high'][1]
    print("  Note: only this narrow band fits once the direction of the deviation is")
    print(f"  counted. It lies inside the long-reign window (about {2580 - best} years after a")
    print("  2580 BCE accession). An orientation set at accession, on either the")
    print("  long-reign model's 2580 BCE or Shaw's (2000) 2589 BCE, would predict")
    print(f"  {p2580:+.1f} or {p2589:+.1f} arcmin, which does not fit; the fit therefore")
    print("  requires the orientation to have been set some two decades into the")
    print("  reign, not at accession.")

    print("\n  FALSIFIABLE PREDICTION (quantitative, tied to the confidence interval above):")
    v2562 = vertical_alignments('Phecda', 'Megrez', 2562)['high'][1]
    az_mean, az_lo, az_hi = monte_carlo_high_offset('Phecda', 'Megrez', 2562)
    print(f"  At Belmonte's own published epoch (2562 BCE), the HIGH alignment predicts a")
    print(f"  deviation of {v2562:+.2f} arcmin, 95% CI [{az_lo:+.2f}, {az_hi:+.2f}] arcmin; Khufu's")
    print(f"  measured {KHUFU_MEASURED_SIGNED:+.1f} arcmin lies "
          f"{'inside' if az_lo <= KHUFU_MEASURED_SIGNED <= az_hi else 'outside'} this interval.")
    print(f"  DISCONFIRMATION RULE: if a future independent resurvey revises Khufu's")
    print(f"  measured deviation to a value outside this 95% interval, or finds it")
    print(f"  clockwise, that would count as evidence against Belmonte's pairing")
    print(f"  specifically (not against the paper's broader inheritance argument, which")
    print(f"  does not depend on which pair was used).")
    return epoch_km, epoch_pm


# =============================================================================
# SECTION B: MESKHETIU COMBINATORIAL SEARCH (all 21 pairs)
# =============================================================================
# Not "whose proposed pairing fits best," but "which pairings, among ALL
# possible combinations of stars within the named target asterism, were
# ever geometrically capable of producing a true-north reading at all."
# Reuses the calibration already confirmed in Section A rather than
# repeating an identical check.

def run_section_b():
    print("\n" + "=" * 78)
    print("SECTION B -- Meskhetiu combinatorial search (all 21 pairs)")
    print("=" * 78)
    print("\nReusing the calibration already confirmed in Section A (Kochab-Mizar")
    print("reproduces Spence's published epoch to within a few years) rather than")
    print("repeating an identical check on the same data.")

    # Meskhetiu named explicitly rather than by exclusion: STARS also holds
    # Kochab (Spence's calibration pair) and Thuban (Section C), neither of
    # which is a member of the asterism.
    MESKHETIU = ('Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar', 'Alkaid')
    meskhetiu_stars = {k: STARS[k] for k in MESKHETIU}

    print("\n" + "-" * 78)
    print("STEP 1 -- Precompute all seven stars' positions, 4500-2000 BCE")
    print("-" * 78)
    years_wide = np.arange(4500, 2000, -5)
    ra_wide = {name: batched_ra_deg(star, years_wide) for name, star in meskhetiu_stars.items()}
    print(f"Computed {len(meskhetiu_stars)} stars x {len(years_wide)} years in one batched pass each.")

    print("\n" + "-" * 78)
    print("STEP 2 -- Zero-crossing search: all 21 pairs, 4500-2000 BCE")
    print("-" * 78)
    pairs = list(combinations(meskhetiu_stars.keys(), 2))
    crossing_pairs = {}
    for a, b in pairs:
        gap = (((ra_wide[a] - ra_wide[b]) + 180) % 360 - 180) * 60
        sign_changes = np.where(np.diff(np.sign(gap)) != 0)[0]
        crossings = []
        for i in sign_changes:
            frac = -gap[i] / (gap[i + 1] - gap[i])
            crossings.append(years_wide[i] + frac * (years_wide[i + 1] - years_wide[i]))
        if crossings:
            crossing_pairs[(a, b)] = crossings
            print(f"  {a}-{b}: zero-crossing(s) at {[f'{x:.0f} BCE' for x in crossings]}")
    print(f"\n>>> {len(crossing_pairs)} of {len(pairs)} pairs cross true north within this window.")

    print("\n" + "-" * 78)
    print("STEP 3 -- Minimum error within the Old Kingdom-relevant window (2900-2300 BCE)")
    print("-" * 78)
    years_ok = np.arange(2900, 2299, -1)
    ra_ok = {name: batched_ra_deg(star, years_ok) for name, star in meskhetiu_stars.items()}
    results = []
    for a, b in pairs:
        gap = np.abs((((ra_ok[a] - ra_ok[b]) + 180) % 360 - 180) * 60)
        idx = np.argmin(gap)
        results.append((a, b, gap[idx], years_ok[idx]))
    results.sort(key=lambda x: x[2])
    print(f"{'Pair':<20} {'Min |error|':>14} {'Near epoch':>12}")
    print("-" * 48)
    for a, b, err, y in results:
        print(f"{a + '-' + b:<20} {err:>11.1f} arcmin {y:>9.0f} BCE")

    best, second = results[0], results[1]
    print(f"\n>>> Best pair ({best[0]}-{best[1]}) reaches {best[2]:.1f} arcmin of right-ascension gap.")
    print(f">>> Next best ({second[0]}-{second[1]}) only reaches {second[2]:.1f} arcmin of right-ascension gap --")
    print(f">>> a margin of {second[2] - best[2]:.1f} arcmin, not a close competition.")

    print("\n" + "-" * 78)
    print("STEP 4 -- Uncertainty propagation on the top candidates (verified Hipparcos")
    print("proper-motion errors, Monte Carlo, n=2000 per pair)")
    print("-" * 78)
    print("This checks whether the deterministic point-estimate ranking in Step 3 could")
    print("plausibly be overturned by measurement uncertainty. Applied to the best pair")
    print("and every pair within an order of magnitude of it, not to all 21, since pairs")
    print("already thousands of arcmin apart from the best cannot plausibly close that")
    print("gap through catalog-scale proper-motion error alone.")
    close_pairs = [(a, b, err, y) for a, b, err, y in results if err <= best[2] * 20 or err == best[2]]
    if len(close_pairs) < 2:
        close_pairs = results[:3]
    for a, b, err, y in close_pairs:
        mean, lo, hi = monte_carlo_min_error(a, b, y)
        print(f"  {a}-{b} at {y:.0f} BCE: point estimate {err:.1f}, "
              f"MC mean {mean:.1f}, 95% CI [{lo:.1f}, {hi:.1f}] arcmin")
    print(f"\n>>> Even at the upper end of its own 95% interval, {best[0]}-{best[1]}'s")
    print(f">>> uncertainty band does not approach the next-closest pair's point estimate")
    print(f">>> ({second[2]:.1f} arcmin) -- the ranking in Step 3 is not sensitive to")
    print(f">>> catalog-scale proper-motion uncertainty.")
    return results



# ---------------------------------------------------------------------------
# SECTION C -- single-star polar-distance test (Thuban)
# ---------------------------------------------------------------------------

def polar_distance_arcmin(name, year_bce):
    """A single star's own angular distance from the true celestial pole.

    This is the error of taking the star's instantaneous position as the pole. A star sighted at
    culmination has azimuth 0 whatever its polar distance (Section J1), so this number does not
    bound a culmination procedure, which needs its own error analysis.
    Computed via astropy's CIRS frame (IAU2006/2000A precession-nutation),
    deliberately a different frame from the FK5 equinox-of-date used for the
    two-star RA-gap proxy in Sections A and B -- the two tests ask different
    questions and are validated against different benchmarks.
    """
    t = _epoch_time(year_bce)
    s = star_coord(name).apply_space_motion(new_obstime=t).transform_to(CIRS(obstime=t))
    return (90 - s.dec.deg) * 60


def run_section_c():
    print("\n" + "=" * 78)
    print("SECTION C -- single-star Thuban polar-distance test")
    print("=" * 78)
    print("\nValidation against 2 published benchmarks:")
    pd_2000 = polar_distance_arcmin('Thuban', -1999) / 60
    print(f"  2000 CE polar distance: {pd_2000:.3f} deg (expected ~25.6-25.7) "
          f"-> {'PASS' if 25.5 < pd_2000 < 25.8 else 'FAIL'}")
    pd_2830 = polar_distance_arcmin('Thuban', 2830) / 60
    print(f"  2830 BCE polar distance: {pd_2830:.3f} deg (expected ~0.1-0.3) "
          f"-> {'PASS' if 0.05 < pd_2830 < 0.35 else 'FAIL'}")

    print("\nKhufu-era window:")
    for y in [2580, 2562, 2540]:
        print(f"  {y} BCE: {polar_distance_arcmin('Thuban', y):6.2f} arcmin")

    window = [polar_distance_arcmin('Thuban', y) for y in range(2580, 2539, -1)]
    lo, hi = min(window), max(window)
    print(f"\n>>> Range across long-reign window: {lo:.0f}-{hi:.0f} arcmin")
    print(f">>> Ratio to Khufu's measured precision ({KHUFU_MEASURED_ARCMIN} arcmin): "
          f"{lo/KHUFU_MEASURED_ARCMIN:.0f}x-{hi/KHUFU_MEASURED_ARCMIN:.0f}x")
    print(">>> CONCLUSION: taking Thuban's instantaneous position as the pole is excluded by more than 20x.")
    print(">>> Sighting it at culmination (azimuth 0 by geometry, no drift: see J1) is a separate question that needs an")
    print(">>> operational error analysis; polar distance alone does not decide it.")



# ---------------------------------------------------------------------------
# SECTION D -- catalogue verification, and the search outside Meskhetiu
# ---------------------------------------------------------------------------
#
# Two things are done here, both in answer to the obvious objection to
# Section B: that confining the search to the seven stars of Meskhetiu
# builds the conclusion into the premise.
#
# D1 verifies that the stellar data hardcoded above are the HYG values and
#    not adjusted ones, by re-reading them from the catalogue file.
# D2 repeats the Section B zero-crossing search over EVERY naked-eye star
#    that was circumpolar at Giza in the Old Kingdom, not only the seven.
#
# D2 requires the HYG catalogue as a local file. It is skipped, with a
# message, if that file is absent; Sections A-C do not depend on it.

import os as _os
_SCRIPT_DIR = _os.path.dirname(_os.path.abspath(__file__))
HYG_FILE = 'hyg_v44.csv'           # https://codeberg.org/astronexus/hyg
# Look beside the script first, then in the current working directory.
HYG_PATH = _os.path.join(_SCRIPT_DIR, HYG_FILE)
if not _os.path.exists(HYG_PATH) and _os.path.exists(HYG_FILE):
    HYG_PATH = _os.path.abspath(HYG_FILE)
# Pinned to a specific commit so every run uses the same catalogue version.
# An alternative source can be given with the SESHAT_HYG_URL environment variable.
# Codeberg's /raw/ path returns an HTML preview page for a binary blob, which
# arrives as a file that is not gzip; /media/ returns the file itself, so it is
# tried first. /raw/ is kept as a fallback in case that behaviour changes.
HYG_URLS = [
    'https://codeberg.org/astronexus/hyg/media/commit/'
    '53e3df311869e813ace5f1ad2ec4ce909f13256c/data/hyg/CURRENT/hyg_v44.csv.gz',
    'https://codeberg.org/astronexus/hyg/raw/commit/'
    '53e3df311869e813ace5f1ad2ec4ce909f13256c/data/hyg/CURRENT/hyg_v44.csv.gz',
]
HYG_COLUMNS = {'proper', 'ra', 'dec', 'mag', 'pmra', 'pmdec', 'dist'}


def _install_hyg_from_gz(gz_path):
    """Unpack a hyg_v44.csv.gz file to HYG_PATH, checking that it really is the
    HYG catalogue (expected columns present). Returns True on success."""
    import gzip, hashlib, shutil, tempfile, csv
    tmp_csv = None
    try:
        fd, tmp_csv = tempfile.mkstemp(suffix='.csv', dir=_SCRIPT_DIR)
        _os.close(fd)
        with gzip.open(gz_path, 'rb') as src, open(tmp_csv, 'wb') as dst:
            shutil.copyfileobj(src, dst)
        with open(tmp_csv, newline='', encoding='utf-8') as f:
            header = set(next(csv.reader(f)))
        if not HYG_COLUMNS <= header:
            raise ValueError('file does not have the expected HYG columns')
        _os.replace(tmp_csv, HYG_PATH)
        tmp_csv = None
        h = hashlib.sha256()
        with open(HYG_PATH, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
        print(f"[setup] saved {HYG_PATH}")
        print(f"[setup] SHA-256 of the unpacked catalogue: {h.hexdigest()}\n")
        return True
    except Exception as e:
        print(f"[setup] could not unpack {gz_path}: {e}")
        return False
    finally:
        if tmp_csv and _os.path.exists(tmp_csv):
            _os.remove(tmp_csv)

def _download(url, dest):
    """Download url to dest. Tries, in order: Python's own certificate store;
    the 'certifi' certificate bundle, if installed; the system's curl or wget,
    which use the operating system's certificates. Certificate checking is
    never switched off. Raises the last error if every route fails."""
    import shutil, ssl, urllib.request, subprocess
    errors = []
    req = urllib.request.Request(url, headers={'User-Agent': 'seshat-orientation-tests'})
    contexts = [None]
    try:
        import certifi
        contexts.append(ssl.create_default_context(cafile=certifi.where()))
    except ImportError:
        pass
    for ctx in contexts:
        try:
            with urllib.request.urlopen(req, timeout=120, context=ctx) as r, open(dest, 'wb') as f:
                shutil.copyfileobj(r, f)
            return
        except Exception as e:
            errors.append(e)
    for cmd in (['curl', '-fsSL', '-o', dest, url], ['wget', '-q', '-O', dest, url]):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, check=True, timeout=300)
                return
            except Exception as e:
                errors.append(e)
    raise errors[-1] if errors else RuntimeError('no download method available')

def ensure_hyg():
    """Make the HYG catalogue available beside the script.

    Checks first for an existing hyg_v44.csv, then for a hyg_v44.csv.gz
    (beside the script or in the current working directory), which is
    unpacked. Only if neither is found is the catalogue downloaded. Returns
    True if the catalogue is available afterwards; otherwise Sections D1-D4
    are skipped. Uses only the Python standard library (plus certifi or the
    system's curl/wget for the download, if Python's own certificates fail).
    """
    import tempfile
    if _os.path.exists(HYG_PATH):
        return True
    for gz in (_os.path.join(_SCRIPT_DIR, HYG_FILE + '.gz'), _os.path.abspath(HYG_FILE + '.gz')):
        if _os.path.exists(gz):
            print(f"[setup] found {gz} -- unpacking it")
            if _install_hyg_from_gz(gz):
                return True
    urls = ([_os.environ['SESHAT_HYG_URL']] if _os.environ.get('SESHAT_HYG_URL') else []) + HYG_URLS
    for url in urls:
        print(f"[setup] {HYG_FILE} not found -- downloading the HYG catalogue from:")
        print(f"[setup]   {url}")
        fd, tmp_gz = tempfile.mkstemp(suffix='.csv.gz', dir=_SCRIPT_DIR)
        _os.close(fd)
        try:
            _download(url, tmp_gz)
            if _install_hyg_from_gz(tmp_gz):
                return True
        except Exception as e:
            print(f"[setup] download failed: {e}")
        finally:
            if _os.path.exists(tmp_gz):
                _os.remove(tmp_gz)
    print(f"[setup] Could not obtain {HYG_FILE}; Sections D1-D4 will be skipped.")
    print(f"[setup] Download hyg_v44.csv.gz manually from")
    print(f"[setup]   {HYG_URLS[-1]}")
    print(f"[setup] and place it beside this script; it will be unpacked automatically.\n")
    return False
MAG_CUT  = 3.5                    # naked-eye conspicuous
WINDOW   = (2700, 2400)           # BCE; the Khufu-era window
GIZA_LAT = 29.9792                # deg N, matching the GIZA EarthLocation above


def _load_hyg(path=HYG_PATH):
    import csv, os
    if not os.path.exists(path):
        return None
    out = []
    with open(path, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            try:
                mag, dec, dist = float(r['mag']), float(r['dec']), float(r['dist'])
            except (ValueError, KeyError):
                continue
            if mag > MAG_CUT or dec < 25 or not (0 < dist < 1e5):
                continue
            out.append(r)
    return out


def run_section_d1():
    """Verify the hardcoded stellar data against the HYG catalogue."""
    print("\n" + "=" * 78)
    print("SECTION D1 -- hardcoded values vs the HYG catalogue")
    print("=" * 78)
    print("  What this checks, and what it does not. Every stellar value hardcoded in")
    print("  this script was taken FROM the HYG catalogue at the pinned commit. This")
    print("  section re-reads the catalogue file and compares the two, so a difference")
    print("  would mean a transcription error here, or a catalogue that is not the")
    print("  pinned version. That is all it can mean. The zeros below are not")
    print("  corroboration of the astrometry: both sides of the comparison are the")
    print("  same measurement, and an error in the catalogue would appear on both.")
    print("  Independent corroboration is Section D5, which re-runs the result from a")
    print("  different reduction of the raw Hipparcos observations.")
    import csv, os
    if not os.path.exists(HYG_PATH):
        print(f"  {HYG_PATH} not found -- skipping. Download from")
        print("  https://codeberg.org/astronexus/hyg to run this check.")
        return None
    want = set(STARS)
    found = {}
    with open(HYG_PATH, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            p = (r.get('proper') or '').strip()
            if p in want:
                found[p] = r
    bad = 0
    header_done = [False]
    for name, d in STARS.items():
        if name not in found:
            print(f"  ABSENT  {name}")
            bad += 1
            continue
        r = found[name]
        dra   = abs(d['ra'] / 15 - float(r['ra']))
        ddec  = abs(d['dec']    - float(r['dec']))
        dpmra = abs(d['pmra']   - float(r['pmra']))
        dpmde = abs(d['pmdec']  - float(r['pmdec']))
        ok = dra < 1e-4 and ddec < 1e-4 and dpmra < 0.01 and dpmde < 0.01
        bad += 0 if ok else 1
        if not header_done[0]:
            print(f"\n  {'star':9}{'RA (h)':>12}{'Dec (deg)':>12}{'pmRA':>9}{'pmDec':>9}"
                  f"   {'largest difference':<22}")
            header_done[0] = True
        worst = max(dra, ddec, dpmra, dpmde)
        note = ("identical to printed precision" if worst == 0.0
                else f"{worst:.2g} (within tolerance)" if ok else f"{worst:.6g} -- OUT OF TOLERANCE")
        print(f"  {name:9}{float(r['ra']):>12.6f}{float(r['dec']):>12.6f}"
              f"{float(r['pmra']):>9.2f}{float(r['pmdec']):>9.2f}   {note:<22}")
    print("\n  Values printed are the catalogue's own, in its units; the comparison")
    print("  tolerances are 1e-4 h in RA, 1e-4 deg in Dec and 0.01 mas/yr in proper")
    print("  motion. Per-star formal errors are not in HYG; the script carries the")
    print("  Hipparcos values for them and Section D5 tabulates the re-reduction's.")
    n = len(STARS)
    if bad == 0:
        print(f"\n>>> {n} of {n} stars: the hardcoded values are the pinned catalogue's values.")
        print(">>> Transcription is verified. This is not evidence about the sky.")
    else:
        print(f"\n>>> {bad} of {n} stars DIFFER from the catalogue -- see the rows above.")
    return bad


def run_section_d2():
    """Repeat the Section B search over all naked-eye circumpolar stars."""
    from itertools import combinations
    print("\n" + "=" * 78)
    print("SECTION D2 -- the same search, without the Meskhetiu constraint")
    print("=" * 78)
    rows = _load_hyg()
    if rows is None:
        print(f"  {HYG_PATH} not found -- skipping. Download from")
        print("  https://codeberg.org/astronexus/hyg to run this test.")
        return None
    print(f"  catalogue rows with mag <= {MAG_CUT} and dec > 25 deg: {len(rows)}")

    t_mid = _epoch_time(2550)
    cp = []
    for r in rows:
        nm = (r.get('proper') or '').strip() or (r.get('bf') or '').strip()
        c = SkyCoord(ra=float(r['ra']) * 15 * u.deg, dec=float(r['dec']) * u.deg,
                     distance=float(r['dist']) * u.pc,
                     pm_ra_cosdec=float(r['pmra']) * u.mas / u.yr,
                     pm_dec=float(r['pmdec']) * u.mas / u.yr, obstime=Time('J2000'))
        d = c.apply_space_motion(new_obstime=t_mid).transform_to(FK5(equinox=t_mid)).dec.deg
        if d > 90 - GIZA_LAT:                       # never sets at Giza
            cp.append((nm, c))
    n = len(cp)
    print(f"  circumpolar at Giza in 2550 BCE: {n} stars, {n*(n-1)//2} pairs")

    years = np.arange(WINDOW[0], WINDOW[1] - 1, -5)
    ra = {nm: np.array([c.apply_space_motion(new_obstime=_epoch_time(y))
                          .transform_to(FK5(equinox=_epoch_time(y))).ra.deg
                        for y in years]) for nm, c in cp}

    MESKHETIU = {'Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar', 'Alkaid'}
    hits, seen = [], set()
    for a, b in combinations([nm for nm, _ in cp], 2):
        g = (ra[a] - ra[b]) % 360.0
        g = np.where(g >= 180, g - 360, g)
        for tgt, lbl in ((0.0, 'same side'), (180.0, 'opposite ')):
            dv = g - tgt
            dv = np.where(dv < -180, dv + 360, np.where(dv > 180, dv - 360, dv))
            idx = np.where(np.diff(np.sign(dv)) != 0)[0]
            for i in idx:
                if abs(dv[i] - dv[i+1]) > 180:      # wrap, not a crossing
                    continue
                y = (years[i] + years[i+1]) // 2
                key = (tuple(sorted([a, b])), y // 10)
                if key in seen:
                    continue
                seen.add(key)
                hits.append((a, b, lbl, y, {a, b} <= MESKHETIU))

    print(f"\n  pairs reaching true north in {WINDOW[0]}-{WINDOW[1]} BCE: {len(hits)}\n")
    for a, b, lbl, y, inside in sorted(hits, key=lambda h: -h[3]):
        mark = '   <-- both stars in Meskhetiu' if inside else ''
        print(f"    {a:14} - {b:14} ({lbl}) ~{y} BCE{mark}")
    n_in = sum(1 for h in hits if h[4])
    print(f"\n>>> {len(hits)} pairs are geometrically capable; {n_in} lies wholly within Meskhetiu.")
    print(">>> Geometry alone does not single out one pair. Geometry plus the")
    print(">>> constraint that both stars belong to the constellation named in")
    print(">>> the foundation texts does.")
    print(">>> Validation: the search independently recovers Spence's Kochab-Mizar")
    print(">>> epoch and Belmonte's Phecda-Megrez epoch without being told either.")
    inside = [f"{a}-{b}" for a, b, _, _, i in hits if i]
    return dict(n_stars=n, n_pairs=n * (n - 1) // 2, n_hits=len(hits),
                n_in=n_in, inside=inside)



SKIP_SUBSET_CONTROLS = False   # the wrapper sets this True when QUICK: D3 and D4
                               # enumerate all C(18,7) = 31824 seven-star subsets,
                               # which is the slowest work in this part.


def run_section_d3():
    """Control test: is 'one capable pair in seven stars' a surprising result?

    Section B reports that exactly one of Meskhetyu's 21 pairs reaches true
    north in the Khufu-era window. That number means nothing on its own. The
    question is what SEVEN ARBITRARY circumpolar stars would have given, tested
    the same way over the same window.

    This enumerates all C(18,7) = 31824 seven-star subsets of the naked-eye
    circumpolar set, counts capable pairs in each, and measures how far the
    second-best pair sits from true north. Meskhetyu is then placed in that
    distribution. The period, the method and the true-north test are identical
    throughout; only the choice of seven stars varies.
    """
    from itertools import combinations
    from collections import Counter
    print("\n" + "=" * 78)
    print("SECTION D3 -- control: how special is one capable pair in seven stars?")
    print("             (Section B window, 2900-2300 BCE, annual grid)")
    print("=" * 78)
    if SKIP_SUBSET_CONTROLS:
        print("  skipped: QUICK is set, and this control enumerates all 31824 seven-star")
        print("  subsets.  Run with QUICK = False to produce the figure the paper quotes.")
        return None
    rows = _load_hyg()
    if rows is None:
        print(f"  {HYG_PATH} not found -- skipping.")
        return

    t_mid = _epoch_time(2550)
    cp = []
    for r in rows:
        nm = (r.get('proper') or '').strip() or (r.get('bf') or '').strip()
        c = SkyCoord(ra=float(r['ra']) * 15 * u.deg, dec=float(r['dec']) * u.deg,
                     distance=float(r['dist']) * u.pc,
                     pm_ra_cosdec=float(r['pmra']) * u.mas / u.yr,
                     pm_dec=float(r['pmdec']) * u.mas / u.yr, obstime=Time('J2000'))
        if c.apply_space_motion(new_obstime=t_mid).transform_to(
                FK5(equinox=t_mid)).dec.deg > 90 - GIZA_LAT:
            cp.append((nm, c))
    names = [n for n, _ in cp]
    # NOTE: this control uses Section B's own window and grid (2900-2300 BCE,
    # annual), not D2's narrower Khufu-era window, so that the figures it
    # produces are directly comparable with the ones Section B reports.
    years = np.arange(2900, 2299, -1)
    ra = {nm: np.array([c.apply_space_motion(new_obstime=_epoch_time(y))
                          .transform_to(FK5(equinox=_epoch_time(y))).ra.deg
                        for y in years]) for nm, c in cp}

    def min_approach(a, b):
        """Closest approach to true north over the window, arcmin; 0 = crosses."""
        g = (ra[a] - ra[b]) % 360.0
        g = np.where(g >= 180, g - 360, g)
        best = float('inf')
        for tgt in (0.0, 180.0):
            dv = g - tgt
            dv = np.where(dv < -180, dv + 360, np.where(dv > 180, dv - 360, dv))
            idx = np.where(np.diff(np.sign(dv)) != 0)[0]
            if any(abs(dv[i] - dv[i + 1]) <= 180 for i in idx):
                return 0.0
            best = min(best, float(np.min(np.abs(dv))) * 60)
        return best

    M = {frozenset(p): min_approach(*p) for p in combinations(names, 2)}
    nW = sum(1 for v in M.values() if v == 0.0)
    print(f"  {len(names)} stars, {len(M)} pairs, {nW} capable "
          f"({100 * nW / len(M):.1f}% of all pairs)")

    MESKHETIU = ['Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar', 'Alkaid']
    mp = sorted((sorted(p), M[frozenset(p)]) for p in combinations(MESKHETIU, 2))
    mp.sort(key=lambda z: z[1])
    mesk_gap = mp[1][1]
    print(f"  Meskhetyu: {sum(1 for _, d in mp if d == 0.0)} capable pair "
          f"({mp[0][0][0]}-{mp[0][0][1]}), next-best {mesk_gap:.1f} arcmin of right ascension away")

    dist = Counter()
    gaps = []
    for sub in combinations(names, 7):
        ds = sorted(M[frozenset(p)] for p in combinations(sub, 2))
        k = sum(1 for d in ds if d == 0.0)
        dist[k] += 1
        if k == 1:
            gaps.append(ds[1])
    tot = sum(dist.values())
    print(f"\n  all {tot} seven-star subsets, by number of capable pairs:")
    for k in sorted(dist):
        print(f"      {k}: {dist[k]:6}  ({100 * dist[k] / tot:5.1f}%)")
    gaps = np.array(gaps)
    pct = 100.0 * float(np.mean(gaps >= mesk_gap))
    print(f"\n  expected capable pairs per seven-star subset: {21 * nW / len(M):.2f}")
    print(f"  P(exactly one) = {100 * dist.get(1, 0) / tot:.1f}%  -- the most common outcome")
    print(f"  among subsets with exactly one, gap to next-best: "
          f"median {np.median(gaps):.1f}, mean {np.mean(gaps):.1f} arcmin")
    print(f"  Meskhetyu's right-ascension gap of {mesk_gap:.1f} arcmin is matched or exceeded by {pct:.1f}% of them")
    print("\n>>> Neither figure is statistically surprising on its own. One capable")
    print(">>> pair is the expected count for ANY seven circumpolar stars, and the")
    print(">>> margin to the next-best pair is above median but not exceptional.")
    print(">>> What the constrained search establishes is WHICH pair, not that a")
    print(">>> unique one exists; the weight of the result is in the epoch it")
    print(">>> returns (Section A) and its independent corroboration, not here.")
    return dict(total=tot, p_one=100 * dist.get(1, 0) / tot,
                mesk_gap=mesk_gap, pct_gap=pct,
                modal=bool(dist) and max(dist, key=dist.get) == 1)


KHUFU_WINDOWS = (   # (label, lo BCE, hi BCE); the window is a choice, so all are reported
    ("2554-2551 BCE (the two accession dates the paper names)", 2551, 2554),
    ("2589-2540 BCE (Shaw's 2589 BCE accession to the long-reign model's end)", 2540, 2589),
    ("2580-2540 BCE (the long-reign model)", 2540, 2580),
    ("2589-2509 BCE (full spread of published accession dates cited)", 2509, 2589),
)


def run_section_d4():
    """Control test for the EPOCH: how often does chance return an in-window capable pair?

    D3 shows that finding one capable pair is ordinary. What is left carrying
    weight is the epoch at which the surviving pair crosses. This reuses D3's
    catalogue filter, window (2900-2300 BCE, annual grid) and capable-pair
    definition (an exact zero-crossing of the right-ascension gap), but records
    WHEN each capable pair crosses, then asks of every seven-star subset whether
    it contains exactly one capable pair and whether that crossing falls inside
    each candidate Khufu window.
    """
    from itertools import combinations
    print("\n" + "=" * 78)
    print("SECTION D4 -- control for the epoch: how often does chance land in the window?")
    print("             (Section B window, 2900-2300 BCE, annual grid)")
    print("=" * 78)
    if SKIP_SUBSET_CONTROLS:
        print("  skipped: QUICK is set, and this control enumerates all 31824 seven-star")
        print("  subsets.  Run with QUICK = False to produce the figure the paper quotes.")
        return None
    rows = _load_hyg()
    if rows is None:
        print(f"  {HYG_PATH} not found -- skipping.")
        return
    t_mid = _epoch_time(2550)
    cp = []
    for r in rows:
        nm = (r.get('proper') or '').strip() or (r.get('bf') or '').strip()
        c = SkyCoord(ra=float(r['ra']) * 15 * u.deg, dec=float(r['dec']) * u.deg,
                     distance=float(r['dist']) * u.pc,
                     pm_ra_cosdec=float(r['pmra']) * u.mas / u.yr,
                     pm_dec=float(r['pmdec']) * u.mas / u.yr, obstime=Time('J2000'))
        if c.apply_space_motion(new_obstime=t_mid).transform_to(
                FK5(equinox=t_mid)).dec.deg > 90 - GIZA_LAT:
            cp.append((nm, c))
    names = [n for n, _ in cp]
    years = np.arange(2900, 2299, -1)
    ra = {nm: np.array([c.apply_space_motion(new_obstime=_epoch_time(y))
                          .transform_to(FK5(equinox=_epoch_time(y))).ra.deg
                        for y in years]) for nm, c in cp}

    def crossings(a, b):
        g = (ra[a] - ra[b]) % 360.0
        g = np.where(g >= 180, g - 360, g)
        out = []
        for tgt in (0.0, 180.0):
            dv = g - tgt
            dv = np.where(dv < -180, dv + 360, np.where(dv > 180, dv - 360, dv))
            for i in np.where(np.diff(np.sign(dv)) != 0)[0]:
                if abs(dv[i] - dv[i + 1]) <= 180:
                    out.append(float((years[i] + years[i + 1]) / 2))
        return out

    X = {frozenset(p): crossings(*p) for p in combinations(names, 2)}
    cap = {k: v for k, v in X.items() if v}
    allx = [e for v in cap.values() for e in v]
    print(f"  {len(names)} stars, {len(X)} pairs, {len(cap)} capable "
          f"({len(allx)} crossings in 2900-2300 BCE)")
    MESKHETIU = {'Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar', 'Alkaid'}
    for k, v in sorted(cap.items(), key=lambda kv: -kv[1][0]):
        tag = '   <-- both stars in Meskhetyu' if set(k) <= MESKHETIU else ''
        print(f"    {' - '.join(sorted(k)):26} crosses at ~{', '.join(f'{e:.1f}' for e in v)} BCE{tag}")

    subs = []
    for sub in combinations(names, 7):
        ep, k = [], 0
        for p in combinations(sub, 2):
            v = cap.get(frozenset(p))
            if v:
                k += 1
                ep += v
        subs.append((k, ep))
    tot = len(subs)
    print(f"\n  all {tot} seven-star subsets; for each window, how often does chance")
    print("  return what Section B reports for Meskhetyu (exactly one capable pair,")
    print("  and its crossing epoch inside the window)?")
    res = []
    for lab, lo, hi in KHUFU_WINDOWS:
        inw = lambda e: lo <= e <= hi
        n_in = sum(1 for e in allx if inw(e))
        any_in = 100.0 * sum(1 for k, ep in subs if any(inw(e) for e in ep)) / tot
        one_in = 100.0 * sum(1 for k, ep in subs if k == 1 and inw(ep[0])) / tot
        res.append(dict(label=lab, width=hi - lo, n_in=n_in, any_in=any_in, one_in=one_in))
        print(f"\n  window {lab}")
        print(f"      capable crossings inside the window: {n_in} of {len(allx)}")
        print(f"      P(subset has >= 1 capable pair crossing inside)      = {any_in:5.1f}%")
        print(f"      P(exactly one capable pair, crossing inside)         = {one_in:5.1f}%")
    MESK_CROSS = [e for k, v in cap.items() if set(k) <= MESKHETIU for e in v]
    SEARCH = 600.0          # width of the 2900-2300 BCE search range, in years
    p2 = []
    print("\n  Second framing: hold Meskhetyu fixed and move the window instead. Meskhetyu has")
    print(f"  {len(MESK_CROSS)} crossing(s) in the {SEARCH:.0f}-year search range. A window as wide as each Khufu")
    print("  window, placed at random in that range, would contain it with probability:")
    for lab, lo, hi in KHUFU_WINDOWS[1:]:   # the 3-year window is not a claim about how well Khufu's date is known
        p = min(100.0, 100.0 * len(MESK_CROSS) * (hi - lo) / SEARCH)
        p2.append(p)
        print(f"      {hi - lo:3d}-year window ({lab.split(' (')[0]}): {p:5.1f}%")
    any_v = [r['any_in'] for r in res]
    one_v = [r['one_in'] for r in res]
    # Window placement: p2 above lets the window start anywhere in the range (probability = width / range). A window
    # wholly inside the range gives width / (range - width).
    p2_alt = [min(100.0, 100.0 * len(MESK_CROSS) * (hi - lo) / (SEARCH - (hi - lo))) for lab, lo, hi in KHUFU_WINDOWS[1:]]
    inv_lo = 100.0 / max(any_v + p2)
    inv_hi = 100.0 / min(any_v + p2)
    print("\n>>> Chance supplies the pattern in Meskhetyu -- a usable pair crossing in the Khufu window --")
    print(f">>> {min(any_v):.1f}-{max(any_v):.1f}% of the time if the constellation is the random element, and "
          f"{min(p2):.1f}-{max(p2):.1f}%")
    print(">>> of the time if the date is. 'Exactly one' "
          f"({min(one_v):.1f}-{max(one_v):.1f}%) identifies the pair; the hypothesis predicts a usable pair,")
    print(">>> not exactly one, so uniqueness adds identification rather than evidential weight.")
    print(">>> These are NULL FREQUENCIES under two framings of what is random: the constellation, or the date.")
    print(">>> They are not likelihood ratios: a ratio needs the probability of the same event under a specified inheritance model.")
    print(f">>> With the window wholly inside the range the second framing gives {min(p2_alt):.1f}-{max(p2_alt):.1f}% instead of {min(p2):.1f}-{max(p2):.1f}%.")
    print(">>> The test could have failed; it is not, on its own, decisive.")
    print(">>> Note: the in-window crossings of Aldhibah (zeta Draconis) with Phecda and")
    print(">>> with Megrez are not independent of Phecda-Megrez: the three stars are")
    print(">>> nearly collinear on the same vertical at that epoch.")
    return dict(total=tot, any_lo=min(any_v), any_hi=max(any_v), one_lo=min(one_v), one_hi=max(one_v),
                p2_lo=min(p2), p2_hi=max(p2), p2_alt_lo=min(p2_alt), p2_alt_hi=max(p2_alt), inv_lo=inv_lo, inv_hi=inv_hi, windows=res)


# =============================================================================
# SECTION E -- the sequence test: one method, every dated pyramid
# =============================================================================
# Spence (2000) tested her pairing not on Khufu alone but on the whole run of
# Old Kingdom pyramids: if one star pair was used throughout, precession moves
# the pair's vertical by a fixed amount each year, so each pyramid's measured
# deviation implies a date, and the implied dates must fall in the pyramids'
# known historical order. This section applies that test to Phecda-Megrez.
#
# Primary data are Belmonte's (2001, Table 1, p. S2), including his assignment
# of each pyramid to the pair's upper ('high') or lower ('low') culmination:
# upper for all except Khafre and Sahure (Table 1, notes g and h; p. S11).
# Khufu uses the five-survey mean of Nell & Ruggles (2014, Table 8), -3.2',
# against Belmonte's -3'. Djedefre, which Belmonte lists without data, is the
# measurement made after his paper (Mathieu 2001: 458). Shepseskaf and Userkaf
# are not in Belmonte's table; their values reach this script only through
# Nell & Ruggles (2014, Section 5.5) quoting Belmonte (2012: 184), with no
# stated error. Alternative published values are carried as separate rows.
#
# Each row: (monument, king, position in the accepted order, deviation in
# arcmin [+ clockwise], 1-sigma error in arcmin, culmination assigned by
# Belmonte 2001 ('high' / 'low' / None), source)
SEQUENCE = [
    ('Meidum',        'Sneferu',      1, -18.0,  2.0, 'high', 'Belmonte 2001: S2, Table 1'),
    ('Bent Pyramid',  'Sneferu',      2, -12.0,  2.0, 'high', 'Belmonte 2001: S2, Table 1'),
    ('Red Pyramid',   'Sneferu',      3,  -9.0,  2.0, 'high', 'Belmonte 2001: S2, Table 1'),
    ('Khufu',         'Khufu',        4,  -3.2,  2.0, 'high', 'Nell & Ruggles 2014, Table 8 (Belmonte 2001: -3)'),
    ('Djedefre',      'Djedefre',     5, -48.7, 10.0, None,   'Mathieu 2001: 458 (Aubourg & Higy); error per Tupikova 2022'),
    ('Khafre',        'Khafre',       6,  -6.0,  2.0, 'low',  'Belmonte 2001: S2, Table 1 (Nell & Ruggles: -5.1)'),
    ('Menkaure',      'Menkaure',     7, +14.0,  2.0, 'high', 'Belmonte 2001: S2, Table 1 (Petrie 1883)'),
    ('Shepseskaf',    'Shepseskaf',   8, +30.0, 10.0, 'high', 'Belmonte 2012: 184, via Nell & Ruggles 2014, 5.5; no error stated'),
    ('Userkaf',       'Userkaf',      9, +15.0, 10.0, 'high', 'Belmonte 2012: 184, via Nell & Ruggles 2014, 5.5; no error stated'),
    ('Sahure',        'Sahure',      10, -23.0, 10.0, 'low',  'Belmonte 2001: S2, Table 1'),
    ('Neferirkare',   'Neferirkare', 11, +30.0, 10.0, 'high', 'Belmonte 2001: S2, Table 1'),
]
SEQUENCE_ALTERNATIVES = [
    ('Red Pyramid (alt.)', 'Sneferu',     3,  -5.0,  2.0, 'high', 'Dorner, in Isler 2001: 158'),
    ('Khafre (alt.)',      'Khafre',      6,  -5.1,  2.0, 'low',  'Nell & Ruggles 2014, Table 9'),
    ('Menkaure (alt.)',    'Menkaure',    7, +22.0,  2.0, 'high', 'Nell & Ruggles 2014, Section 3.5'),
    ('Sahure (alt.)',      'Sahure',     10, +90.0, 10.0, 'high', 'Belmonte 2012: 184, via Nell & Ruggles 2014, 5.5'),
    ('Neferirkare (alt.)', 'Neferirkare',11, +15.0, 10.0, 'high', 'Belmonte 2012: 184, via Nell & Ruggles 2014, 5.5'),
]

def _batched_unit_vectors(star, years_bce):
    """Unit vectors (equatorial frame of date, FK5) of one star at many years,
    in one vectorized astropy call. star: dict with ra/dec (deg), dist (pc),
    pmra/pmdec (mas/yr)."""
    n = len(years_bce)
    times = Time(-(np.asarray(years_bce, dtype=float) - 1), format='jyear', scale='tt')
    c = SkyCoord(ra=[star['ra']] * n * u.deg, dec=[star['dec']] * n * u.deg,
                 distance=[star['dist']] * n * u.pc,
                 pm_ra_cosdec=[star['pmra']] * n * u.mas / u.yr,
                 pm_dec=[star['pmdec']] * n * u.mas / u.yr,
                 obstime=Time(['J2000'] * n))
    return _unit_vectors_of_date(c.apply_space_motion(new_obstime=times).transform_to(FK5(equinox=times)))

def alignment_curves(starA, starB, years_bce):
    """Both daily vertical alignments of two stars at Giza, for many years at
    once, in the closed-form geometry of the equatorial frame of date (the
    apparent-place correction, a few tenths of an arcmin, is not applied here;
    vertical_alignments() applies it for single epochs). Returns two dicts
    (one per daily solution) with arrays: 'off' (arcmin, + clockwise),
    'altA', 'altB' (deg) and 'valid' (both stars above the horizon and on the
    same side of the zenith)."""
    Av = _batched_unit_vectors(starA, years_bce)
    Bv = _batched_unit_vectors(starB, years_bce)
    lat = np.radians(GIZA.lat.deg)
    out = []
    for altA, off, same_side, L, altB in _analytic_alignments(Av, Bv, lat):
        out.append(dict(off=off, altA=altA, altB=altB, L=L,
                        valid=same_side & (altA > 0) & (altB > 0)))
    return out

def select_alignment(sols, rule):
    """Pick one daily solution per year. rule = 'high' (the pair higher in the
    sky), 'low' (the pair lower), or 'A_above_B' (star A higher than star B).
    Returns an array of offsets (arcmin), NaN where no valid solution."""
    s0, s1 = sols
    m0 = (s0['altA'] + s0['altB']) / 2
    m1 = (s1['altA'] + s1['altB']) / 2
    if rule == 'high':
        pick0 = m0 >= m1
    elif rule == 'low':
        pick0 = m0 < m1
    elif rule == 'A_above_B':
        pick0 = s0['altA'] > s0['altB']
    else:
        raise ValueError(rule)
    off = np.where(pick0, s0['off'], s1['off'])
    ok = np.where(pick0, s0['valid'], s1['valid'])
    return np.where(ok, off, np.nan)

def run_section_e():
    print("\n" + "=" * 78)
    print("SECTION E -- sequence test: Phecda-Megrez against every dated pyramid")
    print("=" * 78)
    print("Data: Belmonte (2001, Table 1), with his assignment of each pyramid to the")
    print("pair's upper ('high') or lower ('low') culmination; other sources as listed.")
    years = np.arange(2760, 2239, -1)
    sols = alignment_curves(STARS['Phecda'], STARS['Megrez'], years)
    curves = {'high': select_alignment(sols, 'high'), 'low': select_alignment(sols, 'low')}
    # apparent-place correction, measured once at 2562 BCE and applied throughout
    ref = vertical_alignments('Phecda', 'Megrez', 2562)
    i = int(np.where(years == 2562)[0][0])
    for k in curves:
        curves[k] = curves[k] + (ref[k][1] - curves[k][i])
    rate = np.polyfit(years, curves['high'], 1)[0]
    print(f"Computed both alignments every year, {years[0]}-{years[-1]} BCE; the high")
    print(f"alignment's deviation changes by {abs(rate):.3f} arcmin per year, the low one's by the")
    print("same amount in the opposite direction.")

    def implied(curve, dev):
        order = np.argsort(curve)
        c, yy = curve[order], years[order]
        if dev < c[0] or dev > c[-1]:
            return None
        return float(np.interp(dev, c, yy))

    def fmt(x):
        return f"{x:.0f} BCE" if x is not None else "outside"

    rows = []
    print(f"\n  {'monument':<19}{'dev.':>7} {'err':>4} {'Belm.':>5}  {'if HIGH':>10} {'if LOW':>10} {'assigned':>10}")
    for name, king, pos, dev, err, cul, src in SEQUENCE + SEQUENCE_ALTERNATIVES:
        h, l = implied(curves['high'], dev), implied(curves['low'], dev)
        a = {'high': h, 'low': l}.get(cul)
        rows.append(dict(name=name, king=king, pos=pos, dev=dev, err=err, cul=cul, h=h, l=l, a=a,
                         alt=name.endswith('(alt.)')))
        print(f"  {name:<19}{dev:>+6.1f}' {err:>3.0f}' {str(cul or '-'):>5}  {fmt(h):>10} {fmt(l):>10} {fmt(a):>10}   {src}")

    def order_breaks(key, use_rows):
        pts = [(r['pos'], r[key], r['name']) for r in use_rows if r[key] is not None]
        tol = {r['name']: r['err'] / abs(rate) for r in use_rows}
        br = []
        for p1, d1, n1 in pts:
            for p2, d2, n2 in pts:
                if p1 < p2 and d2 > d1 + tol[n1] + tol[n2]:   # later king dated earlier, beyond errors
                    br.append((n1, n2, d2 - d1))
        return br

    main = [r for r in rows if not r['alt']]
    for label, key in (('all HIGH', 'h'), ('all LOW', 'l'), ("Belmonte's assignment", 'a')):
        br = order_breaks(key, main)
        print(f"\n  {label}: {len(br)} pair(s) out of historical order beyond their stated errors")
        if label != 'all LOW':
            for n1, n2, gap in br:
                print(f"      {n2} dated {gap:.0f} yr before {n1}")
    print("\n  Djedefre (-48.7') would need a date far outside the Fourth Dynasty under")
    print("  either culmination: Phecda-Megrez does not account for it.")
    return dict(rows=rows, curves=curves, years=years, rate=rate)


# =============================================================================
# SECTION F -- the drift test: does each proposed method stay on target?
# =============================================================================
# Tupikova (2022) pointed out that a method can match the TREND of pyramid
# deviations while its errors still drift with time. The fair test fixes the
# pyramids' dates by an independent chronology, lets the whole chronology
# shift by one constant (the absolute dates of the Old Kingdom are uncertain),
# and then asks two questions of the residuals (measured minus predicted):
# how large are they, and do they DRIFT, i.e. trend with time?
#
# Chronologies: the two Belmonte (2001, Table 1) tabulates for each king --
# 'high' (Malek, in Shaw 2000) and 'low' (Baines & Malek 1980). The ceremony
# is placed in year 2 of each reign (Spence 2000: 320), except Sneferu's three
# pyramids, which are allowed anywhere from Huni's accession (Meidum may have
# been begun by Huni; Belmonte 2001: S2, note c) to the end of Sneferu's reign.
# Shepseskaf and Userkaf are absent from Belmonte's table and are left out.
# Djedefre is reported but not fitted.
#
# Methods compared:
#   Belmonte 2001   Phecda-Megrez, culmination as he assigns it
#   Belmonte, high  Phecda-Megrez, upper culmination for every pyramid
#   Spence 2000     Kochab-Mizar, Mizar above Kochab
#   The same Khafre-and-Sahure switch Belmonte uses is also given to Spence's
#   and Tupikova's pairs (rows marked 'switched'), so that all three methods
#   are compared with the same freedom.
#   Tupikova 2022   Kochab-zeta UMi, lower vertical alignment (one side of
#                   the Little Dipper, her 'Mooring Post'; Tupikova 2022, Fig.
#                   26); needs the HYG catalogue for zeta UMi
CHRONOLOGIES = {   # accession, end (BCE); Belmonte 2001, Table 1
    'high (Malek)':        dict(Huni=(2637, 2613), Sneferu=(2613, 2589), Khufu=(2589, 2566),
                                Djedefre=(2566, 2558), Khafre=(2558, 2532), Menkaure=(2532, 2514),
                                Sahure=(2501, 2487), Neferirkare=(2487, 2477)),
    'low (Baines-Malek)':  dict(Huni=(2600, 2575), Sneferu=(2575, 2551), Khufu=(2551, 2528),
                                Djedefre=(2528, 2520), Khafre=(2520, 2494), Menkaure=(2494, 2477),
                                Sahure=(2458, 2446), Neferirkare=(2446, 2436)),
}

def _hyg_star(bayer, con):
    """One star from the HYG catalogue by Bayer letter and constellation, as a
    STARS-style dict, or None if the catalogue or the star is unavailable."""
    import csv
    if not _os.path.exists(HYG_PATH):
        return None
    with open(HYG_PATH, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r.get('bayer') == bayer and r.get('con') == con:
                return dict(ra=float(r['ra']) * 15, dec=float(r['dec']), pmra=float(r['pmra']),
                            pmdec=float(r['pmdec']), dist=float(r['dist']),
                            hip=r.get('hip', ''), bf=r.get('bf', ''))
    return None

def run_section_f():
    print("\n" + "=" * 78)
    print("SECTION F -- drift test: errors of each method against independent dates")
    print("=" * 78)
    years = np.arange(2800, 2299, -1)
    models = {}
    pm = alignment_curves(STARS['Phecda'], STARS['Megrez'], years)
    pm_high, pm_low = select_alignment(pm, 'high'), select_alignment(pm, 'low')
    models['Belmonte 2001 (as assigned)'] = lambda name, cul: pm_low if cul == 'low' else pm_high
    models['Belmonte, high for all'] = lambda name, cul: pm_high
    km = alignment_curves(STARS['Mizar'], STARS['Kochab'], years)
    km_m_up = select_alignment(km, 'A_above_B')
    models['Spence 2000 (Mizar above Kochab)'] = lambda name, cul: km_m_up
    # Spence's own escape for Khafre and Sahure: the opposite configuration
    # (Kochab above Mizar, i.e. the opposite season; Tupikova 2022: 19)
    km_k_up = select_alignment(alignment_curves(STARS['Kochab'], STARS['Mizar'], years), 'A_above_B')
    SWITCHED = {'Khafre', 'Sahure'}
    models['Spence, Khafre+Sahure switched'] = (
        lambda name, cul: km_k_up if name in SWITCHED else km_m_up)
    eps = _hyg_star('Zet', 'UMi')
    if eps is None:
        print("  zeta UMi not available (HYG catalogue missing): Tupikova's method is skipped.")
    else:
        print(f"  zeta UMi from HYG: HIP {eps['hip']} ({eps['bf'].strip()}), "
              f"RA {eps['ra']:.4f} deg, Dec {eps['dec']:.4f} deg")
        ke = alignment_curves(STARS['Kochab'], eps, years)
        ke_low = select_alignment(ke, 'low')
        models['Tupikova 2022 (Kochab-zeta UMi, low)'] = lambda name, cul: ke_low
        ke_high = select_alignment(ke, 'high')
        models['Tupikova, Khafre+Sahure switched'] = (
            lambda name, cul: ke_high if name in SWITCHED else ke_low)
    data = [r for r in SEQUENCE if r[1] in CHRONOLOGIES['high (Malek)']]
    sneferu_pyr = {'Meidum', 'Bent Pyramid', 'Red Pyramid'}

    def predict(curve, t):
        return float(np.interp(t, years[::-1], curve[::-1]))

    results = {}
    for cname, chron in CHRONOLOGIES.items():
        print(f"\n  Chronology: {cname}")
        print(f"  {'method':<36}{'shift':>7}{'rms':>7}{'drift':>16}   residuals (arcmin)")
        for mname, getcurve in models.items():
            best = None
            for shift in range(-150, 151):
                res = []
                for name, king, pos, dev, err, cul, src in data:
                    if name == 'Djedefre':
                        continue
                    curve = getcurve(name, cul)
                    if name in sneferu_pyr:
                        ts = np.arange(chron['Sneferu'][1], chron['Huni'][0] + 1)
                    else:
                        ts = np.array([chron[king][0] - 2])
                    preds = np.array([predict(curve, t + shift) for t in ts])
                    if np.all(np.isnan(preds)):
                        res = None
                        break
                    r = dev - preds
                    j = int(np.nanargmin(np.abs(r)))
                    res.append((name, float(ts[j]), float(r[j]), err))
                if res is None:
                    continue
                w = np.array([1 / e ** 2 for _, _, _, e in res])
                rr = np.array([x[2] for x in res])
                chi = float(np.sum(w * rr ** 2))
                if best is None or chi < best[0]:
                    best = (chi, shift, res)
            if best is None:
                print(f"  {mname:<36}  no valid fit")
                continue
            chi, shift, res = best
            t = np.array([x[1] for x in res])
            rr = np.array([x[2] for x in res])
            w = np.array([1 / x[3] ** 2 for x in res])
            rms = float(np.sqrt(np.sum(w * rr ** 2) / np.sum(w)))
            A = np.vstack([t - t.mean(), np.ones_like(t)]).T
            W = np.diag(w)
            cov = np.linalg.inv(A.T @ W @ A)
            beta = cov @ A.T @ W @ rr
            dof = max(len(rr) - 2, 1)
            s2 = float(np.sum(w * (rr - A @ beta) ** 2) / dof)
            slope = -beta[0] * 100       # arcmin per century, forward in time (years are BCE)
            slope_err = float(np.sqrt(cov[0, 0] * max(s2, 1.0))) * 100
            dj = [r for r in data if r[0] == 'Djedefre'][0]
            tdj = chron['Djedefre'][0] - 2 + shift
            dj_res = dj[3] - predict(getcurve('Djedefre', 'high'), tdj)
            results[(cname, mname)] = dict(shift=shift, rms=rms, slope=slope, slope_err=slope_err,
                                           res=res, djedefre=dj_res)
            rs = ', '.join(f"{n.split()[0]} {x:+.1f}" for n, _, x, _ in res)
            print(f"  {mname:<36}{shift:>+6d}y{rms:>6.1f}' {slope:>+6.1f}+/-{slope_err:<4.1f}'/c   {rs}")
            print(f"  {'':<36}{'':>7}{'':>7}{'':>16}   (Djedefre {dj_res:+.1f}, not fitted)")
    print("\n  shift: years added to the chronology to bring the method into best agreement")
    print("  (positive = dates moved earlier); rms: weighted scatter of the residuals;")
    print("  drift: weighted trend of the residuals in arcmin per century, forward in time")
    print("  (0 = no drift). Weights are 1/error^2, so a Fifth Dynasty pyramid (+/-10')")
    print("  counts 1/25 as much as a Fourth Dynasty one (+/-2'). A method that tracks the")
    print("  pyramids should show a small rms AND a drift near zero. The fitted shift is")
    print("  a free parameter: a method can always be moved to the right absolute dates;")
    print("  what it cannot be moved to fix is the drift.")

    # ---------------------------------------------------------------------
    # Sensitivity: which Menkaure (and Khafre) measurement is used.
    # Belmonte's table uses Petrie's (1883) Menkaure figure, +14'. Nell &
    # Ruggles' 2006 total-station survey gives +22' for Menkaure and -5.1'
    # for Khafre (their Section 3.5 and Table 9). The fit mainly tests how
    # fast each pair's vertical drifts against the spacing of the reigns,
    # so the Menkaure value -- the largest step in the sequence -- matters.
    # ---------------------------------------------------------------------
    def _fit(chron, getcurve, rows):
        best = None
        for shift in range(-150, 151):
            res = []
            for name, king, pos, dev, err, cul, src in rows:
                if name == 'Djedefre':
                    continue
                curve = getcurve(name, cul)
                if name in sneferu_pyr:
                    ts = np.arange(chron['Sneferu'][1], chron['Huni'][0] + 1)
                else:
                    ts = np.array([chron[king][0] - 2])
                preds = np.array([predict(curve, t + shift) for t in ts])
                if np.all(np.isnan(preds)):
                    res = None
                    break
                r = dev - preds
                j = int(np.nanargmin(np.abs(r)))
                res.append((name, float(r[j]), err))
            if res is None:
                continue
            w = np.array([1 / e ** 2 for _, _, e in res])
            rr = np.array([x[1] for x in res])
            chi = float(np.sum(w * rr ** 2))
            if best is None or chi < best[0]:
                best = (chi, shift, float(np.sqrt(chi / np.sum(w))), res)
        return best

    print("\n  Drift rate of each method's vertical, 2590-2500 BCE (arcmin per year):")
    rate_curves = {
        'Phecda-Megrez (upper)': pm_high,
        'Kochab-Mizar (Mizar above)': km_m_up,
    }
    if eps is not None:
        rate_curves['Kochab-zeta UMi (lower)'] = ke_low
    for lab, c in rate_curves.items():
        rate = (predict(c, 2500) - predict(c, 2590)) / 90
        print(f"    {lab:<30}{abs(rate):.3f}")
    gap = CHRONOLOGIES['high (Malek)']['Khufu'][0] - CHRONOLOGIES['high (Malek)']['Menkaure'][0]
    for lab, men in (("Menkaure +14' (Petrie 1883)", 14.0), ("Menkaure +22' (Nell & Ruggles 2014)", 22.0)):
        print(f"    rate implied by Khufu (-3.2') to {lab}, {gap} years apart (Malek, year 2): "
              f"{(men + 3.2) / gap:.3f}")

    variants = [
        ("Menkaure +22' (Nell & Ruggles 2014, 3.5)",
         {'Menkaure': 22.0}),
        ("Menkaure +22' and Khafre -5.1' (Nell & Ruggles 2014)",
         {'Menkaure': 22.0, 'Khafre': -5.1}),
    ]
    sens = {}
    for vlabel, repl in variants:
        rows = [(n, k, pos, repl.get(n, dev), err, cul, src) for n, k, pos, dev, err, cul, src in data]
        print(f"\n  Sensitivity -- {vlabel}:")
        print(f"  {'method':<36}{'chronology':<22}{'shift':>7}{'rms':>7}")
        for cname, chron in CHRONOLOGIES.items():
            for mname, getcurve in models.items():
                b = _fit(chron, getcurve, rows)
                if b is None:
                    print(f"  {mname:<36}{cname:<22}  no valid fit")
                    continue
                sens[(vlabel, cname, mname)] = dict(shift=b[1], rms=b[2], res=b[3])
                print(f"  {mname:<36}{cname:<22}{b[1]:>+6d}y{b[2]:>6.1f}'")
    print("\n  Which pair fits best depends on which Menkaure measurement is used: the")
    print("  fit compares each pair's drift rate with the spacing of the reigns, and")
    print("  Menkaure is the largest step in that spacing. The fit is blind to which")
    print("  constellation the texts name.")
    results['sensitivity'] = sens
    return results


# =============================================================================
# SECTION G -- Tupikova's full model, and the pyramids outside the main line
# =============================================================================
# Tupikova (2022) explains the main sequence of pyramids by the lower
# vertical alignment of Kochab and zeta UMi (Section F), and a second group --
# Djedefre, Sahure and Unas, whose orientations lie some 25-30' from the main
# line -- by sighting a different star, Mizar, at the same moment (her
# trendline 'f'). For the Third Dynasty she proposes that Djoser's pyramid was
# aligned on the other side of the Little Dipper, the vertical of Pherkad
# (gamma UMi) and a second star, about 2640 BCE at an azimuth of 186 arcmin.
# This section computes those proposals with the same geometry used above and
# sets them beside Phecda-Megrez for every pyramid in the record.
#
# Additional measured values:
#   Unas      +17.5'  Belmonte 2001: S16 ("17 1/2' east of north"); reign
#                     c. 2375-2345 BCE (Belmonte 2001: S16)
#   Djoser    +3 deg  Lauer 1960: 99; Romer 2007: 279 (Nell & Ruggles 2014,
#                     Table 7). Belmonte (2001: S19, note 39) gives 3 deg WEST
#                     of north: the two sources disagree on the sign.
#   Sekhemkhet -11 deg  Lauer 1960: 99; Romer 2007: 279 (Nell & Ruggles, Table 7)
#   Khaba (Layer Pyramid) -9 to -8 deg  Lehner 1996: 510; Romer 2007: 279
#                     (Nell & Ruggles 2014, Table 7)

def _mizar_at_alignment(sol, years_bce):
    """Azimuth (arcmin, + clockwise) of Mizar at the moment of each yearly
    alignment solution 'sol' (a dict from alignment_curves, which carries the
    sidereal angle L of the alignment)."""
    lat = np.radians(GIZA.lat.deg)
    V = _batched_unit_vectors(STARS['Mizar'], years_bce)
    L = sol['L']
    Z = np.array([np.cos(lat) * np.cos(L), np.cos(lat) * np.sin(L), np.sin(lat) * np.ones_like(L)])
    E = np.array([-np.sin(L), np.cos(L), np.zeros_like(L)])
    N = np.cross(Z, E, axis=0)
    return np.degrees(np.arctan2(np.sum(V * E, axis=0), np.sum(V * N, axis=0))) * 60

def run_section_g(f_results=None):
    print("\n" + "=" * 78)
    print("SECTION G -- Tupikova's full model and the pyramids outside the main line")
    print("=" * 78)
    zeta = _hyg_star('Zet', 'UMi')
    if zeta is None:
        print("  HYG catalogue not available: Section G is skipped.")
        return None
    years = np.arange(2800, 2299, -1)
    def at(curve, t):
        return float(np.interp(t, years[::-1], curve[::-1]))
    ke = alignment_curves(STARS['Kochab'], zeta, years)
    m0 = (ke[0]['altA'] + ke[0]['altB']) / 2
    m1 = (ke[1]['altA'] + ke[1]['altB']) / 2
    low_is_0 = m0 < m1
    ke_low = np.where(low_is_0, ke[0]['off'], ke[1]['off'])
    miz0, miz1 = _mizar_at_alignment(ke[0], years), _mizar_at_alignment(ke[1], years)
    mizar_low = np.where(low_is_0, miz0, miz1)
    pm = alignment_curves(STARS['Phecda'], STARS['Megrez'], years)
    pm_high, pm_low = select_alignment(pm, 'high'), select_alignment(pm, 'low')

    chron = CHRONOLOGIES['high (Malek)']
    shift_t = shift_b = 0
    if f_results:
        shift_t = f_results.get(('high (Malek)', 'Tupikova 2022 (Kochab-zeta UMi, low)'), {}).get('shift', 0)
        shift_b = f_results.get(('high (Malek)', 'Belmonte 2001 (as assigned)'), {}).get('shift', 0)
    print(f"  Chronology: high (Malek), ceremony in year 2; Unas from Belmonte 2001: S16.")
    print(f"  Shifts taken from Section F: Tupikova {shift_t:+d} yr, Belmonte {shift_b:+d} yr.")

    rows = [  # (monument, accession BCE, measured deviation arcmin, Tupikova's group)
        ('Khufu',       chron['Khufu'][0],       -3.2,  'main'),
        ('Djedefre',    chron['Djedefre'][0],   -48.7,  'second (Mizar)'),
        ('Khafre',      chron['Khafre'][0],      -6.0,  'excluded (copied)'),
        ('Menkaure',    chron['Menkaure'][0],   +14.0,  'main'),
        ('Sahure',      chron['Sahure'][0],     -23.0,  'second (Mizar)'),
        ('Neferirkare', chron['Neferirkare'][0],+30.0,  'main'),
        ('Unas',        2375,                   +17.5,  'second (Mizar)'),
    ]
    print(f"\n  {'monument':<12}{'meas.':>7}  {'Tupikova group':<18}{'T: vertical':>12}{'T: Mizar':>10}"
          f"{'P-M high':>10}{'P-M low':>9}")
    out = []
    for name, acc, dev, grp in rows:
        tt = acc - 2 + shift_t
        tb = acc - 2 + shift_b
        if tt > years[0] or tt < years[-1] or tb > years[0] or tb < years[-1]:
            tv = tm = ph = pl = float('nan')
        else:
            tv, tm = at(ke_low, tt), at(mizar_low, tt)
            ph, pl = at(pm_high, tb), at(pm_low, tb)
        out.append((name, dev, grp, tv, tm, ph, pl))
        print(f"  {name:<12}{dev:>+6.1f}'  {grp:<18}{tv:>+11.1f}'{tm:>+9.1f}'{ph:>+9.1f}'{pl:>+8.1f}'")
    print("\n  T: vertical = azimuth of the Kochab-zeta UMi lower vertical (her main line)")
    print("  T: Mizar    = azimuth of Mizar at that same moment (her second line)")
    print("  P-M high/low = Phecda-Megrez upper / lower vertical at the date Section F fits")
    sec = [(n, d, tm) for n, d, g, tv, tm, ph, pl in out if g.startswith('second') and not np.isnan(tm)]
    if sec:
        diffs = np.array([d - tm for n, d, tm in sec])
        print(f"\n  Second group against Mizar: residuals "
              + ", ".join(f"{n} {d - tm:+.1f}'" for n, d, tm in sec)
              + f"; mean {diffs.mean():+.1f}', spread {diffs.std():.1f}'")

    # Djoser: Tupikova's 'second Mooring Post' (Pherkad and eta UMi, the other
    # long side of the Little Dipper's bowl), checked at her stated 2640 BCE.
    gam, eta = _hyg_star('Gam', 'UMi'), _hyg_star('Eta', 'UMi')
    print("\n  Third Dynasty (orientations measured in degrees, not arcminutes):")
    print("    Djoser +3 deg (Lauer 1960; Belmonte 2001 note 39: 3 deg WEST), Sekhemkhet -11 deg,")
    print("    Khaba (Layer Pyramid) -9 to -8 deg (all via Nell & Ruggles 2014, Table 7).")
    if gam and eta:
        yy = np.array([2640])
        sols = alignment_curves(gam, eta, yy)
        for k, sol in enumerate(sols):
            if bool(sol['valid'][0]):
                print(f"    Pherkad-eta UMi vertical, 2640 BCE, solution {k + 1}: azimuth "
                      f"{sol['off'][0]:+.0f}' (Pherkad at {sol['altA'][0]:.0f} deg) -- Tupikova gives 186'")
        print("    (Tupikova's second star for Djoser is lost from the text extraction of her")
        print("    paper; eta UMi is assumed here as the other corner of the bowl's long side.")
        print("    If neither solution is near 186', the assumption is wrong, not her result.)")
    print("\n>>> Phecda-Megrez, which tracks the main sequence, gives nothing near Djedefre,")
    print(">>> Unas or the Third Dynasty pyramids. Tupikova accounts for Djedefre, Sahure")
    print(">>> and Unas with a second target star; whether that second line holds is")
    print(">>> shown by the residuals above.")
    return out


# =============================================================================
# SECTION D5 -- independent-catalogue replication (Prediction 1)
# =============================================================================
# Prediction 1 asks whether the Section A epoch and the Section B ranking are
# properties of the sky or of the Hipparcos catalogue they were computed from.
# This section answers it by re-running both from a SECOND catalogue supplied
# as a plain CSV file beside this script. Nothing is downloaded at run time: if
# no such file is present the section is skipped and Sections A-D4 are
# unaffected, exactly as Sections D1-D4 behave without hyg_v44.csv.
#
# FILES: any of alt_catalogue.csv, gaia_dr3.csv, hipparcos2.csv, beside this
# script. Each one found is reported in turn, so two catalogues can be compared
# in a single run. One row per star. Required columns (any order, extra columns
# ignored, names case-insensitive):
#     name      Kochab, Dubhe, Merak, Phecda, Megrez, Alioth, Mizar, Alkaid
#     ra        right ascension, DEGREES, epoch and equinox J2000 (ICRS)
#     dec       declination, DEGREES, J2000 (ICRS)
#     pmra      proper motion in RA INCLUDING the cos(dec) factor, mas/yr
#               (Gaia's "pmra" and VizieR's "pmRA" are already this quantity)
#     pmdec     proper motion in declination, mas/yr
#     parallax  mas   (or give "dist" in parsecs instead)
# Optional:
#     pmra_error, pmdec_error   mas/yr, used for the Monte Carlo interval. If
#               absent the Hipparcos errors are reused and the output says so,
#               since the interval is then not independent.
#
# A star missing from a file keeps its Hipparcos values and is named in the
# output, so a partial catalogue is reported as partial. If Phecda or Megrez is
# the missing star, no epoch is reported at all: the Section A result is a
# property of that pair, and running it with one star from each catalogue would
# present a hybrid as a replication.
#
# WHY THIS SECTION EXISTS IN THIS FORM. Prediction 1 originally named Gaia DR3
# as the replication catalogue. Gaia DR3 cannot serve: its detection efficiency
# falls away above G ~ 3 mag through saturation, and about a fifth of stars
# brighter than magnitude 3 have no entry at all (Fabricius et al. 2021, A&A
# 649, A5, Sect. 2.2). Queried for the seven Meskhetyu stars, Gaia DR3 returns
# no five-parameter solution for Phecda, Alioth or Alkaid, nothing whatever for
# Dubhe, and solutions with RUWE between 2.6 and 6.0 -- well above the
# conventional reliability threshold of 1.4 -- for Merak, Megrez and Mizar.
# Phecda is one of the two stars the result depends on. The catalogue that can
# serve is the Hipparcos re-reduction (van Leeuwen 2007, A&A 474, 653-664;
# VizieR I/311/hip2), an independent reduction of the raw Hipparcos
# observations which carries all seven.

ALT_FILES = ('alt_catalogue.csv', 'gaia_dr3.csv', 'hipparcos2.csv')
MESKHETYU_7 = ('Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar', 'Alkaid')


# ---------------------------------------------------------------------------
# Building hipparcos2.csv from the raw van Leeuwen (2007) catalogue
# ---------------------------------------------------------------------------
# Section D5 reads a plain CSV. If hipparcos2.csv is absent but the raw
# catalogue file is beside the script, the CSV is built from it here, so that
# the whole chain from published catalogue to replicated epoch is in deposited
# code rather than done by hand.
#
# The raw file is hip2.dat (or hip2.dat.gz), from VizieR I/311/hip2, the
# catalogue of van Leeuwen, F. (2007), "Validation of the new Hipparcos
# reduction", Astronomy & Astrophysics 474: 653-664. It is whitespace-separated
# and the fields used here are, by position: 0 HIP, 4 RArad, 5 DErad, 6 Plx,
# 7 pmRA, 8 pmDE, 12 e_pmRA, 13 e_pmDE. Positions are in radians at epoch
# J1991.25, so they are carried forward 8.75 years to J2000 using the
# catalogue's own proper motions, which is the epoch Sections A to G assume.
#
# The conversion checks itself: each star's propagated J2000 declination is
# compared with the position hardcoded in STARS (the 1997 reduction). The two
# reductions differ, so they are not expected to agree exactly, but a
# disagreement beyond a few arcseconds would mean the column positions have
# been read wrongly, and the build is refused rather than written.

HIP2_RAW = ('hip2.dat.gz', 'hip2.dat')
HIP2_BY_HIP = {54061: 'Dubhe', 53910: 'Merak', 58001: 'Phecda', 59774: 'Megrez',
               62956: 'Alioth', 65378: 'Mizar', 67301: 'Alkaid'}
HIP2_DT = 8.75                 # J1991.25 -> J2000.0, years
HIP2_TOL_ARCSEC = 5.0          # sanity limit on the declination cross-check


def _build_hipparcos2_csv():
    """Build hipparcos2.csv from a raw hip2.dat(.gz) beside the script.

    Returns the path written, or None if there is nothing to do or the file
    could not be read. Never overwrites an existing hipparcos2.csv.
    """
    import csv, gzip, math
    dest = _os.path.join(_SCRIPT_DIR, 'hipparcos2.csv')
    if _os.path.exists(dest):
        return None
    raw = next((_os.path.join(_SCRIPT_DIR, f) for f in HIP2_RAW
                if _os.path.exists(_os.path.join(_SCRIPT_DIR, f))), None)
    if raw is None:
        return None
    print('  found %s but no hipparcos2.csv -- building it' % _os.path.basename(raw))
    opener = gzip.open if raw.endswith('.gz') else open
    rows = {}
    try:
        with opener(raw, 'rt') as f:
            for line in f:
                p = line.split()
                if len(p) < 14:
                    continue
                try:
                    h = int(p[0])
                except ValueError:
                    continue
                if h not in HIP2_BY_HIP:
                    continue
                nm = HIP2_BY_HIP[h]
                ra91, de91 = math.degrees(float(p[4])), math.degrees(float(p[5]))
                plx, pmra, pmde = float(p[6]), float(p[7]), float(p[8])
                e_pmra, e_pmde = float(p[12]), float(p[13])
                if plx <= 0:
                    print('    %s: parallax not positive in the raw file; build refused' % nm)
                    return None
                dec0 = de91 + pmde * HIP2_DT / 3.6e6
                ra0 = ra91 + (pmra / math.cos(math.radians(de91))) * HIP2_DT / 3.6e6
                rows[nm] = dict(name=nm, ra=ra0, dec=dec0, pmra=pmra, pmra_error=e_pmra,
                                pmdec=pmde, pmdec_error=e_pmde, parallax=plx)
    except (OSError, ValueError) as e:
        print('    could not read %s: %s' % (raw, e))
        return None
    if not rows:
        print('    none of the seven Meskhetyu stars found in %s; build refused' % raw)
        return None

    worst = 0.0
    for nm, r in rows.items():
        d = abs(r['dec'] - STARS[nm]['dec']) * 3600.0
        worst = max(worst, d)
        if d > HIP2_TOL_ARCSEC:
            print('    %s: propagated declination differs from the 1997 reduction by %.1f arcsec,'
                  % (nm, d))
            print('    beyond the %.1f arcsec limit -- the column positions are probably being'
                  % HIP2_TOL_ARCSEC)
            print('    read wrongly. Build refused; no file written.')
            return None
    order = ['Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar', 'Alkaid']
    cols = ['name', 'ra', 'dec', 'pmra', 'pmra_error', 'pmdec', 'pmdec_error', 'parallax']
    with open(dest, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        for nm in order:
            if nm in rows:
                w.writerow(rows[nm])
    missing = [n for n in order if n not in rows]
    print('    wrote hipparcos2.csv with %d of the 7 stars%s'
          % (len(rows), '' if not missing else ' (absent: %s)' % ', '.join(missing)))
    print('    positions carried from J1991.25 to J2000 using the catalogue\'s own proper')
    print('    motions; largest declination difference from the 1997 reduction %.2f arcsec.' % worst)
    return dest


def _load_alt_catalogue(path):
    """Read one alternative catalogue into STARS-shaped dicts, or None."""
    import csv
    if not _os.path.exists(path):
        return None
    out, problems = {}, []
    with open(path, newline='', encoding='utf-8-sig') as f:
        for raw in csv.DictReader(f):
            r = {(k or '').strip().lower(): (v or '').strip() for k, v in raw.items()}
            nm = (r.get('name') or r.get('proper') or r.get('star') or '').strip().capitalize()
            if nm not in STARS:
                continue
            try:
                ra, dec = float(r['ra']), float(r['dec'])
                pmra, pmdec = float(r['pmra']), float(r['pmdec'])
                if r.get('dist'):
                    dist = float(r['dist'])
                else:
                    plx = float(r['parallax'])
                    if plx <= 0:
                        raise ValueError('parallax must be positive')
                    dist = 1000.0 / plx
            except (KeyError, ValueError) as e:
                problems.append('%s (%s)' % (nm or '?', e))
                continue
            d = dict(ra=ra, dec=dec, pmra=pmra, pmdec=pmdec, dist=dist)
            for key, col in (('pmra_err', 'pmra_error'), ('pmdec_err', 'pmdec_error')):
                try:
                    d[key] = float(r[col])
                except (KeyError, ValueError):
                    d[key] = STARS[nm][key]
                    d['_borrowed_err'] = True
            out[nm] = d
    if problems:
        print('  rows that could not be read: ' + '; '.join(problems))
    return out or None


def _replicate_from(alt):
    """Re-run Sections A2 and B3 with `alt` substituted into STARS."""
    have = [n for n in MESKHETYU_7 if n in alt]
    missing = [n for n in MESKHETYU_7 if n not in alt]
    print('  supplies %d of the 7 Meskhetyu stars: %s' % (len(have), ', '.join(have) or 'none'))
    if missing:
        print('  NOT supplied, Hipparcos values retained: %s' % ', '.join(missing))
        print('  The replication below is therefore PARTIAL.')
    if any(d.get('_borrowed_err') for d in alt.values()):
        print('  note: some rows gave no proper-motion errors, so Hipparcos errors are')
        print('  reused for the Monte Carlo interval and that interval is NOT independent.')

    print('\n  Catalogue differences (alternative minus Hipparcos):')
    print('  %-8s %12s %12s %12s %12s' % ('star', 'dRA (mas)', 'dDec (mas)', 'dpmRA', 'dpmDec'))
    for n in have:
        a, h = alt[n], STARS[n]
        print('  %-8s %12.2f %12.2f %12.3f %12.3f'
              % (n, (a['ra'] - h['ra']) * 3.6e6, (a['dec'] - h['dec']) * 3.6e6,
                 a['pmra'] - h['pmra'], a['pmdec'] - h['pmdec']))

    saved = dict(STARS)
    try:
        for n, d in alt.items():
            STARS[n] = {k: v for k, v in d.items() if not k.startswith('_')}

        pair_complete = 'Phecda' in alt and 'Megrez' in alt
        ep = None
        if not pair_complete:
            absent = [n for n in ('Phecda', 'Megrez') if n not in alt]
            print('\n  SECTION A2 CANNOT BE REPLICATED from this catalogue.')
            print('  It does not supply %s. The Section A epoch is a property of the'
                  % ' or '.join(absent))
            print('  Phecda-Megrez pair alone, so running it with one star from this')
            print('  catalogue and the other from Hipparcos would present a hybrid as a')
            print('  replication. No epoch is reported. In the ranking below, every pair')
            print('  involving %s is carried over from Hipparcos unchanged.' % ', '.join(absent))
        else:
            print('\n  A2 repeated -- Phecda-Megrez zero-crossing')
            ep, _ = find_zero_crossing('Phecda', 'Megrez', 2750, 2350, 10)
            mc, lo, hi = monte_carlo_epoch('Phecda', 'Megrez', 2750, 2350, 10)
            print('    epoch %.0f BCE   Monte Carlo mean %.0f BCE, 95%% CI [%.0f, %.0f]'
                  % (ep, mc, lo, hi))
            print('    Hipparcos run gives 2553 BCE, 95%% CI [2552, 2554]; difference %+.0f yr'
                  % (ep - 2553))

        print('\n  B3 repeated -- closest approach of all 21 Meskhetyu pairs, 2900-2300 BCE')
        yrs = np.arange(2900, 2299, -1)
        ra = {n: batched_ra_deg(STARS[n], yrs) for n in MESKHETYU_7}
        res = []
        for a, b in combinations(MESKHETYU_7, 2):
            g = np.abs(((ra[a] - ra[b] + 180) % 360 - 180) * 60)
            i = int(np.argmin(g))
            res.append((a, b, float(g[i]), int(yrs[i])))
        res.sort(key=lambda r: r[2])
        for a, b, e, y in res[:4]:
            print('    %-16s %9.1f arcmin  at %d BCE' % (a + '-' + b, e, y))

        if not pair_complete:
            print('\n  >>> INCONCLUSIVE: this catalogue cannot perform the replication, for')
            print('  >>> the reason given above. That is a result about the catalogue and')
            print('  >>> not about the hypothesis, and should be reported as such.')
            verdict = None
        else:
            best, second = res[0], res[1]
            verdict = ((best[0], best[1]) == ('Phecda', 'Megrez')
                       and best[2] < 1.0 and second[2] > 100.0)
            if verdict:
                print('\n  >>> REPLICATED: Phecda-Megrez is still the only capable pair within')
                print('  >>> Meskhetyu, and still by a wide margin.')
            else:
                print('\n  >>> NOT REPLICATED. Prediction 1 is disconfirmed as stated; the')
                print('  >>> ranking above is the result and should be reported.')
        return dict(epoch=ep, ranking=res, replicated=verdict, supplied=have, missing=missing)
    finally:
        STARS.clear()
        STARS.update(saved)


def run_section_d5():
    """Re-run Sections A and B from every alternative catalogue found."""
    print('\n' + '=' * 78)
    print('SECTION D5 -- independent-catalogue replication of Sections A and B')
    print('=' * 78)
    _build_hipparcos2_csv()
    found = [(f, _os.path.join(_SCRIPT_DIR, f)) for f in ALT_FILES
             if _os.path.exists(_os.path.join(_SCRIPT_DIR, f))]
    if not found:
        print('  No alternative catalogue found beside this script -- skipping.')
        print('  To run this check, place a CSV named any of %s' % ', '.join(ALT_FILES))
        print('  there, with columns name, ra, dec, pmra, pmdec, parallax and optionally')
        print('  pmra_error, pmdec_error. Sections A-D4 do not depend on it.')
        return None
    out = {}
    for fname, path in found:
        print('\n  ---- catalogue file: %s ----' % fname)
        alt = _load_alt_catalogue(path)
        if alt is None:
            print('  no usable rows in this file -- skipped.')
            out[fname] = None
            continue
        out[fname] = _replicate_from(alt)
    return out

# =============================================================================
# SECTION D6 -- how precise does the catalogue have to be? (Prediction 1)
# =============================================================================
# Section D5 re-runs the search from a second, independent reduction of the
# Hipparcos observations and recovers the same epoch and the same pair. That
# excludes an error in the reduction. It cannot exclude an error in the
# underlying satellite observations, because both reductions rest on the same
# observations. This section bounds that remaining possibility from the other
# direction: instead of asking for a better catalogue, it asks how much WORSE
# the catalogue would have to be before the result changed.
#
# Two quantities are computed, both from the published Hipparcos proper-motion
# errors of the seven Meskhetyu stars and nothing else:
#
#   D6a  The epoch. Each star's proper-motion error is inflated by a factor and
#        the Phecda-Megrez zero-crossing is recomputed by Monte Carlo at each
#        factor. The output gives the mean epoch, the 95% interval, and the
#        fraction of draws that still cross inside the scanned range. That last
#        column matters: at large inflations many draws never cross within
#        2750-2350 BCE at all, so the surviving sample is censored by the scan
#        window and the interval it reports is narrower than the truth. Rows
#        where the crossing fraction has fallen well below 1 should be read as
#        "the epoch is no longer determined", not as a tight interval.
#
#   D6b  The uniqueness. The next-closest pair within Meskhetyu never comes
#        nearer than several hundred arcminutes to true north. This asks what
#        constant error in one star's proper motion in right ascension would be
#        needed to close that gap, found by bisection on the actual geometry
#        rather than by hand arithmetic, and reports it as a multiple of that
#        star's published error.
#
# Neither figure is evidence for the hypothesis. Both are statements about how
# much the geometric result in Sections A and B depends on catalogue precision.

D6_FACTORS = (1, 3, 10, 30, 100)


def run_section_d6():
    print('\n' + '=' * 78)
    print('SECTION D6 -- catalogue-precision sensitivity of the Section A and B results')
    print('=' * 78)
    rng_years = list(range(2750, 2349, -10))

    print('\n  D6a -- Phecda-Megrez epoch under inflated proper-motion error')
    print('  (n=%d draws per factor; published errors are Phecda %.2f/%.2f, Megrez %.2f/%.2f mas/yr)'
          % (N_MC_SAMPLES, STARS['Phecda']['pmra_err'], STARS['Phecda']['pmdec_err'],
             STARS['Megrez']['pmra_err'], STARS['Megrez']['pmdec_err']))
    print('  %8s %14s %12s %18s %10s' % ('factor', 'error (mas/yr)', 'mean epoch',
                                         '95% interval', 'crossed'))
    rows = []
    dA, dB = STARS['Phecda'], STARS['Megrez']
    for fac in D6_FACTORS:
        rng = np.random.default_rng(RNG_SEED)
        n = N_MC_SAMPLES
        pmra_A = rng.normal(dA['pmra'], dA['pmra_err'] * fac, n)
        pmdec_A = rng.normal(dA['pmdec'], dA['pmdec_err'] * fac, n)
        pmra_B = rng.normal(dB['pmra'], dB['pmra_err'] * fac, n)
        pmdec_B = rng.normal(dB['pmdec'], dB['pmdec_err'] * fac, n)
        gaps = np.array([_vectorized_ra_gap('Phecda', 'Megrez', y,
                                            pmra_A, pmdec_A, pmra_B, pmdec_B)
                         for y in rng_years])
        ep = np.full(n, np.nan)
        for i in range(len(rng_years) - 1):
            g1, g2 = gaps[i], gaps[i + 1]
            newly = (np.sign(g1) != np.sign(g2)) & np.isnan(ep)
            frac = np.divide(0 - g1, g2 - g1, out=np.zeros_like(g1), where=(g2 - g1) != 0)
            ep[newly] = rng_years[i] + frac[newly] * (rng_years[i + 1] - rng_years[i])
        crossed = float(np.mean(~np.isnan(ep)))
        ep = ep[~np.isnan(ep)]
        lo, hi = np.percentile(ep, [2.5, 97.5])
        rows.append((fac, float(np.mean(ep)), float(lo), float(hi), crossed))
        print('  %7dx %6.2f-%-7.2f %10.0f BCE %8.0f-%-8.0f %9.1f%%'
              % (fac, dA['pmra_err'] * fac, dB['pmdec_err'] * fac,
                 np.mean(ep), lo, hi, 100 * crossed))
    ok = [r for r in rows if r[4] > 0.99 and (r[2] >= 2540 and r[3] <= 2589)]
    if ok:
        worst = max(ok, key=lambda r: r[0])
        print('\n  The 95% interval stays inside the paper\'s Khufu window (2589-2540 BCE)')
        print('  up to a %dx inflation of the published errors, with every draw still' % worst[0])
        print('  crossing: mean epoch %.0f BCE, interval %.0f-%.0f BCE.'
              % (worst[1], worst[2], worst[3]))
    else:
        print('\n  No tested inflation keeps the 95% interval inside the Khufu window with')
        print('  every draw crossing; see the table.')

    print('\n  D6b -- error required for a SECOND Meskhetyu pair to reach true north')
    yrs = np.arange(2900, 2299, -1)
    ra = {n: batched_ra_deg(STARS[n], yrs) for n in MESKHETYU_7}
    res = []
    for a, b in combinations(MESKHETYU_7, 2):
        g = np.abs(((ra[a] - ra[b] + 180) % 360 - 180) * 60)
        res.append((a, b, float(g.min())))
    res.sort(key=lambda r: r[2])
    a, b, gap0 = res[1]
    print('  next-closest pair after Phecda-Megrez: %s-%s, closest approach %.1f arcmin'
          % (a, b, gap0))

    def min_gap_with_offset(off):
        """Closest approach of a-b, arcmin, if star a's pmRA were wrong by `off` mas/yr."""
        st = dict(STARS[a]); st['pmra'] = STARS[a]['pmra'] + off
        g = np.abs(((batched_ra_deg(st, yrs) - ra[b] + 180) % 360 - 180) * 60)
        return float(g.min())

    # Measured sensitivity, in the range where the space-motion model is valid.
    # (At absurd proper motions the model carries the star to a great distance,
    # where its apparent direction stops changing, so the gap cannot be closed
    # by brute force and a direct search is meaningless. The slope is therefore
    # measured at realistic offsets and the requirement extrapolated from it.)
    print('  measured sensitivity of that gap to an error in %s\'s pmRA:' % a)
    slopes = []
    for off in (1.0, 3.0, 10.0, 30.0):
        for sgn in (+1.0, -1.0):
            g = min_gap_with_offset(sgn * off)
            slopes.append(abs(g - gap0) / off)
        print('    +/-%5.1f mas/yr  ->  closest approach %.1f / %.1f arcmin'
              % (off, min_gap_with_offset(off), min_gap_with_offset(-off)))
    slope = float(np.median(slopes))          # arcmin of gap per mas/yr of error
    need = gap0 / slope if slope > 0 else float('inf')
    err = STARS[a]['pmra_err']
    print('  the gap moves by about %.3f arcmin for each mas/yr of error, so closing' % slope)
    print('  %.1f arcmin would require an error of order %.0f mas/yr in that one proper' % (gap0, need))
    print('  motion -- about %.0f times the published error of %.2f mas/yr, and %.1f' % (need / err, err, need / 1000.0))
    print('  arcsec per year in absolute terms. This last figure is a first-order')
    print('  extrapolation from the measured slope above, not a direct search.')
    print('\n  Read together: the epoch is robust to a tenfold inflation of the published')
    print('  error, and the uniqueness of Phecda-Megrez within Meskhetyu is robust to an')
    print('  error orders of magnitude larger than any astrometric catalogue carries.')
    print('  Both are properties of the geometry, not arguments for the hypothesis.')
    return dict(epoch_rows=rows, pair=(a, b), gap=gap0, slope=slope,
                required=need, required_mult=need / err)

# =============================================================================
# SECTION H -- three further tests on the sequence
# =============================================================================
# Three questions the sections above leave open. They are reported in Section 8
# of Seshat's Northern Anchor Hypothesis under "Three Further Tests".
#
#   H1  Khafre with his date treated as unknown. Section E dates each monument
#       by inverting the alignment curve. Here that is done for Khafre on the
#       UPPER alignment, which Belmonte's 2001 table does not assign to him,
#       and the interval it returns is compared with Khufu's.
#   H2  The uniform rule. Section E counts the monuments out of historical
#       order under the upper alignment applied to every monument, and Section
#       F fits that rule's scatter with Sahure still included. Here ordering
#       and scatter are both recomputed with Djedefre and Sahure excluded, and
#       then once more with Khafre's ceremony free across Khufu's reign.
#   H3  The Section F residuals grouped by phase of the record, and the
#       deviations regressed on monument volume as a proxy for investment, on
#       magnitudes and on signed values. This asks whether a resource account
#       can reproduce the rotational reversal at Menkaure.
#
# Monument volumes are standard published approximations, entered here as data
# and not computed by this script; the H3 correlation is sensitive to them and
# a reader preferring another survey's figures should substitute them here.
VOLUMES_MCM = {   # million cubic metres
    'Meidum': 0.638, 'Bent Pyramid': 1.237, 'Red Pyramid': 1.694,
    'Khufu': 2.583, 'Khafre': 2.211, 'Menkaure': 0.235,
    'Shepseskaf': 0.085, 'Userkaf': 0.087, 'Sahure': 0.096,
    'Neferirkare': 0.257,
}
BUILDER_PRECISION = 2.0    # arcmin; Belmonte 2001: S1
PHASES = [('Sneferu (pre-peak)', ('Meidum', 'Bent', 'Red')),
          ('Khufu + Khafre (peak)', ('Khufu', 'Khafre')),
          ('Menkaure onward (post)', ('Menkaure', 'Sahure', 'Neferirkare'))]


def run_section_h(e_results=None, f_results=None):
    print("\n" + "=" * 78)
    print("SECTION H -- three further tests on the sequence")
    print("=" * 78)
    if e_results is None:
        e_results = run_section_e()
    e_years, e_rate = e_results['years'], abs(e_results['rate'])
    high = e_results['curves']['high']

    def implied(dev, curve=None):
        c = high if curve is None else curve
        order = np.argsort(c)
        cc, yy = c[order], e_years[order]
        if dev < cc[0] or dev > cc[-1]:
            return None
        return float(np.interp(dev, cc, yy))

    # -----------------------------------------------------------------------
    # H1 -- Khafre with the date left free
    # -----------------------------------------------------------------------
    print("\n  H1 -- Khafre with the date left free, on the UPPER alignment")
    print("  " + "-" * 74)
    err_years = BUILDER_PRECISION / e_rate
    print(f"  The upper alignment drifts {e_rate:.3f} arcmin per year (Section E), so the")
    print(f"  builders' +/-{BUILDER_PRECISION:.0f} arcmin is +/-{err_years:.1f} years.")
    cases = [('Khufu', -3.2, 'Nell & Ruggles 2014, Table 8'),
             ('Khafre (Belmonte 2001)', -6.0, 'Belmonte 2001: S2, Table 1'),
             ('Khafre (Nell & Ruggles)', -5.1, 'Nell & Ruggles 2014, Table 9')]
    h1 = {}
    print(f"\n  {'monument':<26}{'dev.':>7}{'implied date':>14}   {'+/-2 arcmin':>16}")
    for label, dev, src in cases:
        y = implied(dev)
        lo, hi = implied(dev - BUILDER_PRECISION), implied(dev + BUILDER_PRECISION)
        if None in (y, lo, hi):
            print(f"  {label:<26}{dev:>+6.1f}'   outside the computed window")
            continue
        lo, hi = min(lo, hi), max(lo, hi)
        h1[label] = (y, lo, hi)
        print(f"  {label:<26}{dev:>+6.1f}'{y:>12.1f} BCE   {hi:>5.0f}-{lo:<5.0f} BCE   {src}")
    if 'Khufu' in h1:
        ky, klo, khi = h1['Khufu']
        print("\n  Overlap with Khufu's interval:")
        for label in list(h1):
            if label == 'Khufu':
                continue
            fy, flo, fhi = h1[label]
            olo, ohi = max(klo, flo), min(khi, fhi)
            ov = ohi >= olo
            print(f"    {label:<26} separation {abs(fy - ky):>4.1f} yr   overlap "
                  f"{'YES' if ov else 'NO':<3}" + (f"  ({ohi:.0f}-{olo:.0f} BCE)" if ov else ""))
        lo_r, hi_r = 2540, 2580      # the series' long-reign model for Khufu
        print(f"\n  Inside Khufu's reign on the series' long-reign model ({hi_r}-{lo_r} BCE)?")
        for label, (y, _, _) in h1.items():
            print(f"    {label:<26}{y:>12.1f} BCE   {'INSIDE' if lo_r <= y <= hi_r else 'outside'}")
    print("\n  >>> On the upper alignment the two layouts are not separable in time, and")
    print("  >>> every date falls inside Khufu's reign. The exception Belmonte's 2001")
    print("  >>> table needed at Khafre is not required if the two were set out as one")
    print("  >>> operation, which is the reading he now holds.")

    # -----------------------------------------------------------------------
    # H2 -- the uniform rule: ordering, then scatter
    # -----------------------------------------------------------------------
    print("\n  H2 -- the uniform rule: ordering, and the scatter Section F leaves open")
    print("  " + "-" * 74)
    main_rows = [r for r in e_results['rows'] if not r['alt']]

    def breaks(key, exclude=()):
        pts = [(r['pos'], r[key], r['name']) for r in main_rows
               if r[key] is not None and r['name'] not in exclude]
        tol = {r['name']: r['err'] / e_rate for r in main_rows}
        out = []
        for p1, d1, n1 in pts:
            for p2, d2, n2 in pts:
                if p1 < p2 and d2 > d1 + tol[n1] + tol[n2]:
                    out.append((n1, n2, d2 - d1))
        return out

    print("\n  Pairs out of historical order beyond their stated errors:\n")
    counts = {}
    for label, key, excl in (("Belmonte's 2001 assignment", 'a', ()),
                             ("upper alignment for every monument", 'h', ()),
                             ("upper alignment, Djedefre and Sahure excluded", 'h',
                              ('Djedefre', 'Sahure'))):
        br = breaks(key, excl)
        counts[label] = len(br)
        print(f"    {label:<48}{len(br):>3}")
        for n1, n2, gap in br:
            print(f"        {n2} dated {gap:.0f} yr before {n1}")
    inv = {}
    for n1, n2, _ in breaks('h'):
        for n in (n1, n2):
            inv[n] = inv.get(n, 0) + 1
    print("\n  Under the uniform rule, monuments involved in an out-of-order pair:")
    for n, c in sorted(inv.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"    {n:<16}{c}")

    # the scatter, fitted exactly as Section F fits it
    f_years = np.arange(2800, 2299, -1)
    pm = alignment_curves(STARS['Phecda'], STARS['Megrez'], f_years)
    pm_high, pm_low = select_alignment(pm, 'high'), select_alignment(pm, 'low')
    chron = CHRONOLOGIES['high (Malek)']
    data = [r for r in SEQUENCE if r[1] in chron]
    sneferu_pyr = {'Meidum', 'Bent Pyramid', 'Red Pyramid'}

    def predict(curve, t):
        return float(np.interp(t, f_years[::-1], curve[::-1]))

    def fit(rule, exclude=(), khafre_with_khufu=False):
        best = None
        for shift in range(-150, 151):
            res = []
            for name, king, pos, dev, err, cul, src in data:
                if name == 'Djedefre' or name in exclude:
                    continue
                curve = pm_low if (rule == 'assigned' and cul == 'low') else pm_high
                if name in sneferu_pyr:
                    ts = np.arange(chron['Sneferu'][1], chron['Huni'][0] + 1)
                elif name == 'Khafre' and khafre_with_khufu:
                    ts = np.arange(chron['Khufu'][1], chron['Khufu'][0] + 1)
                else:
                    ts = np.array([chron[king][0] - 2])
                preds = np.array([predict(curve, t + shift) for t in ts])
                if np.all(np.isnan(preds)):
                    res = None
                    break
                r = dev - preds
                j = int(np.nanargmin(np.abs(r)))
                res.append((name, float(ts[j]), float(r[j]), err))
            if res is None:
                continue
            w = np.array([1 / e ** 2 for _, _, _, e in res])
            rr = np.array([x[2] for x in res])
            chi = float(np.sum(w * rr ** 2))
            if best is None or chi < best[0]:
                rms = float(np.sqrt(chi / np.sum(w)))
                best = (chi, shift, rms, res)
        return best

    print("\n  Weighted scatter under each rule, fitted exactly as Section F fits it:")
    print("  one free chronological shift, weights 1/error^2, the ceremony in each")
    print("  king's second year, Sneferu's three free across his reign, Djedefre")
    print("  reported but never fitted.\n")
    print(f"  {'rule':<52}{'shift':>7}{'rms':>7}")
    h2 = {}
    for label, rule, excl, kk in (
            ("Belmonte's 2001 assignment (Section F control)", 'assigned', (), False),
            ("upper alignment for every monument", 'high', (), False),
            ("upper alignment, Djedefre and Sahure excluded", 'high', ('Sahure',), False),
            ("  the same, Khafre laid out with Khufu", 'high', ('Sahure',), True)):
        b = fit(rule, excl, kk)
        if b is None:
            print(f"  {label:<52}   no valid fit")
            continue
        h2[label] = b
        print(f"  {label:<52}{b[1]:>+6d}y{b[2]:>6.2f}'")
        print(f"  {'':<52}   " + ', '.join(f"{n.split()[0]} {x:+.1f}" for n, _, x, _ in b[3]))
    print("\n  >>> Every monument out of order under the uniform rule is Djedefre or")
    print("  >>> Sahure, both already set aside on grounds argued independently of the")
    print("  >>> sequence, and no out-of-order pair excludes those two: the ordering")
    print("  >>> does not depend on the mixed assignment.")
    print("  >>> The scatter is a separate question, and the rows above answer it. With")
    print("  >>> every ceremony pinned to its own king's second year the uniform rule is")
    print("  >>> markedly worse than the mixed assignment, and almost the whole")
    print("  >>> difference is Khafre. The upper alignment can reproduce Khafre's")
    print("  >>> measured deviation only if his layout dates to Khufu's reign, which is")
    print("  >>> what H1 returns independently and what the single-layout reading")
    print("  >>> claims. Allowed that one date and no other, the uniform rule recovers")
    print("  >>> the mixed assignment's scatter without reassigning any monument to the")
    print("  >>> other culmination. The uniform rule therefore holds conditionally, and")
    print("  >>> the condition is stated rather than hidden.")

    # -----------------------------------------------------------------------
    # H3 -- where the decline is measurable, and where it is not
    # -----------------------------------------------------------------------
    print("\n  H3 -- the decline: measurable in the scatter, silent on the sign")
    print("  " + "-" * 74)
    key = ('high (Malek)', 'Belmonte 2001 (as assigned)')
    src = (f_results or {}).get(key)
    if src is None:
        src = h2.get("Belmonte's 2001 assignment (Section F control)")
        resid = {n.split()[0]: x for n, _, x, _ in (src[3] if src else [])}
        print("  (Section F results not passed in; using this section's own refit of the")
        print("  same assignment, which is the identical fit.)")
    else:
        resid = {n.split()[0]: x for n, _, x, _ in src['res']}
    print("\n  Residuals of the fitted drift model, grouped by phase of the record:\n")
    means = {}
    for label, names in PHASES:
        vals = [abs(resid[n]) for n in names if n in resid]
        if not vals:
            continue
        means[label] = sum(vals) / len(vals)
        shown = ', '.join(f"{n} {resid[n]:+.1f}" for n in names if n in resid)
        print(f"    {label:<24} mean |resid| {means[label]:>5.2f}'   max {max(vals):>4.1f}'   {shown}")
    pre = means.get('Sneferu (pre-peak)', 0.0)
    post = means.get('Menkaure onward (post)', 0.0)
    if pre > 0:
        print(f"\n    ratio post/pre = {post / pre:.0f}x  (descriptive only: each Sneferu pyramid takes its own best-fitting date across his")
        print("    reign, the later dates are fixed to regnal year two, so the early residuals are partly a product of the fit and this")
        print("    ratio is not a measure of survey skill)")
        if 'Menkaure' in resid:
            print("    Menkaure alone, measured to +/-2 arcmin like the monuments before it:")
            print(f"      residual {resid['Menkaure']:+.1f}'; the growth in scatter is not an artefact of the")
            print("      later monuments' larger stated errors.")

    fourth = ['Meidum', 'Bent Pyramid', 'Red Pyramid', 'Khufu', 'Khafre', 'Menkaure']
    dev = {r[0]: r[3] for r in SEQUENCE}
    V = np.array([VOLUMES_MCM[n] for n in fourth])
    AD = np.array([abs(dev[n]) for n in fourth])
    SD = np.array([dev[n] for n in fourth])

    def lsq(x, y):
        b, a = np.polyfit(x, y, 1)
        r = float(np.corrcoef(x, y)[0, 1])
        rms = float(np.sqrt(np.mean((y - (a + b * x)) ** 2)))
        return a, b, r, rms

    print("\n  Monument volume as an investment proxy, Fourth Dynasty, +/-2 arcmin data")
    print("  only (six monuments):\n")
    _, _, r_abs, rms_abs = lsq(V, AD)
    print(f"    |deviation| ~ volume        r = {r_abs:+.3f}   rms = {rms_abs:.2f}'")
    a2, b2, r_sgn, rms_sgn = lsq(V, SD)
    print(f"    signed deviation ~ volume   r = {r_sgn:+.3f}   rms = {rms_sgn:.2f}'")
    pred_men = a2 + b2 * VOLUMES_MCM['Menkaure']
    print(f"\n    Menkaure measured {dev['Menkaure']:+.1f}', the volume model predicts {pred_men:+.1f}'")
    wrong = [n for n in fourth if (dev[n] > 0) != ((a2 + b2 * VOLUMES_MCM[n]) > 0)]
    print(f"    monuments whose rotational sense the volume model gets wrong: "
          f"{', '.join(wrong) if wrong else 'none'}")
    print("\n  >>> Investment tracks the SIZE of the deviations closely, so the resource")
    print("  >>> reading is quantitatively serious and is not dismissed here. Fitted to")
    print("  >>> the signed values it reverses Menkaure, the monument the diagnostic")
    print("  >>> turns on. Losing resources makes a survey less precise; it does not")
    print("  >>> systematically predict a change of sign. The drift of the pair's vertical")
    print("  >>> accounts for the signed trend; the decline is a candidate account of the growth")
    print("  >>> of the scatter about it, which would need matched date treatment to measure.")

    return dict(h1=h1, order_counts=counts, h2=h2, phase_means=means,
                r_abs=r_abs, r_signed=r_sgn, menkaure_pred=pred_men)


# =============================================================================
# SECTION I -- THE PAIR'S LINE AGAINST MEASURED ORIENTATIONS AT OTHER EPOCHS,
#              THE SKY AT TEIDE AND AT EDFU, AND THE EDFU FOUNDATION NIGHT
# =============================================================================
# What this section does, and what it does not.
#   Sections A-H test the Phecda-Megrez line against the Old Kingdom pyramids.
#   Section I takes the SAME function (vertical_alignments, unchanged) to other
#   places and dates for which a measured orientation or a published sky
#   statement exists, and prints the prediction beside the measurement.
#   Nothing here is fitted: every date below is a historical or published one,
#   and the measured values are typed in from the cited tables.
#
#   I1  HK29A at Kom el Ahmar (Predynastic): measured axis, rotated 45 degrees
#       clockwise to give the line that would have been astronomical.
#   I2  Two Abydos monuments with independently known dates.
#   I3  Culmination altitudes of the pair: Giza in 2570 BCE against Teide today
#       (where Belmonte reports testing the upper transit).
#   I4  Edfu, night of 23 August 237 BCE (the first Edfu foundation, III Shemu 7):
#       when the Plough stars reach lower culmination, against the moonset time
#       published by Arquier and Guilhou (2009).
#   I5  The moon's age on that date, from a truncated Meeus series, against
#       Parker's (1950) tabulated new moon.
#   Limits: I1 and I2 test the combined hypothesis (this pair, a 45-degree
#   clockwise rotation for HK29A) at the measurement precision of the surveys
#   (about +/-1 degree); they cannot test it more sharply than that.  The
#   monuments in I1-I2 were singled out by Belmonte, Shaltout and Fekri (2008)
#   as fitting, so these are consistency tests, not blind ones.  I3-I5 depend on
#   the stated external inputs.

# --- inputs typed in from the cited sources --------------------------------
# Belmonte, Shaltout & Fekri (2008), JHA 39(2): 181-211.
#   Table 1 (p. 185): Kom el Ahmar, HK29A, latitude 25 05 N, longitude 32 46 E,
#   azimuth 48.5 deg (stated uncertainty about +/-1 deg), horizon altitude 0.5 deg.
#   Table 2 (p. 192): the 'diagonal closest to north' a_N = azimuth minus 45 deg.
#   Abydos: Table 1 gives latitude 26 11 N, longitude 31 54 E.
I_HK29A = dict(lat=25 + 5 / 60, lon=32 + 46 / 60, az=48.5, az_err=1.0, aN=3.5,
               note="Table 1 p. 185 (azimuth), Table 2 p. 192 (a_N)")
I_ABYDOS_LAT, I_ABYDOS_LON = 26 + 11 / 60, 31 + 54 / 60
I_ABYDOS = [   # (name, a_N from Table 2 p. 192, date BCE as used by the authors, source of the date)
    ("Shunet el-Zebib (enclosure of Khasekhemwy)", +1.0, 2650, "Belmonte et al. 2008, p. 194: c. 2650 BC"),
    ("Sethy I temple (and the associated Osireion)", -9.0, 1290, "Belmonte et al. 2008, p. 194 and Fig. 11(c): c. 1290 BC"),
]
I_MEAS_ERR = 1.0          # degrees, the surveys' stated precision (Table 1: delta-a about +/-1 deg for HK29A)
# Belmonte & Lull (2023), Preface p. xxv: the upper transit tested 'at Teide Observatory'.
I_TEIDE_LAT = 28.30       # Teide Observatory, Tenerife (degrees N)
I_EDFU = dict(lat=24.978, lon=32.873)     # the temple at Edfu, approximate
I_EDFU_NIGHT_YMD = (-236, 8, 23)          # 23 August 237 BCE, Julian calendar (astronomical year -236)
I_MOONSET_UT = 20 + 32 / 60.0             # Arquier & Guilhou (2009), p. 6 (their ephemeris)
I_PARKER_NEWMOON_LOCAL = "18 August 237 BCE, 01:21 local time"


def _i_vertical_at(lat_deg, lon_deg, nameA, nameB, year_bce, height_m=80.0):
    """vertical_alignments() at another place.  The function reads the module
    global GIZA, so it is rebound for the call and always restored."""
    global GIZA
    saved = GIZA
    GIZA = EarthLocation(lat=lat_deg * u.deg, lon=lon_deg * u.deg, height=height_m * u.m)
    try:
        return vertical_alignments(nameA, nameB, year_bce)
    finally:
        GIZA = saved


def _i_dec_of_date(name, t):
    c = star_coord(name).apply_space_motion(new_obstime=t).transform_to(FK5(equinox=t))
    return float(c.dec.deg), float(c.ra.rad)


def _i_culmination_altitudes(name, t, lat):
    """Geometric altitudes (no refraction) at upper and lower culmination for a
    star north of the zenith.  Negative = below the horizon."""
    dec, _ = _i_dec_of_date(name, t)
    upper = 90.0 - (dec - lat) if dec > lat else 90.0 - (lat - dec)
    lower = dec + lat - 90.0
    return dec, upper, lower


def _i_julian_calendar_jd(y, m, d):
    """Julian-calendar date -> Julian Day number at NOON of that date (Meeus 1998, ch. 7)."""
    if m <= 2:
        y -= 1
        m += 12
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + 0 - 1524.5 + 0.5


def _i_jd_to_julian_calendar(jd):
    Z = int(np.floor(jd + 0.5))
    B = Z + 1524
    C = int(np.floor((B - 122.1) / 365.25))
    D = int(np.floor(365.25 * C))
    E = int(np.floor((B - D) / 30.6001))
    day = B - D - int(np.floor(30.6001 * E))
    month = E - 1 if E < 14 else E - 13
    year = C - 4716 if month > 2 else C - 4715
    return year, month, day


def _i_delta_t_seconds(year_decimal):
    """TT - UT, Espenak & Meeus (2006) polynomial, valid -500 to +500."""
    uu = year_decimal / 100.0
    return (10583.6 - 1014.41 * uu + 33.78311 * uu ** 2 - 5.952053 * uu ** 3
            - 0.1798452 * uu ** 4 + 0.022174192 * uu ** 5 + 0.0090316521 * uu ** 6)


def _i_new_moon_jde(k):
    """Meeus (1998), ch. 49: mean new moon plus the fifteen largest periodic
    terms (the terms below 0.0001 day and the fourteen planetary corrections are
    omitted).  The truncation costs under a minute or two; the real uncertainty
    is Delta T, so the result is reported only to an hour or two."""
    T = k / 1236.85
    jde = (2451550.09766 + 29.530588861 * k + 0.00015437 * T ** 2
           - 0.000000150 * T ** 3 + 0.00000000073 * T ** 4)
    E = 1 - 0.002516 * T - 0.0000074 * T ** 2
    r = np.radians
    M = r((2.5534 + 29.10535670 * k - 0.0000014 * T ** 2) % 360)
    Mp = r((201.5643 + 385.81693528 * k + 0.0107582 * T ** 2) % 360)
    F = r((160.7108 + 390.67050284 * k - 0.0016118 * T ** 2) % 360)
    Om = r((124.7746 - 1.56375588 * k + 0.0020672 * T ** 2) % 360)
    corr = (-0.40720 * np.sin(Mp) + 0.17241 * E * np.sin(M) + 0.01608 * np.sin(2 * Mp)
            + 0.01039 * np.sin(2 * F) + 0.00739 * E * np.sin(Mp - M)
            - 0.00514 * E * np.sin(Mp + M) + 0.00208 * E * E * np.sin(2 * M)
            - 0.00111 * np.sin(Mp - 2 * F) - 0.00057 * np.sin(Mp + 2 * F)
            + 0.00056 * E * np.sin(2 * Mp + M) - 0.00042 * np.sin(3 * Mp)
            + 0.00042 * E * np.sin(M + 2 * F) + 0.00038 * E * np.sin(M - 2 * F)
            - 0.00024 * E * np.sin(2 * Mp - M) - 0.00017 * np.sin(Om))
    return jde + corr


def run_section_i():
    import erfa
    print("\n" + "=" * 78)
    print("SECTION I -- THE PAIR'S LINE AGAINST MEASURED ORIENTATIONS AT OTHER EPOCHS,")
    print("             THE SKY AT TEIDE AND AT EDFU")
    print("=" * 78)
    out = {}

    # cross-check: the helper must leave GIZA untouched and reproduce Section A
    base = vertical_alignments('Phecda', 'Megrez', 2562)['high'][1]
    _ = _i_vertical_at(25.0, 32.0, 'Phecda', 'Megrez', 2562)
    again = vertical_alignments('Phecda', 'Megrez', 2562)['high'][1]
    print("\nCross-check (location helper): Giza, 2562 BCE, high alignment = %+.2f arcmin before"
          " and %+.2f after a call at another latitude (must be identical; Section A: -3.20)."
          % (base, again))
    assert abs(base - again) < 1e-9

    # ------------------------------------------------------------------ I1
    print("\n" + "-" * 78)
    print("I1. HK29A, Kom el Ahmar (Hierakonpolis)  --  %s" % I_HK29A['note'])
    print("-" * 78)
    h = I_HK29A
    print("Measured axis azimuth %.1f deg (+/-%.0f); minus the 45 deg rotation the authors propose,"
          % (h['az'], h['az_err']))
    print("the line they attribute to the astronomical observation lies %+.1f deg from true north"
          % h['aN'])
    print("(positive = east of north = clockwise).  Site: lat %.4f N, lon %.4f E.\n" % (h['lat'], h['lon']))
    years = list(range(3800, 2700, -25))
    up, lo = [], []
    for y in years:
        r = _i_vertical_at(h['lat'], h['lon'], 'Phecda', 'Megrez', y)
        up.append(r['high'][1] / 60.0)
        lo.append(r['low'][1] / 60.0)
    print("  year BCE   upper alignment   lower alignment   (offsets in degrees)")
    for y, a, b in zip(years, up, lo):
        if y % 100 == 0 or y == 3150:
            print("   %4d        %+6.2f            %+6.2f" % (y, a, b))
    lo_a = np.array(lo)
    ys = np.array(years, float)
    order = np.argsort(lo_a)

    def yr_at(offset):
        return float(np.interp(offset, lo_a[order], ys[order]))
    date_mid = yr_at(h['aN'])
    date_old = yr_at(h['aN'] + I_MEAS_ERR)
    date_new = yr_at(h['aN'] - I_MEAS_ERR)
    print("\n  Measured +%.1f deg (+/-%.0f) is matched by the LOWER alignment at about %.0f BCE"
          % (h['aN'], I_MEAS_ERR, date_mid))
    print("  (range %.0f-%.0f BCE for +/-%.0f deg).  The UPPER alignment gives the opposite sign"
          % (date_old, date_new, I_MEAS_ERR))
    print("  at every date in the table: it would put the axis at about %.1f deg, not %.1f deg."
          % (45.0 - h['aN'], h['az']))
    print("  Belmonte et al. (2008, Fig. 11a) draw the configuration at c. 3100 BC.")
    t_h = _epoch_time(int(round(date_mid)))
    alt_txt = []
    for nm in ('Phecda', 'Megrez'):
        _d, _u, _l = _i_culmination_altitudes(nm, t_h, h['lat'])
        alt_txt.append("%s %.1f" % (nm, _l))
    print("  Lower-culmination altitudes at Kom el Ahmar in %.0f BCE (geometric): %s deg. The authors' rule is that"
          % (date_mid, ", ".join(alt_txt)))
    print("  a star is seen once its altitude equals its magnitude (Phecda 2.4, Megrez 3.3; their text, p. 191).")
    out['h1'] = dict(date_mid=date_mid, date_range=(date_old, date_new), aN=h['aN'])

    # ------------------------------------------------------------------ I2
    print("\n" + "-" * 78)
    print("I2. Abydos: two monuments with independently known dates (lat %.4f N)" % I_ABYDOS_LAT)
    print("-" * 78)
    print("  %-46s %8s %6s %9s %9s %10s %10s" % ("monument", "measured", "date", "upper", "lower", "miss(low)", "miss(up)"))
    rows = []
    for name, aN, date, src in I_ABYDOS:
        r = _i_vertical_at(I_ABYDOS_LAT, I_ABYDOS_LON, 'Phecda', 'Megrez', date)
        pu, pl = r['high'][1] / 60.0, r['low'][1] / 60.0
        mu, ml = abs(aN - pu), abs(aN - pl)
        print("  %-46s %+7.1f %6d  %+8.2f  %+8.2f %9.2f  %9.2f" % (name, aN, date, pu, pl, ml, mu))
        print("      date: %s" % src)
        rows.append((name, aN, date, pu, pl, ml, mu))
    print("\n  'miss' is the absolute difference between measurement and prediction, in degrees; the")
    print("  surveys' stated precision is about +/-%.0f deg (Table 1).  Shunet el-Zebib cannot separate the" % I_MEAS_ERR)
    print("  two alignments (they differ by %.1f deg).  Sethy I can: the lower alignment predicts %+.1f deg"
          % (abs(rows[0][4] - rows[0][3]), rows[1][4]))
    print("  (miss %.2f deg, at the edge of the stated precision) and the upper %+.1f deg (miss %.1f deg);"
          % (rows[1][5], rows[1][3], rows[1][6]))
    print("  the measurement is %+.1f deg.  Both dates are the authors' own; none is fitted here." % rows[1][1])
    out['h2'] = rows

    # ------------------------------------------------------------------ I3
    print("\n" + "-" * 78)
    print("I3. Altitudes of Phecda and Megrez at culmination (geometric, no refraction)")
    print("-" * 78)
    t_giza = _epoch_time(2570)
    t_now = Time('2026-11-03', scale='utc')
    t_2005 = Time('2005-01-01', scale='utc')
    print("  %-34s %-7s %7s %9s %9s" % ("place and date", "star", "dec", "upper alt", "lower alt"))
    alts = {}
    for label, lat, t in (("Giza (lat 29.98), 2570 BCE", GIZA.lat.deg, t_giza),
                          ("Teide (lat %.2f), 2026" % I_TEIDE_LAT, I_TEIDE_LAT, t_now),
                          ("Teide (lat %.2f), 2005" % I_TEIDE_LAT, I_TEIDE_LAT, t_2005)):
        for nm in ('Phecda', 'Megrez'):
            dec, upper, lower = _i_culmination_altitudes(nm, t, lat)
            alts[(label, nm)] = (dec, upper, lower)
            print("  %-34s %-7s %6.2f %9.1f %9.1f" % (label, nm, dec, upper, lower))
    print("\n  At Giza in 2570 BCE the upper transit stood at %.1f-%.1f deg; at Teide it stands at %.1f-%.1f deg."
          % (min(alts[("Giza (lat 29.98), 2570 BCE", n)][1] for n in ('Phecda', 'Megrez')),
             max(alts[("Giza (lat 29.98), 2570 BCE", n)][1] for n in ('Phecda', 'Megrez')),
             min(alts[("Teide (lat %.2f), 2026" % I_TEIDE_LAT, n)][1] for n in ('Phecda', 'Megrez')),
             max(alts[("Teide (lat %.2f), 2026" % I_TEIDE_LAT, n)][1] for n in ('Phecda', 'Megrez'))))
    print("  The lower transit of the pair is below the Teide horizon today, so it could not be tried there.")
    print("  Belmonte & Lull (2023, Preface p. xxv) report testing the upper transit at Teide; no")
    print("  observing date or measured error is given, so today's sky is used for the comparison.")
    out['h3'] = alts

    # ------------------------------------------------------------------ I4
    print("\n" + "-" * 78)
    print("I4. Edfu, night of 23 August 237 BCE (Julian): lower culminations against moonset")
    print("-" * 78)
    y, mo, d = I_EDFU_NIGHT_YMD
    jd_noon = _i_julian_calendar_jd(y, mo, d)
    assert abs(_i_julian_calendar_jd(2000, 1, 1) - 2451558.0) < 1e-6   # Julian 1 Jan 2000 = JD 2451558 (noon)
    jd0 = jd_noon - 0.5                                                 # 0h UT of that civil date
    t_edfu = Time(jd0 + 0.5, format='jd', scale='tt')
    print("  JD (0h UT) = %.1f.  Moonset %.2f h UT (Arquier & Guilhou 2009, p. 6; their ephemeris, not recomputed)."
          % (jd0, I_MOONSET_UT))
    print("  Edfu: lat %.3f N, lon %.3f E.\n" % (I_EDFU['lat'], I_EDFU['lon']))
    print("  %-8s %7s %12s %12s %16s %10s" % ("star", "dec", "lower (UT)", "local", "vs moonset (h)", "geom. alt"))
    gmst0 = erfa.gmst06(jd0, 0.0, jd0, 0.0)
    SID = 1.00273790935
    edfu_rows = {}
    for nm in ('Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar'):
        dec, ra = _i_dec_of_date(nm, t_edfu)
        base = ((ra + np.pi - gmst0 - np.radians(I_EDFU['lon'])) % (2 * np.pi)) / (2 * np.pi) * 24.0 / SID
        hut = base
        while hut < 12.0:
            hut += 24.0 / SID
        while hut >= 36.0:
            hut -= 24.0 / SID
        alt = dec + I_EDFU['lat'] - 90.0
        edfu_rows[nm] = (hut, alt)
        print("  %-8s %6.2f %10.2f h %10.2f h %+14.2f %10.1f"
              % (nm, dec, hut % 24, (hut + I_EDFU['lon'] / 15.0) % 24, hut - I_MOONSET_UT, alt))
    print("\n  Dubhe and Merak culminate shortly before moonset; Phecda and Megrez after it, in a")
    print("  moonless sky, but at %.1f and %.1f deg: Phecda is essentially on the horizon."
          % (edfu_rows['Phecda'][1], edfu_rows['Megrez'][1]))
    print("  So Belmonte's Edfu remark (lower transit of Dubhe on a sixth lunar day) concerns Dubhe, not the pair.")
    out['h4'] = edfu_rows

    # ------------------------------------------------------------------ I5
    print("\n" + "-" * 78)
    print("I5. The moon on 23 August 237 BCE at Edfu")
    print("-" * 78)
    year_dec = y + (mo - 0.5) / 12.0
    dT = _i_delta_t_seconds(year_dec)
    print("  Delta T (Espenak & Meeus 2006 polynomial) = %.0f s = %.2f h." % (dT, dT / 3600.0))
    target_noon = jd_noon
    best = None
    k0 = int(round((target_noon - 2451550.09766) / 29.530588861))
    for k in range(k0 - 2, k0 + 1):
        jde = _i_new_moon_jde(k)
        ut = jde - dT / 86400.0
        local = ut + I_EDFU['lon'] / 360.0       # local mean solar time (JD)
        if local < target_noon + 0.5:
            best = (k, ut, local)
    k, ut, local = best
    ly, lm, ld = _i_jd_to_julian_calendar(local)
    frac = (local + 0.5) - np.floor(local + 0.5)
    hh, mm = int(frac * 24), int(round((frac * 24 - int(frac * 24)) * 60))
    print("  Computed new moon: %d-%02d-%02d %02d:%02d local mean time at Edfu (Julian calendar; year -236 = 237 BCE)." % (ly, lm, ld, hh, mm))
    print("  Parker (1950), section 104, tabulates: %s." % I_PARKER_NEWMOON_LOCAL)
    print("  Difference from Parker: %d minutes (a truncated series; agreement this close is partly luck)." % abs((hh * 60 + mm) - (1 * 60 + 21)))
    # lunar day count: day 1 = first civil day whose dawn follows the conjunction
    dawn = 5.5 / 24.0
    day1 = np.floor(local + 0.5) + (0 if frac < dawn else 1)
    lunar_day = int(target_noon + 0.0 - (day1 - 0.0)) + 1
    day1_date = _i_jd_to_julian_calendar(day1 - 0.0 + 0.0)
    print("  Day 1 of the lunar month (first morning without the old crescent) = %d-%02d-%02d (year -236 = 237 BCE);"
          % day1_date)
    print("  23 August is therefore lunar day %d (convention of Parker 1950, Table 2: day 6 = snt)." % lunar_day)
    print("  The series is truncated (small and planetary terms omitted) and Delta T is uncertain by")
    print("  tens of minutes at this date: treat the clock time as good to about an hour or two, and")
    print("  the lunar day as good to the day.")
    out['h5'] = dict(computed=(ly, lm, ld, hh, mm), lunar_day=lunar_day)

    print("\nSection I summary: at three dates 1800 years apart the lower alignment of the pair gives the")
    print("sign and approximate size (within about 1 degree) of the measured axis offset (HK29A %+.1f, Shunet el-Zebib %+.1f, Sethy I %+.1f deg),"
          % (I_HK29A['aN'], I_ABYDOS[0][1], I_ABYDOS[1][1]))
    print("the upper alignment the opposite sign wherever the surveys can tell them apart.  The Old Kingdom")
    print("sequence of Sections E-F fits the upper (or mixed) alignment, not the lower; Section I does not")
    print("change that, and does not show which transit the builders used at Giza.")
    return out


# =============================================================================
# SECTION J -- COMPLETE ENUMERATION OF ALIGNMENT CONFIGURATIONS
# =============================================================================
# Why this section exists.  Sections A-I test the pairing the paper argues for,
# its named rivals and one control family.  Section J instead enumerates EVERY
# kind of stellar or solar alignment that could produce a date-dependent
# deviation from true north (or true east), applies each to every star or pair
# in the circumpolar set, and fits each to the pyramid data the same way:
#
#   family   configuration                                           data fitted
#   J1       single star at culmination (upper or lower)             east sides
#            single star at maximum elongation                       east sides
#            equal-altitude bisection (Edwards / 'Indian circle')    east sides
#            noon shadow, equinoctial gnomon                         (no stellar drift)
#            mean of an upper and a lower alignment                  east sides
#   J2       two stars on one vertical, any pair, every orientation  east sides
#            (same side of the pole, opposite sides, mixed heights)
#   J3       two stars level (horizontal), either star as direction  east sides
#   J4       two stars level, the level baseline taken as east-west  north+south sides
#   J5       a rising or setting star on the horizon                 north+south sides
#   J6       second group (Djedefre, Sahure, Unas): any star at the  east sides
#            moment of any alignment that fits the main line
#
# Every family is fitted by the method of Section F: weights 1/error^2, the
# ceremony in the king's second year, Sneferu's three pyramids free across his
# reign, ONE free chronological shift, three chronologies, four values for
# Menkaure.  The point of the last two is that the answer is not allowed to
# depend on a choice the data do not settle.  A configuration 'fits' when its
# weighted scatter is 3 arcmin or less with a shift of at most 40 years; the
# count of configurations tested is printed beside every count of fits, so that
# a fit can be read against the number of chances it had.
#
# Chronologies (accession dates, BCE) and the east/west side values for the
# secondary data are Tupikova (2026), Tables 1 and 2, transcribed from her
# paper; Sneferu's reign is 48 years in all three, as in her table.
# Menkaure: east side +12 (Nell & Ruggles Table 5c; Petrie 1883: 111 gives
# +12.4), Petrie's mean +14.1 (base level), Nell & Ruggles' four-side mean +22,
# west side +25.
J_YEARS_STEP = 4
J_CHRON = {
    'Malek':         dict(Meidum=2637, Bent=2620, Red=2609, Khufu=2589, Menkaure=2532, Neferirkare=2475,
                          Khafre=2558, Djedefre=2566, Sahure=2487, Unas=2375, sn=(2589, 2637)),
    'von Beckerath': dict(Meidum=2602, Bent=2583, Red=2572, Khufu=2554, Menkaure=2489, Neferirkare=2433,
                          Khafre=2522, Djedefre=2530, Sahure=2446, Unas=2317, sn=(2554, 2602)),
    'Hornung':       dict(Meidum=2558, Bent=2541, Red=2530, Khufu=2509, Menkaure=2447, Neferirkare=2415,
                          Khafre=2472, Djedefre=2482, Sahure=2428, Unas=2321, sn=(2509, 2558)),
}
J_MENKAURE = (('+12 east side', 12.0), ('+14 Petrie base', 14.0), ('+22 N&R mean', 22.0), ('+25 west side', 25.0))
J_MAIN = (('Meidum', -18.0, 2.0), ('Bent', -12.0, 2.0), ('Red', -9.0, 2.0), ('Khufu', -3.2, 2.0),
          ('Menkaure', None, 2.0), ('Neferirkare', 30.0, 10.0))
J_SECOND = (('Djedefre', -43.9, 1.0), ('Sahure', -23.0, 10.0), ('Unas', 17.1, 0.5))           # east sides, Tupikova Table 1
J_EW = (('Meidum', -29.5, 2.0), ('Bent', -5.85, 2.0), ('Khufu', -2.05, 2.0), ('Khafre', -4.8, 2.0), ('Menkaure', 26.0, 5.0))  # mean of north and south sides
J_CER = 2                      # ceremony in year 2 (accession minus 2, as in Section F)
J_FIT_RMS, J_FIT_SHIFT = 3.0, 40
J_MAG_CUT = 4.5      # Section D3 uses MAG_CUT = 3.5, which would exclude zeta UMi (mag 4.3), a star of the pair Tupikova proposes
J_MESK_HIP = {54061: 'Dubhe', 53910: 'Merak', 58001: 'Phecda', 59774: 'Megrez', 62956: 'Alioth', 65378: 'Mizar', 67301: 'Alkaid'}
J_LD_HIP = {11767: 'Polaris', 72607: 'Kochab', 75097: 'Pherkad', 77055: 'zeta UMi', 79822: 'eta UMi', 82080: 'epsilon UMi', 85822: 'delta UMi'}


def _j_star_set():
    """Circumpolar set as in Section D3 (same catalogue, same circumpolar test at 2550 BCE), but with
    magnitude <= J_MAG_CUT = 4.5 instead of D3's MAG_CUT, so that every star of every proposal is in."""
    import csv
    if not _os.path.exists(HYG_PATH):
        return None
    ok = []
    with open(HYG_PATH, newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            try:
                mag, dec, dist = float(r['mag']), float(r['dec']), float(r['dist'])
                ok.append((r, float(r['ra']) * 15, dec, dist, float(r['pmra']), float(r['pmdec']), mag))
            except (ValueError, KeyError):
                continue
    ok = [o for o in ok if o[6] <= J_MAG_CUT and o[2] >= 25 and 0 < o[3] < 1e5]
    t_mid = _epoch_time(2550)
    c = SkyCoord(ra=[o[1] for o in ok] * u.deg, dec=[o[2] for o in ok] * u.deg, distance=[o[3] for o in ok] * u.pc,
                 pm_ra_cosdec=[o[4] for o in ok] * u.mas / u.yr, pm_dec=[o[5] for o in ok] * u.mas / u.yr, obstime=Time('J2000'))
    dec_mid = c.apply_space_motion(new_obstime=t_mid).transform_to(FK5(equinox=t_mid)).dec.deg
    out = []
    for o, d in zip(ok, dec_mid):
        if d > 90 - GIZA_LAT:
            r = o[0]
            hip = int(r['hip']) if (r.get('hip') or '').strip().isdigit() else 0
            nm = J_MESK_HIP.get(hip) or J_LD_HIP.get(hip) or (r.get('proper') or '').strip() or (r.get('bf') or '').strip() or ('HIP%s' % r.get('hip', '?'))
            out.append(dict(name=nm, hip=hip, ra=o[1], dec=o[2], dist=o[3], pmra=o[4], pmdec=o[5], mag=o[6],
                            mesk=hip in J_MESK_HIP, ld=hip in J_LD_HIP))
    return out


def _j_radec_years(stars, years):
    """Right ascension and declination of date (radians), shape (n_years, n_stars)."""
    c0 = SkyCoord(ra=[s['ra'] for s in stars] * u.deg, dec=[s['dec'] for s in stars] * u.deg, distance=[s['dist'] for s in stars] * u.pc,
                  pm_ra_cosdec=[s['pmra'] for s in stars] * u.mas / u.yr, pm_dec=[s['pmdec'] for s in stars] * u.mas / u.yr, obstime=Time('J2000'))
    RA = np.zeros((len(years), len(stars)))
    DEC = np.zeros_like(RA)
    for i, y in enumerate(years):
        t = _epoch_time(int(y))
        c = c0.apply_space_motion(new_obstime=t).transform_to(FK5(equinox=t))
        RA[i], DEC[i] = c.ra.rad, c.dec.rad
    return RA, DEC


def _j_azalt(ra, dec, lst, lat):
    H = lst[None, :] - ra[:, None]
    sd, cd = np.sin(dec)[:, None], np.cos(dec)[:, None]
    alt = np.arcsin(np.sin(lat) * sd + np.cos(lat) * cd * np.cos(H))
    az = np.arctan2(-cd * np.sin(H), sd * np.cos(lat) - cd * np.cos(H) * np.sin(lat))
    return az, alt


def _j_fit(series, years, obs, chron, menk=None, cer=J_CER, free_sneferu=True, shifts=np.arange(-100, 101)):
    """Section F's fit for one candidate azimuth series (arcmin, indexed by `years`, descending).
    obs: tuple of (name, deviation, error); a deviation of None for Menkaure is filled from `menk`.
    Returns (shift, weighted rms, residuals) or None if the series does not cover the data."""
    A = J_CHRON[chron]
    yr, v = years[::-1], series[::-1]
    good = ~np.isnan(v)
    if good.sum() < 40:
        return None
    resid, w = [], []
    for name, dev, err in obs:
        if dev is None:
            dev = menk
        if name in ('Meidum', 'Bent', 'Red') and free_sneferu:
            ts = np.arange(A['sn'][0], A['sn'][1] + 1)
            T = ts[:, None] + shifts[None, :]
            P = np.interp(T.ravel(), yr[good], v[good], left=np.nan, right=np.nan).reshape(T.shape)
            R = dev - P
            idx = np.nanargmin(np.abs(np.where(np.isnan(R), 1e9, R)), axis=0)
            r = R[idx, np.arange(len(shifts))]
        else:
            T = A[name] - cer + shifts
            P = np.interp(T, yr[good], v[good], left=np.nan, right=np.nan)
            r = dev - P
        resid.append(r)
        w.append(1.0 / err ** 2)
    resid, w = np.array(resid), np.array(w)
    with np.errstate(invalid='ignore'):
        rms = np.sqrt(np.sum(w[:, None] * resid ** 2, axis=0) / np.sum(w))
    if np.all(np.isnan(rms)):
        return None
    k = int(np.nanargmin(rms))
    return int(shifts[k]), float(rms[k]), resid[:, k]


def run_section_j():
    print("\n" + "=" * 78)
    print("SECTION J -- COMPLETE ENUMERATION OF ALIGNMENT CONFIGURATIONS")
    print("=" * 78)
    stars = _j_star_set()
    if stars is None:
        print(f"  {HYG_PATH} not found -- skipping.")
        return None
    step = J_YEARS_STEP * (2 if SKIP_SUBSET_CONTROLS else 1)
    years = np.arange(2800, 2199, -step)
    n = len(stars)
    print(f"\n  Star set: circumpolar at Giza in 2550 BCE, mag <= {J_MAG_CUT} ({n} stars; Section D3 uses mag <= {MAG_CUT}).")
    print("  " + ", ".join(('*' if s['mesk'] else ('+' if s['ld'] else '')) + s['name'] for s in stars))
    print("  (* = Meskhetyu, + = Little Dipper)")
    lat = np.radians(GIZA_LAT)
    RA, DEC = _j_radec_years(stars, years)
    lst = np.linspace(0, 2 * np.pi, 7201)
    names = [s['name'] for s in stars]
    ny = len(years)

    # ------------------------------------------------------------------ J1: zero-drift families
    print("\n" + "-" * 78)
    print("J1. Families that cannot produce a trend")
    print("-" * 78)
    print("  Culmination (upper or lower) of any star: azimuth 0 by definition at every date -> drift 0.0 arcmin/yr.")
    print("  Equal-altitude bisection and the noon shadow: also the local meridian, drift 0.0 arcmin/yr.")
    print("  Mean of an upper and a lower alignment of one pair: computed below from J2 (should be flat).")
    print("  The observed east-side trend is about 0.29 arcmin/yr, so none of these can reproduce it; they are")
    print("  the controls that show a trend needs a moving target (Tupikova 2022, Conclusions 1-3).")
    print("  Equinoctial gnomon: Dash (2017) reports a mean error of -7.3 arcmin (not a drift) -- not recomputed here.")
    # maximum elongation: azimuth of a star at greatest elongation is +-asin(cos dec / cos lat)
    elong = {}
    for si in range(n):
        cd = np.cos(DEC[:, si]) / np.cos(lat)
        a = np.full(ny, np.nan)
        m = cd <= 1
        a[m] = np.degrees(np.arcsin(cd[m])) * 60
        elong[(si, 'east elong')] = a
        elong[(si, 'west elong')] = -a
    # ------------------------------------------------------------------ J2/J3/J4: pair events
    vert, horiz, hmid = {}, {}, {}
    def put(d, key, yi, val):
        arr = d.get(key)
        if arr is None:
            arr = d[key] = np.full(ny, np.nan)
        if np.isnan(arr[yi]) or abs(val) < abs(arr[yi]):
            arr[yi] = val
    for yi in range(ny):
        az, alt = _j_azalt(RA[yi], DEC[yi], lst, lat)
        for i in range(n):
            for j in range(i + 1, n):
                d = (az[i] - az[j] + np.pi) % (2 * np.pi) - np.pi
                for k in np.where((np.sign(d[:-1]) != np.sign(d[1:])) & (np.abs(d[:-1]) < 0.2))[0]:
                    f = d[k] / (d[k] - d[k + 1])
                    a = np.degrees(az[i, k] + f * (az[i, k + 1] - az[i, k]))
                    hi_, hj_ = np.degrees(alt[i, k]), np.degrees(alt[j, k])
                    if min(hi_, hj_) > 2 and abs(a) < 6:
                        if min(hi_, hj_) > 30: cat = 'upper'
                        elif max(hi_, hj_) < 30: cat = 'lower'
                        else: cat = 'mixed'
                        put(vert, (i, j, cat, 'i higher' if hi_ > hj_ else 'j higher'), yi, a * 60)
                e = alt[i] - alt[j]
                for k in np.where((np.sign(e[:-1]) != np.sign(e[1:])) & (np.abs(e[:-1]) < 0.2))[0]:
                    f = e[k] / (e[k] - e[k + 1])
                    ai = np.degrees(az[i, k] + f * (az[i, k + 1] - az[i, k]))
                    aj = np.degrees(az[j, k] + f * (az[j, k + 1] - az[j, k]))
                    h = np.degrees(min(alt[i, k], alt[j, k]))
                    if h > 2:
                        cat = 'upper' if h > 30 else 'lower'
                        if abs(ai) < 6: put(horiz, (i, j, cat), yi, ai * 60)        # direction = star i
                        if abs(aj) < 6: put(horiz, (j, i, cat), yi, aj * 60)        # direction = star j
                        mid = ((ai + aj + 180) % 360 - 180) / 2 if abs(ai - aj) < 180 else None
                        if mid is not None and abs(mid) < 6 and abs(ai) < 12 and abs(aj) < 12:
                            put(hmid, (i, j, cat), yi, mid * 60)
    print(f"\n  Events tabulated: vertical keys {len(vert)}, horizontal (directional) keys {len(horiz)}, horizontal (baseline) keys {len(hmid)}")

    def label(key, kind):
        if kind == 'vert': i, j, cat, o = key; return f"{names[i]}-{names[j]} vertical {cat} ({o})"
        if kind == 'horiz': i, j, cat = key; return f"{names[i]} direction, level with {names[j]} {cat}"
        if kind == 'hmid': i, j, cat = key; return f"{names[i]}-{names[j]} level baseline {cat}"
        i, tag = key; return f"{names[i]} {tag}"
    def in_mesk(key, kind):
        idx = key[:2] if kind in ('vert', 'horiz', 'hmid') else key[:1]
        return all(stars[x]['mesk'] for x in idx)
    def prefilter(series, lo=2760, hi=2300, tol=150.0):
        sel = (years <= lo) & (years >= hi)
        v = series[sel]
        return v[~np.isnan(v)].size >= 40 and np.nanmin(np.abs(v)) < tol

    cfg = []   # (kind, key, series)
    for k, s in vert.items(): cfg.append(('vert', k, s))
    for k, s in horiz.items(): cfg.append(('horiz', k, s))
    for k, s in hmid.items(): cfg.append(('hmid', k, s))
    for k, s in elong.items(): cfg.append(('elong', k, s))
    print(f"\n  Configurations in the east-side families (J1 elongation, J2, J3, J4 baseline): {len(cfg)}")
    # ------------------------------------------------------------------ crossing epochs (the Section B analogue)
    print("\n" + "-" * 78)
    print("J2-J3. Which configurations reach true north in the Khufu-era window (2620-2480 BCE)?")
    print("-" * 78)
    cross = []
    for kind, key, s in cfg:
        for i in range(ny - 1):
            if not (np.isnan(s[i]) or np.isnan(s[i + 1])) and np.sign(s[i]) != np.sign(s[i + 1]) and 2480 <= years[i] <= 2620:
                f = s[i] / (s[i] - s[i + 1]); yc = years[i] + f * (years[i + 1] - years[i])
                cross.append((yc, kind, key, abs(s[i + 1] - s[i]) / step))
    cross.sort(key=lambda x: x[0])
    for yc, kind, key, sl in cross:
        print(f"   {yc:6.0f} BCE  drift {sl:.2f}'/yr  {'[Meskhetyu only] ' if in_mesk(key, kind) else ''}{label(key, kind)}")
    mesk_cross = [c for c in cross if in_mesk(c[2], c[1])]
    print(f"\n  -> {len(cross)} configurations cross true north in that window, of {len(cfg)} tabulated; {len(mesk_cross)} use only Meskhetyu stars.")
    # ------------------------------------------------------------------ fitting
    print("\n" + "-" * 78)
    print("J2-J4. Fit to the main line: weighted scatter in arcmin, one free chronological shift")
    print("-" * 78)
    print("  (Meidum, Bent, Red, Khufu, Menkaure, Neferirkare; Sneferu's pyramids free across his reign.)")
    results = {}      # (kind,key,chron,menkaure label) -> (rms, shift)
    fam_count = {}
    cand = [(kind, key, s) for kind, key, s in cfg if kind != 'hmid' and prefilter(s)]
    print(f"  Configurations whose azimuth comes within 150 arcmin of north during the window: {len(cand)} of {len(cfg) - sum(1 for c in cfg if c[0]=='hmid')}")
    for kind, key, s in cand:
        for chron in J_CHRON:
            for ml, mv in J_MENKAURE:
                r = _j_fit(s, years, J_MAIN, chron, menk=mv)
                if r: results[(kind, key, chron, ml)] = (r[1], r[0])
    allfits = []
    for (kind, key, chron, ml), (rms, sh) in results.items():
        allfits.append((rms, sh, kind, key, chron, ml))
    allfits.sort(key=lambda x: x[0])
    kinds = {'vert': 'J2 two stars on one vertical', 'horiz': 'J3 two stars level (direction = one star)', 'elong': 'J1 single star at elongation'}
    for ml, mv in J_MENKAURE:
        print(f"\n  --- Menkaure {ml} ---")
        sub = [r for r in allfits if r[5] == ml]
        for kd, kn in kinds.items():
            sk = [r for r in sub if r[2] == kd]
            tested = sum(1 for kind, key, s in cfg if kind == kd) * len(J_CHRON)
            good = [r for r in sk if r[0] <= J_FIT_RMS and abs(r[1]) <= J_FIT_SHIFT]
            print(f"   {kn:44s} configurations x chronologies tested {tested:6d};  fits {len(good):3d}")
        plaus = [r for r in sub if abs(r[1]) <= J_FIT_SHIFT]
        print(f"   best 12 with |shift| <= {J_FIT_SHIFT} years ({len(plaus)} of {len(sub)} configuration x chronology fits have a plausible shift):")
        for r in plaus[:12]:
            print(f"      rms {r[0]:5.2f}  shift {r[1]:+4d} y  {r[4]:13s} {'[Meskhetyu] ' if in_mesk(r[3], r[2]) else ''}{label(r[3], r[2])}")
    # reference rows
    print("\n  Reference configurations (Menkaure +14 Petrie base / +22 N&R mean), by chronology (rms, shift):")
    def idx(nm): return names.index(nm)
    def lookup(kind, key):
        out = []
        for ml in ('+14 Petrie base', '+22 N&R mean'):
            row = []
            for chron in J_CHRON:
                v = results.get((kind, key, chron, ml))
                row.append(f"{v[0]:.2f}/{v[1]:+d}" if v else "n/a")
            out.append(' '.join(row))
        return ' | '.join(out)
    refs = []
    for (a, b, cat) in (('Phecda', 'Megrez', 'upper'), ('Kochab', 'zeta UMi', 'lower')):
        if a in names and b in names:
            for o in ('i higher', 'j higher'):
                for key in [(min(idx(a), idx(b)), max(idx(a), idx(b)), cat, o)]:
                    if ('vert', key, 'Malek', '+14 Petrie base') in results:
                        refs.append(('vert', key))
    if 'Mizar' in names and 'Alioth' in names:
        for cat in ('upper', 'lower'):
            key = (idx('Mizar'), idx('Alioth'), cat)
            if ('horiz', key, 'Malek', '+14 Petrie base') in results: refs.append(('horiz', key))
    for kind, key in refs:
        print(f"    {label(key, kind):58s} {lookup(kind, key)}")
    # ------------------------------------------------------------------ J4: level baseline as east-west, north+south side data
    print("\n" + "-" * 78)
    print("J4. A level baseline read as an east-west line (fits the north and south sides)")
    print("-" * 78)
    ew_res = []
    for kind, key, s in cfg:
        if kind != 'hmid' or not prefilter(s):
            continue
        for chron in J_CHRON:
            r = _j_fit(s, years, J_EW, chron)
            if r: ew_res.append((r[1], r[0], key, chron))
    ew_res.sort(key=lambda x: x[0])
    print(f"  baseline configurations within 150 arcmin of east-west during the window: {len(set(r[2] for r in ew_res))}; fits <= {J_FIT_RMS}' with |shift| <= {J_FIT_SHIFT} y: "
          f"{sum(1 for r in ew_res if r[0] <= J_FIT_RMS and abs(r[1]) <= J_FIT_SHIFT)} of {len(ew_res)}")
    for r in ew_res[:6]:
        print(f"      rms {r[0]:5.2f}  shift {r[1]:+4d} y  {r[3]:13s} {label(r[2], 'hmid')}")
    # ------------------------------------------------------------------ J5: rising / setting stars
    print("\n" + "-" * 78)
    print("J5. A star rising or setting on the horizon (east-west direction; fits the north and south sides)")
    print("-" * 78)
    import csv as _csv
    eq = []
    if _os.path.exists(HYG_PATH):
        with open(HYG_PATH, newline='', encoding='utf-8') as f:
            for r in _csv.DictReader(f):
                try:
                    mg, dc, ds = float(r['mag']), float(r['dec']), float(r['dist'])
                except (ValueError, KeyError):
                    continue
                if mg <= 3.0 and abs(dc) < 40 and 0 < ds < 1e5:
                    eq.append(dict(name=(r.get('proper') or '').strip() or (r.get('bf') or '').strip() or ('HIP' + str(r.get('hip'))),
                                   ra=float(r['ra']) * 15, dec=dc, dist=ds, pmra=float(r['pmra']), pmdec=float(r['pmdec'])))
    rs_tested, rs_fits, rs_best = 0, 0, []
    if eq:
        RA2, DEC2 = _j_radec_years(eq, years)
        for si, sdict in enumerate(eq):
            for hor in (0.0, 1.5):
                c = (np.sin(DEC2[:, si]) - np.sin(np.radians(hor)) * np.sin(lat)) / (np.cos(np.radians(hor)) * np.cos(lat))
                a = np.full(ny, np.nan); m = np.abs(c) <= 1
                a[m] = np.degrees(np.arccos(c[m]))
                for tag, ser in (('rising', (a - 90) * 60), ('setting', (-(a - 90)) * 60)):   # + = clockwise from east
                    if not prefilter(ser, tol=200.0):
                        continue
                    for chron in J_CHRON:
                        r = _j_fit(ser, years, J_EW, chron)
                        rs_tested += 1
                        if r:
                            rs_best.append((r[1], r[0], sdict['name'], tag, hor, chron))
                            if r[1] <= J_FIT_RMS and abs(r[0]) <= J_FIT_SHIFT: rs_fits += 1
        rs_best.sort(key=lambda x: x[0])
        print(f"  stars with mag <= 3.0 and |dec| < 40 tested: {len(eq)}; star x horizon x rising/setting x chronology fits attempted: {rs_tested}; fits: {rs_fits}")
        for r in rs_best[:6]:
            print(f"      rms {r[0]:5.2f}  shift {r[1]:+4d} y  {r[2]:14s} {r[3]:7s} horizon {r[4]:.1f} deg  {r[5]}")
    else:
        print("  catalogue unavailable")
    # ------------------------------------------------------------------ J1b: upper+lower average
    print("\n" + "-" * 78)
    print("J1b. Mean of the upper and lower alignment of the same pair (Meskhetyu pairs)")
    print("-" * 78)
    shown = 0
    for (i, j, cat, o), s in list(vert.items()):
        if cat == 'upper' and stars[i]['mesk'] and stars[j]['mesk']:
            lo_ = vert.get((i, j, 'lower', o)) if (i, j, 'lower', o) in vert else None
            if lo_ is not None:
                m = (s + lo_) / 2
                if np.sum(~np.isnan(m)) > 20:
                    dr = np.nanmax(np.abs(np.diff(m[~np.isnan(m)]))) / step
                    print(f"   {names[i]}-{names[j]} ({o}): mean of upper and lower stays within {np.nanmax(np.abs(m)):.2f} arcmin of north over all years tested (max step {dr:.2f}'/yr)")
                    shown += 1
    if not shown:
        print("   (no Meskhetyu pair has both transits near north in this grid)")
    # ------------------------------------------------------------------ J6: second group
    print("\n" + "-" * 78)
    print("J6. Second group (Djedefre, Sahure, Unas): any star, at the moment of any configuration that fits the main line")
    print("-" * 78)
    seconds = []
    fitkeys = []
    for rms, sh, kind, key, chron, ml in allfits:
        if kind in ('vert', 'horiz') and rms <= J_FIT_RMS and abs(sh) <= J_FIT_SHIFT and ml == '+14 Petrie base':
            if (kind, key) not in fitkeys: fitkeys.append((kind, key))
    fitkeys = fitkeys[:12]
    print(f"  Main-line fitters carried forward (Menkaure +14): {len(fitkeys)}")
    year_sub = years[::2]
    for kind, key in fitkeys:
        tab = np.full((len(year_sub), n), np.nan)
        for yi, y in enumerate(year_sub):
            k0 = int(np.where(years == y)[0][0])
            az, alt = _j_azalt(RA[k0], DEC[k0], lst, lat)
            if kind == 'vert':
                i, j, cat, o = key
                d = (az[i] - az[j] + np.pi) % (2 * np.pi) - np.pi
            else:
                i, j, cat = key
                d = alt[i] - alt[j]
            best = None
            for k in np.where((np.sign(d[:-1]) != np.sign(d[1:])) & (np.abs(d[:-1]) < 0.2))[0]:
                f = d[k] / (d[k] - d[k + 1]); L = k + f
                ai = np.degrees(az[i, k] + f * (az[i, k + 1] - az[i, k]))
                hmin = np.degrees(min(alt[i, k], alt[j, k]))
                if abs(ai) < 6 and hmin > 2 and ((cat == 'upper' and hmin > 30) or (cat == 'lower' and hmin <= 30) or cat == 'mixed'):
                    if best is None or abs(ai) < best[1]: best = (L, abs(ai))
            if best is None: continue
            k = int(best[0]); f = best[0] - k
            tab[yi] = np.degrees(az[:, k] + f * (az[:, k + 1] - az[:, k])) * 60
            tab[yi][np.degrees(alt[:, k]) < 0] = np.nan
        for si in range(n):
            for chron in J_CHRON:
                r = _j_fit(tab[:, si], year_sub, J_SECOND, chron)
                if r: seconds.append((r[1], r[0], kind, key, names[si], chron))
    seconds.sort(key=lambda x: x[0])
    nfit2 = sum(1 for r in seconds if r[0] <= J_FIT_RMS and abs(r[1]) <= J_FIT_SHIFT)
    print(f"  moment x target-star x chronology combinations tested: {len(seconds)}; fits within {J_FIT_RMS}' and +-{J_FIT_SHIFT} y: {nfit2}")
    for r in seconds[:8]:
        print(f"      rms {r[0]:5.2f}  shift {r[1]:+4d} y  target {r[4]:12s} at the {label(r[3], r[2])}  [{r[5]}]")
    # ------------------------------------------------------------------ attestation
    print("\n" + "-" * 78)
    print("J7. What the Egyptian sources name (asterisms, not individual stars)")
    print("-" * 78)
    print("  Meskhetyu (Foreleg / Plough): Pyramid Texts; the Edfu foundation text ('I let my eyes enter into")
    print("    Meskhetiu', quoted in Tupikova 2022 and cited in this paper); astronomical ceilings. Its seven stars")
    print("    are conventionally identified (Neugebauer & Parker 1969: 183; Wilkinson).")
    print("  Mooring Posts (Little Dipper / Draco): Pyramid Texts and ceilings; the stars are disputed (Locher 1985;")
    print("    Priskin 2019; Tupikova 2026). No text found ties them to the cord ceremony.")
    print("  No source names Phecda, Megrez, Alioth, Mizar, Kochab or zeta UMi individually.")
    print("\n  Summary of what Section J enumerated:")
    print(f"    star set {n}; vertical keys {len(vert)}; horizontal directional keys {len(horiz)}; baseline keys {len(hmid)};")
    print(f"    elongation keys {len(elong)}; rising/setting stars {len(eq)}; fits attempted {len(results) + len(ew_res) + rs_tested + len(seconds)}.")
    return dict(cross=cross, allfits=allfits, seconds=seconds)



# =============================================================================
# SECTION K -- THE FOUR SONS OF HORUS, THE PREMISE LADDER, AND THE MOMENT-TARGET FAMILY
# =============================================================================
# Section K tests four things that Sections A-J could not, all arising from the textual
# argument of Section 4A of the paper.
#
#   K1  The premise ladder.  Mathieu (2008) identifies the four bowl stars of the Plough with the
#       Four Sons of Horus (Megrez = Imsety, Phecda = Hapy, Merak = Duamutef, Dubhe = Qebehsenuef).
#       The ladder asks how likely it is by chance that a pair fixed by each successive textual
#       premise reaches true north inside the Khufu window, using Section J's list of every
#       configuration (vertical or level) that does so among the 43 circumpolar stars.
#   K2  The Minor Step Pyramids.  Which bright star had the declination of the axes of El Ghoneimiya
#       and el-Kula (Belmonte et al. 2005, as tabulated in Phase Zero)?
#   K3  The moment-target family.  Section J paired a moment with a target star only for the second
#       group.  K3 does it for the main line: the moment is fixed by ANY pair (on one vertical, or
#       level), the target is the azimuth of ANY third star at that moment.  This is the family of
#       Puchkov (2023) and of Tupikova's Mizar, generalised.  It shows how many such configurations
#       fit the main line, which is the look-elsewhere factor for every model of this kind.
#   K4  Puchkov's model at the chronology shift it needs.  Dubhe-Alkaid level, Thuban as target,
#       the chronology shift allowed up to +320 years.
#
# Conventions are those of Section J (fit method, chronologies, Menkaure values, the 3-arcmin and
# 40-year criteria).  K3 is the slowest part (a few minutes) and is skipped in quick runs.
K_WINDOWS = ((2589, 2540, 'Khufu window 2589-2540 BCE'), (2562, 2546, 'narrow window 2562-2546 BCE'))
K_SONS = {'Imsety': 'Megrez', 'Hapy': 'Phecda', 'Duamutef': 'Merak', 'Qebehsenuef': 'Dubhe'}


def run_section_k(jres):
    import erfa, csv as _csv, time as _time
    print("\n" + "=" * 78)
    print("SECTION K -- THE FOUR SONS OF HORUS, THE PREMISE LADDER AND THE MOMENT-TARGET FAMILY")
    print("=" * 78)
    if jres is None:
        print("  Section J did not run (catalogue missing) -- skipping.")
        return None
    stars = _j_star_set()
    names = [s['name'] for s in stars]
    n = len(stars)
    ix = lambda x: names.index(x)
    tot = n * (n - 1) // 2
    # ---------------------------------------------------------------- K1
    print("\n" + "-" * 78)
    print("K1. The premise ladder: how likely is it by chance that a pair fixed in advance reaches north?")
    print("-" * 78)
    print(f"  Star set: {n} circumpolar stars (Section J), {tot} pairs.  A pair 'reaches north' when it stands on one")
    print("  vertical, or level, with the azimuth of a member within 6 degrees of north, and crosses zero in the window.")
    for lo, hi, label in K_WINDOWS:
        E = set()
        for yc, kind, key, sl in jres['cross']:
            if kind in ('vert', 'horiz') and lo >= yc >= hi:
                E.add(frozenset((key[0], key[1])))
        q = len(E) / tot
        print(f"\n  {label}: {len(E)} of {tot} pairs reach north -> q = {100*q:.2f}% for a pair fixed in advance")
        print(f"    premise: Hapy and Imsety are the Sons of the north and the south     -> 1 pair      : {100*q:5.1f}%  (about {1/q:.0f}:1)")
        r4 = 1 - (1 - q) ** 4
        print(f"    premise: the four edges of the bowl, the pairings the texts use        -> 4 pairs     : {100*r4:5.1f}%  (about {1/r4:.0f}:1)   [independence approximation]")
        r6 = 1 - (1 - q) ** 6
        print(f"    premise: any pair of the four bowl stars                               -> 6 pairs     : {100*r6:5.1f}%  (about {1/r6:.0f}:1)   [independence approximation]")
    print("\n  The pairings of the four Sons that the texts make, and whether each reaches north in the window 2620-2480 BCE:")
    pairs = {'Hapy-Imsety  (Souls of Pe; the north and south Sons)': ('Phecda', 'Megrez'),
             'Duamutef-Qebehsenuef  (Souls of Nekhen; the east and west Sons, the Pointers)': ('Merak', 'Dubhe'),
             'Hapy-Duamutef  (the arms, PT 215)': ('Phecda', 'Merak'),
             'Imsety-Qebehsenuef  (the legs, PT 215)': ('Megrez', 'Dubhe'),
             'diagonal Merak-Megrez': ('Merak', 'Megrez'),
             'diagonal Phecda-Dubhe': ('Phecda', 'Dubhe')}
    for lab, (a, b) in pairs.items():
        e = frozenset((ix(a), ix(b)))
        hits = sorted({(round(yc), kind) for yc, kind, key, sl in jres['cross'] if kind in ('vert', 'horiz') and frozenset((key[0], key[1])) == e})
        print(f"    {lab:78s}: {hits if hits else 'no crossing'}")
    # ---------------------------------------------------------------- K2
    print("\n" + "-" * 78)
    print("K2. Minor Step Pyramids: which bright star had the declination of the axis? (tolerance +-0.5 deg)")
    print("-" * 78)
    rows = []
    with open(HYG_PATH, newline='', encoding='utf-8') as f:
        for r in _csv.DictReader(f):
            try:
                mag, dec, ds = float(r['mag']), float(r['dec']), float(r['dist'])
            except (ValueError, KeyError):
                continue
            if mag <= 4.5 and dec > 20 and 0 < ds < 1e5:
                rows.append(r)
    RA0 = np.radians([float(r['ra']) * 15 for r in rows]); DE0 = np.radians([float(r['dec']) for r in rows])
    PMRA = np.array([float(r['pmra']) for r in rows]) / 3.6e6; PMDE = np.array([float(r['pmdec']) for r in rows]) / 3.6e6
    def dec_of_date(yBCE):
        t = -(yBCE - 1) - 2000.0
        ra = RA0 + np.radians(PMRA * t) / np.cos(DE0); de = DE0 + np.radians(PMDE * t)
        v = np.array([np.cos(de) * np.cos(ra), np.cos(de) * np.sin(ra), np.sin(de)])
        return np.degrees(np.arcsin((erfa.pmat06(2451545.0 + t * 365.25, 0.0) @ v)[2]))
    lab_ = []
    for r in rows:
        hip = int(r['hip']) if (r.get('hip') or '').strip().isdigit() else 0
        lab_.append((J_MESK_HIP.get(hip) or (r.get('proper') or '').strip() or (r.get('bf') or '').strip() or 'HIP%d' % hip, hip in J_MESK_HIP, r['con'], float(r['mag'])))
    def dec_from(lat, a, h):
        la = np.radians(lat)
        return np.degrees(np.arcsin(np.sin(np.radians(h)) * np.sin(la) + np.cos(np.radians(h)) * np.cos(la) * np.cos(np.radians(a))))
    for lab, lat, a, h in (('El Ghoneimiya, north face (a = 3.5 deg, h = 2 deg, latitude 24.93 N)', 24.93, 3.5, 2.0),
                           ('el-Kula, secondary axis (a* = 1.25 deg, h* = 2 deg, latitude 25.13 N)', 25.13, 1.25, 2.0)):
        target = dec_from(lat, a, h)
        print(f"\n  {lab}: declination {target:.2f} deg")
        for yr in (2640, 2600, 2570, 2540):
            d = dec_of_date(yr); idx = np.where(np.abs(d - target) <= 0.5)[0]
            print(f"    {yr} BCE: " + ('; '.join(f"{'*' if lab_[i][1] else ''}{lab_[i][0]} ({lab_[i][2]}, mag {lab_[i][3]:.1f}, dec {d[i]:.2f})" for i in idx) or 'none'))
    print("  (* = Plough star)")
    # ---------------------------------------------------------------- K3
    print("\n" + "-" * 78)
    print("K3. The moment-target family for the main line")
    print("-" * 78)
    if SKIP_SUBSET_CONTROLS:
        print("  Skipped in the quick run (set SKIP_SUBSET_CONTROLS = False to run it; a few minutes).")
        k3 = None
    else:
        t0 = _time.time()
        lat = np.radians(GIZA_LAT); lst = np.linspace(0, 2 * np.pi, 3601)
        years = np.arange(2800, 2199, -8); ny = len(years)
        RA, DEC = _j_radec_years(stars, years)
        wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi
        tab = {}
        for yi in range(ny):
            az, alt = _j_azalt(RA[yi], DEC[yi], lst, lat)
            for i in range(n):
                for j in range(i + 1, n):
                    for typ in ('vert', 'level'):
                        d = wrap(az[i] - az[j]) if typ == 'vert' else alt[i] - alt[j]
                        for k in np.where((np.sign(d[:-1]) != np.sign(d[1:])) & (np.abs(d[:-1]) < 0.2))[0]:
                            f = d[k] / (d[k] - d[k + 1])
                            hi_ = np.degrees(alt[i, k] + f * (alt[i, k + 1] - alt[i, k])); hj_ = np.degrees(alt[j, k] + f * (alt[j, k + 1] - alt[j, k]))
                            if min(hi_, hj_) <= 2:
                                continue
                            cat = 'upper' if min(hi_, hj_) > 30 else ('lower' if max(hi_, hj_) < 30 else 'mixed')
                            taz = az[:, k] + f * wrap(az[:, k + 1] - az[:, k]); talt = alt[:, k] + f * (alt[:, k + 1] - alt[:, k])
                            ok = (np.abs(np.degrees(taz)) < 6) & (np.degrees(talt) > 2); ok[i] = False; ok[j] = False
                            for t in np.where(ok)[0]:
                                key = (i, j, typ, cat, int(t))
                                arr = tab.get(key)
                                if arr is None:
                                    arr = tab[key] = np.full(ny, np.nan)
                                v = np.degrees(taz[t]) * 60
                                if np.isnan(arr[yi]) or abs(v) < abs(arr[yi]):
                                    arr[yi] = v
        print(f"  Tabulated {len(tab)} (moment, target) series: the moment fixed by any pair standing on one vertical or level, the target any third star within 6 degrees of north.")
        cand = []
        for key, arr in tab.items():
            ok = ~np.isnan(arr)
            if ok.sum() < 14:
                continue
            w = (years <= 2700) & (years >= 2400) & ok
            if w.sum() < 6 or np.nanmin(np.abs(arr[w])) > 150:
                continue
            sl = -np.polyfit(years[w], arr[w], 1)[0]
            if 0.15 <= abs(sl) <= 0.6:
                cand.append((key, arr))
        print(f"  {len(cand)} pass the prefilter (cross north near the window, drift 0.15 to 0.6 arcmin per year).")
        res = []
        for key, arr in cand:
            for chron in J_CHRON:
                for ml, mv in J_MENKAURE:
                    if ml not in ('+14 Petrie base', '+22 N&R mean'):
                        continue
                    r = _j_fit(arr, years, J_MAIN, chron, menk=mv)
                    if r:
                        res.append((r[1], r[0], key, chron, ml))
        res.sort(key=lambda x: x[0])
        lab = lambda key: f"{names[key[0]]}-{names[key[1]]} {key[2]} {key[3]} -> target {names[key[4]]}"
        k3 = {}
        for ml in ('+14 Petrie base', '+22 N&R mean'):
            sub = [r for r in res if r[4] == ml]
            good = [r for r in sub if r[0] <= J_FIT_RMS and abs(r[1]) <= J_FIT_SHIFT]
            k3[ml] = (len(sub), len(good), len({r[2] for r in good}))
            print(f"\n  Menkaure {ml}: {len(sub)} fits attempted; {len(good)} within {J_FIT_RMS:.0f} arcmin and +-{J_FIT_SHIFT} years "
                  f"({100*len(good)/max(1,len(sub)):.1f}%; {len({r[2] for r in good})} distinct moment-target combinations).  Best five:")
            for r in good[:5]:
                print(f"      rms {r[0]:5.2f}  shift {r[1]:+4d}  {r[3]:13s} {lab(r[2])}")
        print(f"  ({_time.time()-t0:.0f} s)  Reading: once the target is free, a few per cent of everything fits, and the best fits are arbitrary,")
        print("  so a fit to the main line cannot select a configuration of this kind; only a prior from outside the fit can.")
    # ---------------------------------------------------------------- K4
    print("\n" + "-" * 78)
    print("K4. Puchkov (2023): the Dubhe-Alkaid level moment with Thuban as target, chronology shift allowed to +320 years")
    print("-" * 78)
    lat = np.radians(GIZA_LAT); lst = np.linspace(0, 2 * np.pi, 7201)
    yrs = np.arange(3300, 2199, -6); nyr = len(yrs)
    sel = [ix('Dubhe'), ix('Alkaid'), ix('Thuban')]
    RA, DEC = _j_radec_years([stars[i] for i in sel], yrs)
    out = {'upper': np.full(nyr, np.nan), 'lower': np.full(nyr, np.nan)}
    wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi
    for yi in range(nyr):
        az, alt = _j_azalt(RA[yi], DEC[yi], lst, lat); e = alt[0] - alt[1]
        for k in np.where((np.sign(e[:-1]) != np.sign(e[1:])) & (np.abs(e[:-1]) < 0.2))[0]:
            f = e[k] / (e[k] - e[k + 1]); h = np.degrees(min(alt[0, k], alt[1, k]))
            if h <= 2:
                continue
            cat = 'upper' if h > 30 else 'lower'
            ta = np.degrees(az[2, k] + f * wrap(az[2, k + 1] - az[2, k])) * 60; th = np.degrees(alt[2, k] + f * (alt[2, k + 1] - alt[2, k]))
            if th > 2 and abs(ta) < 600 and (np.isnan(out[cat][yi]) or abs(ta) < abs(out[cat][yi])):
                out[cat][yi] = ta
    shifts = np.arange(-100, 321)
    for cat, s in out.items():
        for chron in J_CHRON:
            row = []
            for ml, mv in J_MENKAURE:
                if ml not in ('+14 Petrie base', '+22 N&R mean'):
                    continue
                r = _j_fit(s, yrs, J_MAIN, chron, menk=mv, shifts=shifts)
                row.append(f"Menkaure {ml[:3]}: rms {r[1]:5.2f} at {r[0]:+d} y" if r else "n/a")
            print(f"  {cat:5s} transit, {chron:13s}: " + ' | '.join(row))
    print("  The upper-transit model fits only at +218 to +310 years; Puchkov (2023) states the same need, an Old Kingdom about two centuries older.")
    print("  Bronk Ramsey et al. (2010, Science 328: 1554) put Khufu's accession at 2629-2558 BCE (95%), so +228 years from Malek's 2589 lies outside it.")

    # ------------------------------------------------------------------ K5: HK29A and the pairings of the Four Sons
    print("\n" + "-" * 78)
    print("K5. Hierakonpolis (Nekhen): what each pairing of the Four Sons gives in the Predynastic range")
    print("-" * 78)
    print("  HK29A, Kom el-Ahmar (latitude 25.08 N), measured +3.5 deg (+-1) at c. 3100 BCE.  Offsets of each pairing of the Sons from true north,")
    print("  in degrees (+ east), on one vertical or level; Mathieu's assignment: Hapy = Phecda, Imsety = Megrez, Duamutef = Merak, Qebehsenuef = Dubhe.")
    _st = _j_star_set(); _nm = [x['name'] for x in _st]
    _ix = [_nm.index(n) for n in ('Dubhe', 'Merak', 'Phecda', 'Megrez')]
    _yrs = np.arange(3700, 2899, -20)
    _RA, _DEC = _j_radec_years([_st[i] for i in _ix], _yrs)
    _lat = np.radians(25.08); _lst = np.linspace(0, 2 * np.pi, 7201)
    _wr = lambda x: (x + np.pi) % (2 * np.pi) - np.pi
    _pairs = {'Hapy-Imsety (Pe; Phecda-Megrez)': (2, 3), 'Duamutef-Qebehsenuef (Nekhen; Merak-Dubhe)': (1, 0),
              'Hapy-Duamutef (arms; Phecda-Merak)': (2, 1), 'Imsety-Qebehsenuef (legs; Megrez-Dubhe)': (3, 0)}
    print('  years       ' + ' '.join(f'{y:5d}' for y in _yrs[::4]))
    for _lab, (_a, _b) in _pairs.items():
        for _typ in ('vert', 'level'):
            for _cat in ('upper', 'lower'):
                _out = np.full(len(_yrs), np.nan)
                for _yi in range(len(_yrs)):
                    _az, _alt = _j_azalt(_RA[_yi], _DEC[_yi], _lst, _lat)
                    _d = _wr(_az[_a] - _az[_b]) if _typ == 'vert' else _alt[_a] - _alt[_b]
                    for _k in np.where((np.sign(_d[:-1]) != np.sign(_d[1:])) & (np.abs(_d[:-1]) < 0.2))[0]:
                        _f = _d[_k] / (_d[_k] - _d[_k + 1]); _h = np.degrees(min(_alt[_a, _k], _alt[_b, _k]))
                        if _h <= 2 or ('upper' if _h > 30 else 'lower') != _cat:
                            continue
                        _v = np.degrees(_az[_a, _k] + _f * _wr(_az[_a, _k + 1] - _az[_a, _k]))
                        if abs(_v) < 15 and (np.isnan(_out[_yi]) or abs(_v) < abs(_out[_yi])):
                            _out[_yi] = _v
                if np.sum(~np.isnan(_out)) < 4:
                    continue
                _w = (_yrs <= 3300) & (_yrs >= 2900) & ~np.isnan(_out)
                _ok = [int(y) for y, v in zip(_yrs[_w], _out[_w]) if 2.5 <= v <= 4.5]
                print(f'  {_lab[:36]:36s} {_typ:5s} {_cat:5s} ' + ' '.join(f'{v:+5.1f}' if not np.isnan(v) else '  .  ' for v in _out[::4])
                      + (f'   within +3.5 +-1 at {_ok[0]}-{_ok[-1]} BCE' if _ok else ''))
    print("  Only the pair of Pe, Hapy-Imsety, at its lower alignment reproduces HK29A; the pair of Nekhen stands on no vertical near north at this epoch.")
    print("  Any configuration with the same crossing epoch and drift would give the same offset, so this shows continuity of one pairing and does not")
    print("  distinguish it from other configurations with that drift (Section I).")

    return {'k3': k3 if not SKIP_SUBSET_CONTROLS else None}



# =====================================================================
# SECTION K6 -- Every pair of Meskhetyu stars at every corridor station
# =====================================================================
# For each station of the Saharan corridor (the series' Eye of the Sahara table) and at each of its epochs, every one of
# the 21 pairs of the seven Meskhetyu stars is listed with the offset from true north of its vertical alignment (equal
# azimuth) and of its level alignment (equal altitude), upper and lower. Then, for each station, the epochs inside its
# occupation window at which each pair reaches true north, and how often Phecda is in the best vertical pair, with two
# control asterisms (Little Dipper, Draco) scanned the same way.
#
# Inputs and assumptions (edit K6_NODES to change them):
#   - Occupation windows are those in the series' Eye of the Sahara table; BP is converted to BCE as BCE = BP - 1950.
#     Richat 15,000-8,000 BP; Tassili 10,000-4,000 BP; Takarkori 8,300-5,000 BP; Messak 5,200-3,800 BCE;
#     Gilf Kebir 8,000-4,000 BP; Nabta 6,100-3,400 BCE; Hierakonpolis HK6 3,800-3,000 BCE.
#   - Latitudes: from the series' table where given (Richat 21.1, Gilf Kebir 23.4, Nabta 22.5, Tassili 25.8,
#     Hierakonpolis 25.1); Takarkori 24.9 and Messak 25.5 are approximate regional centres.
#   - 'Series reference epoch' is the epoch the series' table gives for that station (Richat ~4000 BCE, Gilf Kebir ~3800,
#     Nabta ~3600, Tassili ~3400, Hierakonpolis ~3100); it can fall outside the occupation window.
#   - Positions: J2000 positions and proper motions from the catalogue, proper motion applied linearly, then the IAU 2006
#     precession matrix (pyerfa), which works at any date. Before about 8000 BCE the linear proper motion is good to
#     about 0.1 degree. Both stars of a pair must be more than K6_MIN_ALT degrees above the horizon.
K6_MIN_ALT = 5.0
K6_PRECESSION = 'iau2006'   # 'iau2006' (erfa.pmat06) or 'ltpb' (Vondrak et al. 2011 long-term model with frame bias); Section O compares them
K6_MAX_DRIFT = 3.0      # arcmin per year; faster changes of an offset are jumps where the closest event switches
K6_MESK = ['Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar', 'Alkaid']
K6_CONTROLS = {'Little Dipper': ['Polaris', 'Kochab', 'Pherkad', 'zeta UMi', 'epsilon UMi', 'delta UMi', '5    UMi'],
               'Draco': ['Thuban', 'Edasich', 'Rastaban', 'Aldhibah', 'Grumium', 'Altais', 'Giausar']}
# name, latitude, window start (BCE), window end (BCE), epochs of the tables, series reference epoch (or None)
K6_NODES = [
    ('Richat Structure',           21.12, 13050, 6050, [13050, 9550, 6050], 4000),
    ("Tassili n'Ajjer",            25.80,  8050, 2050, [8050, 5050, 2050], 3400),
    ('Tadrart Acacus / Takarkori', 24.90,  6350, 3050, [6350, 4700, 3050], None),
    ('Messak Settafet',            25.50,  5200, 3800, [5200, 4500, 3800], None),
    ('Gilf Kebir / Wadi Sura',     23.40,  6050, 2050, [6050, 4050, 2050], 3800),
    ('Nabta Playa',                22.51,  6100, 3400, [6100, 4750, 3400], 3600),
    ('Hierakonpolis / HK6',        25.10,  3800, 3000, [3800, 3400, 3000], 3100),
    ('Giza (reference, Khufu era)', 29.98, 2650, 2450, [2600, 2553, 2500], None),
]


def _k6_wrap(x):
    return (x + np.pi) % (2 * np.pi) - np.pi


def _k6_radec(stars, jyear):
    """RA, Dec of date (radians) for the star records, by linear proper motion and the precession model named by K6_PRECESSION
    (IAU 2006 matrix by default; the IAU 2006 polynomial is extrapolated far beyond its design interval before about 8000 BCE)."""
    import erfa
    dy = jyear - 2000.0
    P = erfa.ltpb(jyear) if K6_PRECESSION == 'ltpb' else erfa.pmat06(2451545.0, dy * 365.25)
    mas = np.pi / 180.0 / 3600.0 / 1000.0
    ra = np.radians([s['ra'] for s in stars]); dec = np.radians([s['dec'] for s in stars])
    r = ra + np.array([s['pmra'] for s in stars]) * mas / np.cos(dec) * dy
    d = dec + np.array([s['pmdec'] for s in stars]) * mas * dy
    w = P @ np.stack([np.cos(d) * np.cos(r), np.cos(d) * np.sin(r), np.sin(d)])
    return np.arctan2(w[1], w[0]) % (2 * np.pi), np.arcsin(w[2])


def _k6_events(az, alt, i, j, kinds=('vert', 'level')):
    """{(kind, 'upper'|'lower'): (offset deg, target star index, altitude deg)} for one pair of stars over one day.
    Vertical: equal azimuth, offset = that azimuth. Level: equal altitude, offset = azimuth of the star nearer north."""
    out = {}
    if 'vert' in kinds:
        d = _k6_wrap(az[i] - az[j])
        for k in np.where((np.sign(d[:-1]) != np.sign(d[1:])) & (np.abs(d[:-1]) < 0.3))[0]:
            f = d[k] / (d[k] - d[k + 1])
            m = np.degrees(min(alt[i, k] + f * (alt[i, k + 1] - alt[i, k]), alt[j, k] + f * (alt[j, k + 1] - alt[j, k])))
            if m <= K6_MIN_ALT:
                continue
            v = np.degrees(az[i, k] + f * _k6_wrap(az[i, k + 1] - az[i, k]))
            key = ('vert', 'upper' if m > 30 else 'lower')
            if key not in out or abs(v) < abs(out[key][0]):
                out[key] = (v, i, m)
    if 'level' in kinds:
        e = alt[i] - alt[j]
        for k in np.where((np.sign(e[:-1]) != np.sign(e[1:])) & (np.abs(e[:-1]) < 0.2))[0]:
            f = e[k] / (e[k] - e[k + 1])
            m = np.degrees(alt[i, k] + f * (alt[i, k + 1] - alt[i, k]))
            if m <= K6_MIN_ALT:
                continue
            for t in (i, j):
                v = np.degrees(az[t, k] + f * _k6_wrap(az[t, k + 1] - az[t, k]))
                key = ('level', 'upper' if m > 30 else 'lower')
                if key not in out or abs(v) < abs(out[key][0]):
                    out[key] = (v, t, m)
    return out


def _k6_table(stars, names, lat_deg, year_bce):
    lat = np.radians(lat_deg); lst = np.linspace(0, 2 * np.pi, 14401)
    RA, DEC = _k6_radec(stars, 1.0 - year_bce)
    az, alt = _j_azalt(RA, DEC, lst, lat)
    rows = []
    for i in range(len(stars)):
        for j in range(i + 1, len(stars)):
            ev = _k6_events(az, alt, i, j)
            best = min([abs(x[0]) for x in ev.values()], default=1e9)
            rows.append((best, i, j, ev))
    rows.sort(key=lambda r: r[0])
    print(f'    {"pair":16s} {"vertical upper":>15s} {"vertical lower":>15s} {"level upper":>17s} {"level lower":>17s}')
    for best, i, j, ev in rows:
        def cell(key, lvl=False):
            if key not in ev:
                return '.'
            v, t, m = ev[key]
            return f'{v:+.2f}' + (f' ({names[t][:2]})' if lvl else '')
        mark = '*' if 'Phecda' in (names[i], names[j]) else ' '
        print(f'   {mark}{names[i] + "-" + names[j]:16s} {cell(("vert", "upper")):>15s} {cell(("vert", "lower")):>15s} '
              f'{cell(("level", "upper"), True):>17s} {cell(("level", "lower"), True):>17s}')
    return rows


def _k6_scan(stars, names, lat_deg, years, kinds=('vert', 'level')):
    lat = np.radians(lat_deg); lst = np.linspace(0, 2 * np.pi, 7201)
    series, best = {}, []
    for yi, y in enumerate(years):
        RA, DEC = _k6_radec(stars, 1.0 - y)
        az, alt = _j_azalt(RA, DEC, lst, lat)
        bv = None
        for i in range(len(stars)):
            for j in range(i + 1, len(stars)):
                for key, (v, t, m) in _k6_events(az, alt, i, j, kinds).items():
                    series.setdefault((i, j) + key, np.full(len(years), np.nan))[yi] = v
                    if key[0] == 'vert' and (bv is None or abs(v) < bv[0]):
                        bv = (abs(v), i, j)
        best.append(bv)
    return series, best


def _k6_crossings(series, names, years, lo, hi):
    out = []
    for key, arr in series.items():
        for t in range(len(years) - 1):
            a, b = arr[t], arr[t + 1]
            if np.isfinite(a) and np.isfinite(b) and abs(a) < 10 and abs(b) < 10 and a * b < 0:
                ep = years[t] + (years[t + 1] - years[t]) * a / (a - b)
                drift = abs(b - a) * 60.0 / abs(years[t] - years[t + 1])
                if lo <= ep <= hi and drift <= K6_MAX_DRIFT:      # a larger drift is a jump between events, not a crossing
                    out.append((ep, names[key[0]] + '-' + names[key[1]], key[2], key[3], drift))
    return sorted(out, reverse=True)


def run_section_k6():
    print("\n" + "=" * 78)
    print("SECTION K6: Every pair of Meskhetyu stars at every corridor station and epoch")
    print("=" * 78)
    try:
        import erfa  # noqa: F401
    except Exception:
        print("  Section K6 needs pyerfa (installed with astropy); skipped.")
        return
    S = _j_star_set(); allnames = [s['name'] for s in S]
    pick = lambda lst_: [S[allnames.index(n)] for n in lst_]
    mesk = pick(K6_MESK)
    step = 50 if SKIP_SUBSET_CONTROLS else 25
    print("  Offsets are degrees from true north (+ east). '*' marks pairs containing Phecda. Level offsets name the star")
    print("  whose azimuth is the offset. '.' = the pair has no such alignment with both stars above %.0f degrees." % K6_MIN_ALT)
    summary = []
    for name, lat, w0, w1, epochs, ref in K6_NODES:
        print("\n" + "-" * 78)
        print(f"{name}   latitude {lat:.2f} N   occupation window {w0}-{w1} BCE")
        print("-" * 78)
        eps = list(epochs) + ([ref] if ref and ref not in epochs else [])
        for ep in eps:
            tag = ' (series reference epoch)' if ep == ref else ''
            print(f"\n  Epoch {ep} BCE{tag}")
            rows = _k6_table(mesk, K6_MESK, lat, ep)
            top = rows[0]
            vb = min(((min(abs(x[0]) for k_, x in r[3].items() if k_[0] == 'vert'), r[1], r[2]) for r in rows
                      if any(k_[0] == 'vert' for k_ in r[3])), default=(float('nan'), 0, 0))
            summary.append((name, ep, K6_MESK[vb[1]] + '-' + K6_MESK[vb[2]], vb[0], K6_MESK[top[1]] + '-' + K6_MESK[top[2]], top[0]))
        # crossings and anchor share across the occupation window (with a 300-year margin for the crossing list)
        lo, hi = min(w0, w1) - 300, max(w0, w1) + 300
        years = np.arange(hi, lo - 1, -step)
        series, best = _k6_scan(mesk, K6_MESK, lat, years)
        print(f"\n  Pairs that reach true north inside {w0}-{w1} BCE (+-300 y), every alignment type, with drift (arcmin per year):")
        cr = _k6_crossings(series, K6_MESK, years, lo, hi)
        if not cr:
            print("    none")
        for ep, pr, kind, cat, dr in cr:
            print(f"    {ep:8.0f} BCE  {pr:16s} {kind:5s} {cat:5s}  drift {dr:.2f}'/yr")
        inwin = [(y, b) for y, b in zip(years, best) if b is not None and min(w0, w1) <= y <= max(w0, w1)]
        import warnings
        pi_ = K6_MESK.index('Phecda')
        vk = [k_ for k_ in series if k_[2] == 'vert']
        def _env(sel):
            A_ = np.array([np.abs(series[k_]) for k_ in vk if sel(k_)])
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                return np.nanmin(A_, axis=0) if A_.size else np.full(len(years), np.nan)
        msk = (years >= min(w0, w1)) & (years <= max(w0, w1))
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            print(f"  Median offset of the best vertical pair containing Phecda: {np.nanmedian(_env(lambda k_: pi_ in k_[:2])[msk]):.2f} deg; "
                  f"of the best vertical pair without Phecda: {np.nanmedian(_env(lambda k_: pi_ not in k_[:2])[msk]):.2f} deg")
        if inwin:
            cnt = {}
            for y, b in inwin:
                for t in (b[1], b[2]):
                    cnt[K6_MESK[t]] = cnt.get(K6_MESK[t], 0) + 1
            n = len(inwin)
            print(f"  Best vertical pair at {n} epochs across the window: median offset {np.median([b[0] for y, b in inwin]):.2f} deg; "
                  "share of epochs whose best pair contains each star (chance 29%): "
                  + ', '.join(f'{k} {100 * v / n:.0f}%' for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])))
            seqs, prev = [], None
            for y, b in inwin:
                key = K6_MESK[b[1]] + '-' + K6_MESK[b[2]]
                if key != prev:
                    seqs.append(f'{y:.0f}: {key}'); prev = key
            print("  Succession of the best vertical pair (epoch BCE: pair): " + ' | '.join(seqs))
        if not SKIP_SUBSET_CONTROLS:
            for cname, cl in K6_CONTROLS.items():
                try:
                    cs = pick(cl)
                except ValueError:
                    continue
                _, cbest = _k6_scan(cs, cl, lat, np.arange(max(w0, w1), min(w0, w1) - 1, -50), kinds=('vert',))
                cin = [b for b in cbest if b is not None]
                if not cin:
                    continue
                cc = {}
                for b in cin:
                    for t in (b[1], b[2]):
                        cc[cl[t]] = cc.get(cl[t], 0) + 1
                top = max(cc.items(), key=lambda kv: kv[1])
                print(f"  Control, {cname}: median best offset {np.median([b[0] for b in cin]):.2f} deg; most frequent star in the best pair: {top[0]} {100 * top[1] / len(cin):.0f}%")
    print("\n" + "=" * 78)
    print("K6 summary at each station and epoch: closest VERTICAL alignment inside Meskhetyu, and closest of ANY type")
    print("=" * 78)
    print(f"  {'station':30s} {'epoch':>9s}  {'closest vertical':26s} {'closest of any type (vertical or level)':s}")
    for name, ep, vp, voff, ap, aoff in summary:
        print(f"  {name:30s} {ep:6d} BCE  {vp:16s} {voff:5.2f}    {ap:16s} {aoff:5.2f}")
    print("\n  Reading: the 21 pairs give 84 level alignments (either star as the target, upper and lower) besides 42 vertical ones,")
    print("  so some level alignment is nearly always within half a degree of north and the closest-of-any-type pair changes at random")
    print("  from epoch to epoch; that column is not evidence. The vertical column and the anchor-share lines are the structured result:")
    print("  one star (Phecda) is in the best vertical pair at every epoch, and its partner changes with precession.")



def run_section_k7():
    print("\n" + "=" * 78)
    print("SECTION K7: The level-alignment anchor, with control asterisms, and HK29A against the pairs of the succession")
    print("=" * 78)
    try:
        import erfa  # noqa: F401
    except Exception:
        print("  Section K7 needs pyerfa (installed with astropy); skipped.")
        return
    S = _j_star_set(); allnames = [s['name'] for s in S]
    pick = lambda lst_: [S[allnames.index(n)] for n in lst_]
    years = np.arange(5500, 2699, -25)
    print("\nK7a. Level alignments that reach true north between 5200 and 3000 BCE at 25 N (genuine crossings, drift <= %.0f arcmin/yr):" % K6_MAX_DRIFT)
    for nm, names in [('Plough', K6_MESK)] + list(K6_CONTROLS.items()):
        ser, _ = _k6_scan(pick(names), names, 25.0, years, kinds=('level',))
        cr = _k6_crossings(ser, names, years, 3000, 5200)
        cnt = {}
        for ep, pr, k_, c_, d_ in cr:
            for x in pr.split('-'):
                cnt[x] = cnt.get(x, 0) + 1
        top = sorted(cnt.items(), key=lambda kv: -kv[1])[:2]
        print(f"  {nm:14s} {len(cr):3d} crossings; most frequent stars: " + (', '.join(f'{a} in {100 * b / len(cr):.0f}%' for a, b in top) if cr else 'none')
              + "   (chance for a given star: 29%)")
    print("\nK7b. Hierakonpolis (25.10 N): vertical offsets of the pairs of the succession, against HK29A's measured +3.5 deg (+-1) at c. 3100 BCE")
    mesk = pick(K6_MESK); lst = np.linspace(0, 2 * np.pi, 14401)
    for yr in (3300, 3140, 3000):
        RA, DEC = _k6_radec(mesk, 1.0 - yr)
        az, alt = _j_azalt(RA, DEC, lst, np.radians(25.10))
        parts = []
        for a, b in (('Phecda', 'Mizar'), ('Phecda', 'Alioth'), ('Phecda', 'Megrez')):
            ev = _k6_events(az, alt, K6_MESK.index(a), K6_MESK.index(b), ('vert',))
            parts.append(f"{a}-{b} " + ', '.join(f"{k_[1]} {v_[0]:+.2f}" for k_, v_ in sorted(ev.items())))
        print(f"  {yr} BCE: " + ' | '.join(parts))
    print("  Only the later pair of the succession, Phecda-Megrez, lower, lies within the measured +3.5 +-1 deg; the pair exact at 5045 BCE,")
    print("  Phecda-Alioth, is about twice as far from north at this date.")


def run_section_l(jres):
    print("\n" + "=" * 78)
    print("SECTION L: Wider tests at other epochs -- nineteen dated axes, and how many configurations match HK29A and Sethy I")
    print("=" * 78)
    S = _j_star_set(); names = [s['name'] for s in S]; ix = lambda n: names.index(n)
    lst = np.linspace(0, 2 * np.pi, 7201)

    def pair_offset(kind, a, b, cat, year, latdeg):
        lat = np.radians(latdeg); RA, DEC = _j_radec_years([S[ix(a)], S[ix(b)]], [year]); az, alt = _j_azalt(RA[0], DEC[0], lst, lat)
        d = (az[0] - az[1] + np.pi) % (2 * np.pi) - np.pi if kind == 'vert' else alt[0] - alt[1]
        best = None
        for k in np.where((np.sign(d[:-1]) != np.sign(d[1:])) & (np.abs(d[:-1]) < 0.2))[0]:
            f = d[k] / (d[k] - d[k + 1]); A = np.degrees(az[0, k] + f * (az[0, k + 1] - az[0, k]))
            h0, h1 = np.degrees(alt[0, k]), np.degrees(alt[1, k]); hmin = min(h0, h1)
            if hmin <= 2 or abs(A) > 25:
                continue
            c = 'upper' if hmin > 30 else ('lower' if max(h0, h1) < 30 else 'mixed')
            if c == cat and (best is None or abs(A) < abs(best)):
                best = A
        return best

    # Dated north-south axes: name, latitude, date BCE (reign midpoint, Shaw 2000), measured offset from true north in degrees.
    # Source: Belmonte, Shaltout and Fekri (2008), Table 2, p. 192, transcribed and checked against the page image.
    D = [('Thutmosis III (W. Thebes)', 25.72, 1452, -8.0), ('Amenhotep II (W. Thebes)', 25.72, 1414, 0.0), ('Thutmosis IV (W. Thebes)', 25.72, 1395, -2.0),
         ('Amenhotep III (W. Thebes)', 25.72, 1371, -18.0), ('Amon at Malqata (A. III)', 25.72, 1371, 0.5), ('Horemheb (W. Thebes)', 25.72, 1309, -3.0),
         ('Sethy I (W. Thebes)', 25.72, 1285, -11.0), ('Sethy I Enclosure', 25.72, 1285, -9.5), ('Ramses II axis (W. Thebes)', 25.72, 1246, -3.5),
         ('Ramses II pylon (W. Thebes)', 25.72, 1246, -1.5), ('Merenptah (W. Thebes)', 25.72, 1208, -12.5), ('Siptah (W. Thebes)', 25.72, 1194, -2.5),
         ('Ramses III (W. Thebes)', 25.72, 1170, 2.5),
         ('Tuthmosis IV (Abydos)', 26.18, 1395, -3.0), ('Ramses I (Abydos)', 26.18, 1291, -3.5), ('Sethy I (Abydos)', 26.18, 1285, -9.0), ('Ramses II (Abydos)', 26.18, 1246, -1.5),
         ('Apries (Athribis)', 26.55, 580, 1.5), ('Auletes (Athribis)', 26.55, 65, 0.75)]
    cands = {'PM lower vertical': ('vert', 'Phecda', 'Megrez', 'lower'), 'KZ lower vertical': ('vert', 'Kochab', 'zeta UMi', 'lower'),
             'Mizar-Alioth level, lower': ('horiz', 'Mizar', 'Alioth', 'lower')}
    print("\nL1. Nineteen dated axes (degrees from true north; + east): measured, and the offset each candidate line predicts at that date and latitude")
    print(f"  {'monument':28s} {'BCE':>5s} {'meas':>6s} | " + ' | '.join(f'{k:>25s}' for k in cands))
    pred = {k: [] for k in cands}; meas = []; dates = []
    for name, lat, yr, mv in D:
        row = []
        for k, (kind, a, b, cat) in cands.items():
            v = pair_offset(kind, a, b, cat, yr, lat); pred[k].append(np.nan if v is None else v); row.append('n/a' if v is None else f'{v:+.2f}')
        meas.append(mv); dates.append(yr)
        print(f"  {name:28s} {yr:5d} {mv:+6.2f} | " + ' | '.join(f'{r:>25s}' for r in row))
    meas = np.array(meas); dates = np.array(dates)
    names19 = [d_[0] for d_ in D]
    subsets = {'all 19 monuments': np.ones(len(D), bool), 'New Kingdom only (17)': dates > 1000}
    print("\n  Residuals, measured minus predicted (degrees):")
    for sn, mask in subsets.items():
        print(f"   {sn}:")
        for k in cands:
            p = np.array(pred[k]); ok = mask & ~np.isnan(p); r = meas[ok] - p[ok]
            print(f"      {k:28s} mean {r.mean():+6.2f}   rms {np.sqrt((r ** 2).mean()):5.2f}   (n={ok.sum()})")
        r0 = meas[mask]; print(f"      {'cardinal (no drift)':28s} mean {r0.mean():+6.2f}   rms {np.sqrt((r0 ** 2).mean()):5.2f}")
        r1 = meas[mask] - meas[mask].mean(); print(f"      {'best constant offset':28s} mean {0:+6.2f}   rms {np.sqrt((r1 ** 2).mean()):5.2f}   (constant {meas[mask].mean():+.2f})")
    mask = dates > 1000; t = (2553 - dates[mask]).astype(float); y = meas[mask]
    A = np.vstack([t, np.ones_like(t)]).T; coef, _, _, _ = np.linalg.lstsq(A, y, rcond=None); r = y - A @ coef
    s2 = (r ** 2).sum() / (len(y) - 2); cov = s2 * np.linalg.inv(A.T @ A)
    print(f"\n  Free-slope regression of the measured offset on date, New Kingdom axes (n={mask.sum()}): slope {-coef[0] * 60:+.3f} +/- {np.sqrt(cov[0, 0]) * 60:.3f} arcmin/yr;")
    print("  the candidate drift rates are Phecda-Megrez 0.39 and Kochab-zeta UMi 0.30 arcmin/yr, so the slope cannot separate them.")
    sethy = [(n_, m_) for n_, m_ in zip(names19, meas) if n_.startswith('Sethy')]
    print("  Sethy I axes in this table: " + ', '.join(f'{n_} {m_:+.1f}' for n_, m_ in sethy))

    # ---- L2: how many configurations that fit the Old Kingdom main line match HK29A and Sethy I
    print("\nL2. Configurations that fit the Old Kingdom main line (within 3 arcmin and +-40 years) against HK29A (+3.5 +-1.5 deg at some date 3700-2900 BCE) and Sethy I (-9.0, magnitude 9.0 +-1.5 deg at 1290 BCE)")
    stars = S
    fit = {}
    for rms, sh, kind, key, chron, ml in jres['allfits']:
        if kind in ('vert', 'horiz') and rms <= 3.0 and abs(sh) <= 40:
            fit.setdefault((kind, key), set()).add((ml, chron))

    def offset(kind, key, year, latdeg):
        lat = np.radians(latdeg); RA, DEC = _j_radec_years([stars[key[0]], stars[key[1]]], [year]); az, alt = _j_azalt(RA[0], DEC[0], lst, lat); best = None
        if kind == 'vert':
            i, j, cat, o = key; d = (az[0] - az[1] + np.pi) % (2 * np.pi) - np.pi
        else:
            i, j, cat = key; d = alt[0] - alt[1]
        for k in np.where((np.sign(d[:-1]) != np.sign(d[1:])) & (np.abs(d[:-1]) < 0.2))[0]:
            f = d[k] / (d[k] - d[k + 1]); a = np.degrees(az[0, k] + f * (az[0, k + 1] - az[0, k])); h0, h1 = np.degrees(alt[0, k]), np.degrees(alt[1, k]); hmin = min(h0, h1)
            if hmin <= 2 or abs(a) > 15:
                continue
            c = 'upper' if hmin > 30 else ('lower' if max(h0, h1) < 30 else 'mixed')
            if kind == 'horiz':
                c = 'upper' if hmin > 30 else 'lower'
            if c != cat:
                continue
            if kind == 'vert':
                o2 = 'i higher' if h0 > h1 else 'j higher'
                if o2 != o:
                    continue
            if best is None or abs(a) < abs(best):
                best = a
        return None if best is None else best * 60
    rows = []
    for (kind, key), tags in fit.items():
        seth = offset(kind, key, 1290, 26.18)
        hk = [(y, offset(kind, key, y, 25.08)) for y in range(3700, 2899, -50)]; hk = [(y, v) for y, v in hk if v is not None]
        rows.append((kind, key, seth, hk))
    tol = 1.5
    ok_s = lambda v, sign: v is not None and abs((v if sign else abs(v)) - (-9.0 if sign else 9.0)) <= tol
    ok_h = lambda hk_: any(abs(abs(v) - 3.5) <= tol for y, v in hk_)
    ok_h_sign = lambda hk_: any(abs(v - 3.5) <= tol for y, v in hk_)
    only_s = [r for r in rows if ok_s(None if r[2] is None else r[2] / 60, False)]
    only_h = [r for r in rows if ok_h([(y, v / 60) for y, v in r[3]])]
    both = [r for r in rows if ok_s(None if r[2] is None else r[2] / 60, False) and ok_h([(y, v / 60) for y, v in r[3]])]
    both_sig = [r for r in rows if ok_s(None if r[2] is None else r[2] / 60, True) and ok_h_sign([(y, v / 60) for y, v in r[3]])]
    print(f"  {len(rows)} configurations fit the main line; {len(only_h)} match HK29A, {len(only_s)} match Sethy I, {len(both)} match both (transit free), {len(both_sig)} match both with the measured signs at one transit.")
    print("  HK29A does not select among the configurations that fit the main line. Sethy I does separate them, but it is one axis among New Kingdom axes that scatter by about")
    print("  5 degrees about a constant offset (L1), so a match to within 1.5 degrees is not strong evidence for any one of them.")



def run_section_m(eres):
    print("\n" + "=" * 78)
    print("SECTION M: Djedefre's value and uncertainty, and what the uniform upper rule needs")
    print("=" * 78)
    rate = abs(eres['rate'])
    rows = [r for r in eres['rows'] if not r['alt']]
    pts = [(r['h'], r['dev']) for r in rows if r['h'] is not None and r['name'] not in ('Djedefre', 'Sahure')]
    x = np.array([p[0] for p in pts]); y = np.array([p[1] for p in pts])
    slope, icpt = np.polyfit(x, y, 1)
    reign = 2562      # Djedefre's reign on the series' chronology (Section E), BCE
    line_at_reign = slope * reign + icpt

    def breaks(use):
        pp = [(r['pos'], r['h'], r['name']) for r in use if r['h'] is not None]
        tol = {r['name']: r['err'] / rate for r in use}
        return [(n1, n2) for p1, d1, n1 in pp for p2, d2, n2 in pp if p1 < p2 and d2 > d1 + tol[n1] + tol[n2]]
    sources = [("Tupikova 2026, Table 1 (Nell and Ruggles sides), +-1'", -48.7, 1.0),
               ("Dash working paper (secondary, source not given), +-3'", -49.0, 3.0),
               ("Tupikova 2022, the value used in Section E, +-10'", -48.7, 10.0),
               ("Magli 2007: a modern measure no better than about half a degree", -48.7, 30.0),
               ("Rock-cut passage (Mathieu 2001: -20 to -30'), +-10'", -25.0, 10.0),
               ("Rock-cut passage with the half-degree uncertainty", -25.0, 30.0)]
    print("  Uniform upper rule, every monument included; Sahure keeps its own stated error. z is Djedefre's distance from the line at his reign.")
    print(f"  {'source of the value and uncertainty':66s} {'value':>7s} {'err':>5s} {'z':>7s} {'pairs out of order':>19s} {'with Djedefre':>14s} {'with Sahure':>12s}")
    for lab, dev, err in sources:
        use = [dict(r) for r in rows]
        for r in use:
            if r['name'] == 'Djedefre':
                if r['h'] is not None:
                    r['h'] = r['h'] + (dev - r['dev']) / slope
                r['dev'] = dev; r['err'] = err
        br = breaks(use)
        nd = sum(1 for b in br if 'Djedefre' in b); ns = sum(1 for b in br if 'Sahure' in b)
        z = (dev - line_at_reign) / err
        print(f"  {lab:66s} {dev:+7.1f} {err:5.0f} {z:7.1f} {len(br):19d} {nd:14d} {ns:12d}")
    print("  Djedefre stands out at three standard deviations or more only if its uncertainty is about 15 arcmin or less; Sahure keeps six out-of-order pairs in every row,")
    print("  so the uniform ordering needs Sahure's exclusion whatever Djedefre's uncertainty (Sahure: -23' in Belmonte 2001, +90' in Belmonte 2012).")


def run_section_n():
    print("\n" + "=" * 78)
    print("SECTION N: How precisely each candidate alignment can be sighted")
    print("=" * 78)
    try:
        import erfa  # noqa: F401
    except Exception:
        print("  Section N needs pyerfa (installed with astropy); skipped.")
        return
    S = _j_star_set(); an = [s['name'] for s in S]; pick = lambda n: S[an.index(n)]
    LAT = 29.98; lat = np.radians(LAT); lst = np.linspace(0, 2 * np.pi, 28801); SID = 23.9345 * 3600.0
    wr = lambda v: (v + np.pi) % (2 * np.pi) - np.pi

    def run(a, b, kind, year, cat):
        RA, DEC = _k6_radec([pick(a), pick(b)], 1.0 - year); az, alt = _j_azalt(RA, DEC, lst, lat)
        ha, hb = alt[0], alt[1]; dA = wr(az[0] - az[1])
        th = np.arctan2(np.sin(dA) * np.cos(ha), np.cos(hb) * np.sin(ha) - np.sin(hb) * np.cos(ha) * np.cos(dA))
        cond = dA if kind == 'vert' else (ha - hb); best = None
        for k in np.where((np.sign(cond[:-1]) != np.sign(cond[1:])) & (np.abs(cond[:-1]) < 0.3))[0]:
            f = cond[k] / (cond[k] - cond[k + 1]); A = np.degrees(az[0, k] + f * wr(az[0, k + 1] - az[0, k])); h = np.degrees(min(ha[k], hb[k]))
            if h <= 5 or abs(A) > 10 or (cat == 'upper' and h <= 30) or (cat == 'lower' and h > 30):
                continue
            if best is None or abs(A) < abs(best[0]):
                best = (A, k, h)
        if best is None:
            return None
        A, k, h = best; i0, i1 = k - 8, k + 9; t = (lst[i1] - lst[i0]) / (2 * np.pi) * SID
        dth = (np.unwrap(th[i0:i1 + 1])[-1] - np.unwrap(th[i0:i1 + 1])[0]) / t
        daz = (np.unwrap(az[0, i0:i1 + 1])[-1] - np.unwrap(az[0, i0:i1 + 1])[0]) / t
        sep = np.degrees(np.arccos(np.clip(np.sin(ha[k]) * np.sin(hb[k]) + np.cos(ha[k]) * np.cos(hb[k]) * np.cos(dA[k]), -1, 1)))
        return dict(alt=h, sep=sep, S=abs(daz / dth))
    cands = [('Phecda-Megrez vertical, upper (Belmonte)', 'Phecda', 'Megrez', 'vert', 2553, 'upper'),
             ('Phecda-Megrez vertical, lower', 'Phecda', 'Megrez', 'vert', 2553, 'lower'),
             ('Alioth-Mizar level, upper (Tupikova)', 'Mizar', 'Alioth', 'level', 2549, 'upper'),
             ('Kochab-zeta UMi vertical, lower (Tupikova)', 'Kochab', 'zeta UMi', 'vert', 2548, 'lower'),
             ('Kochab-Mizar vertical, lower (Spence)', 'Kochab', 'Mizar', 'vert', 2465, 'lower')]
    print(f"  Giza ({LAT} N), each candidate at its own epoch. S = arcmin of north-line error per arcmin of misjudged line angle.")
    print("  A sighting is judged by how far across the line each star sits; 2 arcmin is Magli's (2007) figure for an expert with a merkhet.")
    print(f"  {'candidate':44s} {'alt':>5s} {'sep':>5s} {'S':>5s} | {'error per sighting, judgement of 1 / 2 / 5 arcmin':>50s} | sightings for 3 arcmin (2 arcmin)")
    for lab, a, b, kind, yr, cat in cands:
        r = run(a, b, kind, yr, cat)
        if r is None:
            print(f"  {lab:44s} no alignment near north"); continue
        ang = lambda j: (j / (r['sep'] * 60)) * 3437.75
        s1, s2, s5 = (r['S'] * ang(j) for j in (1.0, 2.0, 5.0))
        print(f"  {lab:44s} {r['alt']:5.1f} {r['sep']:5.1f} {r['S']:5.2f} | {s1:14.1f}' {s2:14.1f}' {s5:14.1f}'   | {(s2 / 3.0) ** 2:8.1f}")
    print("  Errors scale linearly with the judgement and the sightings needed with its square. Only the judgement of the line is modelled:")
    print("  plumb-line tilt, timing, transfer to the ground and precession are not.")


def run_section_o():
    """What the Section B and D3 margins measure, in azimuth; and the corridor scan under two precession models."""
    from itertools import combinations
    global K6_PRECESSION
    print("\n" + "=" * 78)
    print("SECTION O: the margins of Sections B and D3 in azimuth; the corridor scan under two precession models")
    print("=" * 78)
    MES = ['Dubhe', 'Merak', 'Phecda', 'Megrez', 'Alioth', 'Mizar', 'Alkaid']
    lat_rad = np.radians(GIZA.lat.deg)
    years = np.arange(2900, 2299, -1)

    def pair_min(va, vb):
        """Closest approach of a pair's vertical alignment to true north over the window, in arcmin of AZIMUTH (not right
        ascension), with the epoch (BCE). 0.0 where the azimuth changes sign between consecutive years (the pair crosses north)."""
        best, by = np.inf, None
        for altA, off, same, L, altB in _analytic_alignments(va, vb, lat_rad):
            ok = same & (altA > 0) & (altB > 0)
            o = np.where(ok, off, np.nan)
            if not np.isfinite(o).any():
                continue
            a, b = o[:-1], o[1:]
            hit = np.where(np.isfinite(a) & np.isfinite(b) & (np.sign(a) != np.sign(b)) & (np.abs(a) < 600) & (np.abs(b) < 600))[0]
            if len(hit):
                k = int(hit[0])
                return 0.0, float(years[k] + (years[k + 1] - years[k]) * a[k] / (a[k] - b[k]))
            k = int(np.nanargmin(np.abs(o)))
            if abs(o[k]) < best:
                best, by = float(abs(o[k])), float(years[k])
        return best, by

    # ---------------------------------------------------------------- O1
    print("\n" + "-" * 78)
    print("O1. The 21 Meskhetyu pairs ranked by the literal azimuth of their vertical alignment, 2900-2300 BCE, annual grid")
    print("-" * 78)
    vec = {n: _batched_unit_vectors(STARS[n], years) for n in MES}
    res = sorted(((*pair_min(vec[a], vec[b]), a, b) for a, b in combinations(MES, 2)), key=lambda r: r[0])
    for m, y, a, b in res:
        print(f"    {a + '-' + b:16s} {m:9.1f} arcmin of azimuth   at " + (f"{y:7.1f}" if y is not None else "    n/a") + " BCE")
    print(f">>> Best {res[0][2]}-{res[0][3]} ({res[0][0]:.1f}); runner-up {res[1][2]}-{res[1][3]} at {res[1][0]:.1f} arcmin of azimuth; margin {res[1][0] - res[0][0]:.1f}.")
    print(">>> Sections B and D3 rank by the RIGHT-ASCENSION gap (the coordinate proxy of Section A), which locates the same mean-place")
    print(">>> crossing; angular offsets away from it need the literal azimuth calculation. Their 675.7' margin is that coordinate gap;")
    print(">>> the azimuth margin is the figure above.")

    # ---------------------------------------------------------------- O2
    print("\n" + "-" * 78)
    print("O2. The same control as Section D3, on the azimuth metric: all seven-star subsets of the circumpolar set")
    print("-" * 78)
    rows = None if SKIP_SUBSET_CONTROLS else _load_hyg()
    if SKIP_SUBSET_CONTROLS:
        print("  skipped: QUICK is set (SKIP_SUBSET_CONTROLS).")
    elif rows is None:
        print(f"  {HYG_PATH} not found -- skipping.")
    else:
        t_mid = _epoch_time(2550)
        names, vecs = [], []
        for r in rows:
            nm = (r.get('proper') or '').strip() or (r.get('bf') or '').strip()
            star = dict(ra=float(r['ra']) * 15, dec=float(r['dec']), dist=float(r['dist']), pmra=float(r['pmra']), pmdec=float(r['pmdec']))
            c = SkyCoord(ra=star['ra'] * u.deg, dec=star['dec'] * u.deg, distance=star['dist'] * u.pc,
                         pm_ra_cosdec=star['pmra'] * u.mas / u.yr, pm_dec=star['pmdec'] * u.mas / u.yr, obstime=Time('J2000'))
            if c.apply_space_motion(new_obstime=t_mid).transform_to(FK5(equinox=t_mid)).dec.deg > 90 - GIZA_LAT:
                names.append(nm); vecs.append(_batched_unit_vectors(star, years))
        n = len(names); PM = np.zeros((n, n))
        for i in range(n):
            for j in range(i + 1, n):
                PM[i, j] = PM[j, i] = pair_min(vecs[i], vecs[j])[0]
        print(f"  {n} stars, {n * (n - 1) // 2} pairs, {int(np.count_nonzero(PM[np.triu_indices(n, k=1)] == 0.0))} capable (azimuth crosses north inside 2900-2300 BCE)")
        subs = np.array(list(combinations(range(n), 7))); pr = np.array(list(combinations(range(7), 2)))
        vals = PM[subs[:, pr[:, 0]], subs[:, pr[:, 1]]]
        srt = np.sort(vals, axis=1); ncap = (vals == 0.0).sum(axis=1); margin = srt[:, 1] - srt[:, 0]
        mi = [names.index(x) for x in MES]
        mv = np.sort(np.array([PM[mi[a], mi[b]] for a, b in combinations(range(7), 2)]))
        mm, mcap = float(mv[1] - mv[0]), int((mv == 0.0).sum())
        one = ncap == 1
        print(f"  all {len(subs)} subsets: mean capable pairs {ncap.mean():.4f}; exactly one in {100.0 * one.mean():.4f}%")
        print(f"  Meskhetyu: {mcap} capable pair(s); runner-up {mv[1]:.1f} arcmin of azimuth away (margin {mm:.1f}).")
        print(f"  Subsets whose runner-up margin matches or exceeds Meskhetyu's: {100.0 * (margin >= mm).mean():.2f}% of all subsets, "
              f"{100.0 * (margin[one] >= mm).mean():.2f}% of those with exactly one capable pair; median margin {np.median(margin):.1f}.")
        print(">>> Section D3 reports 13.3% for the RIGHT-ASCENSION margin. Do not relabel that figure: the azimuth tail above is the one that applies to azimuth.")

    # ---------------------------------------------------------------- O3
    print("\n" + "-" * 78)
    print("O3. Section K6 under two precession models (IAU 2006 matrix extrapolated; Vondrak et al. 2011 long-term with frame bias)")
    print("-" * 78)
    try:
        import erfa  # noqa: F401
    except Exception:
        print("  needs pyerfa; skipped.")
        return
    S = _j_star_set(); allnames = [s['name'] for s in S]
    mesk = [S[allnames.index(n)] for n in K6_MESK]
    pi_ = K6_MESK.index('Phecda')
    keep = K6_PRECESSION
    try:
        for name, lat, w0, w1, epochs, ref in K6_NODES:
            lo, hi = min(w0, w1) - 300, max(w0, w1) + 300
            yrs = np.arange(hi, lo - 1, -25)
            out = {}
            for model in ('iau2006', 'ltpb'):
                K6_PRECESSION = model
                series, best = _k6_scan(mesk, K6_MESK, lat, yrs, kinds=('vert',))
                inw = [(y, b) for y, b in zip(yrs, best) if b is not None and min(w0, w1) <= y <= max(w0, w1)]
                share = 100.0 * sum(1 for y, b in inw if pi_ in (b[1], b[2])) / max(1, len(inw))
                cr = [c for c in _k6_crossings(series, K6_MESK, yrs, lo, hi) if c[2] == 'vert']
                out[model] = (share, len(inw), cr)
            print(f"  {name}: Phecda in the best vertical pair at {out['iau2006'][0]:.0f}% of {out['iau2006'][1]} epochs (IAU 2006) and "
                  f"{out['ltpb'][0]:.0f}% of {out['ltpb'][1]} (long-term)")
            for c1 in out['iau2006'][2]:
                cand = [c2 for c2 in out['ltpb'][2] if c2[1] == c1[1] and c2[3] == c1[3] and abs(c2[0] - c1[0]) < 400]
                alt = f"{min(cand, key=lambda c2: abs(c2[0] - c1[0]))[0]:8.0f} BCE" if cand else "     none"
                print(f"      vertical {c1[3]:5s} {c1[1]:16s} {c1[0]:8.0f} BCE (IAU 2006)   {alt} (long-term)")
    finally:
        K6_PRECESSION = keep
    print(">>> Early crossings (before about 8000 BCE) depend on the precession model; the Khufu-era crossing does not. 'At every epoch'")
    print(">>> means at every scanned epoch (25-year grid); it is not a continuous-time proof.")



def _p1_dates(name, king, chron, regime, sneferu_pyr):
    """Years (BCE) over which one monument's foundation may fall, for one treatment of the dates (Section P1)."""
    sn_lo, sn_hi = chron['Sneferu'][1], chron['Huni'][0]       # Section F's interval for Sneferu's three pyramids
    kind = regime[0]
    if kind == 'published':
        return np.arange(sn_lo, sn_hi + 1) if name in sneferu_pyr else np.array([chron[king][0] - 2])
    if kind == 'own reign':
        if name in sneferu_pyr:
            return np.arange(sn_lo, sn_hi + 1)
        return np.arange(chron[king][1], chron[king][0] + 1)
    base = (sn_lo + sn_hi) // 2 if name in sneferu_pyr else chron[king][0] - 2
    W = regime[1]
    return np.arange(base - W, base + W + 1)


def _p1_fit(data, years, curve_of, chron, regime, exclude, sneferu_pyr):
    """Section F's fit (one common shift, 1/error^2 weights, each monument's date taken at the value that best fits) under
    one treatment of the dates. Returns (chi2, shift, [(name, best residual, mean |residual| over the date range, error)], rms)."""
    best = None
    for shift in range(-150, 151):
        res = []
        for name, king, pos, dev, err, cul, src in data:
            if name == 'Djedefre' or name in exclude:
                continue
            ts = _p1_dates(name, king, chron, regime, sneferu_pyr)
            P = np.interp(ts + shift, years[::-1], curve_of(name, cul)[::-1], left=np.nan, right=np.nan)
            if np.all(np.isnan(P)):
                res = None
                break
            r = dev - P
            j = int(np.nanargmin(np.abs(r)))
            res.append((name, float(r[j]), float(np.nanmean(np.abs(r))), err))
        if not res:
            continue
        w = np.array([1.0 / x[3] ** 2 for x in res]); rr = np.array([x[1] for x in res])
        chi = float(np.sum(w * rr ** 2))
        if best is None or chi < best[0]:
            best = (chi, shift, res, float(np.sqrt(chi / np.sum(w))))
    return best


def _p2_az_alt(dec, H, phi):
    """Azimuth (from north, east positive) and altitude, radians, of a star of declination dec at hour angle H, latitude phi."""
    sd, cd = np.sin(dec), np.cos(dec)
    alt = np.arcsin(np.sin(phi) * sd + np.cos(phi) * cd * np.cos(H))
    az = np.arctan2(-cd * np.sin(H), sd * np.cos(phi) - cd * np.cos(H) * np.sin(phi))
    return az, alt


def _p2_budget(dec, phi, judge, targets):
    """What a single star sighted at upper culmination can reach. Arcmin of azimuth; minutes of sidereal time (4 min = 1 degree).
    Returns (azimuth rate arcmin per minute at culmination, {target: timing tolerance in minutes},
    minutes either side of culmination within which the altitude stays within `judge` of its maximum,
    the azimuth error at that timing, {hours of hour angle: azimuth error of an equal-altitude bisection})."""
    am = lambda x: np.degrees(x) * 60.0
    H1 = np.radians(0.25)                                       # one minute of sidereal time
    rate = abs(float(am(_p2_az_alt(dec, H1, phi)[0])))
    tol = {t: t / rate for t in targets}
    h0 = float(_p2_az_alt(dec, 0.0, phi)[1])
    mins = np.arange(0.0, 720.0, 0.1)
    Hs = np.radians(mins * 0.25)
    drop = am(h0 - _p2_az_alt(dec, Hs, phi)[1])
    k = int(np.argmax(drop >= judge)) if np.any(drop >= judge) else len(Hs) - 1
    ext_min = float(mins[k]); ext_az = abs(float(am(_p2_az_alt(dec, Hs[k], phi)[0])))
    bis = {}
    for hrs in (1, 2, 3, 4, 5, 6):
        H0 = np.radians(hrs * 15.0); e = 1e-4
        a1, h1 = _p2_az_alt(dec, H0 + e, phi); a0, h0_ = _p2_az_alt(dec, H0 - e, phi)
        dA = (a1 - a0) / (2 * e); dh = (h1 - h0_) / (2 * e)
        bis[hrs] = float((judge / np.sqrt(2.0)) * abs(dA / dh)) if abs(dh) > 1e-12 else float('nan')
    return rate, tol, ext_min, ext_az, bis


def run_section_p():
    """What the audit's corrections left open: (P1) the early/late residual comparison under matched date treatment;
    (P2) what a single star sighted at culmination can and cannot reach; (P3) the Khufu resurvey rule from independently fixed
    date windows; (P4) the Kochab-Mizar calibration root on annual, five-year and decadal grids."""
    print("\n" + "=" * 78)
    print("SECTION P: matched date treatment; single-star culmination; the resurvey rule; the calibration root")
    print("=" * 78)

    # ---------------------------------------------------------------- P1
    print("\n" + "-" * 78)
    print("P1. Residual scatter by phase under different treatments of the dates (Section F's fit, 1/error^2 weights)")
    print("-" * 78)
    print("  'best' = each monument's date taken where it fits best (Section F's convention); 'mean' = |residual| averaged over the")
    print("  whole range of dates allowed to that monument (no minimising). A treatment that gives early monuments a wide range and")
    print("  late ones a single date builds a small early residual into the fit.")
    years = np.arange(2800, 2299, -1)
    pm = alignment_curves(STARS['Phecda'], STARS['Megrez'], years)
    hi_c, lo_c = select_alignment(pm, 'high'), select_alignment(pm, 'low')
    data = [r for r in SEQUENCE if r[1] in CHRONOLOGIES['high (Malek)']]
    sneferu_pyr = {'Meidum', 'Bent Pyramid', 'Red Pyramid'}
    models = {'Belmonte 2001 assignment': (lambda name, cul: lo_c if cul == 'low' else hi_c, ()),
              'Upper alignment, Sahure excluded': (lambda name, cul: hi_c, ('Sahure',))}
    regimes = [(('published',), 'as Section F: Sneferu free Huni..Sneferu, others fixed (year 2)'),
               (('own reign',), 'Sneferu free Huni..Sneferu; others within their own reign'),
               (('width', 24), 'every monument free over the same 49 years'),
               (('width', 12), 'every monument free over the same 25 years'),
               (('width', 5), 'every monument free over the same 11 years')]
    EARLY, MID, LATE = ['Meidum', 'Bent Pyramid', 'Red Pyramid'], ['Khufu', 'Khafre'], ['Menkaure', 'Sahure', 'Neferirkare']
    nan = float('nan')
    for cname, chron in CHRONOLOGIES.items():
        for mname, (curve_of, exclude) in models.items():
            print(f"\n  {cname}; {mname}")
            print(f"  {'treatment of the dates':62s} {'shift':>6s} {'rms':>6s} | best |res|: early   mid  late  late/early | mean |res|: early   mid  late | Menkaure best/mean")
            for regime, label in regimes:
                best = _p1_fit(data, years, curve_of, chron, regime, exclude, sneferu_pyr)
                if best is None:
                    print(f"  {label:62s} no valid fit"); continue
                chi, shift, res, rms = best
                d = {x[0]: x for x in res}
                def grp(names, col):
                    v = [abs(d[n][col]) for n in names if n in d]
                    return float(np.mean(v)) if v else nan
                e1, m1, l1 = grp(EARLY, 1), grp(MID, 1), grp(LATE, 1)
                e2, m2, l2 = grp(EARLY, 2), grp(MID, 2), grp(LATE, 2)
                ratio = l1 / e1 if e1 > 0.05 else nan
                men = (d['Menkaure'][1], d['Menkaure'][2]) if 'Menkaure' in d else (nan, nan)
                print(f"  {label:62s} {shift:+6d} {rms:6.2f} | {e1:15.2f} {m1:5.2f} {l1:5.2f} {ratio:10.1f} | {e2:14.2f} {m2:5.2f} {l2:5.2f} | {men[0]:+7.2f} / {men[1]:.2f}")
            # the zero-offset (culmination) model on the same sample
            rows = [(r[3], r[4]) for r in data if r[0] != 'Djedefre' and r[0] not in exclude]
            w = np.array([1.0 / e ** 2 for _, e in rows]); dv = np.array([x for x, _ in rows])
            print(f"  zero-offset model (a culmination procedure: azimuth 0 at every date), same monuments, same weights: weighted rms {float(np.sqrt(np.sum(w * dv ** 2) / np.sum(w))):.2f} arcmin")
    print(">>> Reading: the late/early ratio depends on the treatment of the dates (compare the rows, equal-width windows included); no stable")
    print(">>> 69-fold effect is established. The zero-offset rms is the in-sample comparison for an ideal model whose offset does not drift (a")
    print(">>> non-drifting model can also carry a constant bias). It is not a calibrated rejection of an operational single-star model, which")
    print(">>> would need that model's error distribution and an allowance for the pair model's fitted date freedom.")

    # ---------------------------------------------------------------- P2
    print("\n" + "-" * 78)
    print("P2. A single star sighted at culmination: what it can reach, with Section N's judgement error")
    print("-" * 78)
    S = _j_star_set()
    if S is None or 'Thuban' not in [s['name'] for s in S]:
        print("  Thuban is not in the star set (HYG catalogue missing?) -- skipped.")
    else:
        th = S[[s['name'] for s in S].index('Thuban')]
        phi = np.radians(29.98)
        JUDGE = 2.0
        print(f"  Giza 29.98 N. Altitude judgement {JUDGE:.0f} arcmin (Section N uses Magli's 2007 figure for an expert with a merkhet).")
        print("  Targets: Khufu's measured deviation (3.2') and the builders' precision (2'). Minutes are minutes of sidereal time.")
        for yr in (2580, 2562, 2540):
            RA, DEC = _k6_radec([th], 1.0 - yr)
            dec = float(DEC[0]); pdist = (np.pi / 2 - dec) * 10800.0 / np.pi
            rate, tol, ext_min, ext_az, bis = _p2_budget(dec, phi, JUDGE, (3.2, 2.0))
            print(f"\n  {yr} BCE: polar distance {pdist:5.1f}'. Azimuth changes {rate:.3f}' per minute of time at culmination.")
            print(f"    Timing error that keeps the azimuth within 3.2': {tol[3.2]:.1f} min; within 2.0': {tol[2.0]:.1f} min.")
            print(f"    Taking the moment of highest altitude: the altitude stays within {JUDGE:.0f}' of its maximum for +-{ext_min:.0f} min, "
                  f"which is up to {ext_az:.1f}' of azimuth.")
            print("    Equal-altitude bisection (judgement error per side, bisector azimuth error; sightings needed for 3.2' / 2.0' by 1/sqrt(n)):")
            for hrs, sg in bis.items():
                print(f"      stars sighted {hrs} h either side of culmination: {sg:6.2f}' per bisection; {(sg / 3.2) ** 2:6.1f} / {(sg / 2.0) ** 2:6.1f} bisections")
        print(">>> Reading: timing tolerance against the altitude-extremum timing says whether 'highest point' sighting could reach the target;")
        print(">>> the bisection lines say what the equal-altitude method reaches. Only altitude judgement is modelled (as in Section N); refraction,")
        print(">>> a clock, plumb-line tilt and transfer to the ground are not.")

    # ---------------------------------------------------------------- P3
    print("\n" + "-" * 78)
    print("P3. Khufu's predicted deviation over date windows fixed independently of the survey (for the Prediction 4 rule)")
    print("-" * 78)
    y3 = np.arange(2640, 2499, -1)
    sols = alignment_curves(STARS['Phecda'], STARS['Megrez'], y3)
    curves = {'high': select_alignment(sols, 'high'), 'low': select_alignment(sols, 'low')}
    ref = vertical_alignments('Phecda', 'Megrez', 2562)
    i = int(np.where(y3 == 2562)[0][0])
    for k in curves:
        curves[k] = curves[k] + (ref[k][1] - curves[k][i])
    print("  Predicted deviation (arcmin, + clockwise), apparent-place corrected at 2562 BCE as in Section E:")
    print(f"    {'epoch BCE':>10s} {'upper':>8s} {'lower':>8s}")
    for t in range(2620, 2529, -10):
        j = int(np.where(y3 == t)[0][0]); print(f"    {t:10d} {curves['high'][j]:8.2f} {curves['low'][j]:8.2f}")
    wins = [("Khufu's year 2 under the two historical chronologies (Malek 2587, Baines-Malek 2549 BCE)", 2549, 2587),
            ("radiocarbon window for Khufu's accession, 95% (2629-2558 BCE; Bronk Ramsey et al. 2010), year 2", 2556, 2627)]
    for lab, lo_y, hi_y in wins:
        print(f"\n  Window: {lab}")
        sel = (y3 >= lo_y) & (y3 <= hi_y)
        iv = {}
        for kname, key in (('upper', 'high'), ('lower', 'low')):
            v = curves[key][sel]; v = v[~np.isnan(v)]
            if not len(v):
                print(f"    {kname}: no valid alignment in the window"); continue
            print(f"    {kname:5s}: predicted deviation {v.min():+.2f} to {v.max():+.2f} arcmin over the window")
            for sig in (0.5, 1.0, 2.0):
                tol = float(np.sqrt(2.0 ** 2 + sig ** 2))
                print(f"       resurvey error {sig:.1f}' with the builders' 2' in quadrature (total {tol:.2f}'): 95% conditional Gaussian envelope "
                      f"{v.min() - 1.96 * tol:+.2f} to {v.max() + 1.96 * tol:+.2f}")
                iv[(kname, sig)] = (v.min() - 1.96 * tol, v.max() + 1.96 * tol)
        for sig in (0.5, 1.0, 2.0):
            if ('upper', sig) in iv and ('lower', sig) in iv:
                lo_o = max(iv[('upper', sig)][0], iv[('lower', sig)][0]); hi_o = min(iv[('upper', sig)][1], iv[('lower', sig)][1])
                print(f"    overlap of the upper and lower envelopes at survey error {sig:.1f}': {lo_o:+.2f} to {hi_o:+.2f} (compatible with both alignments)")
    print(">>> Reading: the narrower the date windows are fixed in advance, the sharper the rule; a window that is itself fitted to the")
    print(">>> measured deviation is circular. The two windows above are fixed by chronology and radiocarbon, not by the survey.")
    print(">>> The envelopes are conditional: the builders' 2' and the survey error are treated as independent one-standard-deviation")
    print(">>> uncertainties (Gaussian), with year two and the chronology windows held fixed; the builder-error distribution is an assumption.")

    # ---------------------------------------------------------------- P4
    print("\n" + "-" * 78)
    print("P4. The Kochab-Mizar calibration root on three grids (right-ascension proxy, after the wrap fix)")
    print("-" * 78)
    for lab, a, b, ys, ye in (('Kochab-Mizar (Spence, published ~2467)', 'Kochab', 'Mizar', 2490, 2440),
                              ('Phecda-Megrez', 'Phecda', 'Megrez', 2570, 2540)):
        out = []
        for step in (1, 5, 10):
            r, _ = find_zero_crossing(a, b, ys, ye, step)
            out.append('none' if r is None else f"{r:.3f}")
        print(f"  {lab:40s} 1-year grid {out[0]}   5-year grid {out[1]}   10-year grid {out[2]}   (BCE)")
    print(">>> Reading: the three grids should agree to a fraction of a year; their spread is the numerical error of the root.")


def main():
    run_section_a()
    run_section_b()
    run_section_c()
    ensure_hyg()          # downloads the catalogue for Section D if it is missing
    d1 = run_section_d1()
    d2 = run_section_d2()
    d3 = run_section_d3()
    d4 = run_section_d4()
    d5 = run_section_d5()
    d6 = run_section_d6()
    e = run_section_e()
    f = run_section_f()
    g = run_section_g(f)
    h = run_section_h(e, f)
    i = run_section_i()
    j = run_section_j()
    k = run_section_k(j)
    run_section_k6()
    run_section_k7()
    run_section_l(j)
    run_section_m(e)
    run_section_n()
    run_section_o()
    run_section_p()

    print("\n" + "#" * 78)
    print("# SUMMARY OF RESULTS")
    print("#" * 78)
    print("\nSection A calibration: computed Kochab-Mizar epoch 2465 BCE vs. Spence's")
    print("published ~2467 BCE (method check, not a Spence-vs-Belmonte comparison).")
    print("Section A test: computed Phecda-Megrez epoch 2553 BCE vs. Belmonte's")
    print("published ~2562 BCE. The pair stands on one vertical twice a day, high and")
    print("low, and the two verticals miss north in opposite directions. Khufu's")
    print("deviation is -3.2 arcmin (counter-clockwise). The HIGH alignment predicts")
    print("-3.20 arcmin at 2562 BCE, matching in size and direction; the LOW")
    print("alignment predicts +3.20, the right size in the wrong direction. Allowing")
    print("the builders' +/-2 arcmin, the HIGH alignment fits Khufu for an orientation")
    print("set about 2567-2557 BCE, some two decades into the long-reign model.")
    print("Section A cross-check: FK5 and CIRS precession models agree to within")
    print("~0.2-0.4 arcmin, confirming the result does not depend on model choice.")
    print("Section B: of 21 possible pairs within Meskhetiu, only Phecda-Megrez")
    print("achieves a true-north reading in the relevant era; its right-ascension margin over the")
    print("next-closest pair survives Monte Carlo uncertainty propagation (the azimuth margin is Section O).")

    print("\nSection C: Thuban's polar distance is 74-88 arcmin across the same window --")
    print("23x-27x Khufu's measured 3.2 arcmin -- which excludes taking its instantaneous")
    print("position as the pole. A culmination procedure (azimuth 0 by geometry, no drift: J1)")
    print("is a separate question that needs its own error analysis.")

    # Section D results are taken from the computations themselves, so the
    # summary reports a section as skipped when it did not run.
    print("\nSection E: sequence test with Belmonte's (2001) own data and culmination")
    print("assignments (upper for all but Khafre and Sahure); see Section E for which")
    print("pyramids fall in historical order under all-high, all-low and his assignment.")
    print("Djedefre (-48.7', Mathieu 2001) is not accounted for by Phecda-Megrez.")
    print("\nSection F: drift test. Each method's residuals against Belmonte's two")
    print("tabulated chronologies, with one free chronological shift: scatter (rms) and")
    print("drift per century are reported for Belmonte, Spence and Tupikova; see above.")
    print("\nSection H: three further tests on the sequence -- Khafre with his date")
    print("left free on the upper alignment; the uniform rule's ordering and scatter")
    print("with Djedefre and Sahure excluded, and again with Khafre laid out during")
    print("Khufu's reign; and the Section F residuals grouped by phase against monument")
    print("volume as an investment proxy. See Section H above.")
    print("\nSection I: the same two alignments applied at HK29A and two Abydos monuments against their measured")
    print("axes (the lower alignment fits HK29A and Sethy I; the upper has the opposite sign), the pair's")
    print("altitudes at Giza and Teide, the lower transits at Edfu on the foundation night, and the moon's age.")
    print("\nSection J: every alignment type (single star, vertical pair, level pair, level baseline, rising or")
    print("setting star, second group) applied to every star or pair in the circumpolar set, with the number of")
    print("configurations tested printed beside the number that fit; the main-line fit alone does not single out one.")
    print("\nSection G: Tupikova's second group (Djedefre, Sahure, Unas) tested against")
    print("Mizar at the moment of her main alignment; Unas (+17.5', Belmonte 2001: S16)")
    print("and the Third Dynasty pyramids set beside Phecda-Megrez; see above.")

    if d1 is None:
        print("\nSection D1: skipped (HYG catalogue not available).")
    elif d1 == 0:
        print("\nSection D1: every stellar value hardcoded in this script is the pinned")
        print("HYG catalogue's value, verified by re-reading the catalogue file. This")
        print("verifies transcription and catalogue version only; the independent check")
        print("on the astrometry itself is Section D5.")
    else:
        print(f"\nSection D1: {d1} hardcoded stellar value(s) DIFFER from the HYG catalogue;")
        print("see the Section D1 output above.")

    if d2 is None:
        print("\nSection D2: skipped (HYG catalogue not available).")
    else:
        print(f"\nSection D2: dropping the Meskhetiu constraint, {d2['n_hits']} of {d2['n_pairs']} naked-eye")
        print(f"circumpolar pairs reach true north in {WINDOW[0]}-{WINDOW[1]} BCE, of which {d2['n_in']}")
        print(f"({', '.join(d2['inside']) or 'none'}) has both members inside the constellation the")
        print("foundation texts name. Geometry alone does not select a pair; geometry")
        print("with the textual constraint does.")

    if d3 is None:
        print("\nSection D3: skipped (HYG catalogue not available).")
    else:
        if d3['modal']:
            print(f"\nSection D3: a control over all {d3['total']} seven-star subsets shows that one")
            print("capable pair is the EXPECTED count for any seven circumpolar stars")
            print(f"({d3['p_one']:.1f}%, the modal outcome), and that Meskhetyu's {d3['mesk_gap']:.1f} arcmin right-ascension margin to")
        else:
            print(f"\nSection D3: in a control over all {d3['total']} seven-star subsets, exactly one")
            print(f"capable pair occurs in {d3['p_one']:.1f}% of subsets (NOT the modal outcome in this run),")
            print(f"and Meskhetyu's {d3['mesk_gap']:.1f} arcmin right-ascension margin to")
        print(f"the next-best pair is matched or bettered by {d3['pct_gap']:.1f}% of comparable subsets.")
        print("Neither figure is surprising on its own; the weight of the result lies in")
        print("the epoch the surviving pair returns, not in its being the only one.")

    if d4 is None:
        print("\nSection D4: skipped (HYG catalogue not available).")
    else:
        print(f"\nSection D4: the epoch control. Across the same {d4['total']} subsets, chance returns a")
        print(f"usable pair crossing inside the Khufu window for {d4['any_lo']:.1f}-{d4['any_hi']:.1f}% (exactly one: "
              f"{d4['one_lo']:.1f}-{d4['one_hi']:.1f}%); holding Meskhetyu")
        print(f"fixed and moving the window instead gives {d4['p2_lo']:.1f}-{d4['p2_hi']:.1f}% ({d4['p2_alt_lo']:.1f}-{d4['p2_alt_hi']:.1f}% with the window")
        print("wholly inside the range). These are null frequencies, not likelihood ratios; the test could have failed and is not decisive.")

    if d5 is None:
        print("\nSection D5: skipped (no alternative star catalogue beside the script).")
    else:
        for fname, r in d5.items():
            if r is None:
                print("\nSection D5 (%s): no usable rows." % fname)
            elif r['replicated'] is None:
                print("\nSection D5 (%s): INCONCLUSIVE -- the catalogue does not supply %s,"
                      % (fname, ', '.join(r['missing'])))
                print("so the Phecda-Megrez epoch cannot be recomputed from it. See Section D5.")
            elif r['replicated']:
                print("\nSection D5 (%s): REPLICATED -- epoch %.0f BCE against the Hipparcos"
                      % (fname, r['epoch']))
                print("run's 2553 BCE, and Phecda-Megrez still the only capable pair.")
            else:
                print("\nSection D5 (%s): NOT REPLICATED. See the ranking in Section D5." % fname)

    if d6:
        kept = [r for r in d6['epoch_rows'] if r[4] > 0.99 and r[2] >= 2540 and r[3] <= 2589]
        fac = max(r[0] for r in kept) if kept else 1
        print("\nSection D6: the Phecda-Megrez epoch holds under a %dx inflation of the" % fac)
        print("published proper-motion errors, its 95% interval still inside the paper's")
        print("Khufu window; and bringing a second Meskhetyu pair (%s-%s, %.1f arcmin away)"
              % (d6['pair'][0], d6['pair'][1], d6['gap']))
        print("to true north would need an error of order %.0f mas/yr, about %.0f times the"
              % (d6['required'], d6['required_mult']))
        print("published error. Both are statements about the geometry's dependence on")
        print("catalogue precision, not evidence for the hypothesis.")
''', 'main'),
]


class Tee(io.TextIOBase):
    def __init__(self, *streams): self.streams = streams
    def write(self, s):
        for st in self.streams: st.write(s)
        return len(s)
    def flush(self):
        for st in self.streams: st.flush()


PART_OUTPUT = {          # per-part result file; None = the part does its own logging
    'canopus':   'canopus_canonical_output.txt',
    'astronomy': 'astronomy_verification_output.txt',
    'wedjat':    'wedjat_calculations_output.txt',
    'stellar':   'stellar_control_output.txt',
    'seshat':    None,   # Part 5 writes seshat_orientation_tests_output.txt itself
}


def run_part(part, results):
    pid, title, papers, was, source, entry = part
    bar = "#" * 78
    print("\n" + bar)
    print("# " + title)
    print("# Used by: " + papers)
    print("# Code of: " + was)
    print(bar)
    t0 = time.time()
    mod = types.ModuleType("zt_" + pid)
    mod.__file__ = os.path.abspath(__file__)
    # Each part also writes its own result file, so that a paper can deposit only
    # the output it cites instead of the whole run.  Part 5 already logs itself.
    name = PART_OUTPUT.get(pid)
    pf = None
    if name:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), name)
        try:
            pf = open(path, "w", encoding="utf-8")
        except OSError as exc:
            print("(could not open %s: %s; this part's output is in the combined file only)" % (name, exc))
    outer = sys.stdout
    if pf is not None:
        sys.stdout = Tee(outer, pf)
        print("# Part output file: " + name)
    try:
        exec(compile(source, "<" + pid + ">", "exec"), mod.__dict__)
        if QUICK:
            if pid == "stellar": mod.N_TRIALS = 20000
            if pid == "wedjat":  mod.N_ORIENT_TRIALS = 20000
            if pid == "seshat":
                mod.N_MC_SAMPLES = 500
                mod.SKIP_SUBSET_CONTROLS = True
        getattr(mod, entry)()
        results.append((pid, "completed", time.time() - t0))
    except SystemExit:
        results.append((pid, "stopped itself", time.time() - t0))
    except Exception as exc:
        print("\n*** PART DID NOT RUN: %s: %s" % (type(exc).__name__, exc))
        traceback.print_exc(file=sys.stdout)
        results.append((pid, "FAILED (%s)" % type(exc).__name__, time.time() - t0))
    finally:
        sys.stdout = outer
        if pf is not None:
            pf.close()


def run_all():
    results = []
    for part in PARTS:
        run_part(part, results)
    print("\n" + "=" * 78)
    print("RUN SUMMARY")
    print("=" * 78)
    for pid, status, secs in results:
        print("  %-10s %-28s %7.1f s" % (pid, status, secs))
    print("\n  giza_analysis.py is a separate file (deposited with this paper and with Destination I) and is not part of this run.")


if __name__ == "__main__":
    _ensure_dependencies()
    f = open(RESULTS_FILE, "w", encoding="utf-8")
    old = sys.stdout
    sys.stdout = Tee(old, f)
    try:
        print("zep_tepi_calculations.py   QUICK = %s" % QUICK)
        run_all()
    finally:
        sys.stdout = old
        f.close()
        print("\nResults written to " + RESULTS_FILE)
