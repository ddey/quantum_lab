# Qubit, Bloch Sphere and Quantum Gates

A standalone desktop application for the quantum computing experiments in
**BAPHY105**. It opens one window with a Bloch sphere and a set of controls;
students set states, apply gates, and read the results off the screen.

There is no code visible anywhere in the interface and nothing a student can
edit by accident, which is the point: it replaces a Jupyter notebook whose
source sat open in front of the class.

---

## Files

| File | Purpose |
|---|---|
| `quantum_lab.py` | The whole application. Physics and interface in one file. |
| `Run_Quantum_Lab.bat` | Windows launcher. This is what the Desktop shortcut points at. |
| `quantum_lab.ico` | Icon for the Desktop shortcut. |
| `make_quantum_icon.py` | Regenerates the icon if you want different colours. |

Only the first two are needed to run the experiment.

---

## Requirements

**NumPy and Matplotlib. Nothing else.**

No Qiskit, no Jupyter, no ipywidgets, no browser, no network. Both libraries
ship with Anaconda, so a standard lab install needs no extra setup. Qiskit was
dropped deliberately: the gates are 2×2 and 4×4 matrices and the Bloch vector
is three traces, so nothing needed it, and Qiskit's API changes often enough to
break a notebook between semesters.

---

## Running it

Double-click the **Qubit and Bloch Sphere** shortcut on the Desktop, or the
`Run_Quantum_Lab.bat` file directly.

A console window opens first and prints the Python, NumPy and Matplotlib
versions, then the application window appears. Leave the console open while
working; closing it stops the program. If anything goes wrong, the error stays
on screen in that console rather than vanishing.

From a prompt, equivalently:

```
cd /d C:\PhysicsLab\QuantumLab
python quantum_lab.py
```

---

## The four sections

Chosen with the radio buttons at the top right.

**1. Bloch sphere.** Set θ and φ with the sliders and watch the state vector
move. The state, its Bloch components, and the measurement probabilities are
printed at the bottom.

**2. Single-qubit gates.** Prepare a state with θ and φ, then apply **one** gate
to it — I, X, Y, Z or H. Gates are not chained; sequences are a separate topic
and are deliberately not offered here.

**3. Arbitrary state.** Type α and β directly, real and imaginary parts. The
state is normalised automatically, and θ and φ are reported back — which is the
"back calculate (θ, φ)" step in Part B of the manual.

**4. Two qubits.** Type the four amplitudes, apply Identity, CNOT or SWAP. Each
qubit is drawn as its own Bloch sphere from its reduced density matrix, with
|r|, θ and φ printed above it. The concurrence C is shown with a plain-language
verdict. There are preset buttons for a Bell state and a product state.

Entanglement is visible rather than asserted: for a product state each arrow
reaches the surface (|r| = 1), and for a Bell state both arrows vanish
(|r| = 0) because neither qubit has a state of its own. In between,
|r| = √(1 − C²).

### snap to π/8

Both angle sliders have a **snap to π/8** box. Off by default, so the sliders
give fine control. Tick it and each step moves the angle by exactly π/8 — which
is also the spacing of the grid drawn on the sphere, so the arrow tip lands on a
grid intersection every time. All six cardinal states are reachable in whole
steps.

---

## Qubit ordering

**Textbook convention throughout: in |q₀q₁⟩ the leftmost symbol is qubit 0, and
CNOT's control is qubit 0. So CNOT|10⟩ = |11⟩.**

This matches the CNOT matrix printed in the lab manual. Qiskit uses the opposite
(little-endian) order, where the rightmost symbol is qubit 0 and CNOT|01⟩ =
|11⟩. The physics is identical; only the labels differ. If anyone holds an
answer key produced by the old Qiskit notebook, its two-qubit rows will look
swapped.

Setting `QISKIT_ORDERING = True` switches the labels to match Qiskit.

---

## Adjusting the appearance

Everything worth changing is in the **settings block** at the top of
`quantum_lab.py`, above any logic. Change a number, save, relaunch.

| Setting | Effect |
|---|---|
| `WINDOW_INCHES`, `START_MAXIMISED` | Window size; opens full-screen by default |
| `SPHERE_SHADE`, `SPHERE_RESOLUTION` | Lit sphere on/off, and its smoothness |
| `SPHERE_BASE_COLOUR`, `SPHERE_ALPHA` | Sphere colour and translucency |
| `GRID_ALPHA`, `SPHERE_COLOUR` | How strongly the π/8 grid reads |
| `ARROW_COLOUR`, `ARROW_COLOUR_B` | State vectors for qubit 0 and qubit 1 |
| `STATE_LABEL_SIZE`, `STATE_LABEL_OFFSET` | The \|0⟩, \|1⟩, \|+⟩ … labels |
| `ANGLE_STEP`, `SNAP_BY_DEFAULT` | Slider increment and whether snapping starts on |
| `FONT_SIZE`, `TITLE_SIZE`, `READOUT_SIZE` | Text sizes |

