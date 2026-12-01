# Brownfield Narrative & Comprehension Diagnosis

This diagnosis applies the 5 structural checks from `.agents/skills/paper-architecture-and-narrative/SKILL.md` to the unmodified PHIDS manuscript, mapping concrete structural defects directly to co-author feedback (*high information density, excessive prerequisite knowledge, and unclear connections between sub-aspects*).

---

## Diagnostic 1: Discipline-Switch Density (Abstract + Sections 1-2)

* **Abstract Word Count & Density:** `250` words (exceeding the `180-240` target budget). The Abstract switches across 5 specialist vocabularies in a single paragraph: (1) plant physiology/biochemistry (*sessile autotrophs, lignified cell walls, biogenic silica, VOCs, Holling Type II, MVT, Hill priming, vascular phloem withdrawal*), (2) classical ecology (*Lotka-Volterra, Rosenzweig-MacArthur*), (3) numerical PDEs (*reaction-diffusion-advection, Jacobi chemotactic potentials*), (4) HPC/ECS (*Structure-of-Arrays, LLVM/JIT, Zarr*), and (5) WSN cybersecurity & DSE (*structural homomorphism, EEDSE*), whilst packing micro-metrics (`10.5x-12.1x` Zarr ratios, `90 + 21` and `1,792 + 224` run splits, `1.25-137 ms/tick`).
* **Sections 1-2 Switch Count:** Within the first two pages (`01_introduction.tex` + `02_biological_domain.tex`), a non-botanist CS reviewer encounters `> 12` discipline transitions between phytochemistry, insect sensory ecology, PDE operator splitting, ECS memory layout, and WSN security, with no unified abstract framing table tying them together.

## Diagnostic 2: Thread Continuity Audit Across Sections

| Section File | Chars | Share (%) | WSN / Security Hits | Pillar Coverage |
| :--- | :---: | :---: | :---: | :--- |
| `01_introduction.tex` | `8,997` | `6.1%` | `12` | Introduces P1, P2, P3, P4 (`WSN`) |
| `02_biological_domain.tex` | `10,507` | `7.1%` | `0` | Pure botany & biochemistry; P4 absent |
| `04_related_works.tex` | `5,775` | `3.9%` | `1` | Ecological/biophysical simulators; 1 brief WSN mention |
| `05_mathematical_framework.tex` | `37,621` | `25.5%` | `0` | Canonical PDE-ECS math; P4 absent |
| `06_theoretical_invariants.tex` | `15,403` | `10.4%` | `0` | Analytical bounds (Props. 1-3); P4 absent |
| `07_case_studies.tex` | `45,316` | `30.7%` | `0` | 11-species ecotone, Optuna, ablation, Sobol; P4 absent |
| `08_computational_realisation.tex` | `8,640` | `5.9%` | `0` | P1 engine architecture placed *after* case study |
| `09_discussion.tex` | `9,542` | `6.5%` | `20` | Reintroduces P4 (`WSN homomorphism` + EEDSE) |
| `10_conclusion.tex` | `3,193` | `2.2%` | `2` | Summary + EEDSE outlook |
| `appendix_reproducibility.tex` | `2,560` | `1.7%` | `0` | SHA-256 digests |

* **Critical Thread Failure:** After Section 1.3 introduces WSN security (`12` hits), the WSN pillar **vanishes across `72.5%` of the manuscript body** (Sections 2, 4, 5, 6, 7 - `107,480` characters with `0` WSN hits, plus only `1` passing mention in Section 3) before reappearing on page ~21 in Section 8.2.
* **Inversion of CS Contribution:** `08_computational_realisation.tex` (the primary systems/M&S architecture explaining *how* `1,792 + 224` Sobol runs and `4,000`-tick ensembles run deterministically) is buried *behind* the 45 kB ecological case study (`07_case_studies.tex`).

## Diagnostic 3: Forward-Reference Debt (Sections 1-3)

Scanning `01_introduction.tex`, `02_biological_domain.tex`, and `04_related_works.tex` yields **10 strict `> 2`-section forward references** (`+3` to `+8` sections ahead):

* `01_introduction.tex:38` -> `sec:wsn_isomorphism` (Sec. 1 -> Sec. 8, `+7`)
* `01_introduction.tex:52` -> `sec:computational_realisation` (Sec. 1 -> Sec. 7, `+6`)
* `01_introduction.tex:61` -> `sec:mathematical_framework` (`+3`), `sec:theoretical_invariants` (`+4`), `sec:case_studies` (`+5`), `sec:computational_realisation` (`+6`), `sec:discussion` (`+7`), `sec:conclusion` (`+8`)
* `04_related_works.tex:40` -> `subsec:double_buffering_zarr` (Sec. 3 -> Sec. 7, `+4`) and `sec:computational_realisation` (`+4`)

