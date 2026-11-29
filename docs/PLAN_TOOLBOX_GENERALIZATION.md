# Microwave Amplifier Design Toolbox Generalization - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform the microwave amplifier design toolkit into an interactive, general-purpose RF CAD toolbox capable of accepting arbitrary 2-port network inputs (via Touchstone `.s2p` or manual parameter entry), arbitrary design goals (gain, noise figure, stability, bandwidth), resistive stabilization of conditionally stable devices, bilateral operating/available gain circles, 8-topology L-section and microstrip physical synthesis (with substrate parameters $\varepsilon_r, h$), and $N$-stage cascaded amplifier optimization.

**Architecture:** A modular pure Python & NumPy architecture consisting of decoupled mathematical engines (`sfg_mason`, `stability`, `stabilization`, `circles`, `matching`, `microstrip`, `multistage`) driven by an abstract device model (`RFDevice`), verified by an extensive pytest suite against scikit-rf benchmarks, and exposed through a Streamlit Web App workbench.

**Tech Stack:** Python 3.13, NumPy, SciPy, Matplotlib, Streamlit, Pytest (scikit-rf exclusively for testing).

**Spec:** Course Capstone Project Topic 9 (Pozar 4th Ed, Ch. 2, 3, 4, 5, 10, 12, 13) and Gonzalez (2nd Ed).

---

## Global Constraints

- **Strict Zero External RF Library in `src/`:** Absolutely no `scikit-rf` or commercial RF imports inside `Project/src/`. All calculations must be 100% pure Python, NumPy, SciPy, and Matplotlib.
- **Strict TDD:** Every feature, formula, and edge case must have a unit test written and verified in RED phase before implementation.
- **Numerical Precision:** Maximum allowable relative error compared to analytical formulas and `scikit-rf` is $< 0.1\%$ ($< 10^{-4}$).
- **Workspace Scoping:** All code and tests remain strictly self-contained within `Project/`.

---

## Review Focus

1. **Conditionally Stable Devices ($K < 1$):** Proper detection, circle clipping at Smith chart boundary, and active resistive stabilization without divergent loops.
2. **Bilateral Networks ($S_{12} \neq 0$):** Correct mathematical derivation of operating gain circles $G_p(\Gamma_L)$ and available gain circles $G_a(\Gamma_S)$ when $S_{12}$ is significant.
3. **Complex Reference Impedances and Custom $Z_0$:** Correct normalization for non-$50\,\Omega$ systems ($75\,\Omega, 28\,\Omega$, etc.).
4. **Physical Microstrip Synthesis:** Accurate Wheeler and Hammerstad dispersion-free approximations for characteristic impedance $Z_0(\varepsilon_r, W/h)$ and effective dielectric constant $\varepsilon_{\text{eff}}$.
5. **General $N$-stage Friis Cascading:** Preventing division by zero when a stage has unity or negative available gain.

---

## Detailed Task Breakdown

### Task 1: Abstract Device Model & Manual Parameter Input Engine
- **Files:**
  - Create: `Project/src/core/device.py`
  - Create: `Project/tests/test_device_model.py`
  - Modify: `Project/src/io/s2p_parser.py`
- **Description:** Implement `RFDevice` dataclass that represents an arbitrary microwave transistor or 2-port network. It can be initialized from a parsed Touchstone file OR directly constructed from manual user inputs ($f, Z_0, S_{11}, S_{21}, S_{12}, S_{22}$ in MA, DB, or RI format, and optional noise parameters $F_{\min}, \Gamma_{\text{opt}}, r_n$). Support broadband interpolation of S-parameters and noise parameters to any arbitrary query frequency.
- [ ] Write failing test in `Project/tests/test_device_model.py` testing manual entry, format conversion, and frequency interpolation.
- [ ] Run test to verify RED state (`pytest Project/tests/test_device_model.py`).
- [ ] Implement `RFDevice` in `Project/src/core/device.py`.
- [ ] Run test to verify GREEN state.

### Task 2: Active Resistive Stabilization Engine (`stabilization.py`)
- **Files:**
  - Create: `Project/src/core/stabilization.py`
  - Create: `Project/tests/test_stabilization.py`
