# Template execution contract for the VIGIL industry project report

## Reference

- Retained reference: `C:\Users\hangu\Downloads\Mau-bao-cao_Do An Nganh (2).docx`
- Reference SHA-256: `5f925d53a9ef02e679f01d4091517ead8a00cb3ca395acbd7785267e251f4e24`
- Reference render: `E:\OU\YEAR3\DOAN\transaction-fraud-detection\.codex_work\vigil_report\template_render`
- Reference page count: 24
- Reference section count: 5
- Content source: `C:\Users\hangu\Downloads\Bao_cao_do_an_VIGIL.docx`
- Content source SHA-256: `e9fa1a622a0cd2425a596d92c4934d2e1c768110e3e8334763ffad79e14edda8`
- Content source render: `E:\OU\YEAR3\DOAN\transaction-fraud-detection\.codex_work\vigil_report\source_render`

## Page system

- A4 portrait, 21.0 × 29.7 cm.
- Margins: left 3.0 cm; right, top, and bottom 2.0 cm.
- Header and footer distance: about 1.25 cm.
- Cover pages contain no page number.
- Front matter uses lower-case Roman numerals continuously, beginning with `i` on Lời cảm ơn.
- Main matter begins at Chương 1 and restarts with Arabic page number `1`.
- Each major front-matter item and each chapter starts on a new page.

## Typography and paragraph roles

- Default typeface: Times New Roman, 13 pt, Vietnamese language.
- Default paragraph: justified, 1.5-line spacing, 6 pt after.
- Document title and chapter titles: black, bold, centered where used in the reference; chapter numbering is automatic.
- Heading 1: 14 pt, bold, automatic level-1 numbering, 6 pt before, keep with next.
- Heading 2: 13 pt, bold, automatic level-2 numbering, 10 pt before, no inherited left indent, keep with next.
- Heading 3: 13 pt, bold, automatic level-3 numbering, 6 pt before, 1.905 cm left indent, keep with next.
- Captions: centered, 13 pt, single-spaced; table captions above tables and figure captions below figures.
- Front-matter headings: centered, bold, uppercase.
- References: Times New Roman 13 pt, single entry per paragraph, hanging indentation allowed.

## Lists, tables, figures, and equations

- Heading numbering is limited to three levels: 1 → 1.1 → 1.1.1.
- Body bullets use the reference's list pattern and hanging indent.
- Tables retain their source column proportions, repeat header rows where possible, and have visible borders. Table captions remain above the table.
- Figures retain aspect ratio, are centered, and have a centered caption below. Every main-matter and appendix figure must be included in the list of figures.
- Equations 2.1 and 2.2 must be native Word equations, centered, with their numbers aligned at the right. Raw LaTeX is forbidden.

## Components and content flow

1. Outer cover.
2. Inner cover.
3. Lời cảm ơn.
4. Nhận xét của giáo viên hướng dẫn.
5. Tóm tắt đồ án ngành.
6. Abstract.
7. Mục lục.
8. Danh mục từ viết tắt.
9. Danh mục hình vẽ.
10. Danh mục bảng.
11. Five numbered chapters supplied by the VIGIL content source.
12. Tài liệu tham khảo.
13. Phụ lục ma trận truy vết yêu cầu.
14. Phụ lục danh mục giao diện đã chụp.

## Slot map

- Cover placeholders: replace with the VIGIL author, project title, field, supervisor, place, and year from the content source.
- Front-matter placeholder prose: replace with the corresponding complete VIGIL sections.
- TOC and figure/table lists: regenerate from final headings and captions; do not preserve stale cached text.
- Template chapter prompts and example content: remove and replace with the complete five-chapter VIGIL content, preserving the reference heading hierarchy and page system.
- Template example figures, equations, tables, references, and appendix: remove and replace with VIGIL content.
- Source screenshots and diagrams: preserve unchanged except for proportional scaling needed to fit the reference page geometry.

## Text coverage and stable locators

- Cover and front matter are located by their exact uppercase headings.
- Main content is located by Heading 1, Heading 2, and Heading 3 paragraph styles.
- Captions are located by Caption style and text prefixes `Hình`, `Bảng`, and `Hình PL.`.
- TOC/list insertion points are located by headings `MỤC LỤC`, `DANH MỤC HÌNH VẼ`, and `DANH MỤC BẢNG`.
- Equations are located by source paragraphs containing `\\tag{2.1}` and `\\tag{2.2}`.
- Coverage includes body paragraphs, table cells, images, section properties, footer PAGE fields, bookmarks, and field codes.

## Package preservation

- Preserve all VIGIL media objects and their relationships.
- Preserve the reference theme and the source's required embedded fonts, comments/footnote package parts, custom XML, and image relationships unless a specific repair requires a targeted change.
- Styles, numbering, document body, document relationships, settings, footer, bookmarks, and fields are editable for template alignment and field repair.
- The two input files are read-only and must remain byte-for-byte unchanged.

## Fidelity gates

- A4 geometry and margins match the reference and the supplied formatting image.
- Times New Roman 13 pt and 1.5 spacing are applied to sustained prose.
- No numbering deeper than level 3.
- Covers remain visually source-derived and unnumbered.
- Roman front matter and Arabic main matter are continuous within their sections.
- TOC, list of figures, and list of tables contain valid page numbers with no field errors.
- All captions are placed on the required side of their object.
- No raw LaTeX, clipped text, overlapping objects, broken tables, or missing glyphs.
- Every final page is visually inspected after the last field refresh.
