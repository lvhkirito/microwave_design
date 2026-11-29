# KTSCT LaTeX Report Template Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a clean, compilable LaTeX report template in `Project/latex/` modeled on the DACSN layout, tailored to the general 3-part KTSCT project structure (without locking to Group A) with a task-allocation table and a TikZ verification/error flowchart.

**Architecture:** Replicate the preamble, typography, cover border, and modular chapter layout from `/home/lvh/Documents/Hung/Dai_hoc/DACSN/Báo_cáo_Thực_tập_kỹ_sư/` into `/home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/latex/`. Replace internship-specific content with clean placeholders organized around the three mandatory KTSCT sections (Theory & Hand Calculations, Model/Design/Program, Independent Verification) plus Conclusion and Bibliography, verified via `pdflatex` + `bibtex` compilation.

**Tech Stack:** LaTeX (`pdflatex`, `bibtex`, `vietnam`, `tikz`, `tabularx`, `longtable`, `listings`, `amsmath`, `hyperref`).

## Global Constraints

- Directory location: all files live inside `Project/latex/`.
- Topic-agnostic: omit "Nhóm A" restrictions so the template works seamlessly across Groups A, B, C, D, and E.
- Clean template only: use structured headings, concise placeholder guidance, and reusable LaTeX skeletons (tables, equations, figures, listings) — do **not** convert or copy text from `Project/docs/report_ktsct_detai9.md` or DACSN internship content.
- Task allocation page replaces `acknow.tex` with exact title `PHÂN CÔNG NHIỆM VỤ BÀI TẬP LỚN`, exact columns `STT | Họ và tên | MSSV | Nhiệm vụ thực hiện | Đóng góp`, row 1 `1 | Lê Vĩnh Hưng | 2010305 | | 50%`, row 2 `2 | | | | 50%`.
- Chapter 1 includes a dedicated subsection for core theory (`Nội dung lý thuyết trọng tâm`) alongside hand calculations.
- Chapter 3 includes a TikZ flowchart explicitly depicting independent verification and error calculation/evaluation.
- Academic limit reminder: report body $\le 25$ pages excluding appendices.

## Review Focus

- `pdflatex` + `bibtex` compilation: must complete with exit code 0 and zero undefined references/citations or missing image errors (`logo_BK.png`).
- Task allocation table column widths: `tabularx` column widths (`C`, `L`) must sum cleanly within `\textwidth` without overfull `\hbox` overflow, and `%` must be escaped as `\%`.
- TikZ flowchart layout in Chapter 3: nodes, decision diamonds, feedback arrow (`Không đạt`), and labels must fit inside `1in` margins without overlapping text or exceeding `\textwidth`.
- Vietnamese encoding & hyperref bookmarks: `utf8` + `vietnam` + `hyperref` `unicode`/safe PDF strings must not break section titles or TOC entries.
- Clean separation: zero leftover TagEdu / Octo.ai / TAG Solution / internship strings or Nhóm-A-only wording anywhere in `Project/latex/`.

---

### Task 1: Scaffold `Project/latex/` and Copy University Logo

**Files:**
- Create: `Project/latex/images/logo_BK.png` (copied from `/home/lvh/Documents/Hung/Dai_hoc/DACSN/Báo_cáo_Thực_tập_kỹ_sư/images/logo_BK.png`)
- Create: `Project/latex/main.tex`

- [ ] **Step 1: Create `Project/latex/chapter/` and `Project/latex/images/` and copy `logo_BK.png`**

Run:
```bash
mkdir -p /home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/latex/chapter \
         /home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/latex/images && \
cp "/home/lvh/Documents/Hung/Dai_hoc/DACSN/Báo_cáo_Thực_tập_kỹ_sư/images/logo_BK.png" \
   /home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/latex/images/logo_BK.png
```
Expected: `Project/latex/images/logo_BK.png` exists and is non-empty.

- [ ] **Step 2: Write `Project/latex/main.tex`**

Preserve the DACSN preamble (`article` `a4paper,12pt`, `baselinestretch` `1.25`, `margin=1in`, `vietnam`, `xcolor`, `amsmath/amssymb/bm`, `fancyvrb/fvextra`, `caption/subcaption`, `graphicx`, `hyperref` with `unicode`, `tikz` with `calc, shapes.geometric, arrows.meta, positioning`, `tabularx` with `L/C/R` column types, `multirow`, `longtable`, `enumitem`, `float`, `indentfirst`, `listings`, `chngcntr` numbering by `section`).
Update document flow:
- `pdftitle={Báo cáo Bài tập lớn Kỹ thuật Siêu cao tần}`, `pdfauthor={Lê Vĩnh Hưng}`
- `\input{title.tex}`
- `\pagenumbering{roman}` -> `\input{task_allocation}` -> `\listoffigures` -> `\listoftables` -> `\newpage` -> `\tableofcontents` -> `\newpage`
- `\pagenumbering{arabic}` -> `\input{chapter/1_ly_thuyet_va_tinh_tay}` -> `\input{chapter/2_mo_hinh_thiet_ke_chuong_trinh}` -> `\input{chapter/3_kiem_chung_doc_lap}` -> `\input{chapter/4_ket_luan}` -> `\input{refs}`