In addition, `02_biological_domain.tex` contains **7 forward equation/subsection pointers** jumping `+2` sections ahead into Section 4 (`eq:structural_mass_growth`, `eq:reaction_diffusion_pde`, `eq:myco_neighbor_flux`, `eq:phloem_recovery_recurrence`, `eq:math_holling_type_ii`, `eq:boltzmann_softmax`, `eq:mvt_logistic_departure`), forcing constant non-linear page flipping.

## Diagnostic 4: Dual-Formalisation Check

* **`02_biological_domain.tex` embeds 4 early displayed equations** (lines 21-23 somatic attenuation $E_{\text{somatic}} = E_{\text{total}}(1 - \delta_{\text{morph}})$, lines 27-29 continuous ODE $\mathrm{d}E_{\text{reserve}}/\mathrm{d}t$, lines 52-58 piecewise toxin latency `eq:toxin_latency`, and lines 61-63 $\theta_{\text{primed}}$ floor formula) that duplicate or conflict notationally with the canonical discrete-time recurrences in Section 4 (`05_mathematical_framework.tex`).
* **`04_related_works.tex:24-27` includes `eq:cc3d_hamiltonian`**, an external Cellular Potts Model Hamiltonian formula that is never referenced anywhere else in the paper.

## Diagnostic 5: Unmodeled-Jargon Audit

| Manuscript Term(s) | Locations | Actual Representation in `src/phids/` | Recommended CS / M&S Abstraction |
| :--- | :--- | :--- | :--- |
| Lignified cell walls, epidermal waxes, biogenic silica phytoliths, trichomes | `01:8`, `02:20`, `07:17`, `tab02` | Two scalar parameters: digestibility discount `morphological_resistance` ($\delta_{\text{morph}}$) and bite attrition `mechanical_wear_rate` ($c_{\text{bite}}$) | *Constitutive physical hardening ($\delta_{\text{morph}}, c_{\text{bite}}$)* |
| Cytosolic $\text{Ca}^{2+}$ transients, inactive MAPKs, chromatin marks on jasmonate-responsive promoters | `02:32` | Single scalar trigger activation lowering delay from $\theta_{\text{synth}}$ to $\theta_{\text{primed}}$ at resting alert flag | *Low-cost primed alert state compressing activation delay* |
| $(Z)$-3-hexenal, $(E)$-2-hexenal, $(E)$-$\beta$-ocimene, DMNT, MeSA, Kunitz TI, salicinoids, $\beta$-thujone, AITC | `02:37`, `07:19`, `tab07` | Integer substance channel IDs `0..8` (`MAX_SUBSTANCE_TYPES = 16`) with scalar decay, diffusion, and lethality | *Channel IDs $s_0$--$s_8$ classified functionally (priming relay, repellent, lethal toxin)* |
| Octadecanoid signalling, transcription, ribosomal translation, enzymatic conversion | `02:51` | Integer countdown timer `synthesis_delay` ($\theta_{\text{synth}}$ / $\theta_{\text{primed}}$) | *De-novo activation latency $\theta$* |
| SNF1-related protein kinases (SnRK1), phloem sieve elements, root parenchyma, mobile sucrose/amino acids | `01:33`, `02:69` | Bounded scalar palatability multiplier `apparent_nutrition` ($\eta_i(t) \in [\eta_{\min}, 1.0]$) | *Reversible local resource throttling ($\eta_i(t)$)* |
| *Ficario-Ulmetum minoris*, *Arrhenatherion*, *Salix-Populus* alluvial corridors | `07:15` | Spatial coordinates $(x, y)$ sampled from Thomas cluster and inhomogeneous Poisson point processes | *Upwind woodland zone, transition fringe, downwind meadow zone* |
| Nitrile-specifier proteins | `07:19,148` | Conditional trigger rule gating channel $s_7$ emission strictly to herbivore guild $h_3$ | *Host-specific trigger gating excluding specialist guild $h_4$* |

## Mapping to Co-Author Feedback (Thomas)

1. **"Excessive information density":** Caused by the 250-word micro-metric-heavy Abstract, 13 total tables (including dense 11-species parameter tables in the main body), and dual formalisation in Section 2. Moving exhaustive tables to `supplementary.tex` (`MOVE_TO_SI`), tightening the Abstract to `180-240` words, and stripping Section 2 equations resolves this cleanly.
2. **"Too much prerequisite knowledge required":** Caused by unmodeled wet-lab biochemistry (`Ca2+`, MAPKs, SnRK1, octadecanoid, phytoliths, IUPAC names) and phytosociological terminology in Sections 1, 2, and 6. Functional abstraction aligned directly to `src/phids/` variables eliminates the biology barrier for CS/M&S reviewers.
3. **"Unclear connections between sub-aspects":** Caused by the `72.5%` WSN vacuum between Section 1 and Section 8, the broken Table 1 WSN citation (`01_introduction.tex:38`), the placement of Engine Architecture *after* the ecotones, and missing section bridges. Unified systems framing in Section 1, promoting Engine Architecture to Section 6, and enforcing 1-2 sentence connective bridges at every section opening resolves this structurally.
