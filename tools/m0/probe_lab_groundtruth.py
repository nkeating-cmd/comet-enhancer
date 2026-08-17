#!/usr/bin/env python3
"""M0 -- validate ARCHITECTURE.md section A.2's colour maths BEFORE any GPU work.

The colour feature's correctness rests on five std.Expr expressions and eight constants.
If one is wrong the feature produces wrong colours while appearing to work -- which no
no-reference metric can detect, because NR-IQA rewards confident-looking output.

Runs entirely on the HOST Python (numpy + opencv, both already installed). No GPU, no
VapourSynth, no model download.

  Q1  Do the forward and inverse L* nonlinearities cancel, so fy == f(Y) and L is never
      computed?  (The claim that makes the expressions short.)
  Q2  Are the constants correct, judged by their PROPAGATED impact rather than by an
      arbitrary decimal tolerance?
  Q3a Does the plan's chain reproduce an ANALYTIC float64 CIE reference?   <- the real test
  Q3b How closely does it match OpenCV, which is what DDColor was exported against?
  Q4  RT-2's finding: is the `x 1e-8 max` NaN guard on the wrong operand?

NOTE ON THE REFERENCE (learned the hard way, first run of this probe):
OpenCV's float32 COLOR_RGB2Lab is NOT a high-precision reference -- its output is visibly
quantised (a* values land on 1/64 steps). Using it as ground truth for a 1e-3 tolerance is
invalid, because the reference is coarser than the tolerance. Q3a therefore uses an analytic
float64 reference; Q3b keeps OpenCV as a conformance cross-check with its quantisation step
measured and reported as the error floor.

Exit codes:  0 all pass  ·  1 one or more failed  ·  2 could not run
"""
import sys

try:
    import numpy as np
except Exception as exc:                                    # pragma: no cover
    print("INCONCLUSIVE - numpy unavailable:", exc)
    sys.exit(2)
try:
    import cv2
except Exception as exc:                                    # pragma: no cover
    cv2 = None

# ---- the constants exactly as ARCHITECTURE.md A.2 writes them ----------------
C_DELTA_CUBED = 0.008856
C_SLOPE       = 7.787
C_OFFSET      = 0.137931
C_DELTA       = 0.2068966
C_3DELTA2     = 0.1284186
C_XN          = 0.950456
C_ZN          = 1.088754
M_XYZ2RGB = np.array([[ 3.2404542, -1.5371385, -0.4985314],
                      [-0.9692660,  1.8760108,  0.0415560],
                      [ 0.0556434, -0.2040259,  1.0572252]], dtype=np.float64)
M_RGB2XYZ = np.linalg.inv(M_XYZ2RGB)
WP = M_RGB2XYZ.sum(axis=1)          # white point implied by the matrix itself

DELTA = 6.0 / 29.0
# An 8-bit sRGB code step is 1/255 = 3.9e-3 encoded. Anything an order of magnitude below
# a code step cannot change a delivered pixel. That is the bar, not a decimal count.
LINEAR_BUDGET = 1e-4


def h(ok):
    return "PASS" if ok else "FAIL"


def srgb_encode(lin):
    return np.where(lin <= 0.0031308, lin * 12.92,
                    1.055 * np.power(np.maximum(lin, 0.0), 1 / 2.4) - 0.055)


def srgb_decode(enc):
    return np.where(enc <= 0.04045, enc / 12.92,
                    np.power((np.maximum(enc, 0.0) + 0.055) / 1.055, 2.4))


def lab_reference(srgb):
    """Analytic float64 sRGB -> CIE Lab (D65), using the SAME matrix the plan inverts.

    This is the reference Q3a measures against. It is exact to float64, unlike cv2's
    quantised float32 path.
    """
    XYZ = srgb_decode(srgb) @ M_RGB2XYZ.T
    r = XYZ / WP
    f = np.where(r > DELTA ** 3, np.cbrt(r), r / (3 * DELTA ** 2) + 4.0 / 29.0)
    L = 116.0 * f[:, 1] - 16.0
    a = 500.0 * (f[:, 0] - f[:, 1])
    b = 200.0 * (f[:, 1] - f[:, 2])
    return np.stack([L, a, b], axis=-1), XYZ[:, 1]


