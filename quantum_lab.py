"""
Qubit, Bloch Sphere and Quantum Gates - STANDALONE DESKTOP APP
==============================================================

Completely self-contained.  Needs ONLY numpy and matplotlib.
No Jupyter, no ipywidgets, no Qiskit, no browser, no ports.

Run with:   python quantum_lab.py
or double-click Run_Quantum_Lab.bat

Four modes, chosen with the selector at the top right:

  1. Bloch sphere      - build |psi> = cos(t/2)|0> + e^{i p} sin(t/2)|1>
  2. Single-qubit gates- apply I, X, Y, Z, H, S, T to that state
  3. Arbitrary state   - type alpha and beta directly (auto-normalised)
  4. Two qubits        - type the four amplitudes, apply CNOT / SWAP / CZ,
                         and see the reduced state of each qubit

QUBIT ORDERING
--------------
The textbook convention is used throughout: in |q0 q1> the LEFTMOST symbol
is qubit 0, and CNOT's control is qubit 0.  So CNOT|10> = |11>.
Qiskit uses the opposite (little-endian) order, where the rightmost symbol
is qubit 0 and CNOT|01> = |11>.  The physics is identical; only the labels
differ.  Set QISKIT_ORDERING = True below to match Qiskit instead.

Entanglement
------------
For a two-qubit state each qubit's own state is a reduced density matrix.
Its Bloch vector has length |r| = sqrt(1 - C^2), where C is the
concurrence.  A product state gives |r| = 1 (arrow on the surface); a Bell
state gives |r| = 0 (no arrow at all - the qubit has no state of its own).
That shrinking arrow is the clearest picture of entanglement available.
"""

from __future__ import annotations

import math
import sys
import traceback

import matplotlib
import matplotlib.pyplot as plt

# matplotlib.use() only records a name; it does not import the backend, so a
# missing tkinter is not discovered until the first figure is created.
# switch_backend() imports it and raises immediately, which is what we want.
_BACKEND_OK = False
for _b in ("TkAgg", "QtAgg", "Qt5Agg", "WXAgg"):
    try:
        plt.switch_backend(_b)
        _BACKEND_OK = True
        break
    except Exception:
        continue

import numpy as np
from matplotlib.widgets import Button, CheckButtons, RadioButtons, Slider, TextBox

# ======================================================================
#  APPEARANCE SETTINGS
#  Edit the numbers below to suit your projector or lab monitors.
# ======================================================================
WINDOW_INCHES = (15.0, 9.0)
START_MAXIMISED = True

QISKIT_ORDERING = False        # keep False: textbook order, leftmost = qubit 0

# Colours follow Qiskit's Bloch sphere defaults:
#   sphere #FFDDDD at alpha 0.2, gray frame, black labels,
#   state vectors #dc267f and #648fff (IBM design palette).
SPHERE_SHADE = True            # lit, solid-looking sphere
SPHERE_BASE_COLOUR = (1.00, 0.867, 0.867)  # Qiskit #FFDDDD
SPHERE_ALPHA = 0.22            # 0 = invisible, 1 = opaque (hides the arrow)
SPHERE_AMBIENT = 0.66          # brightness of the unlit side
LIGHT_DIRECTION = (-0.55, -0.65, 0.52)    # where the light comes from
SPHERE_RESOLUTION = 24         # facets around the equator.  This is by far
                               # the largest cost of a redraw on this machine:
                               # 40 -> ~300 ms, 24 -> ~195 ms, and turning
                               # SPHERE_SHADE off entirely -> ~125 ms.  Raise
                               # it if the lab PCs are quick, lower it (or set
                               # SPHERE_SHADE = False) if dragging feels heavy.

# Grid lines run at exactly the slider step, so every click of a slider
# lands the arrow tip on an intersection.
ANGLE_STEP = math.pi / 8       # slider increment and grid spacing
SNAP_BY_DEFAULT = False        # start with fine control; tick the box to snap
FINE_STEP = 0.01               # step used when snapping is switched off

SPHERE_COLOUR = "gray"         # meridians and parallels (Qiskit frame colour)
GRID_WIDTH = 0.65
GRID_ALPHA = 0.45              # Qiskit uses 0.2; kept higher so the pi/8 grid
                               # stays followable, which is why it is here