Colours follow Qiskit's Bloch sphere defaults — sphere `#FFDDDD`, gray frame,
vectors `#dc267f` and `#648fff` — so the screen resembles the figures in the
manual. One deviation: Qiskit draws the frame at alpha 0.2, which would make the
π/8 grid too faint to follow the arrow tip against, so `GRID_ALPHA` is 0.45. Set
it to 0.2 for exact Qiskit.

**`SPHERE_RESOLUTION` is the main cost of a redraw.** Measured on a modest
machine: 40 → ~300 ms per slider step, 24 → ~195 ms, shading off → ~125 ms. It
ships at 24. Raise it if the lab PCs are quick and you want a smoother sphere;
lower it, or set `SPHERE_SHADE = False`, if dragging feels heavy on a projector.

### Restoring gates

Only the gates the manual covers are offered. The S, T and CZ matrices are still
defined in the file — to bring them back, add them to `GATE_ORDER` or
`GATES_2Q` respectively. One line each.

---

## Deploying to lab machines

Copy the folder to a fixed location, e.g. `C:\PhysicsLab\QuantumLab\`, then
create the shortcut:

1. Right-click `Run_Quantum_Lab.bat` → **Send to → Desktop (create shortcut)**
2. Right-click the shortcut → **Properties → Change Icon → Browse** → pick
   `quantum_lab.ico`
3. Rename it to *Qubit and Bloch Sphere*

The shortcut stores absolute paths, so make it on each machine rather than
copying it between them, and keep the `.ico` in the folder alongside the app.

To stop anyone editing the files from Explorer, remove write permission. From an
**Administrator** prompt:

```
icacls "C:\PhysicsLab\QuantumLab" /inheritance:r
icacls "C:\PhysicsLab\QuantumLab" /grant:r "Administrators:(OI)(CI)F"
icacls "C:\PhysicsLab\QuantumLab" /grant:r "Users:(OI)(CI)RX"
```

`Users:RX` is read and execute only: students can run it, and Windows refuses
any save. Note that `git pull` will also fail once this is applied — clone to a
staging folder as administrator and `robocopy /MIR /XD .git` into the locked
one.

If you fetched the files as a ZIP from GitHub, unblock them once before the
shortcut will run without a SmartScreen warning:

```powershell
Get-ChildItem -Path "C:\PhysicsLab\QuantumLab" -Recurse | Unblock-File
```

Be realistic about the ceiling: anyone with a Python prompt can eventually read
or replace anything the machine can execute. The combination above removes every
accidental and casual route, which is the actual problem.

---

## Troubleshooting

**The window flashes and disappears.** Read the console — it stays open on
error. The usual cause is Anaconda installed somewhere the launcher doesn't
look; open Anaconda Prompt, run `where python`, and set `PY` in the `.bat` to
that path.

**"No interactive plotting backend is available."** Matplotlib has no GUI
toolkit to draw into:

```
conda install -c conda-forge tk matplotlib -y
```

**Dragging a slider feels sluggish.** Lower `SPHERE_RESOLUTION`, or set
`SPHERE_SHADE = False`.

**A text box won't accept typing.** Fixed in the current version. If it ever
recurs, clicking on the sphere first releases the keyboard.

---

## Correctness

The physics is checked against known results rather than by eye: every gate
unitary; H|0⟩ = |+⟩; SH|0⟩ on the +y axis; CNOT|10⟩ = |11⟩; SWAP exchanging
|01⟩ and |10⟩; Bell reduced states maximally mixed; |r| = √(1 − C²) over 300
random states to 3×10⁻¹⁵; and both spheres in two-qubit mode agreeing with the
single-qubit Bloch vector across all 36 cardinal product states and 400 random
product states.

That last check exists because it caught a real bug: the reduced density matrix
for qubit 1 was returned transposed, which flipped the sign of its y-component.
It was invisible for real amplitudes and wrong for imaginary ones — |−i⟩ was
drawn at the |+i⟩ pole. Fixed; see the commit history.

---

*Written for the Engineering Physics laboratory, VIT Chennai.*