---

### Task 2: Create Cover Page (`title.tex`) and Task Allocation Page (`task_allocation.tex`)

**Files:**
- Create: `Project/latex/title.tex`
- Create: `Project/latex/task_allocation.tex`

- [ ] **Step 1: Write `Project/latex/title.tex`**

Replicate the DACSN cover frame (`tikz` 4pt border at `0.75in` inset, ĐHQG-HCM / ĐHBK / Khoa Điện - Điện tử / Bộ môn Viễn thông, `images/logo_BK.png` width `4cm`).
Replace title lines with KTSCT placeholders:
- `BÁO CÁO BÀI TẬP LỚN KỸ THUẬT SIÊU CAO TẦN`
- `ĐỀ TÀI [SỐ]: [TÊN ĐỀ TÀI BÀI TẬP LỚN]`
- Metadata table (`R{0.35} L{0.45}`):
  - `Giảng viên hướng dẫn:` & `[Học hàm/Học vị. Họ và tên GVHD]`
  - `Sinh viên thực hiện:` & `Lê Vĩnh Hưng -- 2010305` (and `[Họ và tên thành viên 2 -- MSSV]`)
- Footer: `Tp. Hồ Chí Minh -- tháng [..] năm 2026`

- [ ] **Step 2: Write `Project/latex/task_allocation.tex`**

Centered heading `\textbf{\large PHÂN CÔNG NHIỆM VỤ BÀI TẬP LỚN}`, followed by a clean `tabularx` (width `\textwidth`) with exact columns and initial rows:
- Columns: `STT` | `Họ và tên` | `MSSV` | `Nhiệm vụ thực hiện` | `Đóng góp`
- Row 1: `1` | `Lê Vĩnh Hưng` | `2010305` | `[Mô tả phần việc đảm nhận]` (or empty cell ready to fill) | `50\%`
- Row 2: `2` | | | | `50\%`
Include brief comment notes on how to add a 3rd row if the group has 3 students (per KTSCT rules: max 3 students/group) and end with `\newpage`.

---

### Task 3: Create Clean 3-Part Chapter Templates + Conclusion

**Files:**
- Create: `Project/latex/chapter/1_ly_thuyet_va_tinh_tay.tex`
- Create: `Project/latex/chapter/2_mo_hinh_thiet_ke_chuong_trinh.tex`
- Create: `Project/latex/chapter/3_kiem_chung_doc_lap.tex`
- Create: `Project/latex/chapter/4_ket_luan.tex`

- [ ] **Step 1: Write `Project/latex/chapter/1_ly_thuyet_va_tinh_tay.tex`**

Structured around Part 1 (*Phân tích lý thuyết và tính tay*) with emphasis on core theory:
- `\section{PHÂN TÍCH LÝ THUYẾT VÀ TÍNH TOÁN BAN ĐẦU}`
- `\subsection{Đặt vấn đề, mục tiêu và chỉ tiêu kỹ thuật}` (placeholders for problem statement, specs table, operating band/parameters)
- `\subsection{Nội dung lý thuyết trọng tâm}` (core theoretical foundation: governing physical/mathematical equations with `equation` skeleton, assumptions, parameter definitions, and circuit/system model figure placeholder)
- `\subsection{Phân tích và tính toán tay ban đầu}` (step-by-step analytical hand calculations + summary baseline table to compare against Chapter 3)

- [ ] **Step 2: Write `Project/latex/chapter/2_mo_hinh_thiet_ke_chuong_trinh.tex`**

Structured around Part 2 (*Mô hình, thiết kế hoặc chương trình*), completely neutral across simulation/design/programming/measurement topics:
- `\section{MÔ HÌNH, THIẾT KẾ VÀ TRIỂN KHAI CHƯƠNG TRÌNH}`
- `\subsection{Phương pháp thực hiện và công cụ sử dụng}` (placeholders for chosen approach/tools, without forcing Group A or any specific software)
- `\subsection{Xây dựng mô hình / Thiết kế / Thuật toán chính}` (sub-sections/placeholders adaptable to schematic/EM geometry/algorithm flowchart/code snippets using `listings`)
- `\subsection{Kết quả mô phỏng / thiết kế / chạy ví dụ tái lập}` (placeholder figure/table skeletons for S-parameters, waveforms, layout, or reproducible test cases)
- `\subsection{Phần mở rộng và tối ưu hóa (nếu có)}`