EQUATOR_COLOUR = "#555555"
EQUATOR_WIDTH = 1.7
ARROW_COLOUR = "#dc267f"       # Qiskit vector_color[0]
ARROW_COLOUR_B = "#648fff"     # Qiskit vector_color[1]
LABEL_COLOUR = "black"        # Qiskit font_color
STATE_LABEL_SIZE = 17                # |0>, |1>, |+>, |->, |+i>, |-i>
STATE_LABEL_WEIGHT = "bold"          # "bold" or "normal"
STATE_LABEL_OFFSET = 1.40            # how far the labels sit from the centre;
                                     # raise it if a larger font crowds the
                                     # sphere, lower it to bring them in

ARROW_WIDTH = 3.5
FONT_SIZE = 12
TITLE_SIZE = 14
READOUT_SIZE = 12
# ======================================================================


# ======================================================================
#  Quantum mechanics - plain numpy, no external library
# ======================================================================
SQ2 = 1.0 / math.sqrt(2.0)

GATES_1Q = {
    "I": np.eye(2, dtype=complex),
    "X": np.array([[0, 1], [1, 0]], dtype=complex),
    "Y": np.array([[0, -1j], [1j, 0]], dtype=complex),
    "Z": np.array([[1, 0], [0, -1]], dtype=complex),
    "H": np.array([[1, 1], [1, -1]], dtype=complex) * SQ2,
    "S": np.array([[1, 0], [0, 1j]], dtype=complex),
    "T": np.array([[1, 0], [0, np.exp(1j * math.pi / 4)]], dtype=complex),
}
# Only the gates the lab manual covers are offered.  S and T remain defined
# in GATES_1Q above, so adding them back is a matter of listing them here.
GATE_ORDER = ["I", "X", "Y", "Z", "H"]

# Two-qubit gates in the textbook basis order |00>, |01>, |10>, |11>
CNOT = np.array([[1, 0, 0, 0],
                 [0, 1, 0, 0],
                 [0, 0, 0, 1],
                 [0, 0, 1, 0]], dtype=complex)
SWAP = np.array([[1, 0, 0, 0],
                 [0, 0, 1, 0],
                 [0, 1, 0, 0],
                 [0, 0, 0, 1]], dtype=complex)
CZ = np.diag([1, 1, 1, -1]).astype(complex)
# CZ is defined above but not offered; add "CZ": CZ here to bring it back.
GATES_2Q = {"Identity": np.eye(4, dtype=complex),
            "CNOT": CNOT, "SWAP": SWAP}


def state_from_angles(theta: float, phi: float) -> np.ndarray:
    """|psi> = cos(theta/2)|0> + e^{i phi} sin(theta/2)|1>."""
    return np.array([math.cos(theta / 2.0),
                     np.exp(1j * phi) * math.sin(theta / 2.0)], dtype=complex)


def normalise(v: np.ndarray):
    n = np.linalg.norm(v)
    return (v / n, n) if n > 1e-12 else (None, 0.0)


def spherical_angles(vec):
    """(theta, phi) of a Bloch vector, or (None, None) if it has no direction."""
    x, y, z = vec
    r = math.sqrt(x * x + y * y + z * z)
    if r < 1e-9:
        return None, None
    theta = math.acos(max(-1.0, min(1.0, z / r)))
    phi = math.atan2(y, x) % (2 * math.pi)
    return theta, phi


def bloch_vector(rho: np.ndarray):
    """Bloch components of a 2x2 density matrix: r_i = Tr(rho sigma_i)."""
    x = 2.0 * np.real(rho[0, 1])
    y = -2.0 * np.imag(rho[0, 1])
    z = np.real(rho[0, 0] - rho[1, 1])
    return float(x), float(y), float(z)


def bloch_from_pure(state: np.ndarray):
    a, b = state[0], state[1]
    return (float(2 * np.real(np.conj(a) * b)),
            float(2 * np.imag(np.conj(a) * b)),
            float(abs(a) ** 2 - abs(b) ** 2))


def reduced_density_matrices(psi4: np.ndarray):
    """Reduced rho for each qubit of a two-qubit pure state."""
    M = psi4.reshape(2, 2)          # rows = qubit 0, columns = qubit 1
    rho_a = M @ M.conj().T                      # (rho_A)_aa' = sum_b M_ab M*_a'b
    rho_b = M.T @ M.conj()                      # (rho_B)_bb' = sum_a M_ab M*_ab'
    # Note: M.conj().T @ M is the TRANSPOSE of rho_b.  For a Hermitian matrix
    # the transpose is the complex conjugate, which silently flips the sign of
    # Im(rho_01) and therefore the y-component of qubit 1's Bloch vector.  That
    # is invisible for real amplitudes and wrong for imaginary ones.
    return rho_a, rho_b


