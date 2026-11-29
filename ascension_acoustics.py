#!/usr/bin/env python3
"""
ascension_acoustics.py
======================
Every acoustic figure quoted in "The Pyramid for Ascension" (Zep Tepi Series,
The Destination - Paper III).  Sefy Levy, ORCID 0009-0002-0309-4420.

Run it with no arguments:

        python3 ascension_acoustics.py

Python 3.8+, standard library only.  No installation, no network.  Runs in
about a second.  Output is printed and also written to
ascension_acoustics_output.txt next to this file.

WHAT IT COMPUTES
----------------
1. The room-mode census of the King's and Queen's Chambers.  Rectangular-room
   eigenfrequencies (Rayleigh):

       f(nx,ny,nz) = (c/2) * sqrt( (nx/Lx)^2 + (ny/Ly)^2 + (nz/Lz)^2 )

   counted inside the bands the paper names and inside the neighbouring bands
   it asks to be compared against.  This is what Prediction 4 means by "in
   rooms of this size there are many": the count is the reason a resonance
   found inside a named band confirms nothing on its own, and the reason the
   prediction is about decay time and modal Q instead.

2. The Dead-end Passage fundamental, as a tube closed at its far end and open
   at the other (quarter wave, f = c/4L), with the closed-both-ends case
   (half wave, f = c/2L) printed beside it so the factor of two cannot be
   mistaken.

3. A temperature sensitivity for all of the above.  The speed of sound in air
   is temperature-dependent,

       c(T) = 331.3 * sqrt(1 + T/273.15)   m/s   (dry air)

   and the King's Chamber is not at laboratory temperature: Sessa et al.
   (2026) record 31.4 to 32.0 C inside it across a visitor day.  Every figure
   is therefore reported at 20 C, the conventional value, and at those
   reported King's Chamber temperatures, applied here to both box models and
   the passage, so that the sensitivity of the published bands to the
   temperature can be seen under a dry-air approximation.

WHAT IT DOES NOT COMPUTE
------------------------
Modal amplitude, decay time and Q.  Those depend on absorption at the granite
surfaces, on the impedance of the joints, on humidity and on the presence of a
human body, none of which follows from the geometry.  The paper says so, and
Prediction 4 exists because they have to be measured rather than derived.
Nothing here is evidence that any mode was audible, sustained or used.

DIMENSIONS (as given in the paper, from Petrie 1883)
----------------------------------------------------
Petrie 1883: King's Chamber mean sides 412.40 / 412.11 x 206.29 / 205.97 in,
height 230.09 in; Queen's Chamber 226.47 (E-W) x 205.85 (N-S) in, ridge 245.1 in
(sect. 41 plan, sect. 42 height); Dead-end Passage from the S. door of the Subterranean Chamber (672 in)
to its end (1318 in) = 646 in, about 26-30 in wide and 26-29.5 in high
(sect. 37, p. 59).  1 inch = 0.0254 m.

King's Chamber    10.47 x 5.24 x 5.84 m   (Aswan granite, flat ceiling)
Queen's Chamber    5.75 x 5.23 x 6.23 m   (gabled ceiling; treated as
                                           rectangular to the apex.  The box
                                           overstates the chamber's volume;
                                           the direction of error in each
                                           finite-band mode count is not
                                           established without a model of the
                                           gable and openings)
Dead-end Passage  16.41 m long, closed at its far end

RELEASE NOTES
-------------
Summary labels and passage conclusions follow the current settings.  Fixed
quotations from the paper are marked as reference text, not current results.
The Collins percentage uses Collins's reported value as its denominator.
Adjacent census bands use [lower, upper), with the highest upper endpoint
included, so a mode on a shared edge is not counted twice.  Published default
counts are unchanged.  Invalid inputs and insufficient manual mode-order
limits raise ValueError rather than silently producing misleading results.

Deposited with the paper for independent replication.  Corrections welcome.
"""

import math
import sys
from pathlib import Path

RULE = "=" * 74

# ---------------------------------------------------------------------------
# settings (edit here; there are no command-line options)
# ---------------------------------------------------------------------------
T_CONVENTIONAL = 20.0        # deg C, the textbook value
T_CHAMBER_LO   = 31.4        # deg C, Sessa et al. 2026, King's Chamber 05:30
T_CHAMBER_HI   = 32.0        # deg C, Sessa et al. 2026, King's Chamber 10:00

