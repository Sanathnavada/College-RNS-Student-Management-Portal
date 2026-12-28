# Portal image sources

## Current images

- `student_management_app/static/portal/rns-logo-hd.webp`: original 750 x 140 official RNSIT logo, downloaded unchanged from https://www.rnsit.ac.in/wp-content/themes/rnsit/webp/logo-25-years.webp . Displayed on white so the original blue wordmark remains readable. Used on the login page and role sidebars.
- `student_management_app/static/portal/rns-campus-hd.jpeg`: original embedded 930 x 625 campus photograph extracted unchanged from page 1 of RNSIT's February 2025 placement bulletin: https://www.rnsit.ac.in/wp-content/themes/rnsit/pdf/placement-bulletin-february-2025.pdf . No upscaling or generated detail. Display width is capped at 465 CSS pixels to provide 2x pixel density.

These are RNSIT brand and photographic assets; their inclusion does not change their ownership.

## Replaced images and earlier project

The previous local logo was 250 x 58, and the local campus thumbnail was 360 x 242. Both were being enlarged. The original repository's login page linked to a Knauf Danoline campus image with a 1320px width parameter; that old image URL now redirects and returns HTTP 403 rather than the photo. Its other background image was generic login artwork, not RNSIT imagery.

A Wikimedia campus image (1080 x 605, CC0) and the official website's alternative PNG logos were inspected but not selected. The placement bulletin photograph gives a brighter, clearer view of the institute's academic building.