def concurrence(psi4: np.ndarray) -> float:
    """Entanglement measure for a two-qubit pure state: 0 = product, 1 = Bell."""
    a00, a01, a10, a11 = psi4
    return float(min(1.0, 2.0 * abs(a00 * a11 - a01 * a10)))


def basis_labels(n: int, tex: bool = False):
    if n == 2:
        order = ["0", "1"]
    else:
        order = ["00", "01", "10", "11"]
        if QISKIT_ORDERING:
            order = [s[::-1] for s in order]
    if tex:
        return [r"|%s\rangle" % s for s in order]
    return [f"|{s}>" for s in order]


def _tex_coeff(amp):
    """Amplitude as a LaTeX fragment, with a leading + or - sign."""
    re, im = float(np.real(amp)), float(np.imag(amp))
    if abs(im) < 5e-3:
        return ("+" if re >= 0 else "-") + f"{abs(re):.2f}"
    if abs(re) < 5e-3:
        return ("+" if im >= 0 else "-") + f"{abs(im):.2f}i"
    return "+" + f"({re:.2f}{im:+.2f}i)"


def format_state_tex(state: np.ndarray) -> str:
    """The state as a mathtext string, e.g.  0.71|0>+0.71|1>  in LaTeX form."""
    labels = basis_labels(len(state), tex=True)
    terms = []
    for amp, label in zip(state, labels):
        if abs(amp) < 5e-3:
            continue
        terms.append(_tex_coeff(amp) + label)
    if not terms:
        return "0"
    out = r"\,".join(terms)
    return out[1:] if out.startswith("+") else out


def probabilities_tex(state: np.ndarray) -> str:
    labels = basis_labels(len(state), tex=True)
    return r"\qquad ".join(r"P(%s)=%.3f" % (l, abs(a) ** 2)
                           for l, a in zip(labels, state))


def format_state(state: np.ndarray) -> str:
    labels = basis_labels(len(state))
    terms = []
    for amp, label in zip(state, labels):
        if abs(amp) < 5e-3:
            continue
        re, im = float(np.real(amp)), float(np.imag(amp))
        if abs(im) < 5e-3:
            coeff = f"{re:+.2f}"
        elif abs(re) < 5e-3:
            coeff = f"{im:+.2f}i"
        else:
            coeff = f"({re:.2f}{im:+.2f}i)"
        terms.append(f"{coeff}{label}")
    return "  ".join(terms) if terms else "0"


def probabilities(state: np.ndarray) -> str:
    labels = basis_labels(len(state))
    return "   ".join(f"P({l}) = {abs(a) ** 2:.3f}"
                      for l, a in zip(labels, state))


# ======================================================================
#  Bloch sphere drawing
# ======================================================================
def _shaded_facecolors(xs, ys, zs):
    """Per-facet Lambert shading, so the sphere reads as a solid body."""
    light = np.array(LIGHT_DIRECTION, dtype=float)
    light /= np.linalg.norm(light)
    # On the unit sphere the outward normal is the point itself.
    intensity = xs * light[0] + ys * light[1] + zs * light[2]
    intensity = np.clip(intensity, 0.0, 1.0)
    shade = SPHERE_AMBIENT + (1.0 - SPHERE_AMBIENT) * intensity

    rgba = np.zeros(xs.shape + (4,))
    for c in range(3):
        rgba[..., c] = np.clip(SPHERE_BASE_COLOUR[c] * shade, 0.0, 1.0)
    rgba[..., 3] = SPHERE_ALPHA
    return rgba