KINGS  = ("King's Chamber",  10.47, 5.24, 5.84)
QUEENS = ("Queen's Chamber",  5.75, 5.23, 6.23)
PASSAGE_LEN = 16.41          # m, Dead-end Passage (Petrie: 646 in)

# The bands the paper names, with the neighbours Prediction 4 compares against.
KINGS_BANDS  = [("30-90 Hz   (lower neighbour)",  30.0,  90.0),
                ("90-150 Hz  (NAMED BAND)",       90.0, 150.0),
                ("150-210 Hz (upper neighbour)", 150.0, 210.0)]
QUEENS_BANDS = [("70-95 Hz   (lower neighbour)",  70.0,  95.0),
                ("95-120 Hz  (NAMED BAND)",       95.0, 120.0),
                ("120-145 Hz (upper neighbour)", 120.0, 145.0)]

PASSAGE_BAND = (5.0, 6.0)    # the band Prediction 4 names
COLLINS_2019 = 5.13          # Hz, reported smartphone fundamental


def require_finite(value, name, positive=False):
    """Reject non-numeric, non-finite and, when requested, non-positive inputs."""
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value)):
        raise ValueError(f"{name} must be a finite number.")
    if positive and value <= 0:
        raise ValueError(f"{name} must be greater than zero.")


def validate_bands(bands):
    """Require unique labels, positive widths and non-overlapping bands."""
    if not bands:
        raise ValueError("At least one frequency band is required.")
    labels = set()
    intervals = []
    for label, lo, hi in bands:
        if not isinstance(label, str) or not label.strip() or label in labels:
            raise ValueError("Band labels must be non-empty and unique.")
        labels.add(label)
        require_finite(lo, "Band lower boundary")
        require_finite(hi, "Band upper boundary")
        if lo < 0 or hi <= lo:
            raise ValueError("Bands require 0 <= lower < upper.")
        intervals.append((lo, hi))
    ordered = sorted(intervals)
    if any(right[0] < left[1] for left, right in zip(ordered, ordered[1:])):
        raise ValueError("Census bands must not overlap; shared edges are allowed.")


def band_label(label, lo, hi):
    """Derive displayed numerical bounds from settings, not old label text."""
    role = label[label.index("("):] if "(" in label else label
    return f"{lo:g}-{hi:g} Hz {role}"


def in_census_band(frequency, lo, hi, highest_upper):
    """Half-open bands, except that the highest upper endpoint is included."""
    return lo <= frequency and (frequency < hi or (hi == highest_upper
                                                  and frequency <= hi))


def named_band(bands):
    matches = [band for band in bands if "NAMED" in band[0]]
    if len(matches) != 1:
        raise ValueError("Each room requires exactly one band labelled NAMED.")
    return matches[0]


def speed_of_sound(celsius):
    """Speed of sound in dry air, m/s.  Humidity and CO2 are not modelled.
    These runs isolate temperature sensitivity; they are not a reconstruction
    of the measured chamber atmosphere."""
    require_finite(celsius, "Temperature")
    if celsius <= -273.15:
        raise ValueError("Temperature must be above absolute zero (-273.15 C).")
    return 331.3 * math.sqrt(1.0 + celsius / 273.15)


def modes(Lx, Ly, Lz, c, f_max, n_max=None):
    """Every rectangular-room eigenfrequency up to f_max, as a sorted list of
    (f, nx, ny, nz), including multiplicity.  The default n_max is derived
    from f_max.  A supplied n_max must cover every possible contributing
    single-axis order; insufficient manual limits are rejected."""
    for name, value in (("Lx", Lx), ("Ly", Ly), ("Lz", Lz), ("Sound speed", c)):
        require_finite(value, name, positive=True)
    require_finite(f_max, "Maximum frequency")
    if f_max < 0:
        raise ValueError("Maximum frequency must be non-negative.")
    required = int(2.0 * f_max * max(Lx, Ly, Lz) / c)
    if n_max is None:
        n_max = required + 1
    elif isinstance(n_max, bool) or not isinstance(n_max, int) or n_max < required:
        raise ValueError(f"n_max must be an integer >= {required}; "
                         "a smaller limit would truncate the mode census.")
    out = []
    for nx in range(n_max + 1):
        fx = (nx / Lx) ** 2
        for ny in range(n_max + 1):
            fy = (ny / Ly) ** 2
            if (c / 2.0) * math.sqrt(fx + fy) > f_max:
                break
            for nz in range(n_max + 1):
                if nx == ny == nz == 0:
                    continue
                f = (c / 2.0) * math.sqrt(fx + fy + (nz / Lz) ** 2)
                if f > f_max:
                    break
                out.append((f, nx, ny, nz))
    out.sort()
    return out