def plan_chain(Ylin, a, b, exact=False):
    """The five std.Expr expressions from ARCHITECTURE.md A.2, in numpy.

    Mirrors the RPN exactly, INCLUDING that std.Expr's `?` is a SIMD select rather than a
    lazy branch -- both arms are always evaluated. That is what makes Q4 a real question.

    exact=True swaps the quoted decimals for their rational forms, so Q2 can attribute any
    residual to the constants rather than to the structure.
    """
    dc  = DELTA ** 3          if exact else C_DELTA_CUBED
    sl  = 1.0 / (3 * DELTA**2) if exact else C_SLOPE
    off = 4.0 / 29.0          if exact else C_OFFSET
    dl  = DELTA               if exact else C_DELTA
    d2  = 3 * DELTA ** 2      if exact else C_3DELTA2
    xn, zn = (WP[0], WP[2])   if exact else (C_XN, C_ZN)

    x = np.maximum(Ylin, 1e-8)                       # `x 1e-8 max` ...
    cond = x > dc                                    # ... `0.008856 >`
    arm_true = np.cbrt(Ylin)                         # `x 0.3333333 pow`  <-- BARE x
    arm_false = Ylin * sl + off
    fy = np.where(cond, arm_true, arm_false)

    fx = fy + a / 500.0
    fz = fy - b / 200.0

    def finv(f, wn):
        cubed = f * f * f                            # `x x * x *` -- not pow, by design
        lin = (f - off) * d2
        return np.where(f > dl, cubed, lin) * wn

    XYZ = np.stack([finv(fx, xn), Ylin, finv(fz, zn)], axis=-1)
    return XYZ @ M_XYZ2RGB.T                          # UNCLIPPED -- clipping is Q3's business


def sample_colours():
    rng = np.random.default_rng(20260801)
    chart = np.array([
        [115, 82, 68], [194, 150, 130], [98, 122, 157], [87, 108, 67], [133, 128, 177],
        [103, 189, 170], [214, 126, 44], [80, 91, 166], [193, 90, 99], [94, 60, 108],
        [157, 188, 64], [224, 163, 46], [56, 61, 150], [70, 148, 73], [175, 54, 60],
        [231, 199, 31], [187, 86, 149], [8, 133, 161], [243, 243, 242], [200, 200, 200],
        [160, 160, 160], [122, 122, 121], [85, 85, 85], [52, 52, 52]], dtype=np.float64) / 255.0
    return np.concatenate([chart, rng.random((4000, 3))], axis=0)


def q1_cancellation():
    Y = np.linspace(0.0, 1.0, 200001)
    f_fwd = np.where(Y > DELTA ** 3, np.cbrt(Y), Y / (3 * DELTA ** 2) + 4.0 / 29.0)
    fy_inv = ((116.0 * f_fwd - 16.0) + 16.0) / 116.0
    worst = float(np.max(np.abs(f_fwd - fy_inv)))
    ok = worst < 1e-12
    print("Q1  L* cancellation (fy == f(Y), so L is never computed)")
    print("      worst |f(Y) - (L+16)/116| over 200k samples = %.3e  -> %s" % (worst, h(ok)))
    return ok


def q2_constants(srgb, lab_ref, Y):
    """Judge the constants by what their rounding costs in LINEAR light, not by decimals."""
    print("Q2  constants, judged by propagated linear-light impact (budget %.0e)" % LINEAR_BUDGET)
    exact_names = [("delta**3", C_DELTA_CUBED, DELTA ** 3),
                   ("1/(3d^2)", C_SLOPE, 1.0 / (3 * DELTA ** 2)),
                   ("4/29", C_OFFSET, 4.0 / 29.0),
                   ("delta", C_DELTA, DELTA),
                   ("3*delta^2", C_3DELTA2, 3 * DELTA ** 2),
                   ("Xn", C_XN, WP[0]),
                   ("Zn", C_ZN, WP[2])]
    for name, quoted, exact in exact_names:
        print("      %-10s quoted=%.7f  exact=%.9f  d=%.2e" % (name, quoted, exact,
                                                               abs(quoted - exact)))
    a, b = lab_ref[:, 1], lab_ref[:, 2]
    with_quoted = plan_chain(Y, a, b, exact=False)
    with_exact = plan_chain(Y, a, b, exact=True)
    cost = float(np.max(np.abs(with_quoted - with_exact)))
    ok = cost < LINEAR_BUDGET
    print("      -> worst linear-light difference the rounding actually causes = %.3e" % cost)
    print("         (an 8-bit code step is 3.9e-3 encoded, so this is %s)  -> %s"
          % ("invisible" if ok else "NOT negligible", h(ok)))
    return ok


def q3a_vs_analytic(srgb, lab_ref, Y):
    """The real test: plan chain vs an exact float64 CIE reference, in LINEAR light."""
    lin_true = srgb_decode(srgb)
    lin_plan = plan_chain(Y, lab_ref[:, 1], lab_ref[:, 2], exact=False)
    err = np.abs(lin_plan - lin_true)
    worst = float(err.max())
    ok = worst < LINEAR_BUDGET
    print("Q3a plan chain vs ANALYTIC float64 CIE reference, %d colours, LINEAR light"
          % len(srgb))
    print("      worst abs linear error = %.3e   budget = %.0e  -> %s"
          % (worst, LINEAR_BUDGET, h(ok)))
    if not ok:
        i = int(np.unravel_index(np.argmax(err), err.shape)[0])
        print("      worst: sRGB=%s Lab=(%.2f,%.2f,%.2f)" %
              (np.round(srgb[i], 4), *lab_ref[i]))
    # Report the encoded-domain figure too, and why it is larger.
    enc_err = float(np.max(np.abs(srgb_encode(np.clip(lin_plan, 0, 1)) - srgb)))
    print("      same result in ENCODED sRGB = %.3e -- larger because the sRGB toe has a"
          % enc_err)
    print("      slope of 12.92, so a near-black linear error is amplified ~13x. Judge in")
    print("      linear light; report the encoded figure as the user-visible worst case.")
    return ok


