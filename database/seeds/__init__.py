"""Seeds that are not required by the schema itself.

* reference data required to run (provinces, rule catalogue, scoring config) lives
  in the baseline migration;
* ``watchlist``   — reference watchlist entries with a public source (FATF);
* ``staff``       — demo internal users (Analyst / Compliance Officer / Admin);
* ``demo_workflow`` — back-dated analyst/compliance activity on generated alerts.
"""
