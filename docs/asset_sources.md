# Portal image sources

## Current images

- `portal/static/portal/images/rns-logo-hd.webp`: original 750 x 140 official RNSIT logo, downloaded unchanged from https://www.rnsit.ac.in/wp-content/themes/rnsit/webp/logo-25-years.webp . Displayed on white so the original blue wordmark remains readable. Used on the login page and role sidebars.
- `portal/static/portal/images/rns-campus-hd.jpeg`: original embedded 930 x 625 campus photograph extracted unchanged from page 1 of RNSIT's February 2025 placement bulletin: https://www.rnsit.ac.in/wp-content/themes/rnsit/pdf/placement-bulletin-february-2025.pdf . No upscaling or generated detail. Display width is capped at 465 CSS pixels to provide 2x pixel density.

These are RNSIT brand and photographic assets; their inclusion does not change their ownership.

## Replaced images and earlier project

The previous local logo was 250 x 58, and the local campus thumbnail was 360 x 242. Both were being enlarged. The original repository's login page linked to a Knauf Danoline campus image with a 1320px width parameter; that old image URL now redirects and returns HTTP 403 rather than the photo. Its other background image was generic login artwork, not RNSIT imagery.

A Wikimedia campus image (1080 x 605, CC0) and the official website's alternative PNG logos were inspected but not selected. The placement bulletin photograph gives a brighter, clearer view of the institute's academic building.

## Runtime libraries and fonts

Source Sans Pro weights 400/600/700 are local in `portal/static/portal/fonts`, with their license. The original project used this typography. Institutional colors are deep navy `#09015f` and orange `#ff6500`.

Vendored versions are unchanged: AdminLTE 3.2.0 (including Bootstrap 4.6.1 CSS), Bootstrap 4.6.1 JavaScript bundle, jQuery 3.6.0, and Font Awesome Free 5.15.4. The exact upstream licenses are stored beside each retained bundle under `portal/static/portal/vendor`. Font Awesome includes its font and icon license terms. The shared layout needs these files; the deferred attendance scripts also use jQuery. AdminLTE demo scripts and other unused plugins are excluded.
