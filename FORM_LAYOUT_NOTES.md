# Form layout cleanup

Login branding is reduced to the institute logo; repeated institute text, portal labels and footer mentions are removed. Institution colors and the original Source Sans Pro typography remain.

Long create/edit forms use semantic fieldsets and a two-column desktop grid, with a single column below 650px. Manual entry and workbook import are separate keyboard-accessible tabs on student and faculty creation pages. Assessment scheduling and marks import also have separate tabs. Pages without JavaScript retain both forms. The selected method is remembered per page for return visits after submission.

All existing input names, hidden IDs, form actions and multipart encoding are preserved. No fields or backend import capabilities were added or removed. The administrator creation screen supports manual entry only, matching the existing backend. Import instructions reflect the actual column names used by the current handlers.

Shared progressive enhancement also applies compact sizing to legacy forms across all roles. Short forms have a 720px maximum; longer forms have a 960px maximum. Assessment dates share one row on desktop and become a single column on mobile.

Verified: all 23 existing workflow tests pass. Browser checks cover 13 form screens across three roles at desktop and mobile widths, both method panels, keyboard switching, restored method selection, bounded form widths, and a single-row desktop date group. Form-name preservation was checked during template conversion.