- [ ] **Step 3: Write `Project/latex/chapter/3_kiem_chung_doc_lap.tex`**

Structured around Part 3 (*Kiểm chứng bằng công cụ hoặc nguồn số liệu độc lập*), featuring the requested TikZ flowchart:
- `\section{KIỂM CHỨNG ĐỘC LẬP VÀ ĐÁNH GIÁ SAI SỐ}`
- `\subsection{Phương pháp và công cụ kiểm chứng độc lập}` (placeholder for independent reference: hand calculation, textbook benchmark, independent EDA/EM solver, VNA measurement, or reference library)
- `\subsection{Lưu đồ quy trình kiểm chứng và đánh giá sai số}`:
  - Implement a clear, well-proportioned vertical/hybrid **TikZ flowchart** (`\begin{figure}[H] ... \end{figure}`) using `shapes.geometric` (`rectangle`, `rounded corners`, `diamond`) and `arrows.meta`:
    1. `Tham số đầu vào / Cấu hình thử nghiệm`
    2. Split into two parallel branches: `Kết quả của nhóm (X_nhom)` vs. `Công cụ / Số liệu độc lập (X_chuan)`
    3. Merge into `Đối chiếu & Tính toán sai số`: $\Delta x = |X_{\text{nhóm}} - X_{\text{chuẩn}}|$, $\varepsilon(\%) = \frac{|X_{\text{nhóm}} - X_{\text{chuẩn}}|}{|X_{\text{chuẩn}}|} \times 100\%$
    4. Decision diamond: `Sai số đạt ngưỡng cho phép?`
    5. `Đạt` $\to$ `Ghi nhận kết quả & Lập bảng đối chuẩn`
    6. `Không đạt` $\to$ `Phân tích nguyên nhân & Hiệu chỉnh` $\to$ loop back to input/model re-evaluation.
- `\subsection{Bảng tổng hợp đối chiếu và phân tích sai lệch}` (placeholder comparison table with columns: `Thông số / Ca kiểm thử`, `Kết quả của nhóm`, `Công cụ / Nguồn độc lập`, `Sai số tuyệt đối`, `Sai số tương đối (%)`, `Đánh giá`).

- [ ] **Step 4: Write `Project/latex/chapter/4_ket_luan.tex`**

Clean conclusion skeleton:
- `\section{KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN}`
- `\subsection{Kết quả đạt được}`
- `\subsection{Hạn chế và hướng phát triển}`

---

### Task 4: Create Bibliography Files (`refs.tex`, `refs.bib`) and Verify Full PDF Compilation

**Files:**
- Create: `Project/latex/refs.tex`
- Create: `Project/latex/refs.bib`

- [ ] **Step 1: Write `Project/latex/refs.tex` and `Project/latex/refs.bib`**

Keep `refs.tex` matching DACSN (`\cleardoublepage`, `\addcontentsline{toc}{section}{TÀI LIỆU THAM KHẢO}`, `\nocite{*}`, `\bibliographystyle{ieeetr}` or `plain`, `\bibliography{refs}`).
Populate `refs.bib` only with clean KTSCT textbook entries from `Bài tập lớn KT Siêu cao tần_2026 VP.md` (e.g., Pozar 4th ed., Vũ Đình Thành, Gonzalez, Razavi) as starter references.

- [ ] **Step 2: Compile the LaTeX project end-to-end and inspect logs**

Run:
```bash
cd /home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/latex && \
pdflatex -interaction=nonstopmode main.tex && \
bibtex main && \
pdflatex -interaction=nonstopmode main.tex && \
pdflatex -interaction=nonstopmode main.tex
```
Expected: Exit code `0`, `main.pdf` generated, zero `!` LaTeX errors, zero `Citation ... undefined` or `There were undefined references` warnings, and clean check of page layout / overfull `\hbox` in `main.log`.

- [ ] **Step 3: Clean or retain artifacts cleanly and verify zero leftover DACSN/Nhóm-A strings**

Run:
```bash
grep -rnE "TagEdu|Octo\.ai|TAG Solution|Nhóm A|Đề tài 9|TTNT" /home/lvh/Documents/Hung/Dai_hoc/KTSCT/Project/latex/ || echo "CLEAN"
```
Expected: `CLEAN`.
Remove temporary build files (`*.aux`, `*.bbl`, `*.blg`, `*.log`, `*.out`, `*.toc`, `*.lof`, `*.lot`) or leave `main.pdf` as compiled preview depending on clean repo hygiene (keep `.tex` + `refs.bib` + `images/` + optional `main.pdf` — remove intermediate `.aux/.log/.out/.bbl/.blg/.toc/.lof/.lot`).