- **Description:** When a transistor has $K < 1$ or $\mu < 1$ (e.g., BFP420 at 2.4 GHz where $K = 0.942$), the toolbox must not fail or reject the device. Instead, it must offer 4 active resistive stabilization techniques:
  1. Series resistor at input gate/base ($R_{\text{series,in}}$).
  2. Shunt resistor at input gate/base ($R_{\text{shunt,in}}$).
  3. Series resistor at output drain/collector ($R_{\text{series,out}}$).
  4. Shunt resistor at output drain/collector ($R_{\text{shunt,out}}$).
  Algorithm calculates the exact minimal resistor value $R$ required to achieve a user-defined target $K \ge K_{\text{target}}$ (e.g. 1.05) and returns the modified, unconditionally stable S-matrix $S_{\text{stabilized}}$ with the resulting gain penalty $\Delta G$.
- [ ] Write failing test in `Project/tests/test_stabilization.py` asserting stabilization of BFP420 from $K=0.942$ to $K=1.10$.
- [ ] Run test to verify RED state.
- [ ] Implement `stabilization.py` with analytical formulas and numerical solver for exact resistor values.
- [ ] Run test to verify GREEN state.

### Task 3: Bilateral Gain Circles (Operating Gain $G_p$ & Available Gain $G_a$)
- **Files:**
  - Modify: `Project/src/core/circles.py`
  - Create: `Project/tests/test_bilateral_circles.py`
- **Description:** For devices where $S_{12} \neq 0$ and $U$ is non-negligible, unilateral approximation is insufficient. Implement:
  1. **Operating Power Gain Circles ($G_p$):** Loci of load reflection coefficients $\Gamma_L$ that yield constant operating gain $G_p = \frac{1}{1 - |\Gamma_{\text{in}}|^2} |S_{21}|^2 \frac{1 - |\Gamma_L|^2}{|1 - S_{22}\Gamma_L|^2}$.
     - Center: $C_p = \frac{g_p (S_{22} - \Delta S_{11}^*)^*}{1 + g_p (|S_{22}|^2 - |\Delta|^2)}$
     - Radius: $R_p = \frac{\sqrt{1 - 2 K g_p |S_{12}S_{21}| + g_p^2 |S_{12}S_{21}|^2}}{|1 + g_p (|S_{22}|^2 - |\Delta|^2)|}$
     where $g_p = G_p / |S_{21}|^2$.
  2. **Available Power Gain Circles ($G_a$):** Loci of source reflection coefficients $\Gamma_S$ yielding constant available gain $G_a$.
     - Center: $C_a = \frac{g_a (S_{11} - \Delta S_{22}^*)^*}{1 + g_a (|S_{11}|^2 - |\Delta|^2)}$
     - Radius: $R_a = \frac{\sqrt{1 - 2 K g_a |S_{12}S_{21}| + g_a^2 |S_{12}S_{21}|^2}}{|1 + g_a (|S_{11}|^2 - |\Delta|^2)|}$
     where $g_a = G_a / |S_{21}|^2$.
- [ ] Write failing test in `Project/tests/test_bilateral_circles.py` comparing analytical formulas against Gonzalez (Ch. 3) and numerical search.
- [ ] Run test to verify RED state.
- [ ] Implement `calculate_operating_gain_circles` and `calculate_available_gain_circles` in `src/core/circles.py`.
- [ ] Run test to verify GREEN state.

### Task 4: Complete Matching Synthesizer & Physical Microstrip Calculator
- **Files:**
  - Create: `Project/src/core/microstrip.py`
  - Modify: `Project/src/core/matching.py`
  - Create: `Project/tests/test_microstrip.py`
- **Description:**
  1. Expand `matching.py` to synthesize all 8 LC L-section topologies (low-pass, high-pass, series-first, shunt-first) with realistic component values ($L$ in nH, $C$ in pF), and Single-Stub matching (open/short, shunt/series).
  2. Implement `microstrip.py`: Converts electrical line parameters ($Z_0, \theta = \beta d$) to physical microstrip dimensions:
     - Inputs: Characteristic impedance $Z_0$, electrical length $\theta$ (or $d/\lambda$), operating frequency $f$, substrate relative permittivity $\varepsilon_r$, substrate height $h$ (mm), copper thickness $t$ (mm).
     - Outputs: Microstrip width $W$ (mm), effective dielectric constant $\varepsilon_{\text{eff}}$, guided wavelength $\lambda_g$ (mm), physical line length $L_{\text{phys}}$ (mm).
     - Standard Wheeler/Hammerstad equations (Pozar Ch. 3, Section 3.8).
