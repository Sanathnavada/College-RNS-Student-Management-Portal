# Pass 2: RNSIT UI refresh

The three role layouts now extend `templates/shared/base.html`, with shared navigation, local CSS and a small progressive-enhancement script under `student_management_app/static/portal/`. Existing forms, URLs, view permissions and database schema are retained.

Includes responsive navigation, role-specific shortcuts, profile summaries, consistent forms and tables, visible focus states, label associations, empty-table messages, destructive-action confirmation, password visibility toggle, and an RNSIT-branded sign-in page. Create actions remain available from directory pages. RNSIT branding is retained throughout. The institute logo and campus photographs are stored locally; no external image or font requests are needed for the shared layout or login page.

Existing page-specific scripts continue to receive jQuery and Bootstrap. Dashboard demo scripts and unused plugins were removed from the shared shell. Empty states and table wrappers are progressive enhancements; server-rendered records and forms work without JavaScript.

Verification: the existing 23 regression tests pass. `scripts/check_ui.py` checks all three roles in Chrome at 1440px and 390px, login and sign-out, mobile navigation and keyboard dismissal, field visibility, horizontal overflow, empty tables, and deletion cancellation. It saves ignored screenshots in `ui-preview/` and fails on JavaScript errors. Run it with the local server running: `.\.venv\Scripts\python.exe scripts/check_ui.py` (requires Playwright and installed Chrome).

Brand assets: RNSIT logo and campus photographs from https://www.rnsit.ac.in/ (footer-logo250X58.webp, campus-infrastructure-img.webp, campus-infrastructure-img2.webp). These remain RNSIT assets, not a new generic portal identity.


Visual direction corrected after review: retain RNSIT's identity and the original portal's Source Sans Pro typography, locally hosted at weights 400/600/700. Use the institution website's deep blue #09015f and orange #ff6500. Reference: https://www.rnsit.ac.in/wp-content/litespeed/css/b99796d71d0d676c5f0161ae41118c8b.css?ver=b539c . The website itself uses Poppins; Source Sans Pro is retained specifically from this project's original shared layout.

Removed the generic product-style welcome banner, decorative cards, marketing text, microtype, and custom Campus brand. Home pages now present personal details with a simple quick-links list. Font license is retained under static/portal/fonts/LICENSE.md.