def draw_sphere(ax, title=""):
    ax.clear()

    if SPHERE_SHADE:
        nu = max(12, int(SPHERE_RESOLUTION))
        nv = max(8, nu // 2)
        u = np.linspace(0, 2 * np.pi, nu + 1)
        v = np.linspace(0, np.pi, nv + 1)
        sx = np.outer(np.cos(u), np.sin(v))
        sy = np.outer(np.sin(u), np.sin(v))
        sz = np.outer(np.ones_like(u), np.cos(v))
        ax.plot_surface(sx, sy, sz, facecolors=_shaded_facecolors(sx, sy, sz),
                        rstride=1, cstride=1, linewidth=0, antialiased=False,
                        shade=False, zorder=0)

    # Meridians every ANGLE_STEP in phi, parallels every ANGLE_STEP in theta.
    n_merid = max(4, int(round(2 * np.pi / ANGLE_STEP)))
    n_par = max(2, int(round(np.pi / ANGLE_STEP)))

    # All meridians go into ONE line artist separated by NaN, and likewise
    # all parallels.  Each 3D artist is re-projected on every redraw, so 2
    # artists instead of 23 is worth far more than reducing the point count.
    def _joined(segments):
        xs, ys, zs = [], [], []
        for sx, sy, sz in segments:
            xs.extend(sx); xs.append(np.nan)
            ys.extend(sy); ys.append(np.nan)
            zs.extend(sz); zs.append(np.nan)
        return np.array(xs), np.array(ys), np.array(zs)

    tt = np.linspace(0, np.pi, 60)
    merids = []
    for k in range(n_merid):
        ph = k * 2 * np.pi / n_merid
        merids.append((np.sin(tt) * np.cos(ph), np.sin(tt) * np.sin(ph),
                       np.cos(tt)))

    pp = np.linspace(0, 2 * np.pi, 90)
    pars, equator_line = [], None
    for k in range(1, n_par):
        th = k * np.pi / n_par
        seg = (np.sin(th) * np.cos(pp), np.sin(th) * np.sin(pp),
               np.full_like(pp, np.cos(th)))
        if abs(th - np.pi / 2) < 1e-9:
            equator_line = seg
        else:
            pars.append(seg)

    gx, gy, gz = _joined(merids + pars)
    ax.plot(gx, gy, gz, color=SPHERE_COLOUR, lw=GRID_WIDTH, alpha=GRID_ALPHA)
    if equator_line is not None:
        ax.plot(*equator_line, color=EQUATOR_COLOUR, lw=EQUATOR_WIDTH)

    for vec in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
        ax.plot([-1.08 * vec[0], 1.08 * vec[0]],
                [-1.08 * vec[1], 1.08 * vec[1]],
                [-1.08 * vec[2], 1.08 * vec[2]],
                color="0.55", lw=0.7)

    kw = dict(color=LABEL_COLOUR, fontsize=STATE_LABEL_SIZE,
              fontweight=STATE_LABEL_WEIGHT, ha="center", va="center")
    d = STATE_LABEL_OFFSET
    ax.text(0, 0, d, r"$|0\rangle$", **kw)
    ax.text(0, 0, -d, r"$|1\rangle$", **kw)
    ax.text(d, 0, 0, r"$|+\rangle$", **kw)
    ax.text(-d, 0, 0, r"$|-\rangle$", **kw)
    ax.text(0, d, 0, r"$|{+}i\rangle$", **kw)
    ax.text(0, -d, 0, r"$|{-}i\rangle$", **kw)

    ax.set_xlim(-1.1, 1.1)
    ax.set_ylim(-1.1, 1.1)
    ax.set_zlim(-1.1, 1.1)
    try:
        ax.set_box_aspect([1, 1, 1])
    except Exception:
        pass
    ax.set_axis_off()
    if title:
        ax.set_title(title, fontsize=TITLE_SIZE, pad=2)


def draw_arrow(ax, vec, colour=ARROW_COLOUR):
    """Draw the state vector and return the artists, so the next update can
    remove just these instead of clearing and rebuilding the whole sphere."""
    x, y, z = vec
    r = math.sqrt(x * x + y * y + z * z)
    if r < 1e-3:
        return [ax.text(0, 0, 0, "  maximally\n  entangled\n  (no arrow)",
                        color=colour, fontsize=FONT_SIZE - 2, ha="center")]
    q = ax.quiver(0, 0, 0, x, y, z, color=colour, linewidth=ARROW_WIDTH,
                  arrow_length_ratio=0.14)
    d = ax.scatter([x], [y], [z], color=colour, s=34, depthshade=False)
    return [q, d]


# ======================================================================
#  Application
# ======================================================================
MODES = ["1. Bloch sphere", "2. Single-qubit gates",
         "3. Arbitrary state", "4. Two qubits"]

# ----------------------------------------------------------------------
#  Layout of the control column, in figure fractions.
#  Every block is listed here so the vertical gaps can be checked at a
#  glance.  A widget's own axes must never overlap another block: matplotlib
#  will happily stack them, and the labels then print on top of each other.
#  NOTE: ax.set_title() on a widget axes is wiped when the widget is built,
#  so headings are figure-level texts placed by _text().
# ----------------------------------------------------------------------
CX0, CX1 = 0.665, 0.975        # left and right edge of the control column

L_MODE_HEAD = 0.940            # "Choose the demonstration"
L_MODE = (CX0, 0.720, CX1 - CX0, 0.205)

L_STATE_HEAD = 0.678           # "Set the state"
L_THETA = (0.705, 0.620, 0.245, 0.028)
L_PHI = (0.705, 0.570, 0.245, 0.028)
L_SNAP = (0.700, 0.498, 0.250, 0.046)

L_GATES_HEAD = 0.452           # "Gate (one at a time)"
L_GATES = (CX0, 0.145, 0.170, 0.295)

L_AMP_HEAD = 0.660             # arbitrary-state / two-qubit heading
L_BOX1 = [0.775, 0.575, 0.110, 0.038]      # first box; rows step by L_ROW
L_ROW = 0.065

L_2Q_ROW0 = 0.585
L_2Q_STEP = 0.053
L_2Q_RE = [0.762, 0.086, 0.038]            # x, width, height
L_2Q_IM = [0.893, 0.082, 0.038]
L_GATE2_HEAD = 0.372
L_GATE2 = (CX0, 0.185, 0.150, 0.178)
L_BELL = (0.845, 0.278, 0.125, 0.046)
L_PROD = (0.845, 0.212, 0.125, 0.046)


class QuantumLab:
    def __init__(self):
        plt.rcParams.update({
            "font.size": FONT_SIZE,
            "axes.titlesize": TITLE_SIZE,
        })
        self.fig = plt.figure(figsize=WINDOW_INCHES)
        try:
            self.fig.canvas.manager.set_window_title(
                "Qubit, Bloch Sphere and Quantum Gates")
        except Exception:
            pass

        self.dyn_axes = []      # control axes rebuilt on every mode change
        self.dyn_texts = []     # static labels belonging to the current mode
        self.arrows = []        # state-vector artists, replaced every  update
        self.widgets = {}
        self.sphere_axes = []

        self.fig.text(0.02, 0.955, "Qubit, Bloch Sphere and Quantum Gates",
                      fontsize=TITLE_SIZE + 3, weight="bold")

        # Mathtext rather than plain ASCII, so kets and Greek letters are set
        # properly.  Monospace is dropped: it does not apply inside $...$.
        self.readout = self.fig.text(0.02, 0.052, "", fontsize=READOUT_SIZE,
                                     va="bottom", linespacing=1.7)

        self.fig.text(CX0, L_MODE_HEAD, "Choose the demonstration",
                      fontsize=FONT_SIZE, weight="bold")
        ax_mode = self.fig.add_axes(L_MODE)
        self.mode_radio = RadioButtons(ax_mode, MODES, active=0)
        for lab in self.mode_radio.labels:
            lab.set_fontsize(FONT_SIZE)
        self.mode_radio.on_clicked(self._on_mode)

        self.mode = MODES[0]
        self._build()

    # -- helpers --------------------------------------------------------
    def _ax(self, rect, **kw):
        a = self.fig.add_axes(rect, **kw)
        self.dyn_axes.append(a)
        return a

    def _text(self, x, y, s, **kw):
        t = self.fig.text(x, y, s, **kw)
        self.dyn_texts.append(t)
        return t

    @staticmethod
    def _release_widget(w):
        """Fully detach a widget before its axes is destroyed.

        Two things matter here.  TextBox._keypress does not check which axes
        the event is in, so a box that still holds keyboard capture keeps
        swallowing every keystroke after it has been deleted - which makes the
        visible boxes look unresponsive.  And every widget stays subscribed to
        the canvas until it is disconnected.
        """
        if isinstance(w, TextBox) and getattr(w, "capturekeystrokes", False):
            stop = getattr(w, "_on_stop_typing", None)
            w.capturekeystrokes = False
            w._on_stop_typing = None
            if stop is not None:
                try:
                    stop()          # restores the key bindings it disabled
                except Exception:
                    pass
        try:
            w.disconnect_events()
        except Exception:
            pass

    def _release_all_widgets(self):
        for w in list(self.widgets.values()):
            if isinstance(w, dict):
                for v in w.values():
                    self._release_widget(v)
            else:
                self._release_widget(w)

    def _clear_dynamic(self):
        self._release_all_widgets()
        for a in self.dyn_axes + self.sphere_axes:
            try:
                self.fig.delaxes(a)
            except Exception:
                pass
        for t in self.dyn_texts:
            try:
                t.remove()
            except Exception:
                pass
        self.dyn_axes = []
        self.dyn_texts = []
        self.sphere_axes = []
        self.widgets = {}

    def _clear_arrows(self):
        for a in self.arrows:
            try:
                a.remove()
            except Exception:
                pass
        self.arrows = []

    def _spheres(self, n):
        self._clear_arrows()
        self.sphere_axes = []
        if n == 1:
            self.sphere_axes.append(
                self.fig.add_axes((0.02, 0.17, 0.60, 0.75), projection="3d"))
        else:
            self.sphere_axes.append(
                self.fig.add_axes((0.00, 0.175, 0.34, 0.71), projection="3d"))
            self.sphere_axes.append(
                self.fig.add_axes((0.31, 0.175, 0.34, 0.71), projection="3d"))

    # -- mode switching -------------------------------------------------
    def _on_mode(self, label):
        self.mode = label
        self._build()
        # A full draw, not draw_idle: deleted widget axes can otherwise leave
        # their last painted pixels behind on some Windows backends, which
        # shows up as a stray tick mark from the check box of the previous mode.
        # A full draw, not draw_idle: deleted widget axes can otherwise leave
        # their last painted pixels behind on some Windows backends.
        # flush_events() is deliberately NOT called here - it re-enters the GUI
        # event loop from inside an event callback, which can drop clicks.
        self.fig.canvas.draw()

    def _build(self):
        self._clear_dynamic()
        n = 2 if self.mode.startswith("4") else 1
        self._spheres(n)
        for ax in self.sphere_axes:      # painted once per mode, not per update
            draw_sphere(ax)

        if self.mode.startswith("1"):
            self._build_bloch()
        elif self.mode.startswith("2"):
            self._build_gates()
        elif self.mode.startswith("3"):
            self._build_arbitrary()
        else:
            self._build_two()

    # -- shared angle controls ------------------------------------------
    def _build_angle_sliders(self):
        """theta and phi sliders, plus a snap-to-ANGLE_STEP toggle.

        With snapping on, each click or drag moves the angle by exactly
        ANGLE_STEP, which is also the spacing of the grid on the sphere, so
        the arrow tip always lands on a grid intersection.
        """
        step = ANGLE_STEP if SNAP_BY_DEFAULT else FINE_STEP
        self._text(CX0, L_STATE_HEAD, "Set the state", fontsize=FONT_SIZE,
                   weight="bold")
        a1 = self._ax(L_THETA)
        a2 = self._ax(L_PHI)
        th = Slider(a1, r"$\theta$", 0.0, math.pi, valinit=0.0,
                    valstep=step, valfmt="%.3f")
        ph = Slider(a2, r"$\varphi$", 0.0, 2 * math.pi, valinit=0.0,
                    valstep=step, valfmt="%.3f")

        a3 = self._ax(L_SNAP)
        snap = CheckButtons(a3, [r"snap to $\pi/8$"], [SNAP_BY_DEFAULT])
        for lab in snap.labels:
            lab.set_fontsize(FONT_SIZE - 1)

        def on_snap(_label):
            on = snap.get_status()[0]
            new = ANGLE_STEP if on else FINE_STEP
            for w in (th, ph):
                w.valstep = new
                if on:
                    w.set_val(round(w.val / ANGLE_STEP) * ANGLE_STEP)
            self._update()

        snap.on_clicked(on_snap)
        self.widgets.update(theta=th, phi=ph, snap=snap)
        th.on_changed(lambda _v: self._update())
        ph.on_changed(lambda _v: self._update())

    def _label_angles(self):
        """Show slider values as multiples of pi, which is how they are read."""
        for key in ("theta", "phi"):
            w = self.widgets.get(key)
            if w is not None:
                w.valtext.set_text(f"{w.val / math.pi:.3f}" + r"$\pi$")

    # -- mode 1 ---------------------------------------------------------
    def _build_bloch(self):
        self._build_angle_sliders()
        self._update()

    # -- mode 2 ---------------------------------------------------------
    def _build_gates(self):
        self._build_angle_sliders()
        th, ph = self.widgets["theta"], self.widgets["phi"]
        self._text(CX0, L_GATES_HEAD, "Gate  (one at a time)",
                   fontsize=FONT_SIZE, weight="bold")
        ac = self._ax(L_GATES)
        # A single gate acting on the state prepared by theta and phi.
        # Radio buttons, not check boxes: sequences of gates are a separate
        # topic and are deliberately not offered here.
        rad = RadioButtons(ac, GATE_ORDER, active=GATE_ORDER.index("I"))
        for lab in rad.labels:
            lab.set_fontsize(FONT_SIZE)
        self.widgets.update(gates=rad)
        rad.on_clicked(lambda _l: self._update())
        self._update()

    # -- mode 3 ---------------------------------------------------------
    def _build_arbitrary(self):
        self._text(CX0, L_AMP_HEAD,
                   r"$\alpha|0\rangle + \beta|1\rangle$  (auto-normalised)",
                   fontsize=FONT_SIZE, weight="bold")
        boxes = {}
        specs = [("Re a", "1.0"), ("Im a", "0.0"),
                 ("Re b", "0.0"), ("Im b", "0.0")]
        labels = [r"Re $\alpha$", r"Im $\alpha$", r"Re $\beta$", r"Im $\beta$"]
        for i, ((key, init), lab) in enumerate(zip(specs, labels)):
            ax = self._ax((L_BOX1[0], L_BOX1[1] - i * L_ROW,
                           L_BOX1[2], L_BOX1[3]))
            tb = TextBox(ax, lab + "  ", initial=init)
            tb.on_submit(lambda _t: self._update())
            boxes[key] = tb
        self.widgets["boxes"] = boxes
        self._update()

    # -- mode 4 ---------------------------------------------------------
    def _build_two(self):
        labels = basis_labels(4)
        self._text(CX0, L_AMP_HEAD, "Amplitudes (auto-normalised)",
                   fontsize=FONT_SIZE, weight="bold")
        boxes = {}
        for i, lab in enumerate(labels):
            y = L_2Q_ROW0 - i * L_2Q_STEP
            axr = self._ax((L_2Q_RE[0], y, L_2Q_RE[1], L_2Q_RE[2]))
            axi = self._ax((L_2Q_IM[0], y, L_2Q_IM[1], L_2Q_IM[2]))
            init_r = "1.0" if i == 0 else "0.0"
            boxes[f"r{i}"] = TextBox(axr, f"Re {lab}  ", initial=init_r)
            boxes[f"i{i}"] = TextBox(axi, "Im  ", initial="0.0")
            boxes[f"r{i}"].on_submit(lambda _t: self._update())
            boxes[f"i{i}"].on_submit(lambda _t: self._update())

        self._text(CX0, L_GATE2_HEAD, "Two-qubit gate", fontsize=FONT_SIZE,
                   weight="bold")
        ag = self._ax(L_GATE2)
        rad = RadioButtons(ag, list(GATES_2Q.keys()), active=0)
        for lab in rad.labels:
            lab.set_fontsize(FONT_SIZE - 1)
        rad.on_clicked(lambda _l: self._update())

        ab = self._ax(L_BELL)
        bell = Button(ab, "Bell state")
        ab2 = self._ax(L_PROD)
        prod = Button(ab2, "Product |00>")

        def set_amps(vals):
            for i, (re, im) in enumerate(vals):
                boxes[f"r{i}"].set_val(re)
                boxes[f"i{i}"].set_val(im)
            self._update()

        bell.on_clicked(lambda _e: set_amps(
            [("1.0", "0.0"), ("0.0", "0.0"), ("0.0", "0.0"), ("1.0", "0.0")]))
        prod.on_clicked(lambda _e: set_amps(
            [("1.0", "0.0"), ("0.0", "0.0"), ("0.0", "0.0"), ("0.0", "0.0")]))

        self.widgets.update(boxes=boxes, gate=rad, bell=bell, prod=prod)
        self._update()

    # -- redraw ---------------------------------------------------------
    @staticmethod
    def _num(textbox):
        try:
            return float(textbox.text)
        except (TypeError, ValueError):
            return 0.0

    def _update(self):
        self._label_angles()
        if self.mode.startswith("4"):
            self._update_two()
        else:
            self._update_one()
        self.fig.canvas.draw_idle()

    def _update_one(self):
        note = ""
        if self.mode.startswith("3"):
            b = self.widgets["boxes"]
            raw = np.array([complex(self._num(b["Re a"]), self._num(b["Im a"])),
                            complex(self._num(b["Re b"]), self._num(b["Im b"]))])
            state, n = normalise(raw)
            if state is None:
                self.readout.set_text(
                    "Both amplitudes are zero - enter a non-zero value.")
                self._clear_arrows()
                return
            note = f"   (input norm {n:.3f}, normalised)"
            title = "Arbitrary qubit state"
        else:
            th = self.widgets["theta"].val
            ph = self.widgets["phi"].val
            state = state_from_angles(th, ph)
            title = "Qubit state"
            if self.mode.startswith("2"):
                g = self.widgets["gates"].value_selected
                state = GATES_1Q[g] @ state
                title = ("No gate applied (identity)" if g == "I"
                         else f"Gate applied:  {g}")
                note = (r"$\qquad\theta = %.3f\pi,\ \varphi = %.3f\pi$"
                        % (th / math.pi, ph / math.pi))
            else:
                note = (r"$\qquad\theta = %.3f\pi,\ \varphi = %.3f\pi$"
                        % (th / math.pi, ph / math.pi))

        x, y, z = bloch_from_pure(state)
        ax = self.sphere_axes[0]
        self._clear_arrows()
        ax.set_title(title, fontsize=TITLE_SIZE, pad=2)
        self.arrows = draw_arrow(ax, (x, y, z))

        # Modes 1 and 2 already quote theta and phi from the sliders, so the
        # angles are only added here for the arbitrary-state page.
        th_s, ph_s = spherical_angles((x, y, z))
        ang = ("" if (th_s is None or not self.mode.startswith("3")) else
               r"$\qquad\theta = %.3f\pi \qquad \varphi = %.3f\pi$"
               % (th_s / math.pi, ph_s / math.pi))
        self.readout.set_text(
            r"$|\psi\rangle = " + format_state_tex(state) + "$" + note + "\n"
            + r"$\mathrm{Bloch\ vector:}\ x = %+.3f \quad y = %+.3f"
              r" \quad z = %+.3f \quad |r| = %.3f$"
              % (x, y, z, math.sqrt(x * x + y * y + z * z)) + ang + "\n"
            + "$" + probabilities_tex(state) + "$")

    def _update_two(self):
        b = self.widgets["boxes"]
        raw = np.array([complex(self._num(b[f"r{i}"]), self._num(b[f"i{i}"]))
                        for i in range(4)])
        state, n = normalise(raw)
        if state is None:
            self.readout.set_text(
                "All four amplitudes are zero - enter a non-zero value.")
            self._clear_arrows()
            return

        gate_name = self.widgets["gate"].value_selected
        state = GATES_2Q[gate_name] @ state

        rho_a, rho_b = reduced_density_matrices(state)
        C = concurrence(state)

        self._clear_arrows()
        for i, (ax, rho, col) in enumerate(zip(
                self.sphere_axes, (rho_a, rho_b),
                (ARROW_COLOUR, ARROW_COLOUR_B))):
            vec = bloch_vector(rho)
            r = math.sqrt(sum(v * v for v in vec))
            th, ph = spherical_angles(vec)
            if th is None:
                angles = "direction undefined (maximally mixed)"
            else:
                angles = (r"$\theta$ = " + f"{th / math.pi:.3f}" + r"$\pi$"
                          + "    " + r"$\varphi$ = " + f"{ph / math.pi:.3f}"
                          + r"$\pi$")
            ax.set_title(f"Qubit {i}      |r| = {r:.3f}\n{angles}",
                         fontsize=TITLE_SIZE, pad=4)
            self.arrows += draw_arrow(ax, vec, col)

        if C < 0.01:
            verdict = "product state - each qubit has its own definite state"
        elif C > 0.99:
            verdict = "maximally entangled - neither qubit has a state alone"
        else:
            verdict = "partially entangled"

        self.readout.set_text(
            f"Gate: {gate_name}      "
            + r"$|\Psi\rangle = " + format_state_tex(state) + "$"
            + f"   (input norm {n:.3f}, normalised)\n"
            + "$" + probabilities_tex(state) + "$\n"
            + r"$\mathrm{Concurrence}\ C = %.3f$" % C + f"   \u2192  {verdict}")

    # -- run ------------------------------------------------------------
    def show(self):
        if START_MAXIMISED:
            try:
                self.fig.canvas.manager.window.state("zoomed")
            except Exception:
                try:
                    self.fig.canvas.manager.window.showMaximized()
                except Exception:
                    pass
        plt.show()


def main():
    QuantumLab().show()


def _startup_check():
    print("  Qubit / Bloch Sphere Laboratory")
    print(f"  python      : {sys.version.split()[0]}")
    print(f"  numpy       : {np.__version__}")
    print(f"  matplotlib  : {matplotlib.__version__}")
    print(f"  backend     : {matplotlib.get_backend()}")
    if not _BACKEND_OK or matplotlib.get_backend().lower() in ("agg", "pdf",
                                                              "svg", "ps"):
        print()
        print("  *** No interactive plotting backend is available.        ***")
        print("  *** Install tk support with:                             ***")
        print("  ***     conda install -c conda-forge tk matplotlib -y    ***")
        return False
    print("  Opening the laboratory window...")
    print()
    return True


if __name__ == "__main__":
    try:
        if not _startup_check():
            input("  Press Enter to close. ")
            sys.exit(1)
        main()
    except Exception:
        print()
        print("  The program could not start.  Details:")
        print()
        traceback.print_exc()
        print()
        input("  Press Enter to close. ")
        sys.exit(1)