def kind(nx, ny, nz):
    z = (nx == 0) + (ny == 0) + (nz == 0)
    return {2: "axial", 1: "tangential", 0: "oblique"}[z]


def census(room, c, bands):
    name, Lx, Ly, Lz = room
    validate_bands(bands)
    f_max = max(hi for _, _, hi in bands)
    M = modes(Lx, Ly, Lz, c, f_max)
    print(f"\n  {name}: {Lx} x {Ly} x {Lz} m"
          f"   (volume {Lx*Ly*Lz:,.1f} m^3)")
    print(f"  {'band':<30}{'modes':>7}{'axial':>7}{'tang.':>7}{'obl.':>7}"
          f"{'density /Hz':>13}")
    print("  " + "-" * 71)
    rows = {}
    for label, lo, hi in bands:
        sel = [m for m in M if in_census_band(m[0], lo, hi, f_max)]
        ks = [kind(*m[1:]) for m in sel]
        rows[label] = len(sel)
        display = band_label(label, lo, hi)
        print(f"  {display:<30}{len(sel):>7}{ks.count('axial'):>7}"
              f"{ks.count('tangential'):>7}{ks.count('oblique'):>7}"
              f"{len(sel)/(hi-lo):>13.2f}")
    return M, rows


def axial_series(room, c, upto=160.0):
    name, Lx, Ly, Lz = room
    require_finite(c, "Sound speed", positive=True)
    require_finite(upto, "Axial-series upper frequency", positive=True)
    print(f"\n  {name}: axial series up to {upto:g} Hz "
          "(the modes a single dimension sets)")
    for axis, L in (("length", Lx), ("width", Ly), ("height", Lz)):
        require_finite(L, axis, positive=True)
        f1 = c / (2.0 * L)
        harm = [f1 * n for n in range(1, int(upto / f1) + 1)]
        shown = ", ".join(f"{h:.1f}" for h in harm) or "none"
        print(f"    {axis:<7} {L:>6.2f} m   f1 = {f1:6.2f} Hz   "
              f"harmonics: {shown}")


def passage(c):
    require_finite(c, "Sound speed", positive=True)
    require_finite(PASSAGE_LEN, "Passage length", positive=True)
    require_finite(COLLINS_2019, "Collins reference frequency", positive=True)
    validate_bands([("Passage", *PASSAGE_BAND)])
    q = c / (4.0 * PASSAGE_LEN)
    h = c / (2.0 * PASSAGE_LEN)
    lo, hi = PASSAGE_BAND
    inside = "inside" if lo <= q <= hi else "OUTSIDE"
    print(f"\n  Dead-end Passage, {PASSAGE_LEN} m")
    print(f"    closed at the far end, open at the other (quarter wave, c/4L)"
          f" : {q:6.3f} Hz   [{inside} the {lo:g}-{hi:g} Hz band]")
    print(f"    closed at both ends                     (half wave,    c/2L)"
          f" : {h:6.3f} Hz   [the factor-of-two alternative]")
    print(f"    Collins (2019) smartphone fundamental                        "
          f" : {COLLINS_2019:6.3f} Hz   "
          f"[{abs(q-COLLINS_2019)/COLLINS_2019*100:.1f}% discrepancy relative "
          f"to Collins's reported value]")
    return q


class Tee:
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")
        self.o = sys.stdout
    def write(self, m):
        self.o.write(m); self.f.write(m)
    def flush(self):
        self.o.flush(); self.f.flush()


def run_at(celsius, label):
    c = speed_of_sound(celsius)
    print("\n" + RULE)
    print(f"{label}   T = {celsius:g} C   c = {c:.2f} m/s")
    print(RULE)
    _, kr = census(KINGS,  c, KINGS_BANDS)
    axial_series(KINGS, c)
    _, qr = census(QUEENS, c, QUEENS_BANDS)
    axial_series(QUEENS, c)
    q = passage(c)
    return c, kr, qr, q


