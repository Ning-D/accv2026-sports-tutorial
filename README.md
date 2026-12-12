# ACCV 2026 Tutorial website

Static single-page site (no build step): `index.html` + `assets/`.

**Live:** https://ning-d.github.io/accv2026-sports-tutorial/
**Repo:** https://github.com/Ning-D/accv2026-sports-tutorial (GitHub Pages, branch `main`, root)

## Update and publish

```bash
cd "ACCV tutorial/website"
# edit index.html
git add . && git commit -m "Update ..." && git push
```

GitHub Pages rebuilds within about a minute of each push.

## Hero artwork

The header shows a **real player mesh from the WorldPose dataset** (SMPL ground truth of FIFA World Cup 2022
broadcasts; ETH Zurich, ECCV 2024) plus a wireframe ball, all rendered as low-poly wireframes that dissolve
into fragments. Generators live in `tools/`; the athlete ones run in the `worldpose` conda env:

```bash
PY=/home/ding/miniconda/envs/worldpose/bin/python
# volley (CRO vs MOR): nearest WorldPose pose to a reference photo, found with tools/pose_retrieval.py
$PY tools/worldpose_lowpoly.py --seq CRO_MOR_184559 --player 20 --frame 1304 --face -3 --mirror --dissolve 0.7 --dir right --seed 4 --out assets/kicker.svg
# ball: truncated icosahedron with trailing fragments (plain python3)
python3 tools/ball_lowpoly.py --out assets/ball.svg --trail right
```

Flags: `--face <deg>` auto-rotates the body to face the camera (0 frontal, ±30 three-quarter); `--cell` mesh
coarseness in metres; `--dissolve` 0.5 (many fragments) … 1 (none); `--dir left|right|up` fragment direction;
`--mirror`, `--seed`. After regenerating, set the `aspect-ratio` of `.hero-art.kicker/.ball` in
`index.html` to the SVG size printed by the script.

**Pose retrieval from a photo** (`tools/pose_retrieval.py`): estimates the SMPL pose of a reference photo with
HMR2 (`~/venvs/hmr2`), converts every WorldPose frame to canonical root-relative 3D joints (cached in
`joints_scan.npz`, ~25 min once), and returns the nearest frames by weighted joint distance, allowing a
left/right mirror. Other close matches for the current volley: CRO_MOR_193322 11 112, ARG_CRO_223805 10 304,
NET_ARG_222226 18 1036 (all with `--mirror`). `tools/worldpose_scan.py` is the older heuristic scorer.
`tools/lowpoly_athlete.py` is the earlier silhouette-based generator (YOLO on a broadcast frame), kept for reference.

## Slides (PDF on Google Drive)

The slides are one PDF, `ACCV2026_tutorial_slides.pdf`, in the shared Drive folder
https://drive.google.com/drive/folders/1OnTbsuzXTU5OWLKd3EnDlCE_bh2wBEQe (anyone with the link can view; files inherit it).
File id `1OPAhX2mO-G-jZU9ryUjR6EfKsg1h-ehc`; the page uses it in four places: the yellow hero button, the
embedded preview below the hero (`/preview`, next to the demo video), its Open PDF / Download buttons, and the
Slides card in `#materials`. Until the full deck is uploaded it holds only the Welcome slide (slide 1 of
`../20261209/ACCV2026_tutorial_alll_v4.pptx`, exported with LibreOffice on 2026-12-12).

To publish the real deck, **replace the file in place** so the id (and every link on the site) stays the same.
Any of these works:

- Drive web: upload a PDF with exactly the same name into the folder and choose **Replace existing file** (it becomes
  a new version of the same file).
- Drive web: right-click the file → File information → Manage versions → Upload new version (any file name).
- Command line: `rclone copyto final.pdf gdrive:ACCV2026_tutorial_slides.pdf --drive-root-folder-id 1OnTbsuzXTU5OWLKd3EnDlCE_bh2wBEQe`

"Keep both files", or deleting the old file before uploading, gives a new id; then the links in `index.html` must
be updated. Drive can take a few minutes to refresh the preview after a new version.

## Layout

Content width is the `--page-w` variable in `:root` (1440px since 2026-12-12; was 900px). Slides preview and demo
video sit side by side and stack below 900px; phone tweaks are in the `max-width: 600px` block. Check at 1920,
1366, 820, 390 and 320 px wide (no horizontal scrolling).

## Related Material (bottom of the page)