- [ ] Write failing test in `Project/tests/test_microstrip.py` asserting $W/h$ and $\varepsilon_{\text{eff}}$ for $50\,\Omega$ lines on FR-4 ($\varepsilon_r=4.4, h=1.6\,\text{mm}$) and Rogers RO4003C ($\varepsilon_r=3.55, h=0.813\,\text{mm}$).
- [ ] Run test to verify RED state.
- [ ] Implement `microstrip.py`.
- [ ] Run test to verify GREEN state.

### Task 5: Arbitrary $N$-Stage Cascaded Amplifier Architecture
- **Files:**
  - Modify: `Project/src/core/multistage.py`
  - Create: `Project/tests/test_n_stage_cascade.py`
- **Description:** Generalize `multistage.py` from 2 stages to an arbitrary $N$-stage cascade:
  - Takes a list of $N$ stages (each with its $S$-matrix, noise parameters, and design target).
  - Computes exact total Friis noise figure:
    $$F_{\text{total}} = F_1 + \sum_{k=2}^N \frac{F_k - 1}{\prod_{i=1}^{k-1} G_{A,i}}$$
  - Computes total gain $G_{\text{total,dB}} = \sum_{k=1}^N G_{k,\text{dB}}$.
  - Synthesizes all $N-1$ interstage matching networks ($\Gamma_{\text{out}, k} \to \Gamma_{S, k+1}^*$).
  - Evaluates intermediate noise figure contributions and dynamic range.
- [ ] Write failing test in `Project/tests/test_n_stage_cascade.py` for 3-stage cascade (LNA + Driver + PA).
- [ ] Run test to verify RED state.
- [ ] Implement $N$-stage generalization in `src/core/multistage.py`.
- [ ] Run test to verify GREEN state.

### Task 6: Enhanced Interactive Streamlit Web CAD App (`app.py`)
- **Files:**
  - Modify: `Project/app.py`
- **Description:** Transform `app.py` into a full-featured Microwave Amplifier CAD Studio with 6 interactive workspaces:
  - **Workspace 1: Device Input & Specification:**
    - Radio toggle: "Upload .s2p File" vs "Manual Parameter Entry" vs "Presets".
    - Manual parameter inputs for $S_{11}, S_{21}, S_{12}, S_{22}$ (choice of Mag/Ang, dB/Ang, Re/Im), $Z_0$, $f$, $F_{\min}, \Gamma_{\text{opt}}, r_n$.
  - **Workspace 2: Stability & Active Stabilization:**
    - Live stability dashboard ($K, \Delta, \mu_1, \mu_2$).
    - If $K < 1$, 1-click active stabilization optimizer slider with live update of $S_{\text{stabilized}}$.
  - **Workspace 3: Gain & Noise Circle Interactive Designer:**
    - Dual Smith Chart (Source Plane & Load Plane).
    - Unilateral AND Bilateral ($G_p, G_a$) gain circles toggle.
    - Noise figure circles overlay.
    - Interactive slider / coordinate picker for $(\Gamma_S, \Gamma_L)$ with live real-time recalculation of $G_T, G_A, G, F, \text{VSWR}_{\text{in}}, \text{VSWR}_{\text{out}}$.
  - **Workspace 4: Matching Network & Substrate Physical Layout:**
    - Select matching style: Single-stub (open/short) OR L-section (LC).
    - Substrate calculator: Enter $\varepsilon_r, h$ to get physical microstrip width $W$ and length $L$ in millimeters!
  - **Workspace 5: Multi-Stage Cascade Studio:**
    - Cascade 2, 3, or more stages with custom interstage networks and Friis noise contribution breakdown.
  - **Workspace 6: Full Design Report & Netlist Export:**
    - Export complete engineering summary, component BOM, and Touchstone files.
- [ ] Verify complete syntax, run headless compile, and test launch.

### Task 7: Comprehensive Documentation & Verification
- **Files:**
  - Modify: `Project/docs/PROGRESS.md`
  - Modify: `Project/docs/report_ktsct_detai9.md`
  - Modify: `Project/README.md`
- **Description:** Update technical report with universal toolbox documentation, mathematical derivations for bilateral circles, stabilization, and microstrip equations.

---

## Plan Verification Gate

1. All new unit tests pass (`pytest Project/tests`).
2. Zero `scikit-rf` imports in `Project/src/`.
3. Complete end-to-end design flow verified for both file upload and manual input modes.
4. Streamlit app runs with 0 warnings or errors.