def main():
    # Validate all scenarios before printing any numerical results.
    for temperature in (T_CONVENTIONAL, T_CHAMBER_LO, T_CHAMBER_HI):
        speed_of_sound(temperature)
    for room, bands in ((KINGS, KINGS_BANDS), (QUEENS, QUEENS_BANDS)):
        validate_bands(bands)
        named_band(bands)
        for length in room[1:]:
            require_finite(length, "Room dimension", positive=True)
    require_finite(PASSAGE_LEN, "Passage length", positive=True)
    require_finite(COLLINS_2019, "Collins reference frequency", positive=True)
    validate_bands([("Passage", *PASSAGE_BAND)])

    print(RULE)
    print("ASCENSION ACOUSTICS - the geometric predictions, and nothing more")
    print(RULE)
    print("""
  Frequencies follow from the configured dimensions and dry-air sound speed.
  How strongly a mode responds, how sharply it is tuned and how long it rings
  are not computed here.  Prediction 4 supplies a measurement protocol.
  Census bands are [lower, upper), except that the highest upper endpoint
  is included.  Distinct mode indices are counted, including degeneracy.""")

    scenarios = [
        (T_CONVENTIONAL, "CONVENTIONAL TEMPERATURE" if T_CONVENTIONAL == 20.0
         else "USER-EDITED REFERENCE TEMPERATURE"),
        (T_CHAMBER_LO,
         "KING'S CHAMBER TEMPERATURE SCENARIO, dry air (Sessa et al. 2026, 05:30)"
         if T_CHAMBER_LO == 31.4 else "USER-EDITED SECOND TEMPERATURE SCENARIO"),
        (T_CHAMBER_HI,
         "KING'S CHAMBER TEMPERATURE SCENARIO, dry air (Sessa et al. 2026, 10:00)"
         if T_CHAMBER_HI == 32.0 else "USER-EDITED THIRD TEMPERATURE SCENARIO"),
    ]
    results = [(temperature, run_at(temperature, label))
               for temperature, label in scenarios]

    print("\n" + RULE)
    print("SUMMARY - calculated from the current settings")
    print(RULE)
    for room, bands, index in ((KINGS, KINGS_BANDS, 1),
                               (QUEENS, QUEENS_BANDS, 2)):
        label, lo, hi = named_band(bands)
        print(f"\n  {room[0]}, {lo:g}-{hi:g} Hz (named band):")
        for temperature, result in results:
            print(f"    {result[index][label]} modes at {temperature:g} C")
    print("\n  Dead-end Passage quarter-wave fundamental:")
    for temperature, result in results:
        print(f"    {result[3]:.6f} Hz at {temperature:g} C")

    lo, hi = PASSAGE_BAND
    inside_count = sum(lo <= result[3] <= hi for _, result in results)
    if inside_count == len(results):
        print(f"\n  Passage result: INSIDE the configured {lo:g}-{hi:g} Hz band"
              " at every tested temperature.")
    else:
        print(f"\n  Passage result: OUTSIDE the configured {lo:g}-{hi:g} Hz band"
              f" in {len(results)-inside_count} of {len(results)} scenarios.")
    print("""
  READING: a calculated frequency inside a named band does not establish
  privileged decay time or modal Q.  Those require measurements against the
  neighbouring bands.  Quarter-wave and half-wave passage cases differ by
  exactly a factor of two.  Geometry alone establishes neither amplitude nor
  physiological exposure, ritual use or ancient intent.

  REFERENCE TEXT FROM THE PAPER (fixed quotations, not current-run results):
    King's Chamber: "more than a hundred modes between 90 and 150 Hz"
    Queen's Chamber: "some two dozen between 95 and 120 Hz"
    Passage: "a 31.3-cubit passage (16.41 m) closed at its far end
    gives about 5.2 Hz"; the paper predicts a fundamental between 5 and 6 Hz.
    These quotations refer to the paper's original inputs.  Edited settings
    need not reproduce them.""")
    print(RULE)


if __name__ == "__main__":
    output_path = Path(__file__).resolve().with_name("ascension_acoustics_output.txt")
    out = Tee(output_path)
    old = sys.stdout
    sys.stdout = out
    try:
        main()
    finally:
        sys.stdout = old
        out.f.close()
        print(f"\nResults also written to {output_path}")