`#related` shows Keisuke Fujii's two books side by side (`.book-grid`, stacked below 1000px):

- *Machine Learning in Sports: Open Approach for Next Play Analytics* (SpringerBriefs in Computer Science, 2025,
  open access CC BY 4.0, DOI 10.1007/978-981-96-1445-5; checked against Crossref). Cover
  `assets/fujii_book_cover.jpg` = the image on slide 12 of `../20261209/ACCV2026_tutorial_alll_v3.pptx`.
- 『AI時代のスポーツアナリティクス』 (*Sports Analytics in the Age of AI*, as printed on the cover), University of Tokyo
  Press, 2026-05-26, ISBN 978-4-13-052709-5, A5, 244 pp.; 35th Okawa Publications Prize (UTP news, 2026-10-22).
  Details, cover (`assets/fujii_book_jp_cover.jpg`, from the publisher's 画像をダウンロード link) and the sample PDF
  link come from https://www.utp.or.jp/book/b10160785.html.

The intro line is one short sentence ("Further reading on the topics of this tutorial."). Why it fits: the English book is cited on slide 12 of `alll_v4` (Part 1); the
Japanese book's chapters 2-4 (data from video; prediction and play evaluation; agent models and simulation) match
Parts 2 and 5. The Japanese book is not in the slides. Both covers are resized to 400px wide. The `#contact` section is the last section: one line with all three
organizers' emails.

## Related events (end of Materials)

"Related events by the organizers" shows two cards (`.event-grid`, stacked below 700px), each a screenshot of the
banner of the workshop's Google Sites page, linking to that site:

- NU Sports ML Workshop 2026 (August 19-20, 2026): https://sites.google.com/g.sp.m.is.nagoya-u.ac.jp/nu-ml-sports-workshop-2026
  → `assets/event_nu_sports_ml_2026.jpg`
- NU Sports ML Workshop 2025 (July 24-25, 2025): https://sites.google.com/g.sp.m.is.nagoya-u.ac.jp/nu-ml-sports-workshop
  → `assets/event_nu_sports_ml_2025.jpg` (the 2026 site's "Previous" page links here)

Taken 2026-12-12 with Playwright: page 1000px wide at 1.5x, the first `<section>` (the banner), cropped to the same
1500×510 px for both and saved as JPEG. Dates are as stated on each site. To refresh after a site changes its
banner, take the same screenshot again and keep the 1500×510 size (the `<img>` width/height and the CSS
aspect-ratio assume it).

## Reading list and resource sheet

`reading-list.html` and `resources.html` are generated; do not edit them by hand. Edit the data in `tools/reading/`,
then rebuild (plain python3, no packages):

```bash
python3 tools/reading/build_reading_pages.py                                          # from the saved data
python3 tools/reading/build_reading_pages.py --deck ../20261209/ACCV2026_tutorial_alll_v4.pptx   # re-read the deck first
```

- **Cited in the tutorial**: the entries of the deck's `References (n/N)` slides (saved in `deck_refs.json`), placed by
  `curation.json` into a part and a topic. Photo and video credits are left out; industry, rules, news, model cards
  and data go under "Also cited". Toru Tamaki's Part 6 slides cite papers that are not on the References slides; they
  are listed in `curation.json` → `part6` with titles and links checked against arXiv, Crossref and CVF Open Access
  (12 Dec 2026). One is still without a link: *Context-Interactive Reasoning* [Ai+, ECCV2026].
- After a new deck, the build prints a warning for every reference that `curation.json` does not place, and for every
  citation on a slide that is listed nowhere; add those to `curation.json` and rebuild.
- **Survey**: `assets/sports_video_papers_2017-2026.csv` (409 rows; also offered as a download) is
  `../paper_trends/papers.csv` from 2017 on. How it was collected and labeled: `../paper_trends/README.md`.
- **Resource sheet**: `tools/reading/resources.json`. Links were checked on 12 Dec 2026 (HTTP status, or the GitHub API
  for repositories); code links are the ones the authors give in their arXiv abstract or project page.
- Styles for both pages: `assets/materials.css` (same palette and widths as `index.html`).
- The date shown on both pages is `UPDATED` at the top of the build script.

## To update later

- Clock times: the `Time` column in `#schedule` follows the 2026-09-04 planning table (9:00–12:00, indicative); update once ACCV publishes the hours.
- Reading list: rebuild after the final deck (see above).
- Presenter changes: `#schedule` and the hero `author-row`.