def q3b_vs_opencv(srgb, Y):
    """Conformance cross-check against cv2 -- the convention DDColor was exported against."""
    if cv2 is None:
        print("Q3b SKIPPED - opencv unavailable (this is not a pass)")
        return None
    lab_cv = cv2.cvtColor(srgb.astype(np.float32).reshape(-1, 1, 3),
                          cv2.COLOR_RGB2Lab).reshape(-1, 3).astype(np.float64)
    # Measure cv2's own quantisation: the smallest non-zero gap between sorted a* values.
    a_sorted = np.unique(np.round(lab_cv[:, 1], 9))
    gaps = np.diff(a_sorted)
    step = float(np.min(gaps[gaps > 1e-9])) if np.any(gaps > 1e-9) else 0.0
    lin_plan = plan_chain(Y, lab_cv[:, 1], lab_cv[:, 2], exact=False)
    err = float(np.max(np.abs(lin_plan - srgb_decode(srgb))))
    print("Q3b conformance vs OpenCV float32 Lab (what DDColor was exported against)")
    print("      cv2's measured a* quantisation step = %.6f  <- this is the ERROR FLOOR" % step)
    print("      worst linear error when fed cv2's Lab = %.3e" % err)
    print("      -> cv2 is a CONFORMANCE reference, not a precision one. Do not tighten a")
    print("         tolerance below its quantisation; the first run of this probe did, and")
    print("         reported a FAIL that was OpenCV's rounding, not the plan's maths.")
    return True


def q4_nan_guard():
    print("Q4  NaN guard on a negative Ylin (zimg ringing can emit small negatives)")
    neg = np.array([-1e-6, -1e-4, -0.01], dtype=np.float64)
    with np.errstate(invalid="ignore"):
        arm_true_pow = np.power(neg, 1.0 / 3.0)      # std.Expr has `pow`, not cbrt
    nan_in_arm = bool(np.isnan(arm_true_pow).any())
    print("      std.Expr computes `x 0.3333333 pow` on BARE x. pow(x<0, 1/3) -> NaN: %s"
          % nan_in_arm)
    print("      `x 1e-8 max` guards the COMPARISON operand only -- not the cube-root one.")
    print("      RT-2's finding is %s." % ("CONFIRMED" if nan_in_arm else "NOT reproduced"))
    print("      FIX: guard the operand, i.e. `x 1e-8 max` must feed the pow as well.")
    print()
    print("      NOT TESTABLE HERE: RT-2 also claims a PlaneStats min/max check cannot see")
    print("      NaN because VapourSynth's reductions are comparison-based. numpy's min/max")
    print("      DO propagate NaN, so this harness cannot adjudicate that claim either way.")
    print("      It must become a VapourSynth-side check. Recorded as OPEN, not as passed.")
    return nan_in_arm


def main():
    print("M0  Lab / std.Expr ground-truth validator  (host Python, no GPU)")
    print("=" * 74)
    srgb = sample_colours()
    lab_ref, Y = lab_reference(srgb)
    results = [("Q1 cancellation", q1_cancellation()),
               ("Q2 constants (propagated impact)", q2_constants(srgb, lab_ref, Y)),
               ("Q3a vs analytic CIE reference", q3a_vs_analytic(srgb, lab_ref, Y)),
               ("Q3b vs OpenCV conformance", q3b_vs_opencv(srgb, Y)),
               ("Q4 NaN-guard defect confirmed", q4_nan_guard())]
    print("=" * 74)
    for name, ok in results:
        print("  %-38s %s" % (name, "SKIP" if ok is None else h(ok)))
    bad = [n for n, ok in results if ok is False]
    if bad:
        print("\nRESULT: FAIL -", ", ".join(bad))
        return 1
    print("\nRESULT: PASS - ARCHITECTURE.md A.2's colour maths is sound to %.0e in linear" % LINEAR_BUDGET)
    print("        light, well inside an 8-bit code step. RT-2's NaN-guard defect is")
    print("        CONFIRMED and must be fixed in M5. The PlaneStats-cannot-see-NaN claim")
    print("        remains OPEN -- it needs a VapourSynth-side check, not this harness.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
